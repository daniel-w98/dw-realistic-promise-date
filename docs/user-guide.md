# Realistic Promise Dates: user guide

For Odoo 20, Community and Enterprise. Free, LGPL-3.

## What it does

Odoo promises a date by adding the product's Delivery Time to today. It does not look at stock or at the vendor.

This module adds two columns to each quote line:

- **Can ship on:** the first day the goods can leave your warehouse. Transport time is not included.
- **Why:** where the date comes from.

It also adds a button, **Use realistic dates**, and a warning when a quote promises too early.

Odoo's own chart icon on the quote line is still there. It shows the forecast quantity on the promised date. The new columns show from which day the quantity is there.

## Set up in 5 steps

1. Install **Realistic Promise Dates** from Apps. It needs the free apps Sales, Inventory and Purchase. Installing changes no date.
2. On each product you want to check, tick **Track Inventory**.
3. On the product's Purchase tab, add the vendor and its **Lead Time** in days. A Lead Time of 0 means "unknown".
4. Keep the **Expected Arrival** on your purchase order lines correct.
5. Optional: in Inventory, Configuration, Settings, Advanced Scheduling, set **Extra Safety Days for Promise Dates**.

![The extra safety days setting (Odoo 20 Community)](../dnw_sale_promise_date/static/description/05_safety_days_setting_ce.png)

*Odoo 20 Community*

## Daily use

**Salesperson**

1. Make the quote as usual.
2. Read "Can ship on" and "Why" on each line.
3. Press **Use realistic dates**. It sets the Lead Time of each line that has a date. You can also type your own number.
4. If a yellow warning appears, check the lines or the Delivery Date before you confirm. The warning does not block.

The button replaces the Lead Time on every line with a date, also one you typed. A typed number stays until someone presses the button. To see the numbers, show the Lead Time column in the order lines.

If the quote has a **Delivery Date**, Odoo uses that date and not the Lead Times. The module warns you when it is too early.

![Warning on a quote that promises too early (Odoo 20 Community)](../dnw_sale_promise_date/static/description/02_lead_time_warning_ce.png)

*Odoo 20 Community*

![The quote after pressing Use realistic dates (Odoo 20 Community)](../dnw_sale_promise_date/static/description/03_use_realistic_dates_ce.png)

*Odoo 20 Community*

![Warning that the Delivery Date is too early (Odoo 20 Community)](../dnw_sale_promise_date/static/description/04_delivery_date_warning_ce.png)

*Odoo 20 Community*

After you confirm, Odoo schedules the delivery as usual:

![First step of the delivery, scheduled on the realistic date (Odoo 20 Community)](../dnw_sale_promise_date/static/description/06_confirmed_delivery_ce.png)

*Odoo 20 Community*

**Buyer**

Update the Expected Arrival on the purchase order line when the vendor gives a new date. Keep vendor lead times up to date.

## Examples with numbers

Quote made on 25 December 2026. The vendor needs 20 days, your company needs 3 days to place a purchase order (Days to Purchase), Delivery Time is 0 and there are no safety days.

| Quote line | Situation | Can ship on | Why |
|---|---|---|---|
| 10 x Gate valve 2 inch | 40 in stock | 25 December | In stock |
| 4 x Centrifugal pump 1.5 kW | 10 arrive on 6 January | 6 January | Arrives 6 January (P00007) |
| 5 x Check valve 2 inch | 10 in stock, 8 already sold | 17 January | Vendor needs 23 days |
| 2 x Booster pump 3 kW | Vendor receipt is 7 days late | 17 January | P00006 is overdue, vendor needs 23 days |
| 3 x Mechanical seal kit | No stock, no vendor | no date | No supply known |

![A quote with the columns Can ship on and Why (Odoo 20 Community)](../dnw_sale_promise_date/static/description/01_quote_dates_and_reasons_ce.png)

*Odoo 20 Community*

**Safety days.** Goods are ready in 12 days. Odoo's Security Lead Time for Sales is 3 days and your extra safety days are 2. "Can ship on" shows day 12. The button sets a Lead Time of 17 days, and Odoo schedules the delivery on day 14.

## What "Why" can say

| Why | Meaning |
|---|---|
| In stock | Free stock is enough |
| Arrives 5 January (P00012) | This purchase order or transfer brings enough |
| Vendor needs 23 days | Buying new goods is the fastest way |
| P00012 is overdue, vendor needs 20 days | The late receipt is not trusted |
| P00012 is overdue | The receipt is late and no vendor time is known. No date |
| Vendor time is not set | Fill in the vendor's Lead Time. No date |
| Kept for later orders | Confirmed orders need the stock. No date |
| Manufactured, not calculated | It must be produced first. No date |
| No supply known | No stock, nothing coming, no vendor. No date |

For a kit, the reason starts with the part that takes longest, or the part without a date.

## Questions and answers

**Does it change my dates by itself?** No. Lead Times change only when you press the button or type them.

**Why is there no date and no reason on a line?** The module skips services, goods without Track Inventory, sections, notes, down payments, rental lines and quantity 0.

**I put the vendor's days into Delivery Time before.** The module does not add that number to its result. The button replaces it. If part of it was handling time, enter it as safety days.

**Can my salesperson see purchase data?** They see the date and the reason, which can name a purchase order number. They need no Inventory or Purchase rights.

**The Amount column is out of view.** On a narrow screen the order lines scroll sideways. Hide a column you do not need with the button at the right of the column titles.

**What does the customer see?** Not the dates or reasons. Printed quotes and the portal show only the Delivery Date, as before.

**What happens when I uninstall?** Columns, button, warnings and setting disappear. Lead Times already filled in stay.

## Limits

- "Can ship on" is the day goods leave the warehouse. Transport time is not included.
- Dates are calendar days. Weekends and holidays are not skipped.
- Manufactured products get a date only from stock or incoming goods, never from a vendor lead time. Components are not checked.
- Stock in other warehouses is not used. Expired lots count as stock.
- Only confirmed orders hold stock. Two open quotes can show the same goods.
- Lines higher on a quote take stock first, so the result can be cautious.
- Odoo 20 moves the receipt when you change the Expected Arrival. A receipt from before an upgrade can still show an older date. The module then uses the Expected Arrival of the order line.
- With two or three step receipts, goods that arrived but are not yet put into stock are not counted from the next day.
- Columns and warnings are on quotes only. The module never changes a confirmed order.
- Not tested: online shop, quote templates, very large databases.

## Contact

Free help with a problem in the module by email: hello@danielwidjojo.dev
Website: danielwidjojo.dev
