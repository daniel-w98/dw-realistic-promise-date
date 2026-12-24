from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    dnw_promise_safety_days = fields.Integer(
        related="company_id.dnw_promise_safety_days",
        readonly=False,
        help='Extra days added when you press "Use realistic dates", on top of the '
        "Security Lead Time for Sales. Odoo's own calculation does not change.",
    )
