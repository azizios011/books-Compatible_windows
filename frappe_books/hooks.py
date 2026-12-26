from frappe_books.company import COMPANY_DOCTYPES

app_name = "frappe_books"
app_title = "Books"
app_publisher = "Frappe Technologies Pvt. Ltd."
app_description = "Frappe Books for Frappe Framework"
app_email = "hello@frappe.io"
app_license = "agpl-3.0"
app_logo_url = "/assets/frappe_books/books-icon.png"
app_icon_url = app_logo_url
app_icon_title = app_title
app_icon_route = "/books"

# Send non-GET requests for this app's endpoints as native `application/json`
# bodies instead of form-encoded, per-key JSON-stringified values.
use_json_request_body = True

add_to_apps_screen = [
	{
		"name": app_name,
		"logo": app_icon_url,
		"title": app_icon_title,
		"route": app_icon_route,
		"has_permission": "frappe_books.custom_modules.enterprise_spaces.boot.has_books_access",
		"sequence_id": 10,
	}
]

website_route_rules = [
	{"from_route": "/books/sw.js", "to_route": "books-service-worker"},
	{"from_route": "/books/s/<space_slug>/<path:app_path>", "to_route": "books"},
	{"from_route": "/books/s/<space_slug>", "to_route": "books"},
	{"from_route": "/books/<path:app_path>", "to_route": "books"},
]

page_renderer = ["frappe_books.pwa.ServiceWorkerPage"]
# A fresh site opens the Books setup wizard, which completes Frappe's setup too.
setup_wizard_url = "/books"

extend_bootinfo = [
	"frappe_books.boot.extend_bootinfo",
	"frappe_books.custom_modules.enterprise_spaces.boot.extend_bootinfo",
]

jinja = {
	"methods": [
		"frappe_books.printing.get_print_settings",
		"frappe_books.printing.get_print_totals",
		"frappe_books.printing.books_format",
		"frappe_books.printing.tax_label",
		"frappe_books.reports.gst.place_of_supply",
		"frappe_books.accounting.invoice.gross_amount",
	]
}

# The search palette's index; a new site builds it now, not at Frappe's next three-hourly check.
sqlite_search = ["frappe_books.search.BooksSearch"]
after_install = [
	"frappe_books.setup.bootstrap",
	"frappe_books.search.build_search_index",
	"frappe_books.custom_modules.enterprise_spaces.setup.after_migrate",
]
after_migrate = ["frappe_books.custom_modules.enterprise_spaces.setup.after_migrate"]

from frappe_books.custom_modules.enterprise_spaces.scoping import ALL_SCOPED_DOCTYPES, SCOPED_AUTONAME_FIELDS

permission_query_conditions = {
	"Books Space": "frappe_books.custom_modules.enterprise_spaces.context.space_permission_query_conditions",
	"Books Company": "frappe_books.custom_modules.enterprise_spaces.scoping.company_permission_query",
	**{
		dt: "frappe_books.custom_modules.enterprise_spaces.scoping.company_permission_query"
		for dt in ALL_SCOPED_DOCTYPES
	},
}
has_permission = {
	"Books Space": "frappe_books.custom_modules.enterprise_spaces.context.space_has_permission",
	"Books Company": "frappe_books.custom_modules.enterprise_spaces.scoping.company_doc_has_permission",
	**{
		dt: "frappe_books.custom_modules.enterprise_spaces.scoping.company_doc_has_permission"
		for dt in ALL_SCOPED_DOCTYPES
	},
}
before_tests = [
	"frappe_books.setup.before_tests",
	"frappe_books.tests.accounting.enable_features",
	"frappe_books.tests.accounting.set_default_inventory_accounts",
]

# Each new document belongs to the one Books Company.
doc_events = {
	doctype: {
		"before_insert": "frappe_books.custom_modules.enterprise_spaces.scoping.set_doc_company",
		**(
			{"autoname": "frappe_books.custom_modules.enterprise_spaces.scoping.autoname_scoped_doc"}
			if doctype in SCOPED_AUTONAME_FIELDS
			else {}
		),
	}
	for doctype in ALL_SCOPED_DOCTYPES
}
# System Settings holds the company currency and country.
doc_events["System Settings"] = {"validate": "frappe_books.company.validate_company_change"}
# Keeps the palette's index in step with saves while Frappe's update stops at ERPNext's search; see search.py.
doc_events["*"] = {
	"before_validate": "frappe_books.settings.require_features",
	"on_update": "frappe_books.search.update_doc_index",
	"on_trash": "frappe_books.search.delete_doc_index",
}

scheduler_events = {
	"daily": ["frappe_books.commerce.loyalty.expire_programs_and_points"],
}

export_python_type_annotations = True
require_type_annotated_api_methods = True
