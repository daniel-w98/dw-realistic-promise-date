from odoo import Command, fields
from odoo.tests import Form, tagged

from .common import PromiseCommon


@tagged("post_install", "-at_install")
class TestSupply(PromiseCommon):
    """Stock, open moves and the choice of the day."""

    def test_pro_02_in_stock(self):
        self._assert_quote(self._product("Hose", stock=10), 5, 0, "In stock")

    def test_pro_02_unknown_date_is_empty(self):
        self._assert_quote(self._product("Seal"), 1, None, "No supply known")

    def test_pro_02_current_after_change_in_form(self):
        product = self._product("Hose", delay=20, stock=10)
        form = Form(self._quote((product, 5)))
        with form.order_line.edit(0) as line:
            line.product_uom_qty = 11
            self.assertEqual(line.dnw_realistic_reason, "Vendor needs 20 days")

    def test_pro_03_lines_without_result(self):
        service = self.env["product.product"].create({"name": "Fitting", "type": "service"})
        untracked = self.env["product.product"].create({"name": "Glue", "type": "consu", "is_storable": False})
        tracked = self._product("Hose", stock=10)
        order = self._quote((service, 1), (untracked, 1), (tracked, 0), (tracked, -1))
        order.order_line = [
            Command.create({"display_type": "line_section", "name": "Section"}),
            Command.create({"display_type": "line_note", "name": "Note"}),
        ]
        order.order_line = [Command.create({
            "product_id": tracked.id, "is_downpayment": True, "product_uom_qty": 1,
        })]
        for line in order.order_line:
            self._assert_line(line, None, False)

    def test_pro_04_owner_warehouse_and_check_location(self):
        other = self.env["stock.warehouse"].create({"name": "Other", "code": "OTH"})
        check = self.env["stock.location"].create({
            "name": "Check", "usage": "internal", "location_id": self.warehouse.view_location_id.id,
        })
        product = self._product("Pump", delay=20)
        self._add_stock(product, 10, owner=self.customer)
        self._add_stock(product, 10, location=other.lot_stock_id)
        self._add_stock(product, 10, location=check)
        self._assert_quote(product, 1, 20, "Vendor needs 20 days")
        shelf = self.env["stock.location"].create({"name": "Shelf", "location_id": self.stock.id})
        self._add_stock(product, 1, location=shelf)
        self._assert_quote(product, 1, 0, "In stock")

    def test_pro_05_dozens(self):
        product = self._product("Bolt", delay=20, stock=10)
        dozen = self.env.ref("uom.product_uom_dozen")
        order = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "order_line": [Command.create({
                "product_id": product.id, "product_uom_qty": 1, "product_uom": dozen.id,
            })],
        })
        self._assert_line(order.order_line, 20, "Vendor needs 20 days")

    def test_pro_06_lines_above(self):
        product = self._product("Pump", delay=20, stock=10)
        order = self._quote((product, 7), (product, 7))
        self._assert_line(order.order_line[0], 0, "In stock")
        self._assert_line(order.order_line[1], 20, "Vendor needs 20 days")

    def test_pro_06_lines_above_on_new_lines(self):
        product = self._product("Pump", delay=20, stock=10)
        form = Form(self.env["sale.order"])
        form.partner_id = self.customer
        for _index in range(2):
            with form.order_line.new() as line:
                line.product_id = product
                line.product_uom_qty = 7
        with form.order_line.edit(1) as line:
            self.assertEqual(line.dnw_realistic_reason, "Vendor needs 20 days")
        with form.order_line.edit(0) as line:
            line.product_uom_qty = 3
        with form.order_line.edit(1) as line:
            self.assertEqual(line.dnw_realistic_reason, "In stock")

    def test_pro_06_each_quote_is_on_its_own(self):
        product = self._product("Pump", delay=20, stock=10)
        orders = self._quote((product, 7)) + self._quote((product, 7))
        self.env.invalidate_all()
        self.assertEqual(orders.order_line.mapped("dnw_realistic_reason"), ["In stock", "In stock"])

    def test_pro_07_sold_goods(self):
        product = self._product("Pump", delay=20, stock=10)
        self._sell(product, 8)
        self._assert_quote(product, 5, 20, "Vendor needs 20 days")
        self._assert_quote(product, 2, 0, "In stock")

    def test_pro_07_two_step_delivery(self):
        self.warehouse.delivery_steps = "pick_ship"
        product = self._product("Pump", delay=20, stock=10)
        self._sell(product, 8)
        self._assert_quote(product, 5, 20, "Vendor needs 20 days")
        self._assert_quote(product, 2, 0, "In stock")

    def test_pro_07_two_step_receipt_counts_once(self):
        self.warehouse.reception_steps = "two_steps"
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, 12)
        reason = f"Arrives {self._day_text(12)} ({order.name})"
        self._assert_quote(product, 10, 12, reason)
        self._assert_quote(product, 11, 20, "Vendor needs 20 days")

    def test_pro_07_two_step_receipt_in_parts(self):
        """4 of 10 have arrived and wait to be put away: they count from tomorrow, the rest on its own date."""
        self.warehouse.reception_steps = "two_steps"
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, 12)
        self._receive(order.picking_ids.filtered(lambda p: p.location_id.usage == "supplier"), 4)
        put_away = self.env["stock.move"].search([
            ("product_id", "=", product.id), ("location_dest_id", "=", self.stock.id),
            ("state", "in", ("assigned", "partially_available")),
        ])
        self._assert_quote(product, 4, 1, f"Arrives {self._day_text(1)} ({put_away.picking_id.name})")
        self._assert_quote(product, 10, 12, f"Arrives {self._day_text(12)} ({order.name})")
        self._assert_quote(product, 11, 20, "Vendor needs 20 days")

    def test_pro_07_not_counted(self):
        product = self._product("Pump", delay=20)
        self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [Command.create({"product_id": product.id, "product_qty": 10})],
        })
        self._quote((product, 10))
        returned = self.env["stock.move"].create({
            "name": "Return",
            "product_id": product.id,
            "product_uom_qty": 10,
            "location_id": self.env.ref("stock.stock_location_customers").id,
            "location_dest_id": self.stock.id,
            "date": self._at(2),
        })
        returned._action_confirm()
        self._assert_quote(product, 1, 20, "Vendor needs 20 days")

    def test_pro_08_expected_arrival_moves(self):
        product = self._product("Pump", delay=60)
        order = self._purchase(product, 10, 50)
        quote = self._quote((product, 10))
        self._assert_line(quote.order_line, 50, f"Arrives {self._day_text(50)} ({order.name})")
        order.order_line.date_planned = self._at(40)
        self._assert_line(quote.order_line, 40, f"Arrives {self._day_text(40)} ({order.name})")

    def test_pro_08_rest_of_a_receipt(self):
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, 5)
        self._receive(order.picking_ids, 4)
        self._sell(product, 4)
        order.order_line.date_planned = self._at(-2)
        rest = order.picking_ids.filtered(lambda p: p.state != "done")
        rest.move_ids.date = self._at(3)
        self._assert_quote(product, 5, 3, f"Arrives {self._day_text(3)} ({order.name})")

    def test_pro_08_past_expected_arrival_uses_later_date(self):
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, 5)
        order.order_line.date_planned = self._at(-2)
        order.picking_ids.move_ids.date = self._at(6)
        self._assert_quote(product, 5, 6, f"Arrives {self._day_text(6)} ({order.name})")

    def test_pro_09_overdue_receipt(self):
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, -7)
        self._assert_quote(product, 5, 20, f"{order.name} is overdue, vendor needs 20 days")

    def test_pro_09_one_day_and_no_vendor_time(self):
        product = self._product("Pump", delay=1)
        order = self._purchase(product, 10, -7)
        self._assert_quote(product, 5, 1, f"{order.name} is overdue, vendor needs 1 day")
        product.seller_ids.delay = 0
        self._assert_quote(product, 5, None, f"{order.name} is overdue")

    def test_pro_09_expected_today_counts_tomorrow(self):
        product = self._product("Pump", delay=20)
        order = self._purchase(product, 10, 0)
        self._assert_quote(product, 5, 1, f"Arrives {self._day_text(1)} ({order.name})")

    def test_pro_10_later_demand_can_still_be_bought(self):
        product = self._product("Pump", delay=5, stock=1000)
        self._sell(product, 2000, 300)
        self._assert_quote(product, 1, 0, "In stock")

    def test_pro_10_receipt_after_vendor_time(self):
        product = self._product("Pump", delay=5)
        self._purchase(product, 10, 60)
        self._assert_quote(product, 1, 5, "Vendor needs 5 days")

    def test_pro_10_balance_must_stay(self):
        product = self._product("Pump", delay=30, stock=10)
        self._sell(product, 10, 10)
        order = self._purchase(product, 10, 15)
        self._assert_quote(product, 5, 15, f"Arrives {self._day_text(15)} ({order.name})")

    def test_pro_12_kept_for_later_orders(self):
        product = self._product("Pump", stock=1000)
        self._sell(product, 2000, 300)
        self._assert_quote(product, 1, None, "Kept for later orders")

    def test_pro_17_local_day(self):
        self.env = self.env(context=dict(self.env.context, tz="Asia/Jakarta"))
        product = self._product("Pump", delay=60)
        order = self._purchase(product, 10, 12)
        # 20:00 UTC is already the next day in Jakarta (UTC+7).
        order.order_line.date_planned = self._at(12, hour=20)
        line = self._quote((product, 10)).with_env(self.env).order_line
        self.env.flush_all()
        self.env.invalidate_all()
        today = fields.Date.context_today(line)
        expected = fields.Datetime.context_timestamp(line, self._at(12, hour=20)).date()
        self.assertEqual(line.dnw_realistic_date, expected)
        self.assertEqual(line.dnw_realistic_days, (expected - today).days)
