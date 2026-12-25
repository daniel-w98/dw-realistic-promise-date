# Realistic promise dates: requirements

Module `dnw_sale_promise_date`, version one, Odoo 20. Depends on `sale_stock` and `purchase_stock`.

## Background
Odoo promises today plus the product's Delivery Time, whatever the stock or the vendor.

**Example.** A pump is not in stock. The vendor needs 20 days. Delivery Time is 0. Odoo promises today. With this module the quote line says "Vendor needs 20 days". If 10 pumps already arrive in 12 days and are free, it says "Arrives 5 January (P00012)".

**Goal.** Each quote line shows the earliest day that stock and purchases support, and why. A button uses it.

**Users.** The salesperson reads the date, presses the button or types a number. The buyer keeps vendor lead times and arrival dates correct. An administrator sets the extra safety days.

## Gap with standard Odoo 20

| Need | Community and Enterprise | Module adds |
|---|---|---|
| Date based on supply | Lead Time comes from the product only | "Can ship on" per line |
| Availability on a quote | Chart icon shows forecast quantity on the promised date, no earliest date | Earliest date |
| Reason | None per line | "Why" column |
| Fill the date | Typed by hand | Button |
| Delivery Date too early | Popup compares with lead times only | Banner that uses supply |
| Vendor time | Used when buying, not for the quote's Lead Time | Used on the quote |

Checked in the Community source. In Enterprise, a search of sales code and module names found no promise date feature.

## Words used
- **Ready days (R):** days from today until all goods of a line can leave the warehouse. Transport time is not included.
- **Suggested lead time (S):** R + Odoo's sales safety days (Security Lead Time for Sales) + the module's extra safety days.
- **Need:** the line quantity in the product's unit.

## Requirements
Priority: M = must, S = should.

**PRO-01 (M) Installing changes nothing.** Accept: before the button is pressed, Lead Time, expected date and delivery dates equal those without the module.

**PRO-02 (M) Result per line.** Quotes (draft, sent) show `dnw_realistic_date` (today + R), `dnw_realistic_days` (R) and `dnw_realistic_reason`. Calculated, not stored. An unknown date is empty, never "today". Accept: all lines are current after saving and after reopening.

**PRO-03 (M) Which lines.** Goods with Track Inventory, and kits with a tracked part. Nothing for services, untracked goods, combo headers, sections, notes, down payments, rental lines, or quantity 0 or less. Accept: date and reason are empty.

**PRO-04 (M) Stock.** Count quantity on hand in the line's warehouse stock location and its sub-locations, without owner. Accept: owned goods, other warehouses and a check location outside the stock location do not count.

**PRO-05 (M) Units.** Convert to the product's unit. Accept: 1 dozen wanted and 10 in stock is not enough.

**PRO-06 (M) Lines above.** Subtract the need of lines higher on the same quote that use the same product (also as a kit part) and warehouse. Buy-to-order lines subtract nothing. Accept: 10 in stock, lines of 7 and 7, vendor 20: R is 0, then 20.

**PRO-07 (M) Open moves.** Use stock moves of the company that are waiting, confirmed, partially or fully available. Incoming: from outside the stock location with final destination inside. Outgoing: the reverse. Use the final destination, else the destination. Not counted: moves within the stock location, customer returns, drafts, requests for quotation, other quotes. Outgoing moves dated today or earlier count today. Accept: goods sold on a two-step delivery are not promised again; a two-step receipt counts once.

**PRO-08 (M) Receipt date.** For a purchase line with exactly one open vendor receipt and nothing received, use the line's Expected Arrival. If that is past, use the later of it and the receipt date. Otherwise use each receipt's date. Open receipts are counted as vendor transfers, not moves: several moves of the line in one transfer are one receipt, a move without a transfer counts as its own. Accept: buyer moves Expected Arrival from day 50 to 40: R = 40, also after raising the quantity first. After 4 of 10 are received and the rest moved to day 3: R = 3.

**PRO-09 (M) Overdue.** An incoming move dated before today is not counted. One expected today counts from tomorrow. Accept: a 7 days late receipt gives vendor time and its order number.

**PRO-10 (M) Finding the day.** Take the balance at the end of each day. D is the first day from which the balance never falls below need, looking up to day L (vendor time). If D exists, R = D, otherwise R = L. If L is unknown, look at all future days and use D if it exists. Accept: 1,000 in stock, 2,000 sold for day 300, vendor 5, want 1: R = 0. Receipt on day 60, vendor 5: R = 5.

**PRO-11 (M) Vendor time.** L is the total delay from Odoo's own lead time method for the warehouse stock location, rounded up. It includes Days to Purchase. Take the vendor as that method does, ignoring minimum quantity. If there is no Buy rule, L = vendor lead time + Days to Purchase. Accept: 20 + 3 gives 23.

**PRO-12 (M) Unknown vendor time.** No valid vendor, a vendor lead time of 0 or less, or a vendor time of more than 3,650 days means L is unknown, even with Days to Purchase. R is never negative. If PRO-10 finds no D, there is no date. Reason, first match: "Kept for later orders" (balance reaches need on some day), overdue, "Vendor time is not set" (vendor with 0 or less, or more than 3,650 days), "No supply known".

**PRO-13 (M) Buy-to-order.** Lines Odoo marks as buy-to-order, including dropship, and kit parts with the Replenish on Order route, ignore stock and moves: R = L. Accept: stock 100, vendor 20: R = 20.

**PRO-14 (S) Kits** (only if Manufacturing is installed). Calculate every tracked part, including parts of sub-kits. The line takes the largest R. If any part is unknown, the line is unknown. Accept: parts free: 0; all sold, vendor 20: 20; one part arrives in 6 days: 6.

**PRO-15 (M) Manufactured** (Odoo would manufacture it at this location; in Odoo 20 "Manufacture" is a route of the warehouse and a bill of materials decides). Stock and open moves give a date as in PRO-10. Otherwise, or if buy-to-order, no date: "Manufactured, not calculated".

**PRO-16 (M) Texts** are exactly as in "Screen texts" and translatable.

**PRO-17 (M) Time zone.** "Today" and all move dates are calendar days in the user's time zone. Weekends are not skipped. Accept: a receipt late in the evening lands on the user's local day.

**PRO-18 (M) Button.** On draft and sent quotes. Each line with a date gets Lead Time = S. Other lines stay. It never sets the Delivery Date and never writes a negative Lead Time. Portal and public users cannot use it. Accept: pressing twice gives the same result.

**PRO-19 (M) Safety days.** New company setting, whole number, default 0, from 0 to 365. The safety days added (Odoo's and these) are limited to between 0 and 3,650, so that very large numbers do not stop the quote or the button. "Can ship on" contains no safety days. Accept: goods on day 12, Odoo 3, extra 0: Lead Time 15, delivery scheduled day 12. With extra 2: 17 and day 14.

**PRO-20 (M) Typed numbers** stay until someone presses the button. No automatic filling. Accept: type 9, change quantity, save: still 9.

**PRO-21 (M) Confirmed orders.** No columns, button or banners, and the module never writes to them. Accept: confirming changes no Lead Time.

**PRO-22 (M) Delivery Date banner.** On a draft or sent quote, show it when the Delivery Date (user's local day) is before today + the largest S of lines with a date, rounded up. Accept: it disappears when the date is late enough.

**PRO-23 (M) Banner before confirming.** On a draft or sent quote without Delivery Date, show it when any line with a date has Lead Time below its S. It never blocks. No popup. Accept: gone after the button.

**PRO-24 (M) Rights.** A salesperson without Inventory or Purchase rights gets date and reason, including order numbers, without error. The calculation reads with system rights and returns nothing else. Portal and public users can read none of the new fields of orders and lines, and the portal page and printed quote still open for them.

**PRO-25 (M) Companies.** Stock, moves, vendor, Days to Purchase and safety days are those of the order's company. Accept: order of company B while A is selected uses B's vendor.

**PRO-26 (S) Speed.** A 50 line quote with 5,000 open moves calculates in under 1.5 seconds on the test machine. Moves are not searched line by line. Measured by an automatic test: two extra queries for each different product on the quote.

**PRO-27 (M) Uninstall** works without errors. Columns, button, banners and setting disappear. Lead Times filled earlier stay.

**PRO-28 (S) Demo data** (demo databases only) has a quote showing each main reason.

## Screen texts
Order lines, both columns shown by default, can be hidden:
- `Can ship on`. Help: `First day the goods can leave the warehouse. Transport time is not included.`
- `Why`. Help: `Where this date comes from.`

Reasons:

| Case | Text |
|---|---|
| R = 0 from stock | `In stock` |
| Waiting for incoming goods | `Arrives 5 January (P00012)` (the date equals "Can ship on"; the reference is the order or transfer that makes stock sufficient) |
| Vendor time | `Vendor needs 23 days` / `Vendor needs 1 day` |
| Vendor time, with an overdue receipt | `P00012 is overdue, vendor needs 20 days` / `... 1 day` |
| Overdue, no vendor time | `P00012 is overdue` |
| Waiting for incoming goods without any reference | `Arrives 5 January` |
| Vendor lead time 0 or less, or vendor time over 3,650 days | `Vendor time is not set` |
| Stock is needed by later orders | `Kept for later orders` |
| Manufactured | `Manufactured, not calculated` |
| Nothing found | `No supply known` |
| Kit, unless all parts are in stock | `Table leg: Vendor needs 20 days` (part with the largest R, or first unknown part) |

An overdue reference is only named for purchase orders.

- Button: `Use realistic dates`. Help: `Set the Lead Time of each line that has a date, including safety days.`
- Setting, in Inventory > Configuration > Settings, Advanced Scheduling: `Extra Safety Days for Promise Dates`. Help: `Extra days added when you press "Use realistic dates", on top of the Security Lead Time for Sales. Odoo's own calculation does not change.` Input: `Add [0] days`.
- Error: `Extra safety days must be between 0 and 365.`
- Delivery Date banner: `The Delivery Date is too early. For the lines with a known date, the earliest realistic Delivery Date is 25 January 2027.`
- Confirm banner: `These lines promise an earlier date than is realistic: Pump, Valve. Press "Use realistic dates" or check them before you confirm.`

## Out of scope and known limits
- No automatic filling, late orders list, older Odoo versions, transport time or working calendars.
- Components of manufactured products are not checked.
- Only confirmed demand counts: two open quotes can show the same goods.
- Printed quotes and the portal show only the Delivery Date.
- Stock in other warehouses and expired lots are not handled specially (expired lots count).
- Lines above reduce stock even when they will be bought new, so the result can be cautious.
- Odoo 20 moves the receipt with the Expected Arrival. Only receipts from before an upgrade can keep an older date; PRO-08 then uses the order line date.
- With two or three step receipts, goods that have arrived but are not yet put into stock are not counted from the next day, so the quote may show the vendor time.
- Not tested: online shop, quote templates, very large databases.

## Decisions where the plan was silent
- Banners, not popups: they do not stop the user. They include extra days, so none remains after the button. Unknown dates get no banner, because "Why" already says it.
- "Can ship on" excludes safety days: it states when goods are ready.
- The setting sits beside Odoo's safety days.
- Sales users see order numbers: the reason texts need them.
- Minimum quantity is ignored, as in Odoo's lead time method.
- Any overdue incoming move is ignored: a passed date is not reliable.
- Added "P00012 is overdue" and the kit part name, because "No supply known" would mislead.
- The button replaces a Lead Time that came from the product: adding both would count days twice.
- Rental lines are excluded: they follow rental periods.
