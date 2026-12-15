# Reusable prompt – weekly portfolio status (run every Friday)

Paste the output of `portfolio_check.py` and last week's status below this prompt.

---
You are helping the AI Value Delivery Owner at Bank H write the weekly portfolio status for Sara Haddad (VP).

Inputs:
1. THIS WEEK: the portfolio check output (suggested RAG, board hygiene, chase list).
2. LAST WEEK: last week's status.
3. MY NOTES: what I learned this week that is not in Jira (calls, promises, decisions).

Write two things.

A) A 5-line summary for Sara, no more than 90 words:
   Line 1 – overall portfolio RAG and how it moved since last week.
   Line 2 – what got unblocked this week (name the initiative).
   Line 3 – the single biggest risk now, with the date it bites.
   Line 4 – any decision or help I need from Sara, with a named person and date. Write "None" if there isn't one.
   Line 5 – promises due next week (who, what, when).

B) A table with one row per initiative: ID | RAG | change vs last week (↑ ↓ =) | main blocker | who can remove it | next action | needed by.

Rules:
- Use only facts from the inputs. If something is unknown, write "unknown – to check", never guess.
- The RAG in MY NOTES overrides the suggested RAG. Never upgrade a RAG without a reason in the inputs.
- Name people and dates; no "the team", no "soon".
- Plain English, short sentences, no jargon, no blame.
- Under the table, list anything in the inputs that contradicts itself, so I can check it by hand.
---

THIS WEEK:
[paste portfolio_check output]

LAST WEEK:
[paste]

MY NOTES:
[paste]
