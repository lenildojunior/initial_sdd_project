# Quickstart: Agent Credit Control

Validates the feature end to end after implementation. Rules are in [data-model.md](./data-model.md)
and screens in [contracts/ui-screens.md](./contracts/ui-screens.md).

## Setup

Requires Python 3.13 and `uv`. From the repository root:

```bash
uv sync
uv run python -m scripts.init_db            # prints the admin login and password once
uv run python -m unittest discover tests    # all tests pass
uv run streamlit run app.py
```

Run `uv run python -m scripts.init_db --reset` to restore the test data. This erases the current database file.

## Test data

Contracts cover whole months, relative to the month the script runs; spending is in the current month.

| Client | Client contracts | Users |
|--------|------------------|-------|
| Alfa | BASE_QUOTA 100, 12 months from this month | Ana: quota 50, spent 20 (plus 15 last month). Bruno: quota 40, spent 40. Carla: no contract |
| Beta | BASE_QUOTA 100, last month and this month; ADDON_CREDIT 30, last month only | Davi: quota 70, spent 10. Elisa: quota 60, spent 5 |
| Gama | none | Fabio: no contract, spent 5. Unknown user 999: spent 3 |

User contracts are BASE_QUOTA for 12 months, from this month in Alfa and from last month in Beta.

## Scenarios

Run in order, starting from fresh data.

1. **Sign-in**: a wrong password is refused. The printed password opens Home.
2. **Home**: Alfa 100 with no alerts; Beta 100, over-allocated by 30 and with a contract about to end;
   Gama 0.
3. **Client**: open Alfa. Cards show 100 and 10. Ana shows 50/20/30 (quota/spent/available). Bruno
   shows 40/40/0, highlighted. Carla is not listed but can be given a first contract.
4. **Quota limits**: edit Ana's contract. The range is 20 to 60. 19 and 61 are refused. 60 is accepted
   and unallocated becomes 0. Set it back to 50.
5. **First contract**: give Carla 11: refused, maximum 10. Give her 10: accepted, unallocated 0. Edit
   it to 0: unallocated returns to 10.
6. **Client contract limit**: click the total credits card and lower the base contract to 89: refused,
   minimum 90. Add an ADDON_CREDIT of 30 for this month only: total 130, unallocated 40. It is
   highlighted only during the last 7 days before its end date.
7. **End a quota**: end Ana's quota. It shows 30 returned now and 50 from next month. After
   confirming, her quota is 20 ending on the last day of the month, and unallocated is 70.
8. **Over-allocation**: in Beta, raising Elisa's quota is refused. Lowering Davi to 60 is accepted and
   the excess becomes 20. Asking to end Davi's quota then shows 50 returned now, of which 20 reduce
   the excess and 30 become unallocated. Cancel it.
9. **Spending outside the list**: Gama shows Fabio with 5 and unknown user 999 with 3.

Behavior on other dates, at month changes, when spending cannot be read, and with simultaneous
changes is covered by the automated tests.
