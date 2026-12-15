# AI Value Delivery – Portfolio Automation

A standalone Python prototype for the fictional **Bank H** case study. It reads a Jira CSV snapshot and produces a Monday "chase pack":

1. **Board hygiene findings**: stale, overdue, unowned, duplicate, falsely "Done" and hidden-blocked tickets.
2. **A chase list**: one message per person, aimed at whoever is actually holding the work up.
3. **A suggested RAG status** per initiative, with the reason shown, for a human to review.

No live Jira connection, no AI API and no pip dependencies are needed. It uses only fictional case data. It does not send messages, change Jira or approve releases.

> The RAG is a *suggestion*. A person decides the final status. The weekly prompt (`weekly_status_prompt.md`) is then used manually with an approved AI tool to write the status report.

## Quick start

```powershell
python portfolio_check.py jira_export_2026-05-04.csv --today 2026-05-04 --golive golive.csv --out portfolio_check_output_2026-05-04.md
```

Requires Python 3. On Windows use `py` if `python` is not found. The date is fixed to the fictional snapshot so results are reproducible. In VS Code you can also press F5 and use the supplied launch configuration (needs the Python Debugger extension).

Run the tests:

```powershell
python -m unittest discover -s tests -v
```

## What it looks like

*(Screenshots are rendered from the script's real output on the sample data.)*

### 1. Run it and read the suggested RAG

![Running the check and the suggested RAG table](docs/1-run-and-rag.png)

Each row explains **why** it got its colour. I-2 is RED because its go-live date has passed. I-5 is RED because four different kinds of risk stack up with 27 days left.

### 2. Board hygiene findings

![Board hygiene findings table](docs/2-board-hygiene.png)

31 findings across 17 of the 20 tickets. Each finding has a suggested fix.

### 3. Chase list

![Chase list before and after](docs/4-chase-before-after.png)

The updated list chases the people who are really holding things up (Yousef, Lina, Omar) instead of the people who are stuck behind them, and no longer asks someone to "find an owner" for a ticket that should simply be closed as a duplicate.

### 4. Tests

![Test run, 10 tests passing](docs/5-tests.png)

## What changed from the original script

The first version was a good prototype but its suggestions did not match the judgment a human would apply. These are the changes, and why.

![RAG before and after](docs/3-rag-before-after.png)

| Area | Problem in the original | Change |
|---|---|---|
| **RAG: I-8** | GREEN, although 90 policies were never ingested, the compliance sign-off has no owner and is stale | RAG now counts risk types, including ownerless open tickets and "Done" tickets that are partial or sandbox-only. I-8 is now AMBER. |
| **RAG: I-5** | AMBER, because RED only triggered within 14 days of go-live | Four risk types within 30 days of go-live now makes it RED. I-5 is now RED. |
| **Chase list** | Chased the person who was *stuck* (Mei, Karim, Nour) rather than the blocker | A ticket waiting on another open ticket is not chased. Its blocker's owner is, with a "holding up AIV-102 (due 12 May)" note. |
| **Duplicates** | The duplicate AIV-109 appeared under "UNASSIGNED – needs an owner" | Duplicates are skipped everywhere (chase list, RAG counts, other findings). Matching also ignores case and punctuation. |
| **Blocked detection** | "Waiting for approval" ignored; the word "waiting" falsely marked AIV-101 as blocked | Status, an explicit `Blocked by` link, or strong wording (`cannot`, `blocked`, `needs`, `until`) now decide it. |
| **Progress check** | The `7/10` pattern could match dates like `04/30` | Only the `7 of 10` form is matched. |
| **`All` row** | Shown like a ninth initiative | Shown last and labelled as portfolio-level tickets. |
| **Hidden coupling** | `chase_list()` only worked if `hygiene()` had run first | Dates and ticket age are computed once when the CSV is loaded. |
| **Bad input** | Missing columns or bad dates crashed with a raw traceback | The run stops with a plain message naming the file, ticket or column. |
| **Windows console** | Non-ASCII Jira comments could crash `print` | Output is forced to UTF-8. |
| **Tests** | None | 10 tests: a golden-file check of the full report, rule tests, and input validation. |

Net effect on the sample data: **33 findings became 31**, because the duplicate ticket now produces only its duplicate finding.

## How the rules work

- **Risk flags:** overdue items; blocked items (status, `Blocked by` link or strong comment wording); open items with no owner; "Done" items that are partial or sandbox-only.
- **RAG:**
  - RED if go-live is missed, **or** anything is blocked or overdue within 14 days of go-live, **or** three or more flag types appear within 30 days of go-live.
  - AMBER if there is any flag.
  - GREEN otherwise.
- **Chase list:** priority is TODAY if overdue or stale for more than 14 days, otherwise "this week". Duplicates are skipped. A ticket waiting on an open ticket is attached to the blocker's owner.
- **Stale:** more than 7 days since the last update.

The thresholds are constants at the top of `portfolio_check.py`.

## Input format

`jira_export_*.csv` needs the columns `Key, Initiative, Summary, Status, Assignee, Updated, Due date` (dates as `YYYY-MM-DD`). Optional columns:

- `Latest comment`: free text, used for blocker and progress detection.
- `Blocked by`: a ticket key such as `AIV-101`. Without it, the script cannot know who the real blocker is, so validate blocker owners before sending follow-ups.

`golive.csv` has the columns `Initiative, Go-live`.

## Files

| File | Purpose |
|---|---|
| `portfolio_check.py` | The rule-based analysis script |
| `jira_export_2026-05-04.csv` | Fictional Jira input, 20 tickets |
| `golive.csv` | Planned release dates per initiative |
| `portfolio_check_output_2026-05-04.md` | Generated sample report (also the golden file for the tests) |
| `weekly_status_prompt.md` | Reusable prompt for the Friday status report |
| `tests/test_portfolio_check.py` | Golden-file, rule and validation tests |
| `docs/` | Screenshots used in this README |
| `.vscode/launch.json` | One-click F5 run configuration |

If you change the rules on purpose, regenerate the sample output and review the diff before committing, otherwise the golden-file test will fail.

## Expected result

31 findings across 17 of 20 tickets. Suggested RAG: I-2, I-5 and I-7 RED; I-1, I-3, I-6, I-8 and the `All` group AMBER; I-4 GREEN. The `All` row is a portfolio-level ticket group, not a ninth initiative.
