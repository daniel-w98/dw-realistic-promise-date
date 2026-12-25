# Realistic promise dates: test report

Date: 25 December 2026. Module `dnw_sale_promise_date` 20.0.1.0.0 on Odoo 20.0, Community and Enterprise.

**Result: all automatic tests pass.** The screen results are in the table below.

## Automatic tests

Every run is a new database: install, then the module tests.

| Database | Tests | Result |
|---|---|---|
| Community | 78 | 0 failures |
| Community with Manufacturing | 78 | 0 failures |
| Community, many apps | 78 | 0 failures |
| Enterprise, many apps | 78 | 0 failures |

## Screens

Demo databases in a desktop browser. The steps are in [functional-tests.md](functional-tests.md).

| Case | Community | Enterprise |
|---|---|---|
| Quote with the two columns and the reasons | Pass | Pass |
| Banner for a Lead Time that is too early | Pass | Pass |
| **Use realistic dates** | Pass | Pass |
| Banner for a Delivery Date that is too early | Pass | Pass |
| Extra safety days setting, also the value 400 | Pass | Pass |
| Confirmed order: delivery date, no columns or button | Pass | Pass |
| Unit price and amount stay in view at 1,280, 1,400, 1,600 and 1,920 px (QA-PRO-60) | Pass | Pass |
| Customer's portal page | Pass | Pass |

## Different on Odoo 20

- The product field "Customer Lead Time" is now called "Delivery Time".
- Odoo moves the receipt when the Expected Arrival of the order line changes.
- "Manufacture" is chosen on the warehouse, not on the product. A bill of materials decides.
- Each different product on a quote costs two more database queries, not one.

## Install, update and uninstall

On Community: installed alone, updated, uninstalled and installed again without errors. A comparison of tables, fields, views, menus and scheduled actions before and after showed no leftovers.

## Not tested

- Speed measurements by hand. The automatic speed test is part of the runs above.
- Upgrade from Odoo 19 to Odoo 20 of a database with data.
- A second language, the online shop, quote templates, the rental app, expired lots, goods in transit between warehouses, many users at once, very large databases, a real phone.
