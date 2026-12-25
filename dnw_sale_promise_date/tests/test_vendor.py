from odoo import Command
from odoo.tests import freeze_time, tagged

from .common import PromiseCommon


@tagged("post_install", "-at_install")
class TestVendor(PromiseCommon):
    """Vendor time, buy to order, kits, manufacturing, time zone, companies and rights."""

    def test_pro_11_days_to_purchase(self):
        self.company.days_to_purchase = 3
        self._assert_quote(self._product("Pump", delay=20), 1, 23, "Vendor needs 23 days")

    def test_pro_11_without_buy_rule(self):
        self.company.days_to_purchase = 3
        self.warehouse.buy_to_resupply = False
        self._assert_quote(self._product("Pump", delay=20), 1, 23, "Vendor needs 23 days")

    def test_pro_11_one_day(self):
        self._assert_quote(self._product("Pump", delay=1), 1, 1, "Vendor needs 1 day")

    def test_pro_12_vendor_time_not_set(self):
        self.company.days_to_purchase = 3
        self._assert_quote(self._product("Pump", delay=0), 1, None, "Vendor time is not set")

    def test_pro_13_buy_to_order(self):
        route = self.env.ref("stock.route_warehouse0_mto")
        route.active = True
        product = self._product("Pump", delay=20, stock=100)
        (route + self.warehouse.buy_pull_id.route_id).product_selectable = True
        product.route_ids = route + self.warehouse.buy_pull_id.route_id
        self._assert_quote(product, 1, 20, "Vendor needs 20 days")
        # A buy-to-order line takes nothing from stock.
        product.route_ids = [Command.clear()]
        order = self._quote((product, 100), (product, 100))
        order.order_line[0].route_ids = route
        self._assert_line(order.order_line[0], 20, "Vendor needs 20 days")
        self._assert_line(order.order_line[1], 0, "In stock")

    def test_pro_13_dropship(self):
        route = self.env.ref("stock_dropshipping.route_drop_shipping", raise_if_not_found=False)
        if not route:
            self.skipTest("Dropshipping is not installed")
        product = self._product("Pump", delay=20, stock=100)
        product.route_ids = route
        self._assert_quote(product, 1, 20, "Vendor needs 20 days")

    def _kit(self, name, parts):
        """A kit made of (product, quantity) parts."""
        if "mrp.bom" not in self.env:
            self.skipTest("Manufacturing is not installed")
        kit = self._product(name)
        self.env["mrp.bom"].create({
            "product_tmpl_id": kit.product_tmpl_id.id,
            "type": "phantom",
            "product_qty": 1,
            "bom_line_ids": [
                Command.create({"product_id": part.id, "product_qty": quantity}) for part, quantity in parts
            ],
        })
        return kit

    def test_pro_14_kit(self):
        top = self._product("Top", stock=10)
        leg = self._product("Leg", delay=20)
        table = self._kit("Table", [(top, 1), (leg, 4)])
        self._assert_quote(table, 1, 20, "Leg: Vendor needs 20 days")
        self._add_stock(leg, 4)
        self._assert_quote(table, 1, 0, "In stock")

    def test_pro_14_sub_kit_and_lines_above(self):
        leg = self._product("Leg", delay=20, stock=8)
        frame = self._kit("Frame", [(leg, 4)])
        table = self._kit("Table", [(frame, 1)])
        order = self._quote((table, 2), (leg, 1))
        self._assert_line(order.order_line[0], 0, "In stock")
        self._assert_line(order.order_line[1], 20, "Vendor needs 20 days")

    def test_pro_14_sold_parts_arrival_and_unknown_part(self):
        leg = self._product("Leg", delay=20, stock=10)
        stool = self._kit("Stool", [(leg, 1)])
        self._sell(stool, 10)
        self._assert_quote(stool, 1, 20, "Leg: Vendor needs 20 days")
        order = self._purchase(leg, 10, 6)
        self._assert_quote(stool, 10, 6, f"Leg: Arrives {self._day_text(6)} ({order.name})")
        screw = self._product("Screw")
        self._assert_quote(self._kit("Chair", [(leg, 1), (screw, 1)]), 20, None, "Screw: No supply known")

    def test_pro_15_manufactured(self):
        route = self.env.ref("mrp.route_warehouse0_manufacture", raise_if_not_found=False)
        if not route:
            self.skipTest("Manufacturing is not installed")
        product = self._product("Cabinet")
        # Since Odoo 20 the warehouse has this route, and a bill of materials decides.
        self.warehouse.route_ids += route
        self.env["mrp.bom"].create({"product_tmpl_id": product.product_tmpl_id.id, "product_qty": 1})
        self._assert_quote(product, 1, None, "Manufactured, not calculated")
        self._add_stock(product, 2)
        self._assert_quote(product, 1, 0, "In stock")

    @freeze_time("2027-01-10 20:00:00")
    def test_pro_17_today_of_the_user(self):
        # In Jakarta it is already 11 January: an arrival on 11 January counts from 12 January.
        env = self.env(context=dict(self.env.context, tz="Asia/Jakarta"))
        product = self._product("Pump", delay=20)
        order = self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [Command.create({
                "product_id": product.id, "product_qty": 10, "date_planned": "2027-01-11 05:00:00",
            })],
        })
        order.button_confirm()
        line = self._quote((product, 10)).with_env(env).order_line
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(str(line.dnw_realistic_date), "2027-01-12")
        self.assertEqual(line.dnw_realistic_reason, f"Arrives 12 January ({order.name})")

    def test_pro_24_salesperson_without_stock_or_purchase_rights(self):
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, 12)
        user = self.env["res.users"].create({
            "name": "Sales only",
            "login": "dnw_sales_only",
            "tz": "UTC",
            "group_ids": [Command.set([self.env.ref("sales_team.group_sale_salesman").id])],
        })
        self.assertFalse(user.has_group("stock.group_stock_user"))
        self.assertFalse(user.has_group("purchase.group_purchase_user"))
        quote = self._quote((product, 10), user_id=user.id).with_user(user)
        reason = f"Arrives {self._day_text(12)} ({order.name})"
        self._assert_line(quote.order_line, 12, reason)
        self.env.invalidate_all()
        quote.dnw_action_use_realistic_dates()
        self.assertEqual(quote.order_line.customer_lead, 12)
        self.env.invalidate_all()
        self.assertFalse(quote.dnw_lead_time_warning)

    def test_pro_25_order_of_another_company(self):
        company = self.env["res.company"].create({"name": "Second", "days_to_purchase": 2})
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        self.env.user.company_ids += company
        product = self.env["product.product"].create({
            "name": "Pump",
            "is_storable": True,
            "seller_ids": [
                Command.create({"partner_id": self.vendor.id, "delay": 33, "company_id": self.company.id}),
                Command.create({"partner_id": self.vendor.id, "delay": 9, "company_id": company.id}),
            ],
        })
        self._add_stock(product, 50)
        order = self.env["sale.order"].with_company(company).create({
            "partner_id": self.customer.id,
            "company_id": company.id,
            "warehouse_id": warehouse.id,
            "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 1})],
        })
        # The first company stays selected: stock, vendor and days are still those of the order.
        line = order.with_company(self.company).order_line
        self._assert_line(line, 11, "Vendor needs 11 days")
