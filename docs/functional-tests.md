# Realistic promise dates: positive functional tests

These tests show what the module does for the business. "Day 12" means 12 days after today.

## Before you start
Use a test database with Sales, Inventory, Purchase and the module. Sign in as an administrator. Set every company safety day and Days to Purchase to 0, unless a test says otherwise. Use a warehouse with one-step receipt and delivery, and your own time zone.

**New product (used in most tests).** Sales > Products > Products > New. Type "Goods", tick "Track Inventory", leave Customer Lead Time (Inventory tab) at 0. On the Purchase tab add a line with a vendor and a Delivery Lead Time. If this column is hidden, show it with the column button at the right of the list header. Use a new product for each test.

**Set stock.** Inventory > Operations > Physical Inventory > New: choose the product and WH/Stock, type the counted quantity, then Apply.

**New quote.** Sales > Orders > Quotations > New, choose a customer, add the product, Save. Show the "Lead Time" column with the column button.

**Purchase order.** Purchase > Orders > Requests for Quotation > New, choose the vendor and product, set "Expected Arrival" on the line, then Confirm Order.

## FT-PRO-01 Installing changes nothing
Requirements: PRO-01
Setup: before installing, a product with vendor time 20, no stock, and a saved quote for 1.
Steps: note the Lead Time and the Expected date (Other Info tab). Install the module from Apps. Open the quote again.
Expected: both values are unchanged. The columns "Can ship on" and "Why" now appear.

## FT-PRO-02 Goods in stock
Requirements: PRO-02, PRO-04
Setup: product with stock 10.
Steps: New quote for 5.
Expected: Can ship on = today. Why = "In stock".

## FT-PRO-03 Vendor time, then one click
Requirements: PRO-11, PRO-16, PRO-18, PRO-23
Setup: product with no stock, vendor time 20.
Steps: New quote for 1. Press "Use realistic dates". Press Confirm, then open the "Delivery" button at the top.
Expected: first, day 20, "Vendor needs 20 days" and a banner naming the product. After the button, Lead Time 20 and no banner. The delivery is scheduled on day 20.

## FT-PRO-04 Goods already on the way
Requirements: PRO-07, PRO-08, PRO-10
Setup: vendor time 20, no stock, a purchase order for 10 with Expected Arrival day 12.
Steps: New quote for 10.
Expected: day 12, "Arrives [day 12] ([order number])". This is 8 days earlier than a new purchase.

## FT-PRO-05 Sold goods are not promised twice
Requirements: PRO-07
Setup: stock 10, vendor time 20. A confirmed sales order for 8 of the product, not yet delivered.
Steps: New quote for 5. Then change the quantity to 2 and Save.
Expected: for 5, day 20, "Vendor needs 20 days". For 2, today, "In stock".

## FT-PRO-06 Same product on two lines
Requirements: PRO-06
Setup: stock 10, vendor time 20.
Steps: New quote with two lines of 7.
Expected: line 1 "In stock", today. Line 2 "Vendor needs 20 days", day 20.

## FT-PRO-07 Purchasing days and safety days
Requirements: PRO-11, PRO-18, PRO-19
Setup: vendor time 20, no stock. Inventory > Configuration > Settings: Days to Purchase 3, tick "Security Lead Time for Sales" and type 3, Extra Safety Days for Promise Dates 2 (all under Advanced Scheduling). Save.
Steps: New quote for 1. Press "Use realistic dates". Confirm and open the delivery.
Expected: Can ship on day 23, "Vendor needs 23 days". Lead Time 28. Delivery Scheduled Date day 25, Deadline day 28. Set the settings back to 0.

## FT-PRO-08 Late vendor delivery is not trusted
Requirements: PRO-09
Setup: vendor time 20, no stock, a purchase order for 10 with Expected Arrival 7 days ago, not received.
Steps: New quote for 5.
Expected: day 20, "[order number] is overdue, vendor needs 20 days".

## FT-PRO-09 Buyer updates the arrival date
Requirements: PRO-08
Setup: vendor time 60, no stock, a confirmed purchase order for 10, Expected Arrival day 40. A saved quote for 10 (shows day 40).
Steps: open the purchase order, change Expected Arrival to day 30, Save. Reopen the quote.
Expected: day 30, "Arrives [day 30] ([order number])".

## FT-PRO-10 No invented dates
Requirements: PRO-02, PRO-12
Setup: product A with a vendor whose Delivery Lead Time is 0. Product B with no vendor. No stock.
Steps: New quote with A and B. Press "Use realistic dates".
Expected: A "Vendor time is not set", B "No supply known". Both dates empty. Lead Times unchanged.

## FT-PRO-11 Buy-to-order
Requirements: PRO-13
Setup: use the archived route Replenish on Order (MTO): turn on Multi-Step Routes in Inventory > Configuration > Settings, open Inventory > Configuration > Routes, filter on Archived, and unarchive it. Product with stock 100, vendor time 20, and on its Inventory tab the route "Replenish on Order (MTO)" and "Buy".
Steps: New quote for 1.
Expected: day 20, "Vendor needs 20 days", although stock exists.

## FT-PRO-12 Kit (needs Manufacturing)
Requirements: PRO-14
Setup: parts "Top" (stock 10) and "Leg" (no stock, vendor time 20). Manufacturing > Products > Bills of Materials > New: product "Table", BoM Type "Kit", 1 Top and 4 Leg.
Steps: New quote for 1 Table. Then add 4 Leg to stock and reopen the quote.
Expected: first day 20, "Leg: Vendor needs 20 days". Then today, "In stock".

## FT-PRO-13 A typed number stays, with a warning
Requirements: PRO-20, PRO-23
Setup: vendor time 20, no stock.
Steps: New quote for 1. Type Lead Time 9, Save. Change quantity to 2, Save.
Expected: Lead Time stays 9. The banner says the line promises an earlier date than is realistic. Confirm is still possible.

## FT-PRO-14 Delivery Date too early
Requirements: PRO-22
Setup: vendor time 20, no stock.
Steps: New quote for 1. On Other Info set Delivery Date to day 5, Save (close Odoo's own popup). Then set day 25, Save.
Expected: with day 5 a banner gives day 20 as the earliest realistic date. With day 25 it is gone.

## FT-PRO-15 Salesperson without purchase rights
Requirements: PRO-24
Setup: Settings > Users & Companies > Users: a user with Sales "User: Own Documents Only", nothing for Inventory and Purchase. Stock and purchase order as in FT-PRO-04.
Steps: sign in as that user, make a quote for 10, press "Use realistic dates".
Expected: date and reason show without an error. Lead Time 12.

## FT-PRO-16 Sold in dozens
Requirements: PRO-05
Setup: Inventory > Configuration > Settings: turn on "Units of Measure". Product in Units, stock 10, vendor time 20.
Steps: New quote for 1, choose Dozens as the unit on the line.
Expected: day 20, "Vendor needs 20 days".

## FT-PRO-17 Confirmed orders are left alone
Requirements: PRO-21
Setup: vendor time 20, no stock, a quote for 1 with Lead Time 7.
Steps: press Confirm.
Expected: Lead Time stays 7. No "Can ship on" or "Why" columns, no button, no banner.

## FT-PRO-18 Buyer raises the quantity and moves the date
Requirements: PRO-08
Setup: vendor time 60, no stock, a confirmed purchase order for 10, Expected Arrival day 50.
Steps: change the quantity to 15 and Save, then change Expected Arrival to day 40 and Save. New quote for 15.
Expected: day 40, "Arrives [day 40] ([order number])".

## FT-PRO-19 Numbers that are not a date
Requirements: PRO-12, PRO-19
Setup: one product with vendor time -5 and one with 9999999, no stock.
Steps: New quote with both, press "Use realistic dates". In the Inventory settings type 400 as Extra Safety Days and Save.
Expected: both lines show "Vendor time is not set", no date, Lead Time unchanged, and the quote opens. Saving 400 is refused: "Extra safety days must be between 0 and 365."

## FT-PRO-20 The customer sees no supply data
Requirements: PRO-24
Setup: a quote as in FT-PRO-04, sent to a customer with portal access.
Steps: sign in as that customer, open the quote on the portal and open the printed version.
Expected: both open. Neither shows "Can ship on", "Why" or a purchase order number.
