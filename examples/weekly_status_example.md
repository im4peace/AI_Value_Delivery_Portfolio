# Example weekly status – SYNTHETIC DEMONSTRATION DATA

> **Illustrative only.** This shows the shape of the output that `weekly_status_prompt.md` is designed to produce.
> The "THIS WEEK" input is the real script output for the fictional Bank H sample (`portfolio_check_output_2026-05-04.md`).
> The "LAST WEEK" RAGs and the "MY NOTES" below are **invented for this demonstration**. Nothing here is real bank data.
> Arrows show movement vs last week: ↓ = worse, ↑ = better, = unchanged.

## Synthetic inputs

**LAST WEEK (invented):** I-1 AMBER, I-2 AMBER, I-3 AMBER, I-4 GREEN, I-5 AMBER, I-6 AMBER, I-7 AMBER, I-8 GREEN.

**MY NOTES (invented):** Omar Khalil said on a call that he will give a decision on the security review (AIV-115) by Wed 6 May.

## A) Summary for Sara Haddad

1. Portfolio is RED: three initiatives are RED (I-2, I-5, I-7), up from none last week.
2. Nothing was unblocked this week.
3. Biggest risk: I-7 security review (AIV-115) is overdue, and go-live is 11 May.
4. Sara: please ask Information Security to approve AIV-115 by Wed 6 May.
5. Next week: Omar Khalil gives the AIV-115 decision, Wed 6 May.

## B) Initiative table

| ID | RAG | Change | Main blocker | Who can remove it | Next action | Needed by |
|---|---|---|---|---|---|---|
| I-1 | AMBER | = | Documentation pack (AIV-101) overdue since 30 Apr; Model Risk validation (AIV-102) cannot start | Yousef Tariq | Submit pack to Model Risk | Before 12 May |
| I-2 | RED | ↓ | Go-live 30 Apr missed; UAT sign-off (AIV-103) overdue since 20 Apr; change request (AIV-105) has no owner | Priya Nair (UAT); owner of AIV-105 unknown – to check | Agree a new go-live date; assign AIV-105 | 7 May |
| I-3 | AMBER | = | Vendor contract (AIV-106) unsigned since 15 Apr, with Procurement | Lina Farouk | Chase Procurement for signature | 20 May |
| I-4 | GREEN | = | None found | Karim Saleh | Finish onboarding the last 3 of 10 RMs | 22 May |
| I-5 | RED | ↓ | Ledger data access (AIV-110) needs Finance Controller sign-off, overdue since 17 Apr; value baseline (AIV-112) has no owner | Finance Controller (name unknown – to check); Rami Aziz | Get approval form signed; assign baseline owner | unknown – to check |
| I-6 | AMBER | = | Business owner disputed between Finance and Procurement (AIV-114), overdue since 15 Apr | unknown – to check | Agree one owner | unknown – to check |
| I-7 | RED | ↓ | Security review (AIV-115) overdue since 24 Apr; production deployment (AIV-116) cannot start | Omar Khalil | Decision on the review | 6 May (per my notes) |
| I-8 | AMBER | ↓ | Compliance sign-off (AIV-119) has no owner | unknown – to check | Assign an owner | 12 May |

## Things in the inputs that contradict themselves (check by hand)

- AIV-118 is Done, but its comment says 320 of 410 policies are ingested.
- AIV-111 is Done, but only in sandbox with dummy data. I-5 may overstate progress.
- AIV-109 duplicates AIV-108; it should be closed.
- AIV-116 is "To Do", but it cannot start until AIV-115 is approved. It should be Blocked.
- AIV-103 says UAT passed 18 of 20 cases, and AIV-104 (the 2 defect fixes) is Done, but the sign-off has not moved.
- AIV-120 belongs to the whole portfolio ("All"), not to one initiative.
