import math
from datetime import timedelta

from odoo import api, fields, models
from odoo.tools import float_compare, format_date


class SaleOrder(models.Model):
    _inherit = "sale.order"

    dnw_delivery_date_warning = fields.Char(
        string="Delivery Date Warning", compute="_compute_dnw_promise_warnings", groups="base.group_user"
    )
    dnw_lead_time_warning = fields.Char(
        string="Lead Time Warning", compute="_compute_dnw_promise_warnings", groups="base.group_user"
    )

    @api.depends(
        "state",
        "commitment_date",
        "company_id",
        "order_line.customer_lead",
        "order_line.dnw_realistic_date",
    )
    @api.depends_context("lang", "tz")
    def _compute_dnw_promise_warnings(self):
        """Warn without blocking when the quote promises more than supply supports."""
        today = fields.Date.context_today(self)
        for order in self:
            order.dnw_delivery_date_warning = False
            order.dnw_lead_time_warning = False
            if order.state not in ("draft", "sent"):
                continue
            lines = order.order_line.filtered("dnw_realistic_date")
            safety = order.company_id._dnw_get_safety_days()
            if order.commitment_date and lines:
                # Odoo uses the Delivery Date and ignores the Lead Times.
                earliest = today + timedelta(days=math.ceil(max(lines.mapped("dnw_realistic_days")) + safety))
                if fields.Datetime.context_timestamp(order, order.commitment_date).date() < earliest:
                    order.dnw_delivery_date_warning = self.env._(
                        "The Delivery Date is too early. For the lines with a known date, "
                        "the earliest realistic Delivery Date is %s.",
                        format_date(self.env, earliest, date_format="d MMMM yyyy"),
                    )
            elif not order.commitment_date:
                early = lines.filtered(
                    lambda line: float_compare(
                        line.customer_lead, line.dnw_realistic_days + safety, precision_digits=2
                    ) < 0
                )
                if early:
                    order.dnw_lead_time_warning = self.env._(
                        "These lines promise an earlier date than is realistic: %s. "
                        'Press "Use realistic dates" or check them before you confirm.',
                        ", ".join(dict.fromkeys(line.product_id.name for line in early)),
                    )

    def dnw_action_use_realistic_dates(self):
        """Fill the Lead Time only on request, so that typed numbers are never lost by themselves."""
        for order in self.filtered(lambda o: o.state in ("draft", "sent")):
            safety = order.company_id._dnw_get_safety_days()
            for line in order.order_line.filtered("dnw_realistic_date"):
                line.customer_lead = line.dnw_realistic_days + safety
        return True
