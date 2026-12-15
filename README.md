# AI Value Delivery – Portfolio Automation

A standalone Python prototype for the fictional Bank H case study. It analyses a Jira CSV snapshot, flags board hygiene issues, groups follow-ups by assignee and proposes initiative RAG statuses for human review. No live Jira connection or AI API is required.

## Run in VS Code

1. Extract the ZIP and open this folder using File > Open Folder.
2. Install Python 3 and the Microsoft Python extension if needed. Select your Python interpreter using Python: Select Interpreter.
3. Open Terminal > New Terminal and run:

```powershell
python portfolio_check.py jira_export_2026-05-04.csv --today 2026-05-04 --golive golive.csv --out portfolio_check_output_2026-05-04.md
```

On Windows, use `py` instead of `python` if necessary. Alternatively, press F5 and select the supplied launch configuration (requires the Python Debugger extension).

No pip dependencies are required. The date is fixed to the fictional assessment snapshot for reproducibility.

## Files

- `portfolio_check.py`: rule-based analysis script.
- `jira_export_2026-05-04.csv`: fictional Jira input, 20 tickets. The optional `Blocked by` column links a ticket to the ticket holding it up.
- `golive.csv`: planned release dates.
- `portfolio_check_output_2026-05-04.md`: generated sample report.
- `tests/test_portfolio_check.py`: golden-file and rule tests. Run `python -m unittest discover -s tests`. If you change the rules on purpose, regenerate the sample output and review the diff.
- `weekly_status_prompt.md`: reusable prompt for preparing weekly status reports from the output and human notes.

## Expected result

31 findings across 17 of 20 tickets. Suggested RAG: I-2, I-5 and I-7 RED; I-1, I-3, I-6, I-8 and the `All` group AMBER; I-4 GREEN. The script provides suggested RAG, not the final human-reviewed portfolio assessment. The `All` row is a portfolio-level ticket group, not a ninth initiative.

## How the rules work

- **Risk flags:** overdue items, blocked items (status, `Blocked by` link or strong wording in the comment), open items with no owner, and "Done" items that are partial or sandbox-only.
- **RAG:** RED if go-live is missed, or if anything is blocked or overdue within 14 days of go-live, or if 3+ flag types appear within 30 days. AMBER if any flag. GREEN otherwise.
- **Chase list:** duplicates are skipped. A ticket waiting on another open ticket is not chased; its blocker's owner is, with a "holding up" note. Without a `Blocked by` value the script cannot know who the real blocker is, so validate blocker owners before sending follow-ups.
- Input is validated: missing columns and bad dates stop the run with a plain message.

This prototype uses only fictional case data. It does not send messages, change Jira or approve releases. The weekly prompt is used manually with an approved AI tool.