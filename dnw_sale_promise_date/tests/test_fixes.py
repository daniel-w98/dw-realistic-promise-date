from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger

from .common import PromiseCommon


@tagged("post_install", "-at_install")
class TestFixes(PromiseCommon):
    """Cases from the quality assurance report."""

    def test_pro_08_two_transfers_use_their_own_dates(self):
        product = self._product("Pump", delay=60)
        order = self._purchase(product, 10, 5)
        order.picking_ids.move_ids.copy({"picking_id": order.picking_ids.copy({"move_ids": []}).id})._action_confirm()
        order.order_line.date_planned = self._at(40)
        # Odoo moves every open receipt along with the order line, the warehouse plans them again
        order.order_line.move_ids.date = self._at(5)
        self.assertEqual(len(order.order_line.move_ids.picking_id), 2)
        self._assert_quote(product, 1, 5, f"Arrives {self._day_text(5)} ({order.name})")

    def test_pro_10_arrival_without_reference(self):
        product = self._product("Seal")
        self.env["stock.move"].create({
            "product_id": product.id, "product_uom_qty": 5, "date": self._at(10),
            "location_id": self.env.ref("stock.stock_location_suppliers").id,
            "location_dest_id": self.stock.id,
        })._action_confirm()
        self._assert_quote(product, 5, 10, f"Arrives {self._day_text(10)}")

    def test_pro_12_negative_and_huge_vendor_time(self):
        for delay in (-5, 3651, 9999999):
            order = self._quote((self._product(f"Pump {delay}", delay=delay), 1))
            self._assert_line(order.order_line, None, "Vendor time is not set")
            order.dnw_action_use_realistic_dates()
            self.assertEqual(order.order_line.customer_lead, 0)
        self._assert_quote(self._product("Slow", delay=3650), 1, 3650, "Vendor needs 3650 days")

    def test_pro_18_button_never_writes_a_negative_lead_time(self):
        self.company.security_lead = -50
        order = self._quote((self._product("Pump", delay=20), 1))
        order.dnw_action_use_realistic_dates()
        self.assertEqual(order.order_line.customer_lead, 20)

    def test_pro_19_extra_days_range(self):
        self.company.dnw_promise_safety_days = 365
        self.env.flush_all()
        for days in (366, 4000000):
            with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"), self.cr.savepoint():
                self.company.dnw_promise_safety_days = days
                self.env.flush_all()
            self.env.invalidate_all()

    def test_pro_19_huge_security_lead_time(self):
        self.company.security_lead = 1e9
        order = self._quote((self._product("Pump", delay=20), 1))
        self.assertTrue(order.dnw_lead_time_warning)
        order.commitment_date = self._at(5)
        date = fields.Date.context_today(order) + timedelta(days=3670)
        self.assertIn(f"{date.day} {date:%B %Y}", order.dnw_delivery_date_warning)
        order.commitment_date = False
        order.dnw_action_use_realistic_dates()
        self.assertEqual(order.order_line.customer_lead, 3670)


@tagged("post_install", "-at_install")
class TestOutsiders(PromiseCommon, HttpCase):
    """Customers and visitors get no supply data, and their quote still opens."""

    def setUp(self):
        """A sent quote of a portal customer, with a purchase order behind it."""
        super().setUp()
        self.portal = new_test_user(self.env, "dnw_portal", "base.group_portal")
        product = self._product("Pump", delay=20)
        self._purchase(product, 10, 12)
        self.order = self._quote((product, 10), partner_id=self.portal.partner_id.id)
        self.order.action_quotation_sent()
        self.env.flush_all()

    def test_pro_24_no_fields_and_no_button(self):
        public = self.env.ref("base.public_user")
        for user in (self.portal, public):
            for record, name in (
                (self.order.order_line, "dnw_realistic_date"),
                (self.order.order_line, "dnw_realistic_days"),
                (self.order.order_line, "dnw_realistic_reason"),
                (self.order, "dnw_delivery_date_warning"),
                (self.order, "dnw_lead_time_warning"),
            ):
                self.env.invalidate_all()
                with self.assertRaises(AccessError):
                    record.with_user(user).read([name])
            with self.assertRaises(AccessError):
                self.order.with_user(user).dnw_action_use_realistic_dates()
            with self.assertRaises(AccessError):
                self.env["sale.order"].with_user(user).onchange(
                    {"order_line": [Command.create({"product_id": self.order.order_line.product_id.id})]},
                    [], {"order_line": {"fields": {"dnw_realistic_reason": {}}}},
                )
        self.assertEqual(self.order.order_line.customer_lead, 0)

    def test_pro_24_portal_page_and_printed_quote(self):
        self.authenticate("dnw_portal", "dnw_portal")
        for query in ("", "?report_type=html", "?report_type=pdf"):
            response = self.url_open(f"/my/orders/{self.order.id}{query}", allow_redirects=False)
            self.assertEqual(response.status_code, 200, query)
            self.assertNotIn("Arrives ", response.text)
