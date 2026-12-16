# AI Value Delivery – Portfolio Automation

**My submission to the AI Value Delivery case study** (fictional Bank H).

Each Monday an AI Value Delivery Owner needs to know which initiatives are at risk and who to chase. Each Friday they need a short status for the VP. This prototype does the first job from a Jira CSV export and prepares the input for the second:

1. **Board hygiene findings**: stale, overdue, unowned, duplicate, falsely "Done" and hidden-blocked tickets.
2. **A chase list**: one message per person, aimed at whoever is actually holding the work up.
3. **A suggested RAG** per initiative, with the reason shown, for a human to review.

It needs no Jira connection, no AI API and no pip packages. All data is **synthetic**.

## Business problem

Delivery status for a portfolio of AI initiatives lives in Jira, and the picture it gives is unreliable: tickets go stale, blockers sit in free-text comments, "Done" tickets are only partly done, and nobody is sure who to chase. Preparing the Monday chase and the Friday VP status by hand is slow, and it depends on who reads the board.

## Solution approach

Two clearly separate stages:

| Stage | What it is | Who does it |
|---|---|---|
| **1. Portfolio check** (`portfolio_check.py`) | **Deterministic Python.** Fixed rules turn a Jira CSV into hygiene findings, a chase list and a suggested RAG. Same input, same output, every time. | The script |
| **2. Weekly status** (`weekly_status_prompt.md`) | **AI-assisted, run manually.** A reusable prompt turns the stage-1 output plus the owner's own notes into a short status for the VP. | An approved AI tool, with the owner reviewing the result |

Nothing in stage 1 uses AI. There is no autonomous agent: the script never calls an AI service, sends a message or changes Jira.

## Governance controls

- **Explainable:** every RAG and every finding shows its reason, so a reviewer can see why an initiative is RED.
- **Human in charge:** the RAG is only a suggestion. In the weekly prompt the owner's notes override it, and the prompt forbids upgrading a RAG without a reason in the inputs.
- **No guessing:** the prompt tells the AI to write "unknown – to check" instead of inventing facts, and to list contradictions for the owner to check by hand.
- **Named accountability:** every chase item names a person, or is flagged as having no owner.
- **Read-only and offline:** it reads a CSV export. It sends nothing, writes only a local report, and needs no credentials.
- **Tested and reproducible:** a fixed snapshot date, 10 automated tests, and a saved sample report that the tests compare against.
- **Synthetic data only:** no real bank or customer data.

## Technical implementation

- Python 3 standard library only (`csv`, `argparse`, `re`, `datetime`); no dependencies.
- The script validates input (missing columns and bad dates stop the run with a plain message) and writes a Markdown report.
- The checks: stale (over 7 days), overdue, no owner, duplicate, "Done" but partial (`320 of 410`) or sandbox-only, "To Do" but actually blocked.
- Blocked work is detected from status, an optional `Blocked by` column, or strong wording in the comment. A ticket waiting on another open ticket is attached to its blocker's owner in the chase list.
- RAG rules are listed under [How the rules work](#how-the-rules-work).

## Practical value

- Replaces a manual read of the board with a repeatable check, so the Monday chase starts from a consistent list.
- Each person gets one message, aimed at the person who can actually remove the blocker.
- Surfaces problems that a status column hides, such as a "Done" ticket that is only sandbox-tested.
- Gives the Friday status a factual base that a person has reviewed, instead of a blank page.

Benefits are qualitative: I have not measured time saved.

## How I built this

I built this with **Claude Code**. The split of work:

- **What I decided:** the deterministic, rule-based approach; the focus on go-live timing, dependencies and ownership; and keeping a person in charge of the final RAG and any release decision.
- **What Claude Code did:** reviewed the prototype and helped improve it (RAG logic, chase-list routing, input validation), wrote the tests, rendered the screenshots in this README and helped draft the documentation.
- **What I checked myself:** I ran the script locally and reviewed its output against the sample data and the case requirements, and reviewed the rules, thresholds and how exceptions (duplicates, partly-done or sandbox-only "Done" tickets) are handled.

## Quick start

Requires Python 3. There is nothing to install.

```powershell
python portfolio_check.py jira_export_2026-05-04.csv --today 2026-05-04 --golive golive.csv --out portfolio_check_output_2026-05-04.md
```

On Windows use `py` if `python` is not found. The date is fixed to the sample snapshot so results are reproducible. In VS Code you can also press F5 (needs the Python Debugger extension).

Run the tests:

```powershell
python -m unittest discover -s tests -v
```

## What it looks like

*(Screenshots are rendered from the script's real output on the sample data.)*

### Suggested RAG

![Running the check and the suggested RAG table](docs/1-run-and-rag.png)

Each row says **why** it has its colour. I-2 is RED because its go-live date has passed. I-5 is RED because four kinds of risk stack up with 27 days left.

### Board hygiene findings

![Board hygiene findings table](docs/2-board-hygiene.png)

31 findings across 17 of the 20 tickets, each with a suggested fix.

### Chase list

![Chase list, one message per person](docs/3-chase-list.png)

Tickets that are waiting on another open ticket are not chased. Their blocker's owner is, with a "holding up" note (for example Yousef Tariq is chased for AIV-101, which holds up AIV-102). Duplicates are skipped.

### Weekly status

`examples/weekly_status_example.md` shows the shape of the Friday status that `weekly_status_prompt.md` is built to produce. It is **synthetic demonstration data**: the "last week" RAGs and notes are invented.

### Tests

![Test run, 10 tests passing](docs/4-tests.png)

## How the rules work

- **Risk flags:** overdue items; blocked items (status, a `Blocked by` link, or strong wording in the comment); open items with no owner; and "Done" items that are partial (`320 of 410`) or sandbox-only.
- **RAG:**
  - RED if go-live is missed, or anything is blocked or overdue within 14 days of go-live, or three or more flag types appear within 30 days of go-live.
  - AMBER if there is any flag.
  - GREEN otherwise.
- **Chase list:** TODAY if overdue or not updated for more than 14 days, otherwise "this week". A ticket waiting on an open ticket is attached to the blocker's owner.
- **Stale:** no update for more than 7 days.
- **Not an initiative:** the `All` row is a group of portfolio-level tickets.

The thresholds are judgment calls and sit as constants at the top of `portfolio_check.py`.

## Limits and next steps

- Blocker detection from comment text is a heuristic. The optional `Blocked by` column makes it reliable; without it, validate blocker owners before sending any chase.
- It reads one CSV snapshot, not live Jira. There is no week-over-week trend yet, which the weekly prompt asks for.
- The weekly status stage is a manual prompt, not automated, and its example is synthetic.
- Next steps: read from the Jira API and its issue links, keep history for RAG movement, and run the tests in CI.

## Input format

`jira_export_*.csv` needs `Key, Initiative, Summary, Status, Assignee, Updated, Due date` (dates as `YYYY-MM-DD`). Optional columns: `Latest comment` and `Blocked by` (a ticket key such as `AIV-101`). `golive.csv` has `Initiative, Go-live`. Missing columns or bad dates stop the run with a plain message.

## Files

| File | Purpose |
|---|---|
| `portfolio_check.py` | The rule-based analysis script |
| `jira_export_2026-05-04.csv` | Synthetic Jira input, 20 tickets |
| `golive.csv` | Planned release dates per initiative |
| `portfolio_check_output_2026-05-04.md` | Generated sample report (also the golden file for the tests) |
| `weekly_status_prompt.md` | Reusable prompt for the Friday status |
| `examples/weekly_status_example.md` | Synthetic example of that status |
| `tests/test_portfolio_check.py` | Golden-file, rule and validation tests |
| `docs/` | Screenshots used in this README |
| `.vscode/launch.json` | F5 run configuration |

If you change the rules on purpose, regenerate the sample report and review the diff, otherwise the golden-file test will fail.
