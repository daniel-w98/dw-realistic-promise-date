{
    "name": "Realistic Promise Dates",
    "version": "17.0.1.0.0",
    "category": "Sales/Sales",
    "summary": "Promise date and delivery date from stock and vendor lead time: show on each quote line when the goods can really leave the warehouse, and why",
    "description": """
Each quote line shows the earliest day that stock and purchases support, with the
reason. A button sets the Lead Time of the lines from it.
""",
    "author": "Daniel Widjojo, danielwidjojo.dev",
    "website": "https://danielwidjojo.dev",
    "support": "hello@danielwidjojo.dev",
    "license": "LGPL-3",
    "depends": ["sale_stock", "purchase_stock"],
    "data": [
        "views/sale_order_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "demo": [
        "demo/sale_promise_date_demo.xml",
    ],
    "images": ["static/description/cover.png"],
    "installable": True,
    "application": False,
}
