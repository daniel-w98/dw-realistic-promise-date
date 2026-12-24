from datetime import datetime, time, timedelta

from odoo import Command, fields
from odoo.tests import Form, TransactionCase


class PromiseCommon(TransactionCase):
    """Main company with every safety day at 0 and a user in UTC, plus helpers to make supply."""

    @classmethod
    def setUpClass(cls):
        """Set up the company, warehouse, customer and vendor used by all tests."""
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tz="UTC", lang="en_US"))
        cls.company = cls.env.company
        cls.company.write({"security_lead": 0, "days_to_purchase": 0, "dnw_promise_safety_days": 0})
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.stock = cls.warehouse.lot_stock_id
        cls.customer = cls.env["res.partner"].create({"name": "Customer"})
        cls.vendor = cls.env["res.partner"].create({"name": "Vendor"})

    def _at(self, day, hour=12):
        """A date `day` days from today, away from midnight so that tests do not flip."""
        return datetime.combine(fields.Date.context_today(self.env.user) + timedelta(days=day), time(hour))

    def _product(self, name, delay=None, stock=0, **values):
        """A tracked product, with a vendor when `delay` is given."""
        if delay is not None:
            values["seller_ids"] = [Command.create({"partner_id": self.vendor.id, "delay": delay})]
        product = self.env["product.product"].create({"name": name, "is_storable": True, **values})
        if stock:
            self._add_stock(product, stock)
        return product

    def _add_stock(self, product, quantity, location=None, owner=None):
        """Put goods on hand."""
        self.env["stock.quant"]._update_available_quantity(
            product, location or self.stock, quantity, owner_id=owner
        )

    def _purchase(self, product, quantity, day):
        """A confirmed purchase order that arrives in `day` days."""
        order = self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [Command.create({
                "product_id": product.id, "product_qty": quantity, "date_planned": self._at(day),
            })],
        })
        order.button_confirm()
        return order

    def _receive(self, picking, quantity):
        """Receive part of a receipt and keep the rest as a backorder."""
        picking.move_ids.quantity = quantity
        picking.move_ids.picked = True
        picking.with_context(skip_backorder=True).button_validate()

    def _quote(self, *lines, **values):
        """A saved quote with (product, quantity) lines."""
        return self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "order_line": [
                Command.create({"product_id": product.id, "product_uom_qty": quantity})
                for product, quantity in lines
            ],
            **values,
        })

    def _sell(self, product, quantity, day=0):
        """A confirmed order that ships in `day` days."""
        order = self._quote((product, quantity))
        order.order_line.customer_lead = day
        order.action_confirm()
        return order

    def _assert_line(self, line, days, reason):
        """Check a saved line with an empty cache; `days` None means no date."""
        self.env.flush_all()
        self.env.invalidate_all()
        expected_date = False if days is None else fields.Date.context_today(line) + timedelta(days=days)
        self.assertEqual(
            (line.dnw_realistic_date, line.dnw_realistic_days, line.dnw_realistic_reason),
            (expected_date, days or 0, reason),
        )

    def _assert_quote(self, product, quantity, days, reason):
        """The same result on an unsaved line in the quote form and on the saved line."""
        self.env.flush_all()
        self.env.invalidate_all()
        expected_date = False if days is None else fields.Date.context_today(self.env.user) + timedelta(days=days)
        form = Form(self.env["sale.order"])
        form.partner_id = self.customer
        with form.order_line.new() as line:
            line.product_id = product
            line.product_uom_qty = quantity
        with form.order_line.edit(0) as line:
            self.assertEqual((line.dnw_realistic_date, line.dnw_realistic_reason), (expected_date, reason), "new line")
        order = form.save()
        self._assert_line(order.order_line, days, reason)
        return order

    def _day_text(self, day):
        """The date as the reason texts write it."""
        date = self._at(day).date()
        return f"{date.day} {date:%B}"
