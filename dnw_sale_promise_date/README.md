# Realistic Promise Dates

`dnw_sale_promise_date`, for Odoo 20 Community and Enterprise.

Odoo promises today plus the product's Delivery Time, whatever the stock or the vendor. This module shows on each quote line the earliest day that your stock and purchases support, and why.

- **Can ship on:** the first day the goods can leave the warehouse. Transport time is not included.
- **Why:** where the date comes from.
- **Use realistic dates:** a button that sets the Lead Time of the lines. Nothing is filled in until you press it.
- **Warnings:** a banner on the quote when it promises an earlier date than is realistic. It never blocks.

## What Odoo promises and what is realistic

Delivery Time is 0 and the vendor needs 20 days.

| Situation | Odoo promises | Can ship on | Why |
|---|---|---|---|
| 10 in stock, you sell 5 | today | today | In stock |
| Nothing in stock | today | in 20 days | Vendor needs 20 days |
| 10 arrive in 12 days | today | in 12 days | Arrives 5 January (P00012) |
| 10 in stock, 8 already sold, you sell 5 | today | in 20 days | Vendor needs 20 days |
| The vendor is 7 days late | today | in 20 days | P00012 is overdue, vendor needs 20 days |
| No vendor, nothing in stock | today | empty | No supply known |

## Install

1. Copy the folder `dnw_sale_promise_date` into your addons path and restart Odoo.
2. Go to Apps, choose "Update Apps List", search for "Realistic Promise Dates" and install it.

It needs the free apps Sales, Inventory and Purchase. Installing changes no Lead Time and no date.

## Set up

1. Tick "Track Inventory" on the goods you want to check.
2. On the Purchase tab of each product, add the vendor and its Lead Time. A Lead Time of 0 means "unknown".
3. Keep the Expected Arrival of your purchase order lines correct.
4. Optional, in the Inventory settings, under Advanced Scheduling: "Extra Safety Days for Promise Dates".

## Use

Make a quote. The two columns are filled in. Press **Use realistic dates**, or type your own Lead Time. A typed number stays until someone presses the button. Confirmed orders are never changed.

A salesperson does not need Inventory or Purchase rights. The reason can name a purchase order number. Only internal users can read the new fields: customers on the portal see no dates or reasons from this module.

## Every reason

| Why | Meaning | Date |
|---|---|---|
| In stock | Free stock covers the quantity | today |
| Arrives 5 January (P00012) | This order or transfer brings enough goods | yes |
| Vendor needs 23 days | Buying new goods is the fastest way: vendor Lead Time plus Days to Purchase | yes |
| P00012 is overdue, vendor needs 20 days | The late receipt is not trusted, so the vendor time is used | yes |
| P00012 is overdue | The late receipt is not trusted and there is no vendor time | no |
| Arrives 5 January | As above, for goods without an order or transfer reference | yes |
| Vendor time is not set | The vendor has a Lead Time of 0 or less, or the vendor time is over 3,650 days | no |
| Kept for later orders | The stock is needed by confirmed orders that cannot be replaced | no |
| Manufactured, not calculated | The product must be manufactured first | no |
| No supply known | No stock, no incoming goods, no vendor | no |
| Table leg: Vendor needs 20 days | For a kit: the part that takes longest, or the first part without a date | as that part |

A line gets no date and no reason if it is a service, untracked goods, a section, a note, a down payment, a rental line, or has no quantity.

## How the date is found

- Stock in the warehouse's stock location counts, including sub-locations. Goods owned by someone else do not.
- Confirmed incoming and outgoing moves count. Drafts, requests for quotation, other quotes and customer returns do not.
- Lines higher on the same quote take stock first.
- Goods that are sold for a later date are not promised again, unless they can still be bought in time.
- A receipt that is late is ignored. One expected today counts from tomorrow.
- Buy-to-order lines, including dropship, use the vendor time only.
- Dates are calendar days in your time zone. Weekends are not skipped.

## Safety days

"Can ship on" contains no safety days: it says when the goods are ready. The button sets:

`Lead Time = ready days + Security Lead Time for Sales + Extra Safety Days for Promise Dates`

Example: goods are ready on day 12, Security Lead Time is 3. The Lead Time becomes 15 and Odoo schedules the delivery on day 12. With 2 extra days: 17 and day 14. The warnings include both kinds of safety days.

Extra Safety Days can be 0 to 365. The module adds at least 0 and at most 3,650 safety days in total.

## If you typed the vendor time into Delivery Time

Some companies put the vendor's 20 days into "Delivery Time" as a workaround. The module does not add that value to its result, because the days would count twice. When you press the button, it replaces the Lead Time. If part of that value was handling time, enter it as safety days instead.

## Known limits

- Components of manufactured products are not checked.
- Only confirmed demand counts: two open quotes can show the same goods.
- Printed quotes and the customer portal show only the Delivery Date.
- Stock in other warehouses and expired lots are not handled specially. Expired lots count.
- Lines higher on a quote reduce stock even when they will be bought new, so the result can be cautious.
- Odoo 20 moves the receipt when the Expected Arrival changes. A receipt from before an upgrade can still show an older date. The module then uses the Expected Arrival of the order line while the line has one open receipt and nothing received.
- Dropshipped parts of a kit that does not track inventory are checked against stock.
- With two or three step receipts, goods that have arrived but are not yet put into stock are not counted from the next day, so the quote may show the vendor time.
- No transport time, working calendars, automatic filling or late order list.
- Not tested: online shop, quote templates, rental app, very large databases.

## Technical notes

- The fields `dnw_realistic_date`, `dnw_realistic_days` and `dnw_realistic_reason` on `sale.order.line` are calculated and not stored.
- The calculation reads stock and purchases with system rights, for the order's company only. It returns only the date and the reason.
- Odoo's own lead time calculation is not overridden. The button writes `customer_lead`.
- Stock and moves are read in grouped queries for all products of a quote. A test with 50 lines and 5,500 open moves must finish in 1.5 seconds. Each different product on the quote costs two more queries, because Odoo looks up its buying rules.
- Uninstalling removes the columns, button, banners and setting. Lead Times that were filled in stay.

## Run the tests

Use a test database.

```
odoo-bin -d test_db -i dnw_sale_promise_date --test-tags /dnw_sale_promise_date --stop-after-init
```

Tests for kits, manufacturing and dropshipping are skipped when those apps are not installed. In Odoo 20, "Manufacture" is chosen on the warehouse, not on the product, and a bill of materials decides.

## Support and licence

Questions and problems: hello@danielwidjojo.dev

Made by Daniel Widjojo. Licence: LGPL-3.
