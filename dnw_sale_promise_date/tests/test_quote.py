from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.tests import Form, tagged
from odoo.tools import convert_file, mute_logger

from .common import PromiseCommon


@tagged("post_install", "-at_install")
class TestQuote(PromiseCommon):
    """Button, safety days, typed numbers, banners, confirmed orders and demo data."""

    def test_pro_01_nothing_changes_before_the_button(self):
        product = self._product("Pump", delay=20, sale_delay=4)
        order = self._quote((product, 1))
        self.assertEqual(order.order_line.dnw_realistic_days, 20)
        self.assertEqual(order.order_line.customer_lead, 4)
        self.assertAlmostEqual(
            order.expected_date, fields.Datetime.now() + timedelta(days=4), delta=timedelta(minutes=1)
        )

    def test_pro_18_button(self):
        product = self._product("Pump", delay=20)
        unknown = self._product("Seal", sale_delay=4)
        order = self._quote((product, 1), (unknown, 1))
        form = Form(order)
        with form.order_line.edit(0) as line:
            self.assertEqual(line.dnw_realistic_reason, "Vendor needs 20 days")
        order.dnw_action_use_realistic_dates()
        order.dnw_action_use_realistic_dates()
        self.assertEqual(order.order_line.mapped("customer_lead"), [20, 4])
        self.assertFalse(order.commitment_date)

    def test_pro_19_safety_days(self):
        self.company.security_lead = 3
        product = self._product("Pump", delay=20)
        purchase = self._purchase(product, 10, 12)
        for extra, lead, scheduled in ((0, 15, 12), (2, 17, 14)):
            self.company.dnw_promise_safety_days = extra
            order = self._quote((product, 1))
            self._assert_line(order.order_line, 12, f"Arrives {self._day_text(12)} ({purchase.name})")
            order.dnw_action_use_realistic_dates()
            self.assertEqual(order.order_line.customer_lead, lead)
            order.action_confirm()
            move = order.picking_ids.move_ids
            today = fields.Date.context_today(order)
            self.assertEqual((move.date.date() - today).days, scheduled)
            self.assertEqual((move.date_deadline.date() - today).days, lead)
            order._action_cancel()

    def test_pro_19_negative_is_refused(self):
        with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"), self.cr.savepoint():
            self.company.dnw_promise_safety_days = -1
            self.env.flush_all()

    def test_pro_19_settings(self):
        settings = self.env["res.config.settings"].create({"dnw_promise_safety_days": 2})
        settings.execute()
        self.assertEqual(self.company.dnw_promise_safety_days, 2)

    def test_pro_20_typed_number_stays(self):
        product = self._product("Pump", delay=20)
        form = Form(self.env["sale.order"])
        form.partner_id = self.customer
        with form.order_line.new() as line:
            line.product_id = product
            line.customer_lead = 9
            line.product_uom_qty = 2
        order = form.save()
        self.assertEqual(order.order_line.customer_lead, 9)
        form = Form(order)
        with form.order_line.edit(0) as line:
            line.product_uom_qty = 3
        form.save()
        self.assertEqual(order.order_line.customer_lead, 9)

    def test_pro_21_confirmed_order_is_left_alone(self):
        product = self._product("Pump", delay=20)
        order = self._quote((product, 1))
        order.order_line.customer_lead = 7
        order.action_confirm()
        order.dnw_action_use_realistic_dates()
        self.assertEqual(order.order_line.customer_lead, 7)
        self._assert_line(order.order_line, None, False)
        self.assertFalse(order.dnw_lead_time_warning)
        self.assertFalse(order.dnw_delivery_date_warning)

    def test_pro_22_delivery_date_banner(self):
        self.company.security_lead = 3
        self.company.dnw_promise_safety_days = 2
        order = self._quote((self._product("Pump", delay=20), 1))
        form = Form(order)
        form.commitment_date = self._at(24)
        date = self._at(25).date()
        self.assertEqual(
            form.dnw_delivery_date_warning,
            "The Delivery Date is too early. For the lines with a known date, "
            f"the earliest realistic Delivery Date is {date.day} {date:%B %Y}.",
        )
        self.assertFalse(form.dnw_lead_time_warning)
        form.commitment_date = self._at(25)
        self.assertFalse(form.dnw_delivery_date_warning)

    def test_pro_23_lead_time_banner(self):
        pump = self._product("Pump", delay=20)
        valve = self._product("Valve", delay=5)
        unknown = self._product("Seal")
        order = self._quote((pump, 1), (valve, 1), (unknown, 1))
        self.assertEqual(
            order.dnw_lead_time_warning,
            "These lines promise an earlier date than is realistic: Pump, Valve. "
            'Press "Use realistic dates" or check them before you confirm.',
        )
        order.dnw_action_use_realistic_dates()
        self.assertFalse(order.dnw_lead_time_warning)
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_pro_23_banner_on_new_quote(self):
        form = Form(self.env["sale.order"])
        form.partner_id = self.customer
        with form.order_line.new() as line:
            line.product_id = self._product("Pump", delay=20)
        self.assertIn("Pump", form.dnw_lead_time_warning)

    def test_pro_28_demo_data(self):
        if not self.env.ref("dnw_sale_promise_date.dnw_demo_quote", raise_if_not_found=False):
            convert_file(
                self.env, "dnw_sale_promise_date", "demo/sale_promise_date_demo.xml", {}, mode="init", noupdate=True
            )
        order = self.env.ref("dnw_sale_promise_date.dnw_demo_quote")
        self.env.invalidate_all()
        reasons = order.order_line.mapped("dnw_realistic_reason")
        expected = ["In stock", "Arrives ", "Vendor needs 20 days", " is overdue, vendor needs 20 days",
                    "Vendor time is not set", "Kept for later orders", "No supply known"]
        self.assertEqual(len(reasons), len(expected))
        for reason, part in zip(reasons, expected):
            self.assertIn(part, reason)
