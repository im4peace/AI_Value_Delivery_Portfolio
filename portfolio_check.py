#!/usr/bin/env python3
"""
portfolio_check.py - turn a raw Jira CSV export into the Monday chase pack.

Usage:
    python3 portfolio_check.py jira_export.csv --today 2026-05-04 [--golive golive.csv] [--out report.md]

What it does (no Jira admin rights or API keys needed - works off a CSV export):
  1. Board hygiene: stale, overdue, unassigned, duplicates, "Done" with partial
     progress, "To Do" items that are really blocked, blockers with no linked owner.
  2. Chase list grouped by person - one line per ask, so each person gets ONE message.
     Tickets that are waiting on another ticket are not chased; the blocker's owner is.
  3. Suggested RAG per initiative from simple, explainable rules. The human decides
     the final RAG; the script only proposes it and shows the reason.
Output is Markdown, ready to paste into Teams/Confluence or feed to an LLM prompt.

Optional input column: "Blocked by" (a ticket key, e.g. AIV-101). When present it is used
instead of guessing from comment text.
"""
import argparse, csv, re, sys
from collections import defaultdict
from datetime import date, datetime

STALE_DAYS = 7          # no update for a week = stale
CRITICAL_STALE = 14     # two weeks = chase today
RED_WINDOW_BLOCKED = 14 # blocked/overdue this close to go-live = RED
RED_WINDOW_MULTI = 30   # 3+ risk flags this close to go-live = RED
PORTFOLIO_GROUP = "All"  # ticket group that is not a real initiative

REQUIRED = ["Key", "Initiative", "Summary", "Status", "Assignee", "Updated", "Due date"]
# Strong blocker wording only. "waiting" is covered by status, "Blocked by" or the status itself.
BLOCK_WORDS = re.compile(r"\b(cannot|can't|blocked|needs|until)\b", re.I)
# "7 of 10" style progress. Slash form is deliberately excluded: it matches dates.
PARTIAL = re.compile(r"(?<![\w/])(\d+)\s+of\s+(\d+)(?![\w/])", re.I)
SANDBOX = re.compile(r"\b(sandbox|dummy|mock)\b", re.I)
BLOCKED_STATUSES = {"blocked", "waiting for approval"}

# Finding codes (used by the RAG rules)
STALE, OVERDUE, NO_OWNER, DUPLICATE, PARTIAL_DONE, SANDBOX_DONE, HIDDEN_BLOCK, BLOCK_NO_REASON = (
    "stale", "overdue", "no_owner", "duplicate", "partial_done", "sandbox_done",
    "hidden_block", "block_no_reason")


def d(s, where=""):
    if not s or not s.strip():
        return None
    try:
        return datetime.strptime(s.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise SystemExit(f"Bad date {s!r}{' in ' + where if where else ''}: expected YYYY-MM-DD")


def read_csv(path, required):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = [c for c in required if c not in (reader.fieldnames or [])]
            if missing:
                raise SystemExit(f"{path}: missing column(s): {', '.join(missing)}")
            return list(reader)
    except FileNotFoundError:
        raise SystemExit(f"File not found: {path}")


def load(path, today):
    """Read the Jira export, parse dates once and attach derived fields."""
    rows = read_csv(path, REQUIRED)
    for r in rows:
        for k in list(r):
            if isinstance(r[k], str):
                r[k] = r[k].strip()
            elif r[k] is None:
                r[k] = ""
        where = f"{path} ({r['Key'] or 'row'})"
        r["_updated"] = d(r["Updated"], where)
        r["_due"] = d(r["Due date"], where)
        r["_age"] = (today - r["_updated"]).days if r["_updated"] else None
        r["_done"] = r["Status"].lower() == "done"
        r["_comment"] = r.get("Latest comment", "")
        r["_blocked_by"] = r.get("Blocked by", "")
    return rows


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def find_duplicates(rows):
    """Return {duplicate_key: kept_key}. The first ticket seen is kept."""
    seen, dups = {}, {}
    for r in rows:
        sig = (r["Initiative"], norm(r["Summary"]))
        if sig in seen:
            dups[r["Key"]] = seen[sig]
        else:
            seen[sig] = r["Key"]
    return dups


def is_blocked(r, by_key):
    """Open ticket that cannot proceed: status, explicit link to an open ticket, or strong wording."""
    if r["_done"]:
        return False
    if r["Status"].lower() in BLOCKED_STATUSES:
        return True
    up = by_key.get(r["_blocked_by"])
    if up and not up["_done"]:
        return True
    return bool(BLOCK_WORDS.search(r["_comment"]))


def hygiene(rows, today, dups):
    issues = []  # (key, code, problem, fix)
    for r in rows:
        k, st = r["Key"], r["Status"].lower()
        done, age, due, cmt = r["_done"], r["_age"], r["_due"], r["_comment"]
        if k in dups:
            issues.append((k, DUPLICATE, f"Duplicate of {dups[k]}", f"Close as duplicate, keep {dups[k]}"))
            continue  # nothing else is worth saying about a ticket that will be closed
        if not done and age is not None and age > STALE_DAYS:
            issues.append((k, STALE, f"Stale - no update for {age} days", "Owner to update or close"))
        if not done and due and due < today:
            issues.append((k, OVERDUE, f"Overdue since {due:%d %b}", "Re-plan due date with owner; flag if on critical path"))
        if not r["Assignee"]:
            issues.append((k, NO_OWNER, "No assignee", "Assign a named owner"))
        m = PARTIAL.search(cmt)
        if done and m and m.group(1) != m.group(2):
            issues.append((k, PARTIAL_DONE, f"Marked Done but comment says {m.group(0)}", "Reopen, or split the remainder into a new ticket"))
        if done and SANDBOX.search(cmt):
            issues.append((k, SANDBOX_DONE, "Marked Done but only in sandbox/dummy data", "Add follow-on ticket for real-data validation"))
        if st == "to do" and (BLOCK_WORDS.search(cmt) or r["_blocked_by"]):
            issues.append((k, HIDDEN_BLOCK, "Status To Do but comment shows it is blocked", "Move to Blocked and link the blocking ticket"))
        if st == "blocked" and not cmt and not r["_blocked_by"]:
            issues.append((k, BLOCK_NO_REASON, "Blocked with no reason", "Add blocker, blocker owner and needed-by date"))
    return issues


def chase_list(rows, today, dups):
    """One entry per person. Duplicates are skipped; tickets waiting on an open ticket are
    attached to the blocker's owner instead of chasing the person who is stuck."""
    by_key = {r["Key"]: r for r in rows}
    blocks = defaultdict(list)  # blocker key -> tickets it holds up
    for r in rows:
        up = by_key.get(r["_blocked_by"])
        if up and not up["_done"] and not r["_done"] and r["Key"] not in dups:
            blocks[up["Key"]].append(r)

    by_person = defaultdict(list)
    for r in rows:
        if r["_done"] or r["Key"] in dups:
            continue
        waiting_on = by_key.get(r["_blocked_by"])
        if waiting_on and not waiting_on["_done"]:
            continue  # chase the blocker, not the person who is stuck behind it
        who = r["Assignee"] or "UNASSIGNED (needs an owner)"
        due, age = r["_due"], r["_age"] or 0
        late = bool(due and due < today)
        if late or age > STALE_DAYS or not r["Assignee"]:
            prio = "TODAY" if late or age > CRITICAL_STALE else "this week"
            line = f'[{prio}] {r["Key"]} ({r["Initiative"]}) {r["Summary"]}' + (f' - due {due:%d %b}' if due else "")
            held = blocks.get(r["Key"])
            if held:
                line += " - holding up " + ", ".join(
                    f'{h["Key"]}' + (f' (due {h["_due"]:%d %b})' if h["_due"] else "") for h in held)
            by_person[who].append(line)
    return by_person


def rag(rows, today, golive, issues, dups):
    """Suggested RAG. Counts distinct risk flags per initiative and weighs them by time to go-live."""
    by_key = {r["Key"]: r for r in rows}
    codes = defaultdict(set)  # ticket -> finding codes
    for k, code, _, _ in issues:
        codes[k].add(code)

    groups = defaultdict(list)
    for r in rows:
        if r["Key"] not in dups:
            groups[r["Initiative"]].append(r)

    out = {}
    order = sorted(groups, key=lambda g: (g == PORTFOLIO_GROUP, g))  # portfolio group last
    for ini in order:
        items = groups[ini]
        open_items = [r for r in items if not r["_done"]]
        overdue = [r for r in open_items if r["_due"] and r["_due"] < today]
        blocked = [r for r in open_items if is_blocked(r, by_key)]
        unowned = [r for r in open_items if not r["Assignee"]]
        unverified = [r for r in items if r["_done"] and codes[r["Key"]] & {PARTIAL_DONE, SANDBOX_DONE}]
        gl = golive.get(ini)
        days_left = (gl - today).days if gl else None

        flags = []
        if overdue: flags.append(f"{len(overdue)} overdue item(s)")
        if blocked: flags.append(f"{len(blocked)} blocked item(s)")
        if unowned: flags.append(f"{len(unowned)} item(s) with no owner")
        if unverified: flags.append(f"{len(unverified)} 'Done' item(s) not really finished")

        if gl and gl < today:
            colour, reasons = "RED", [f"go-live {gl:%d %b} already missed"]
        elif days_left is not None and days_left <= RED_WINDOW_BLOCKED and (blocked or overdue):
            colour, reasons = "RED", [f"{days_left} days to go-live"] + flags
        elif days_left is not None and days_left <= RED_WINDOW_MULTI and len(flags) >= 3:
            colour, reasons = "RED", [f"{len(flags)} risk types with {days_left} days to go-live"] + flags
        elif flags:
            colour, reasons = "AMBER", flags
        else:
            colour, reasons = "GREEN", ["no overdue, blocked, ownerless or unverified items"]
        label = f"{ini} (portfolio-level tickets, not an initiative)" if ini == PORTFOLIO_GROUP else ini
        out[label] = (colour, "; ".join(reasons))
    return out


def build_report(rows, today, golive):
    dups = find_duplicates(rows)
    issues = hygiene(rows, today, dups)
    lines = [f"# Portfolio check - {today:%a %d %b %Y}", ""]
    lines += ["## Suggested RAG (confirm by hand)", "", "| Initiative | Suggested | Why |", "|---|---|---|"]
    lines += [f"| {k} | {c} | {why} |" for k, (c, why) in rag(rows, today, golive, issues, dups).items()]
    lines += ["", f"## Board hygiene - {len(issues)} findings across "
              f"{len({i[0] for i in issues})} of {len(rows)} tickets", "",
              "| Ticket | Problem | Fix |", "|---|---|---|"]
    lines += [f"| {k} | {p} | {f} |" for k, _, p, f in issues]
    lines += ["", "## Chase list (one message per person)", ""]
    for who, asks in sorted(chase_list(rows, today, dups).items()):
        lines.append(f"**{who}**")
        lines += [f"- {x}" for x in asks]
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--golive", help="CSV with columns Initiative,Go-live (YYYY-MM-DD)")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    today = d(a.today, "--today")
    rows = load(a.export, today)
    golive = {}
    if a.golive:
        golive = {r["Initiative"].strip(): d(r["Go-live"], a.golive)
                  for r in read_csv(a.golive, ["Initiative", "Go-live"])}
    text = build_report(rows, today, golive)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
