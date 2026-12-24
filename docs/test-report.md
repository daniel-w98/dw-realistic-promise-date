# Realistic promise dates: test report

Date: 24 December 2026, second round. Module `dnw_sale_promise_date` 19.0.1.0.0 on Odoo 19.0, Community and Enterprise, PostgreSQL 17.

**Result: meets the pass rule of the test plan.** No blocker or major bug is open. 1 minor point is partly fixed (BUG-06).

## Summary of the plan cases
| Edition | Cases | Passed | Failed | Not run |
|---|---|---|---|---|
| Community | 60 | 57 | 1 | 2 |
| Enterprise | 60 | 58 | 1 | 1 |

Failed on both: QA-PRO-60 (BUG-06). Not run: QA-PRO-30 (second language) on both, QA-PRO-07 (rental) on Community.

## Automatic tests
| Database | Tests | Passed | Failed | Skipped |
|---|---|---|---|---|
| Community | 76 | 76 | 0 | 0 |
| Enterprise | 76 | 76 | 0 | 0 |
| Empty Community | 76 | 71 | 0 | 5 |

The 5 skipped tests need Dropshipping or Manufacturing. The 76 include 17 tests in `tests/test_negative.py`. One more Enterprise run with the Rental app, 118 tests including tests of that app, had no failure.

## Open bugs

### BUG-06 (minor, partly fixed): the "Why" column and the width of the line list
- Round 2: the text was cut off at every width, and with the chatter beside the form the list scrolled sideways by 285 px at 1,400 px.
- Fixed after round 2 and checked on Community at 1,400 px: the column is narrower and long reasons wrap onto two lines. All seven demo reasons are fully readable.
- Still open: at 1,400 px with the chatter beside the form, the list scrolls sideways by 185 px, so Amount is out of view. Hide a column you do not need with the button at the right of the column titles.

## Fixed since round 1
| Bug | Was | Retest |
|---|---|---|
| BUG-01 major | A portal user could read supply data | Fixed. Portal page and remote calls on both editions, real PDF text in an automatic test |
| BUG-02 major | Expected Arrival ignored after raising the quantity | Fixed. Community screen, tests and scripts on both |
| BUG-03 minor | Negative vendor time gave a past date | Fixed. Community screen, tests and scripts on both |
| BUG-04 minor | Very large numbers stopped the quote from opening | Fixed. Community screen and the setting on both, tests and scripts |
| BUG-05 minor | Reason ended with "(False)" | Fixed. Tests and scripts on both (cannot be made from the screen) |

Round 1: 64 automatic tests, 5 failed, 2 major and 3 minor bugs. Its "59 passed" for the empty database counted 5 skipped tests as passed.

## Screens
Test records and most setup were made by remote calls on the two demo databases.

- Community, by hand: FT-PRO-07 to 13 and 16 to 20. Buttons, confirming, the Lead Time and quantity edits and the purchase order changes were done on screen. FT-PRO-07 delivery dates were read by remote call, not from the delivery screen.
- Both editions: the button, the banners, the setting with 400, the column widths, the customer's portal page.
- FT-PRO-15 was not run by hand: it needs a new user account. An automatic test covers it.

Records were cancelled or archived and changed settings put back afterwards.

## Observations, not counted as bugs
- After part of a purchase is received, raising the quantity makes a second receipt move. The module follows the move dates, so a line can show a later date than the buyer typed. PRO-08 allows this.
- A negative Days to Purchase can give "Vendor needs 0 days".
- The developer's `test_pro_24_portal_page_and_printed_quote` asks for a PDF, but test mode returns HTML. The real PDF is checked in `test_negative.py`.
- One extra query per product on a quote (64 for 50 products, 214 for 200). With 200 lines the form opened in about 0.3 s and one edit took about 1 s (server side).
- There is a translation template but no translation.

## Not tested
- FT-PRO-01 by installing from the Apps screen (checked in the shell instead).
- A second language, the online shop, expired lots, goods in transit between warehouses, many users at once, very large databases, a real phone.
