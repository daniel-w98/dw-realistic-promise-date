# Realistic promise dates: test report for Odoo 18

Date: 25 December 2026. Odoo 18.0, Community and Enterprise. Module version 18.0.1.0.0. Module `dnw_sale_promise_date`.

**Result: no functional bug is open.** The module was ported from the Odoo 19 version. All automatic tests and the screens were run again on Odoo 18.

## Automatic tests

| Database | Tests | Passed | Failed | Skipped |
|---|---|---|---|---|
| Community with related apps | 77 | 77 | 0 | 0 |
| Enterprise with related apps | 77 | 77 | 0 | 0 |
| Only what the module needs | 77 | 72 | 0 | 5 |

The 5 skipped tests need Dropshipping or Manufacturing.

## Screens

Tested on the real screens with test quotes (browser scripts, pictures checked), on Community and on Enterprise:

- a new quote: date and reason follow the quantity before saving;
- every reason in the user guide except "Manufactured, not calculated";
- **Use realistic dates**, pressed twice, and a Lead Time typed by hand;
- both warnings, the extra safety days (400 and -1 are refused), confirming the order;
- Security Lead Time for Purchase, an order in dozens;
- the customer portal shows no dates, reasons or purchase orders;
- a salesperson without stock or purchase rights.

Uninstalling leaves no fields, views or data behind. Checked on both editions.

## Points found, not changed

- With the chatter beside the form, for example in a window of 1,600 px, the order lines scroll sideways and Amount is out of view. Hide a column you do not need with the button at the right of the column titles.
- On a phone, Odoo shows order lines as cards, without "Can ship on" and "Why". The warning above the quote still shows.

## Not tested

- On the screens: kits, manufactured goods, buy to order, two companies. Automatic tests cover them where the apps are installed.
- A second language, the online shop, goods in transit between warehouses, many users at once, very large databases, a real phone.
