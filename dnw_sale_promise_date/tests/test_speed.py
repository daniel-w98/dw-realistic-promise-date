import logging
import time

from odoo import Command
from odoo.tests import tagged

from .common import PromiseCommon

_logger = logging.getLogger(__name__)


@tagged("post_install", "-at_install")
class TestSpeed(PromiseCommon):
    """A long quote on a busy database."""

    def test_pro_26_fifty_lines_and_5000_moves(self):
        products = self.env["product.product"].create([
            {
                "name": f"Item {index}",
                "type": "product",
                "seller_ids": [Command.create({"partner_id": self.vendor.id, "delay": 20})],
            }
            for index in range(50)
        ])
        customers = self.env.ref("stock.stock_location_customers")
        self.env["stock.move"].create([
            {
                "name": "Delivery",
                "product_id": products[index % 50].id,
                "product_uom_qty": 1,
                "location_id": self.stock.id,
                "location_dest_id": customers.id,
                "date": self._at(index % 30),
            }
            for index in range(5000)
        ])._action_confirm()
        self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [
                Command.create({
                    "product_id": products[index % 50].id, "product_qty": 1, "date_planned": self._at(index % 30),
                })
                for index in range(500)
            ],
        }).button_confirm()
        order = self._quote(*[(product, 1) for product in products])
        self.env.flush_all()
        self.env.invalidate_all()
        start = time.time()
        order.order_line.mapped("dnw_realistic_reason")
        duration = time.time() - start
        _logger.info("50 lines and 5500 open moves: %.2f seconds", duration)
        self.assertLess(duration, 1.5)

    def test_pro_26_no_search_per_line(self):
        # Less than the small quote needs, so that both sizes also write an arrival date.
        product = self._product("Pump", delay=20, stock=2)
        self._purchase(product, 10, 12)
        counts = []  # the first quote only fills Odoo's own caches
        for size in (5, 5, 50):
            order = self._quote(*[(product, 1)] * size)
            self.env.flush_all()
            self.env.invalidate_all()
            # Odoo's own field, which searches per line with Manufacturing and is on the screen anyway.
            order.order_line.mapped("is_mto")
            before = self.cr.sql_log_count
            order.order_line.mapped("dnw_realistic_reason")
            counts.append(self.cr.sql_log_count - before)
        self.assertEqual(counts[1], counts[2], "queries must not grow with the number of lines")

    def test_pro_26_one_query_per_product(self):
        """Measured: Odoo's rule lookup costs one query for each different product."""
        counts = []  # the first quote only fills Odoo's own caches
        for size in (5, 5, 50):
            products = [self._product(f"Item {size}-{index}", delay=20) for index in range(size)]
            order = self._quote(*[(product, 1) for product in products])
            self.env.flush_all()
            self.env.invalidate_all()
            order.order_line.mapped("is_mto")
            before = self.cr.sql_log_count
            order.order_line.mapped("dnw_realistic_reason")
            counts.append(self.cr.sql_log_count - before)
        _logger.info("5 and 50 products: %s and %s queries", *counts[1:])
        self.assertLessEqual(counts[2] - counts[1], 45, "at most one more query per product")
