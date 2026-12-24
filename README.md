# Realistic Promise Dates for Odoo 18

Shows on each quote line when the goods can leave the warehouse, and why. It warns when a quote promises an earlier date, and one button sets realistic dates. Free and open source, for Community and Enterprise.

![A quote with the date each line can ship and the reason](dnw_sale_promise_date/static/description/cover_screenshot.png)

The module is in [dnw_sale_promise_date](dnw_sale_promise_date).

## Install

1. Download this repository, branch `18.0`, and add its folder to `addons_path`.
2. Restart Odoo. Turn on developer mode and choose **Apps > Update Apps List**.
3. Remove the **Apps** filter, search for **Realistic Promise Dates** and press **Activate**.

Other Odoo versions are in the branches `17.0` and `19.0`.

Try new modules on a copy of your database first. The [user guide](docs/user-guide.md) shows the setup and daily use. Known limits are in the [module README](dnw_sale_promise_date/README.md).

## How it is tested

Automatic tests on Community, on Enterprise and on an empty database, and tests on the real screens: [requirements](docs/requirements.md), [test plan](docs/test-plan.md), [test report](docs/test-report.md). [How we work](docs/TEAM.md) explains the four roles behind the module.

Also free: [Receipt Tolerance](https://github.com/daniel-w98/dw-receipt-tolerance), which closes small shortages on receipts without a backorder.

## Help and contact

Found a problem or missing something? Write to [hello@danielwidjojo.dev](mailto:hello@danielwidjojo.dev). Please add your Odoo version, the edition and the steps.

Need an Odoo implementation, a custom module or training? See [danielwidjojo.dev](https://danielwidjojo.dev).

## Licence

[LGPL-3](LICENSE). Odoo is a trademark of Odoo S.A. This module is not made or endorsed by Odoo S.A.
