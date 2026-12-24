from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    dnw_promise_safety_days = fields.Integer(string="Extra Safety Days for Promise Dates")

    _sql_constraints = [
        (
            "dnw_promise_safety_days_range",
            "CHECK(dnw_promise_safety_days BETWEEN 0 AND 365)",
            "Extra safety days must be between 0 and 365.",
        ),
    ]

    def _dnw_get_safety_days(self):
        """Days a promise needs on top of the ready days, so that button and banners agree.

        Kept between 0 and ten years: Odoo accepts any Security Lead Time.
        """
        return min(max(self.security_lead + self.dnw_promise_safety_days, 0), 3650)
