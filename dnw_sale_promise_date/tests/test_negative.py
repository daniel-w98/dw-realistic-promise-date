import io

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger
from odoo.tools.pdf import PdfFileReader

from .common import PromiseCommon


@tagged("post_install", "-at_install")
class TestNegative(PromiseCommon):
    """Quality assurance: wrong users, odd data and cases that must not break."""

    def _user(self, login, group, **values):
        """A user with a single group."""
        return self.env["res.users"].create({
            "name": login, "login": login, "tz": "UTC",
            "groups_id": [Command.set([self.env.ref(group).id])], **values,
        })

    def _move(self, product, quantity, day, source, destination):
        """A confirmed stock move that belongs to no transfer."""
        move = self.env["stock.move"].create({
            "name": product.name,
            "product_id": product.id, "product_uom_qty": quantity, "date": self._at(day),
            "location_id": source.id, "location_dest_id": destination.id,
        })
        move._action_confirm()
        return move

    def test_pro_07_outgoing_overdue_counts_today(self):
        product = self._product("Pump", delay=20, stock=10)
        self._move(product, 8, -5, self.stock, self.env.ref("stock.stock_location_customers"))
        self._assert_quote(product, 5, 20, "Vendor needs 20 days")

    def test_pro_07_move_within_stock_is_not_counted(self):
        product = self._product("Pump", delay=20, stock=10)
        shelf = self.env["stock.location"].create({"name": "Shelf", "location_id": self.stock.id})
        self._move(product, 10, 0, self.stock, shelf)
        self._assert_quote(product, 10, 0, "In stock")

    def test_pro_08_quantity_increased_on_the_order_line(self):
        # One receipt, two moves: the Expected Arrival of the line must still win.
        product = self._product("Pump", delay=60)
        order = self._purchase(product, 10, 50)
        order.order_line.product_qty = 15
        order.order_line.date_planned = self._at(40)
        self.assertEqual(len(order.picking_ids), 1)
        self._assert_quote(product, 15, 40, f"Arrives {self._day_text(40)} ({order.name})")

    def test_pro_10_unknown_vendor_time_uses_a_later_arrival(self):
        product = self._product("Seal")
        self._move(product, 5, 10, self.env.ref("stock.stock_location_suppliers"), self.stock)
        line = self._quote((product, 5)).order_line
        self.assertEqual(line.dnw_realistic_days, 10)
        # A move without transfer or reference must not print "False".
        self.assertNotIn("False", line.dnw_realistic_reason)

    def test_pro_11_negative_vendor_time_gives_no_past_date(self):
        line = self._quote((self._product("Pump", delay=-5), 1)).order_line
        self.assertGreaterEqual(line.dnw_realistic_days, 0)

    def test_pro_12_huge_vendor_time_does_not_crash(self):
        # People type huge numbers for "never": the quote must still open.
        line = self._quote((self._product("Pump", delay=9999999), 1)).order_line
        line.mapped("dnw_realistic_reason")

    def test_pro_12_archived_vendor(self):
        product = self._product("Pump", delay=20)
        self.vendor.active = False
        self._assert_quote(product, 1, None, "No supply known")

    def test_pro_03_negative_quantity_and_combo_header(self):
        item = self._product("Pump", delay=20)
        combo = self.env["product.combo"].create({
            "name": "Combo", "combo_item_ids": [Command.create({"product_id": item.id})],
        })
        header = self.env["product.product"].create({
            "name": "Set", "type": "combo", "combo_ids": [Command.set(combo.ids)],
        })
        order = self._quote((header, 1), (item, -3))
        for line in order.order_line:
            self._assert_line(line, None, False)

    def test_pro_18_sent_quote_and_several_orders(self):
        product = self._product("Pump", delay=20)
        draft = self._quote((product, 1))
        sent = self._quote((product, 1))
        sent.state = "sent"
        empty = self._quote()
        (draft | sent | empty).dnw_action_use_realistic_dates()
        self.assertEqual((draft | sent).order_line.mapped("customer_lead"), [20, 20])

    def test_pro_21_locked_and_cancelled_orders_are_left_alone(self):
        product = self._product("Pump", delay=20)
        locked, cancelled = self._quote((product, 1)), self._quote((product, 1))
        locked.action_confirm()
        locked.action_lock()
        cancelled._action_cancel()
        (locked | cancelled).dnw_action_use_realistic_dates()
        self.assertEqual((locked | cancelled).order_line.mapped("customer_lead"), [0, 0])

    def test_pro_19_safety_days_of_the_order_company(self):
        company = self.env["res.company"].create({"name": "Second", "security_lead": 4})
        company.dnw_promise_safety_days = 1
        self.env.user.company_ids += company
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
        warehouse = warehouse or self.env["stock.warehouse"].create({
            "name": "Second", "code": "SEC", "company_id": company.id,
        })
        product = self._product("Pump")
        self.env["product.supplierinfo"].create({
            "partner_id": self.vendor.id, "delay": 9, "company_id": company.id,
            "product_tmpl_id": product.product_tmpl_id.id,
        })
        order = self._quote((product, 1), company_id=company.id, warehouse_id=warehouse.id)
        order.dnw_action_use_realistic_dates()
        self.assertEqual(order.order_line.customer_lead, 14)

    def test_pro_24_other_salesperson_cannot_use_the_button(self):
        owner = self._user("dnw_qa_owner", "sales_team.group_sale_salesman")
        other = self._user("dnw_qa_other", "sales_team.group_sale_salesman")
        order = self._quote((self._product("Pump", delay=20), 1), user_id=owner.id)
        self.env.invalidate_all()
        with self.assertRaises(AccessError):
            order.with_user(other).dnw_action_use_realistic_dates()

    def test_pro_24_portal_user_learns_nothing_about_supply(self):
        product = self._product("Pump", delay=20)
        self._purchase(product, 10, 12)
        portal = self._user("dnw_qa_portal", "base.group_portal")
        order = self._quote((product, 10), partner_id=portal.partner_id.id)
        order.state = "sent"
        self.env.flush_all()
        for record, name in (
            (order.order_line, "dnw_realistic_reason"),
            (order.order_line, "dnw_realistic_date"),
            (order, "dnw_lead_time_warning"),
        ):
            self.env.invalidate_all()
            try:
                value = record.with_user(portal).read([name])[0][name]
            except AccessError:
                value = False
            self.assertFalse(value, f"portal user can read {name}")

    def test_pro_24_portal_cannot_search_or_group_on_supply(self):
        portal = self._user("dnw_qa_search", "base.group_portal")
        order = self._quote((self._product("Pump", delay=20), 1), partner_id=portal.partner_id.id)
        order.state = "sent"
        self.env.flush_all()
        lines = self.env["sale.order.line"].with_user(portal)
        orders = self.env["sale.order"].with_user(portal)
        for model, name in (
            (lines, "dnw_realistic_date"),
            (lines, "dnw_realistic_days"),
            (lines, "dnw_realistic_reason"),
            (orders, "dnw_delivery_date_warning"),
            (orders, "dnw_lead_time_warning"),
        ):
            self.assertNotIn(name, model.fields_get())
            with self.assertRaises(AccessError):
                model.search_read([], [name])
            # not possible for anybody, because the field is not stored
            with self.assertRaises(ValueError):
                model.read_group([], ["__count"], [name])
            # Odoo leaves out a condition on such a field, so the answer says nothing about it
            with mute_logger("odoo.osv.expression"):
                self.assertEqual(model.search([(name, "!=", False)]), model.search([]))
                self.assertEqual(model.search([(name, "=", False)]), model.search([]))

    def test_pro_08_raised_quantity_after_part_receipt(self):
        # After a part receipt each receipt's own dates count, so the added goods are not early.
        product = self._product("Pump", delay=60)
        order = self._purchase(product, 10, 5)
        self._receive(order.picking_ids, 4)
        order.order_line.product_qty = 15
        self.assertEqual(self._quote((product, 4)).order_line.dnw_realistic_days, 0)
        self.assertGreater(self._quote((product, 15)).order_line.dnw_realistic_days, 5)

    def test_pro_17_far_time_zones(self):
        product = self._product("Pump", delay=60)
        purchase = self._purchase(product, 10, 12)
        purchase.order_line.date_planned = self._at(12, hour=11)
        line = self._quote((product, 10)).order_line
        self.env.flush_all()
        for tz in ("Pacific/Tongatapu", "Pacific/Pago_Pago"):
            self.env.invalidate_all()
            local = line.with_context(tz=tz)
            arrival = fields.Datetime.context_timestamp(local, self._at(12, hour=11)).date()
            self.assertEqual(local.dnw_realistic_date, arrival, tz)
            self.assertEqual(local.dnw_realistic_days, (arrival - fields.Date.context_today(local)).days, tz)


@tagged("post_install", "-at_install")
class TestPortalPdf(PromiseCommon, HttpCase):
    """The printed quote of a customer, read as text and not as raw bytes."""

    def test_pro_24_printed_quote_has_no_supply_text(self):
        portal = new_test_user(self.env, "dnw_qa_pdf", "base.group_portal")
        product = self._product("Pump", delay=20)
        purchase = self._purchase(product, 10, 12)
        order = self._quote((product, 10), partner_id=portal.partner_id.id)
        order.action_quotation_sent()
        self.env.flush_all()
        # In test mode Odoo answers report_type=pdf with HTML, so ask for a real PDF the way the portal does.
        content, kind = self.env["ir.actions.report"].with_user(portal).sudo().with_context(
            force_report_rendering=True
        )._render_qweb_pdf("sale.action_report_saleorder", order.ids)
        self.assertEqual(kind, "pdf")
        reader = PdfFileReader(io.BytesIO(content), strict=False)
        text = "".join(reader.getPage(page).extractText() for page in range(reader.getNumPages()))
        self.assertIn("Pump", text, "the text of the PDF must be readable for this test to mean anything")
        for secret in (purchase.name, "Arrives", "Can ship on", "Vendor needs"):
            self.assertNotIn(secret, text)
