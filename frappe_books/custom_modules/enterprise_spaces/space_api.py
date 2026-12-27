# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Whitelisted API powering the Enterprise Space UI backed by custom_modules DocTypes."""

from __future__ import annotations

import frappe
from frappe import _

from frappe_books.custom_modules.enterprise_spaces.context import (
	get_active_exercice,
	get_space_exercices,
	require_space_access,
	set_active_exercice,
	set_active_space,
)
from frappe_books.custom_modules.enterprise_spaces.provisioning import seed_space_defaults
from frappe_books.custom_modules.space_accounting.reports import (
	get_balance_sheet_data,
	get_general_ledger_rows,
	get_space_dashboard_data,
	get_trial_balance_rows,
)

ALLOWED_SPACE_DOCTYPES = {
	"Space Settings",
	"Space Account",
	"Space Mode of Payment",
	"Space Tax Template",
	"Space Item",
	"Space Customer",
	"Space Print Format",
	"Space Number Series",
	"Space Quotation",
	"Space RS Vente",
	"Space Releve Vente",
	"Space Client",
	"Space RS Achat",
	"Space Releve Achat",
	"Space Fournisseur",
	"Space Sales Invoice",
	"Space Sales Payment",
	"Space Supplier",
	"Space Purchase Invoice",
	"Space Purchase Payment",
	"Space GL Entry",
}

DOCTYPE_LIST_FIELDS = {
	"Space Account": ["name", "account_name", "account_number", "parent_space_account", "root_type", "account_type", "is_group"],
	"Space Mode of Payment": ["name", "mode_name", "payment_type", "default_account", "enabled"],
	"Space Tax Template": ["name", "title", "tax_scope"],
	"Space Item": ["name", "item_code", "item_name", "item_type", "uom", "standard_rate", "tax_template"],
	"Space Customer": ["name", "customer_name", "tax_id", "email", "phone", "receivable_account"],
	"Space Print Format": ["name", "format_name", "target_doctype", "is_default", "modified"],
	"Space Number Series": ["name", "series_name", "target_doctype", "company_code", "journal_code", "current_value", "is_default", "preview"],
	"Space RS Vente": ["name", "mvt", "posting_date", "payer_name", "reference_number", "total_ttc", "total_retenue", "status", "erpnext_rs_vente", "exercice"],
	"Space Releve Vente": ["name", "mvt", "posting_date", "reference_number", "period_label", "row_count", "total_ht", "total_tva", "total_ttc", "status", "erpnext_releve_vente", "exercice"],
	"Space Client": ["name", "account", "client_name", "tax_id", "erpnext_client"],
	"Space RS Achat": ["name", "mvt", "posting_date", "beneficiary_name", "reference_number", "total_ttc", "total_retenue", "status", "erpnext_rs_achat", "exercice"],
	"Space Releve Achat": ["name", "mvt", "posting_date", "reference_number", "period_label", "row_count", "total_ht", "total_tva", "total_ttc", "rs_eligible_count", "status", "erpnext_releve_achat", "exercice"],
	"Space Fournisseur": ["name", "account", "fournisseur_name", "tax_id", "erpnext_fournisseur"],
	"Space Quotation": ["name", "customer", "posting_date", "status", "net_total", "total_taxes", "grand_total", "docstatus"],
	"Space Sales Invoice": ["name", "mvt", "customer", "client_name", "posting_date", "due_date", "reference_number", "total_ttc", "grand_total", "outstanding_amount", "status", "erpnext_facture_vente", "exercice", "docstatus"],
	"Space Sales Payment": ["name", "customer", "posting_date", "mode_of_payment", "amount", "sales_invoice", "status", "docstatus"],
	"Space Supplier": ["name", "supplier_name", "tax_id", "email", "phone", "payable_account"],
	"Space Purchase Invoice": ["name", "mvt", "supplier", "supplier_name_ocr", "posting_date", "due_date", "reference_number", "total_ttc", "grand_total", "outstanding_amount", "status", "erpnext_facture_achat", "exercice", "docstatus"],
	"Space Purchase Payment": ["name", "supplier", "posting_date", "mode_of_payment", "amount", "purchase_invoice", "status", "docstatus"],
	"Space GL Entry": ["name", "posting_date", "account", "debit", "credit", "voucher_type", "voucher_no", "party"],
}


def _check_doctype(doctype: str) -> None:
	if doctype not in ALLOWED_SPACE_DOCTYPES:
		frappe.throw(_("DocType {0} is not available in Enterprise Spaces.").format(doctype), frappe.PermissionError)


def _check_doc_space(doc, space_slug: str) -> None:
	if doc.get("space") != space_slug:
		frappe.throw(_("Document does not belong to this Enterprise Space."), frappe.PermissionError)


@frappe.whitelist()
def get_space_bootstrap(space_slug: str) -> dict:
	"""Load Space info, Space Settings, and quick-pick lists for forms."""
	require_space_access(space_slug)
	set_active_space(space_slug)
	seed_space_defaults(space_slug)

	space = frappe.get_doc("Books Space", space_slug).as_dict()
	settings = frappe.get_doc("Space Settings", space_slug).as_dict()
	accounts = frappe.get_all(
		"Space Account",
		filters={"space": space_slug},
		fields=["name", "account_name", "account_number", "parent_space_account", "root_type", "account_type", "is_group"],
		order_by="lft asc, account_name asc",
		limit_page_length=500,
	)
	modes = frappe.get_all(
		"Space Mode of Payment",
		filters={"space": space_slug, "enabled": 1},
		fields=["name", "mode_name", "payment_type", "default_account"],
		order_by="mode_name asc",
	)
	taxes = frappe.get_all(
		"Space Tax Template",
		filters={"space": space_slug},
		fields=["name", "title", "tax_scope"],
		order_by="title asc",
	)
	for t in taxes:
		t["rows"] = frappe.get_all(
			"Space Tax Template Row",
			filters={"parent": t["name"], "parenttype": "Space Tax Template"},
			fields=["account_head", "description", "rate"],
			order_by="idx asc",
		)
	items = frappe.get_all(
		"Space Item",
		filters={"space": space_slug},
		fields=["name", "item_code", "item_name", "item_type", "uom", "standard_rate", "tax_template", "income_account", "expense_account"],
		order_by="item_name asc",
		limit_page_length=500,
	)
	customers = frappe.get_all(
		"Space Client",
		filters={"space": space_slug},
		fields=["name", "client_name", "account", "tax_id", "erpnext_client"],
		order_by="client_name asc",
		limit_page_length=500,
	)
	erpnext_coa = get_erpnext_chart_of_accounts(space_slug)
	suppliers = frappe.get_all(
		"Space Fournisseur",
		filters={"space": space_slug},
		fields=["name", "fournisseur_name", "account", "tax_id", "erpnext_fournisseur"],
		order_by="fournisseur_name asc",
		limit_page_length=500,
	)
	exercices = get_space_exercices(space_slug)
	active_exercice = get_active_exercice(space_slug)
	number_series = frappe.get_all(
		"Space Number Series",
		filters={"space": space_slug},
		fields=["name", "series_name", "target_doctype", "company_code", "journal_code", "current_value", "is_default", "preview"],
		order_by="is_default desc, series_name asc",
	)
	print_formats = frappe.get_all(
		"Space Print Format",
		filters={"space": space_slug},
		fields=["name", "format_name", "target_doctype", "is_default"],
		order_by="is_default desc, format_name asc",
	)
	return {
		"space": space,
		"settings": settings,
		"exercices": exercices,
		"active_exercice": active_exercice,
		"number_series": number_series,
		"print_formats": print_formats,
		"accounts": accounts,
		"modes_of_payment": modes,
		"tax_templates": taxes,
		"items": items,
		"customers": customers,
		"erpnext_coa": erpnext_coa,
		"suppliers": suppliers,
	}


@frappe.whitelist()
def list_space_docs(
	space_slug: str,
	doctype: str,
	search: str = "",
	exercice: str | None = None,
) -> list[dict]:
	require_space_access(space_slug)
	if doctype == "Print Format":
		filters = {"doc_type": ["in", sorted(ALLOWED_SPACE_DOCTYPES)]}
		or_filters = [["name", "like", f"%{search}%"]] if search.strip() else None
		return frappe.get_all(
			"Print Format",
			filters=filters,
			or_filters=or_filters,
			fields=["name", "doc_type", "standard", "disabled", "modified"],
			order_by="modified desc",
			limit_page_length=100,
		)

	_check_doctype(doctype)
	fields = DOCTYPE_LIST_FIELDS.get(doctype, ["name", "modified"])
	filters: dict = {"space": space_slug}
	if exercice and doctype in ("Space RS Vente", "Space Sales Invoice", "Space Releve Vente", "Space RS Achat", "Space Purchase Invoice", "Space Releve Achat"):
		filters["exercice"] = exercice
	or_filters = None
	if search.strip():
		like = f"%{search.strip()}%"
		or_filters = [[f, "like", like] for f in fields if f not in ("docstatus", "is_group", "enabled", "modified")][:4]
	return frappe.get_all(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=fields,
		order_by="modified desc",
		limit_page_length=200,
	)


@frappe.whitelist()
def get_space_doc(space_slug: str, doctype: str, name: str) -> dict:
	require_space_access(space_slug)
	if doctype == "Print Format":
		doc = frappe.get_doc("Print Format", name)
		if doc.doc_type not in ALLOWED_SPACE_DOCTYPES:
			frappe.throw(_("Print Format is not an Enterprise Space format."), frappe.PermissionError)
		return doc.as_dict()

	_check_doctype(doctype)
	doc = frappe.get_doc(doctype, name)
	_check_doc_space(doc, space_slug)
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def save_space_doc(space_slug: str, doctype: str, data: dict) -> dict:
	require_space_access(space_slug)
	_check_doctype(doctype)
	payload = dict(data or {})
	payload["space"] = space_slug

	name = payload.get("name")
	if name and frappe.db.exists(doctype, name):
		doc = frappe.get_doc(doctype, name)
		_check_doc_space(doc, space_slug)
		if doc.docstatus == 1:
			frappe.throw(_("Submitted documents cannot be edited directly."))
		doc.update(payload)
		doc.space = space_slug
		doc.save(ignore_permissions=True)
	else:
		payload.pop("name", None)
		payload["doctype"] = doctype
		doc = frappe.get_doc(payload)
		doc.space = space_slug
		doc.insert(ignore_permissions=True)
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def submit_space_doc(space_slug: str, doctype: str, name: str) -> dict:
	require_space_access(space_slug)
	_check_doctype(doctype)
	doc = frappe.get_doc(doctype, name)
	_check_doc_space(doc, space_slug)
	doc.submit()
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def cancel_space_doc(space_slug: str, doctype: str, name: str) -> dict:
	require_space_access(space_slug)
	_check_doctype(doctype)
	doc = frappe.get_doc(doctype, name)
	_check_doc_space(doc, space_slug)
	doc.cancel()
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def delete_space_doc(space_slug: str, doctype: str, name: str) -> dict:
	require_space_access(space_slug)
	_check_doctype(doctype)
	doc = frappe.get_doc(doctype, name)
	_check_doc_space(doc, space_slug)
	doc.delete(ignore_permissions=True)
	return {"deleted": name}


@frappe.whitelist(methods=["POST"])
def create_space_account(
	space_slug: str,
	account_name: str,
	root_type: str,
	parent_space_account: str | None = None,
	account_type: str = "",
	is_group: int = 0,
	account_number: str = "",
) -> dict:
	require_space_access(space_slug)
	if parent_space_account:
		parent_space = frappe.db.get_value("Space Account", parent_space_account, "space")
		if parent_space != space_slug:
			frappe.throw(_("Parent account does not belong to this space."), frappe.PermissionError)
	doc = frappe.get_doc(
		{
			"doctype": "Space Account",
			"space": space_slug,
			"account_name": account_name.strip(),
			"account_number": (account_number or "").strip(),
			"parent_space_account": parent_space_account or None,
			"root_type": root_type,
			"account_type": account_type or "",
			"is_group": 1 if is_group else 0,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.as_dict()


@frappe.whitelist()
def get_space_dashboard(space_slug: str) -> dict:
	require_space_access(space_slug)
	seed_space_defaults(space_slug)
	return get_space_dashboard_data(space_slug)


@frappe.whitelist()
def get_space_report(
	space_slug: str,
	report_name: str,
	from_date: str | None = None,
	to_date: str | None = None,
	account: str | None = None,
) -> dict:
	require_space_access(space_slug)
	if report_name == "General Ledger":
		return {"rows": get_general_ledger_rows(space_slug, from_date, to_date, account)}
	if report_name == "Trial Balance":
		return {"rows": get_trial_balance_rows(space_slug, from_date, to_date)}
	if report_name == "Balance Sheet":
		return get_balance_sheet_data(space_slug, to_date)
	frappe.throw(_("Unknown report: {0}").format(report_name))


@frappe.whitelist()
def get_space_print_html(
	space_slug: str,
	doctype: str,
	name: str,
	print_format: str | None = None,
) -> str:
	require_space_access(space_slug)
	_check_doctype(doctype)
	doc = frappe.get_doc(doctype, name)
	_check_doc_space(doc, space_slug)
	return frappe.get_print(doctype, name, print_format=print_format or "Standard")


@frappe.whitelist(methods=["POST"])
def select_space_exercice(space_slug: str, exercice: str) -> dict:
	"""Switch the active ERPNext Exercice context for this Books space."""
	active = set_active_exercice(space_slug, exercice)
	return {"active_exercice": active}


@frappe.whitelist()
def get_erpnext_chart_of_accounts(space_slug: str) -> list[dict]:
	"""Read-only view of ERPNext's Chart of Account for this space's Entreprise."""
	require_space_access(space_slug)
	entreprise = frappe.db.get_value("Books Space", space_slug, "entreprise")
	if not entreprise or not frappe.db.table_exists("Chart of Account"):
		return []
	return frappe.get_all(
		"Chart of Account",
		filters={"entreprise": entreprise, "disabled": 0},
		fields=[
			"name",
			"account_number",
			"account_name",
			"parent_chart_of_account",
			"classe",
			"sens",
			"is_group",
			"is_standard",
			"root_type",
			"account_type",
		],
		order_by="lft asc, account_number asc",
		limit_page_length=2500,
	)


@frappe.whitelist(methods=["POST"])
def sync_space_client_to_erpnext(space_slug: str, name: str) -> dict:
	"""Push a Space Client record into ERPNext Organization / Client (requires valid ERPNext Chart of Account)."""
	require_space_access(space_slug)
	doc = frappe.get_doc("Space Client", name)
	_check_doc_space(doc, space_slug)
	if doc.erpnext_client and frappe.db.exists("Client", doc.erpnext_client):
		return doc.as_dict()
	if not doc.account:
		frappe.throw(_("Select an ERPNext 411* Chart of Account before sending to ERPNext."))
	existing = frappe.db.get_value("Client", {"client_name": doc.client_name}, "name") or frappe.db.get_value("Client", {"account": doc.account}, "name")
	if existing:
		doc.db_set("erpnext_client", existing, update_modified=True)
		return doc.as_dict()

	erp_client = frappe.get_doc(
		{
			"doctype": "Client",
			"account": doc.account,
			"client_name": doc.client_name,
			"tax_id": doc.tax_id,
		}
	)
	erp_client.insert(ignore_permissions=True)
	doc.db_set("erpnext_client", erp_client.name, update_modified=True)
	return doc.as_dict()
