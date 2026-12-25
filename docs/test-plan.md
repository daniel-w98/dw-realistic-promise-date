# Realistic promise dates: test plan

Module `dnw_sale_promise_date` 20.0.1.0.0. Contact: hello@danielwidjojo.dev

## Scope
Requirements PRO-01 to PRO-28. Not in scope: online shop, deliveries, late orders list, older Odoo versions.

## Environments
| Name | Content |
|---|---|
| Community 20 | New database with only the module and what it depends on (automatic tests) |
| Community 20 with manufacturing | The same plus Manufacturing |
| Many apps | Sales, Purchase, Inventory, Accounting, Manufacturing, Subcontracting, Landed Costs, Dropshipping, Repair, Maintenance, Point of Sale, employees at the till, Projects |
| Screens | One Community and one Enterprise demo database, administrator |

## Test types
positive, negative, edge, security, performance, upgrade.

Method: A = developer's automatic test, N = `tests/test_negative.py`, S = script in the Odoo shell, U = by hand on screen.

## Cases
| Id | Requirement | Type | Case | Expected result | Method |
|---|---|---|---|---|---|
| QA-PRO-01 | PRO-01 | positive | Install on a database that already has a quote and a confirmed order | Lead Time, expected date, write date and delivery date unchanged | S |
| QA-PRO-02 | PRO-02 | positive | Stock covers the quantity, new and saved line | Today, In stock | A,U |
| QA-PRO-03 | PRO-02 | negative | No supply at all | Empty date, No supply known | A |
| QA-PRO-04 | PRO-02 | edge | Change quantity on a saved line | Result follows at once | A,U |
| QA-PRO-05 | PRO-03 | negative | Service, untracked, section, note, down payment, quantity 0 and -1 | No date, no reason | A,N |
| QA-PRO-06 | PRO-03 | negative | Combo header, optional section line with quantity 0 | No date on those lines | N,S |
| QA-PRO-07 | PRO-03 | negative | Rental line (Rental app installed, Enterprise only) | No date, no reason | S |
| QA-PRO-08 | PRO-04 | negative | Owned goods, other warehouse, check location; sub-location | Only free stock of the warehouse counts | A |
| QA-PRO-09 | PRO-05 | edge | 1 dozen wanted, 10 in stock; 0.1 kg three times of 0.3 kg | Dozen not enough; all three kg lines in stock | A,S |
| QA-PRO-10 | PRO-06 | positive | 7 + 7 of 10, new and saved lines, reorder lines, two quotes at once | Higher line first; each quote alone | A,S,U |
| QA-PRO-11 | PRO-07 | positive | Sold goods, one and two step delivery, partial delivery | Sold goods are not promised again | A,S,U |
| QA-PRO-12 | PRO-07 | negative | RFQ, other quote, customer return, move within stock | Not counted | A,N |
| QA-PRO-13 | PRO-07 | edge | Outgoing move dated 5 days ago | Counts today | N |
| QA-PRO-14 | PRO-07 | edge | Two step receipt before arrival | Counted once | A |
| QA-PRO-15 | PRO-08 | positive | Buyer moves Expected Arrival; rest of a partial receipt; past Expected Arrival | Module follows the new date | A |
| QA-PRO-16 | PRO-08 | edge | Buyer raises the quantity, then moves Expected Arrival (one receipt, two moves) | Day of the Expected Arrival | N |
| QA-PRO-17 | PRO-09 | negative | Receipt 7 days late, with and without vendor time | Overdue reason, receipt not counted | A |
| QA-PRO-18 | PRO-09 | edge | Receipt expected today | Usable tomorrow | A |
| QA-PRO-19 | PRO-10 | edge | Later demand, late receipt, balance that dips, unknown vendor time with a later arrival | Earliest day that holds | A,N |
| QA-PRO-20 | PRO-10 | edge | Incoming move with no transfer and no reference | Readable reason | N |
| QA-PRO-21 | PRO-11 | positive | Vendor 20, Days to Purchase 3, with and without Buy rule; 1 day | 23, 23, 1 | A |
| QA-PRO-22 | PRO-11 | negative | Vendor lead time -5 | No date in the past | N |
| QA-PRO-23 | PRO-12 | negative | Vendor time 0, kept for later orders, archived vendor, vendor of another company | No date, correct reason | A,N,S |
| QA-PRO-24 | PRO-12 | edge | Vendor lead time 9999999 | Quote still opens | N |
| QA-PRO-25 | PRO-12 | edge | Extra safety days 4000000 with a Delivery Date | Quote still opens | S |
| QA-PRO-26 | PRO-13 | positive | Buy to order route on product and line, dropship | Stock ignored | A |
| QA-PRO-27 | PRO-14 | positive | Kit, kit inside kit, sold kit, unknown part, buy to order part, kit of services | Part with the longest wait decides | A,S |
| QA-PRO-28 | PRO-15 | negative | Manufactured product, manufactured part of a kit, Buy and Manufacture on the warehouse, with a bill of materials | Not calculated unless in stock | A,S |
| QA-PRO-29 | PRO-16 | positive | Reason texts compared with Screen texts | Same words | A,U |
| QA-PRO-30 | PRO-16 | positive | Reason texts in a second language | Translated text | - |
| QA-PRO-31 | PRO-17 | edge | Late evening receipt; today of the user; UTC+13 and UTC-11 | User's calendar day | A,N |
| QA-PRO-32 | PRO-18 | positive | Button twice, sent quote, three orders at once, quote template lines | Lead Time = S on lines with a date | A,N,S,U |
| QA-PRO-33 | PRO-18 | edge | Change quantity or product after the button, then press again | Stays until pressed; product change follows Odoo | S |
| QA-PRO-34 | PRO-19 | positive | Safety days 3 and 2, delivery date; safety days of the order's company | 15/17, delivery day 12/14 | A,N |
| QA-PRO-35 | PRO-19 | negative | Type -1 in the setting | Refused with the message | A,U |
| QA-PRO-36 | PRO-20 | positive | Typed number, then change quantity; copy of a quote | Number stays | A,S |
| QA-PRO-37 | PRO-21 | negative | Button by RPC on confirmed, locked and cancelled orders | Nothing written | A,N |
| QA-PRO-38 | PRO-21 | positive | Screen of a confirmed order | No columns, button or banner | U |
| QA-PRO-39 | PRO-22 | positive | Delivery Date before and after the earliest day; narrow window | Banner, then gone | A,U |
| QA-PRO-40 | PRO-23 | positive | Lead Time below S; after the button; confirm | Banner, gone, never blocks | A,U |
| QA-PRO-41 | PRO-24 | positive | Salesperson without stock or purchase rights | Date and reason, no error | A |
| QA-PRO-42 | PRO-24 | security | Other salesperson with own documents only, plain employee, read-only accountant press the button | Access refused | N,S |
| QA-PRO-43 | PRO-24 | security | Portal user presses the button on his own quote | Access refused | S |
| QA-PRO-44 | PRO-24 | security | Portal user reads the new fields of his own quote by RPC | Nothing about supply | N |
| QA-PRO-45 | PRO-25 | positive | Order of company B while A is selected; two companies in one recordset | B's vendor, stock and days | A,N,S |
| QA-PRO-46 | PRO-25 | edge | Company without a warehouse | No date, no error | S |
| QA-PRO-47 | PRO-26 | performance | 50 lines, 5,500 open moves | Under 1.5 seconds | A |
| QA-PRO-48 | PRO-26 | performance | 200 lines and 200 products: open, edit a line, button | No error, usable | S |
| QA-PRO-49 | PRO-27 | upgrade | Uninstall with data | No fields, views, columns or constraint left; Lead Times stay; form opens | S |
| QA-PRO-50 | PRO-02 | upgrade | Module update (-u) on a database with data | No error | S |
| QA-PRO-51 | PRO-28 | positive | Demo file loads and shows each main reason | Seven reasons | A |
| QA-PRO-52 | PRO-02 | positive | Columns can be hidden; list of 40 orders and export with the new fields | Works | S,U |
| QA-PRO-53 | PRO-12 | edge | Vendor time 0, 1, 3,649, 3,650, 3,651 days | 1 to 3,650 give a date; 0 and 3,651 give "Vendor time is not set" | S |
| QA-PRO-54 | PRO-19 | edge | Extra safety days -1, 365, 366, 400 | 365 saved; the others refused with the message | N,S,U |
| QA-PRO-55 | PRO-19 | negative | Negative Security Lead Time, small and very large | No error, no date before today | S |
| QA-PRO-56 | PRO-08 | edge | One purchase line split over two receipts | Each receipt counts on its own date | S |
| QA-PRO-57 | PRO-08 | edge | Part received, quantity raised, Expected Arrival moved | Dates of the open receipt moves | N,S |
| QA-PRO-58 | PRO-24 | security | Portal user searches, filters, groups, exports and runs onchange on the new fields | No supply data | N,S,U |
| QA-PRO-59 | PRO-24 | security | Customer prints the quote as a real PDF | No supply text in the PDF | N |
| QA-PRO-60 | PRO-16 | positive | Sales order lines at 1,280 and 1,400 px, with and without the chatter beside the form | A common reason is readable and the module does not push price or amount out of view | U |

## Pass rule
A case passes when the expected result is seen. A release needs no open blocker or major bug.

## Run the automatic tests
Use a test database.

```
odoo-bin -d test_db -i dnw_sale_promise_date --test-tags /dnw_sale_promise_date --stop-after-init
```
