import math
from collections import defaultdict
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.tools import float_compare, format_date

OPEN_MOVE_STATES = ("waiting", "confirmed", "partially_available", "assigned")
# A longer vendor time means "never", and very large numbers break date arithmetic.
MAX_VENDOR_DAYS = 3650


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    dnw_realistic_date = fields.Date(
        string="Can ship on",
        compute="_compute_dnw_realistic_date",
        help="First day the goods can leave the warehouse. Transport time is not included.",
        groups="base.group_user",
    )
    dnw_realistic_days = fields.Integer(
        string="Ready Days", compute="_compute_dnw_realistic_date", groups="base.group_user"
    )
    # Text instead of Char, so that a long reason wraps in the list instead of being cut off
    dnw_realistic_reason = fields.Text(
        string="Why",
        compute="_compute_dnw_realistic_date",
        help="Where this date comes from.",
        groups="base.group_user",
    )

    @api.depends(
        "order_id.state",
        "order_id.company_id",
        "order_id.warehouse_id",
        "order_id.order_line.sequence",
        "order_id.order_line.product_id",
        "order_id.order_line.product_uom_qty",
        "order_id.order_line.product_uom",
        "order_id.order_line.route_id",
        "order_id.order_line.warehouse_id",
    )
    @api.depends_context("lang", "tz")
    def _compute_dnw_realistic_date(self):
        """Show per quote line what supply supports; nothing is stored because supply changes daily."""
        self.dnw_realistic_date = False
        self.dnw_realistic_days = 0
        self.dnw_realistic_reason = False
        today = fields.Date.context_today(self)
        quote_lines = self.filtered(lambda line: line.order_id.state in ("draft", "sent"))
        for lines in quote_lines.grouped("order_id").values():
            results = lines._dnw_get_realistic_date()
            for line in lines:
                days, reason = results.get(line.id, (None, False))
                line.dnw_realistic_reason = reason
                if days is not None:
                    line.dnw_realistic_days = days
                    line.dnw_realistic_date = today + timedelta(days=days)

    def _dnw_get_realistic_date(self):
        """Return {line id: (ready days or None, reason)} for the quote of these lines.

        All lines of the quote are walked, because a higher line uses up stock first.
        Reads with system rights for the order's company only, so that salespeople
        without stock or purchase rights get the answer and nothing else.
        """
        company = self.order_id.company_id._origin
        order = self.order_id.sudo().with_context(allowed_company_ids=company.ids)
        lines = (order.order_line | self.with_env(order.env)).sorted("sequence")
        needs = lines._dnw_get_needs(company)

        products = defaultdict(lambda: self.env["product.product"])
        for line, __, parts in needs:
            warehouse = (line.warehouse_id or order.warehouse_id)._origin
            for product, __, __ in parts:
                products[warehouse] |= product
        supply = {}
        for warehouse, warehouse_products in products.items():
            warehouse = warehouse.with_env(order.env)
            warehouse_products = warehouse_products.with_env(order.env)
            stock = lines._dnw_get_supply(warehouse, warehouse_products)
            for product in warehouse_products:
                supply[warehouse.id, product.id] = stock[product.id], lines._dnw_get_vendor_time(warehouse, product)

        results = {}
        used = defaultdict(float)
        for line, is_kit, parts in needs:
            warehouse = (line.warehouse_id or order.warehouse_id)._origin
            part_results = []
            for product, need, is_mto in parts:
                key = warehouse.id, product.id
                stock, vendor = supply[key]
                days, reason = lines._dnw_get_part_result(product, need, used[key], is_mto, stock, vendor)
                part_results.append((days, reason, product))
                if not is_mto:
                    used[key] += need
            # The first unknown part wins, else the slowest one.
            days, reason, product = max(part_results, key=lambda r: math.inf if r[0] is None else r[0])
            if is_kit and days != 0:
                reason = f"{product.name}: {reason}"
            results[line.id] = days, reason
        return results

    def _dnw_get_needs(self, company):
        """List what each line takes from stock as (line, is kit, [(product, quantity, buy to order)]).

        A kit has no stock of its own, so its tracked parts are checked instead.
        """
        lines = self.filtered(
            lambda line: not line.display_type
            and not line.is_downpayment
            and line.product_id.type in ("consu", "product")
            and line.product_uom_qty > 0
            and (line.warehouse_id or line.order_id.warehouse_id)
            and not ("is_rental" in line._fields and line.is_rental)
        )
        boms = {}
        if "mrp.bom" in self.env:
            boms = self.env["mrp.bom"]._bom_find(
                lines.product_id._origin, company_id=company.id, bom_type="phantom"
            )
        needs = []
        for line in lines:
            product = line.product_id._origin
            bom = boms.get(product)
            if not bom:
                if product.type == "product":
                    quantity = line.product_uom._origin._compute_quantity(line.product_uom_qty, product.uom_id)
                    needs.append((line, False, [(product, quantity, line.is_mto)]))
                continue
            factor = line.product_uom._origin._compute_quantity(
                line.product_uom_qty, bom.product_uom_id, round=False
            ) / bom.product_qty
            exploded = bom.explode(product, factor)[1]
            quantities = defaultdict(float)
            for bom_line, data in exploded:
                part = bom_line.product_id
                if part.type == "product":
                    quantities[part] += bom_line.product_uom_id._compute_quantity(data["qty"], part.uom_id)
            mto_route = (line.warehouse_id or line.order_id.warehouse_id)._origin.mto_pull_id.route_id
            parts = [
                (
                    part,
                    quantity,
                    line.is_mto
                    or mto_route in (line.route_id._origin or part.route_ids | part.categ_id.total_route_ids),
                )
                for part, quantity in quantities.items()
            ]
            if parts:
                needs.append((line, True, parts))
        return needs

    def _dnw_get_supply(self, warehouse, products):
        """Read stock and open moves of all products at once, to stay fast on long quotes.

        Returns {product id: {"on_hand", "events": [(day, quantity, reference)], "overdue"}}.
        """
        location = warehouse.lot_stock_id
        inside_path = warehouse.view_location_id.parent_path
        today = fields.Date.context_today(self)
        supply = {product.id: {"on_hand": 0.0, "events": [], "overdue": []} for product in products}
        for product, quantity in products.env["stock.quant"]._read_group(
            [("product_id", "in", products.ids), ("location_id", "child_of", location.id), ("owner_id", "=", False)],
            ["product_id"], ["quantity:sum"],
        ):
            supply[product.id]["on_hand"] = quantity

        moves = products.env["stock.move"].search_fetch(
            [
                ("product_id", "in", products.ids),
                ("company_id", "=", warehouse.company_id.id),
                ("state", "in", OPEN_MOVE_STATES),
            ],
            [
                "product_id", "product_qty", "date", "location_id", "location_dest_id",
                "move_orig_ids", "move_dest_ids", "purchase_line_id", "picking_id", "reference",
            ],
        )
        for move in moves:
            comes_from_stock = move.location_id.parent_path.startswith(location.parent_path)
            goes_to_stock = (
                move.location_dest_id.parent_path.startswith(location.parent_path)
                if comes_from_stock else self._dnw_leads_to_stock(move, warehouse)
            )
            # Customer returns may never arrive, so they are not supply.
            if comes_from_stock == goes_to_stock or (goes_to_stock and move.location_id.usage == "customer"):
                continue
            quantity = move.product_qty
            if goes_to_stock:
                # Odoo 17 makes all steps at once: what an earlier step still has to bring is counted there.
                coming = move.move_orig_ids.filtered(
                    lambda m: m.state not in ("done", "cancel")
                    and m.location_dest_id.parent_path.startswith(inside_path)
                )
                quantity -= sum(coming.mapped("product_qty"))
                if float_compare(quantity, 0, precision_rounding=move.product_id.uom_id.rounding) <= 0:
                    continue
            stock = supply[move.product_id.id]
            purchase = move.purchase_line_id.order_id
            date = self._dnw_get_receipt_date(move, warehouse, today) if goes_to_stock else move.date
            day = (fields.Datetime.context_timestamp(self, date).date() - today).days
            if not goes_to_stock:
                stock["events"].append((max(day, 0), -quantity, False))
            elif day >= 0:
                # A receipt expected today is only usable from tomorrow.
                reference = purchase.name or move.picking_id.name or move.reference
                stock["events"].append((max(day, 1), quantity, reference))
            elif purchase:
                stock["overdue"].append((date, purchase.name))
        return supply

    def _dnw_leads_to_stock(self, move, warehouse):
        """Follow the next steps, so that the first step of a two or three step flow already counts."""
        stock_path = warehouse.lot_stock_id.parent_path
        inside_path = warehouse.view_location_id.parent_path
        seen = move.browse()
        while move:
            if any(m.location_dest_id.parent_path.startswith(stock_path) for m in move):
                return True
            seen |= move
            # Only steps inside this warehouse: goods on the way from another one are counted on arrival here.
            inside = move.filtered(lambda m: m.location_dest_id.parent_path.startswith(inside_path))
            move = inside.move_dest_ids.filtered(lambda m: m.state != "cancel") - seen
        return False

    def _dnw_get_receipt_date(self, move, warehouse, today):
        """Prefer the Expected Arrival: Odoo does not move the receipt when a buyer changes it."""
        arrived = move.move_orig_ids.filtered(lambda m: m.state == "done")
        if arrived and move.location_id.parent_path.startswith(warehouse.view_location_id.parent_path):
            # Odoo 17 keeps the planned date on the next step when goods arrive early or late.
            return max(arrived.mapped("date"))
        line = move.purchase_line_id
        if not line.date_planned or line.qty_received or move.location_id.usage != "supplier":
            return move.date
        receipts = line.move_ids.filtered(
            lambda m: m.state not in ("done", "cancel") and m.location_id.usage == "supplier"
        )
        # A raised quantity adds a move to the same transfer, which is still one receipt.
        if len({receipt.picking_id or receipt for receipt in receipts}) != 1:
            return move.date
        if fields.Datetime.context_timestamp(self, line.date_planned).date() < today:
            return max(line.date_planned, move.date)
        return line.date_planned

    def _dnw_get_vendor_time(self, warehouse, product):
        """Days to get new goods, as Odoo would count them when buying.

        Returns (days or None, manufactured, reason when there are no days).
        """
        rules = product._get_rules_from_location(warehouse.lot_stock_id)
        if "manufacture" in rules.mapped("action"):
            return None, True, False
        seller = product._select_seller(quantity=None)
        if not seller:
            return None, False, _("No supply known")
        not_set = None, False, _("Vendor time is not set")
        if seller.delay <= 0:
            return not_set
        if "buy" in rules.mapped("action"):
            days = rules.with_context(bypass_delay_description=True)._get_lead_days(product)[0]["total_delay"]
        else:
            company = warehouse.company_id
            days = seller.delay + company.po_lead + company.days_to_purchase
        if days > MAX_VENDOR_DAYS:
            return not_set
        return max(math.ceil(days), 0), False, False

    def _dnw_get_part_result(self, product, need, used, is_mto, stock, vendor):
        """Pick the earliest day from stock or vendor, and say which one it is."""
        lead, manufactured, no_lead_reason = vendor
        if manufactured:
            no_lead_reason = _("Manufactured, not calculated")
        if is_mto:
            # Bought or made for this order only, so stock does not help.
            if lead is None:
                return None, no_lead_reason
            return lead, self._dnw_get_vendor_reason(lead)

        rounding = product.uom_id.rounding
        balance = stock["on_hand"] - used
        balances = {0: balance}
        arrivals = {}
        # Outgoing before incoming on the same day, so the reference is the one that fills the need.
        for day, quantity, reference in sorted(stock["events"], key=lambda event: event[:2]):
            balance += quantity
            balances[day] = balance
            if quantity > 0 and float_compare(balance, need, precision_rounding=rounding) >= 0:
                arrivals.setdefault(day, reference)

        # First day from which the balance stays high enough. Demand after the vendor
        # time does not count, it can still be bought in time.
        ready = None
        for day in sorted(balances, reverse=True):
            if lead is not None and day > lead:
                continue
            if float_compare(balances[day], need, precision_rounding=rounding) < 0:
                break
            ready = day
        if ready == 0:
            return 0, _("In stock")
        if ready:
            date = fields.Date.context_today(self) + timedelta(days=ready)
            date = format_date(self.env, date, date_format="d MMMM")
            if not arrivals[ready]:
                return ready, _("Arrives %s", date)
            return ready, _("Arrives %(date)s (%(reference)s)", date=date, reference=arrivals[ready])
        if manufactured:
            return None, no_lead_reason
        overdue = min(stock["overdue"])[1] if stock["overdue"] else False
        if lead is not None:
            return lead, self._dnw_get_vendor_reason(lead, overdue)
        if float_compare(max(balances.values()), need, precision_rounding=rounding) >= 0:
            return None, _("Kept for later orders")
        if overdue:
            return None, _("%s is overdue", overdue)
        return None, no_lead_reason

    def _dnw_get_vendor_reason(self, days, overdue=False):
        """Full sentences for one and many days, so that translators can handle both."""
        if overdue:
            if days == 1:
                return _("%s is overdue, vendor needs 1 day", overdue)
            return _("%(order)s is overdue, vendor needs %(days)s days", order=overdue, days=days)
        if days == 1:
            return _("Vendor needs 1 day")
        return _("Vendor needs %s days", days)
