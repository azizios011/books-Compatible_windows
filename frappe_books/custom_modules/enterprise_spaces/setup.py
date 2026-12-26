# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Idempotent setup helpers for Enterprise Spaces (run on after_migrate)."""

from __future__ import annotations

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.permissions import add_permission, update_permission_property

from frappe_books.custom_modules.enterprise_spaces.scoping import EXTRA_COMPANY_DOCTYPES

CLIENT_ROLE = "Books Enterprise Client"

# Operational modules the enterprise client can create/edit inside their own Books Space.
CLIENT_RW_DOCTYPES = (
	"Books Sales Invoice",
	"Books Purchase Invoice",
	"Books Payment Entry",
	"Books Quotation",
	"Books Delivery Note",
	"Books Purchase Receipt",
	"Books Stock Entry",
	"Books POS Opening Entry",
	"Books POS Closing Entry",
	"Books Customer",
	"Books Supplier",
	"Books Item",
	"Books Item Group",
	"Books Batch",
	"Books Serial No",
	"Books Lead",
	"Address",
	"Contact",
)

# Read-only Books doctypes the client needs in order to run invoices/POS/reports.
CLIENT_RO_DOCTYPES = (
	"Books Company",
	"Books Account",
	"Books Warehouse",
	"Books Mode of Payment",
	"Books Price List",
	"Books Item Price",
	"Books UOM",
	"Books POS Profile",
	"Books Pricing Rule",
	"Books Loyalty Program",
	"Books Loyalty Point Entry",
	"Books Coupon Code",
	"Books Number Series",
	"Books GL Entry",
	"Books Stock Ledger Entry",
	"Books Item Tax Template",
	"Books Sales Taxes and Charges Template",
	"Books Purchase Taxes and Charges Template",
	"Books Accounting Settings",
	"Books Inventory Settings",
	"Books POS Settings",
	"Books Print Settings",
	"Books System Settings",
	"Books Defaults",
	"Books Get Started",
	"Books Misc",
	"Currency",
	"Print Format",
)


def after_migrate() -> None:
	"""Ensure client role, company custom fields, permissions, and legacy space exist."""
	ensure_client_role()
	ensure_company_custom_fields()
	backfill_company_on_existing_records()
	ensure_client_permissions()
	ensure_existing_company_space()


def ensure_client_role() -> None:
	if not frappe.db.exists("Role", CLIENT_ROLE):
		role = frappe.new_doc("Role")
		role.role_name = CLIENT_ROLE
		role.desk_access = 0
		role.is_custom = 1
		role.insert(ignore_permissions=True)
	else:
		frappe.db.set_value("Role", CLIENT_ROLE, "desk_access", 0, update_modified=False)


def ensure_company_custom_fields() -> None:
	"""Add `company` Link -> Books Company on Books masters that originally lacked it."""
	fields = {}
	for doctype in EXTRA_COMPANY_DOCTYPES:
		if not frappe.db.exists("DocType", doctype):
			continue
		fields[doctype] = [
			{
				"fieldname": "company",
				"label": "Company",
				"fieldtype": "Link",
				"options": "Books Company",
				"in_standard_filter": 1,
				"read_only": 1,
			}
		]
	if fields:
		create_custom_fields(fields, ignore_validate=True, update=True)


def backfill_company_on_existing_records() -> None:
	"""Assign the legacy first Books Company to existing records that have no company set."""
	first_company = frappe.db.get_value("Books Company", {}, "name", order_by="creation asc")
	if not first_company:
		return
	for doctype in EXTRA_COMPANY_DOCTYPES:
		if not frappe.db.table_exists(doctype):
			continue
		if not frappe.db.has_column(doctype, "company"):
			continue
		frappe.db.set_value(
			doctype,
			{"company": ("is", "not set")},
			"company",
			first_company,
			update_modified=False,
		)


def ensure_client_permissions() -> None:
	"""Grant Books Enterprise Client permissions strictly inside Books (zero ERPNext firm access)."""
	for doctype in CLIENT_RW_DOCTYPES:
		if not frappe.db.exists("DocType", doctype):
			continue
		add_permission(doctype, CLIENT_ROLE, 0)
		for ptype in ("read", "write", "create", "print", "email", "export", "report"):
			update_permission_property(doctype, CLIENT_ROLE, 0, ptype, 1)

	for doctype in CLIENT_RO_DOCTYPES:
		if not frappe.db.exists("DocType", doctype):
			continue
		add_permission(doctype, CLIENT_ROLE, 0)
		for ptype in ("read", "print", "report", "export"):
			update_permission_property(doctype, CLIENT_ROLE, 0, ptype, 1)
		for ptype in ("write", "create", "delete"):
			update_permission_property(doctype, CLIENT_ROLE, 0, ptype, 0)


def ensure_existing_company_space() -> None:
	"""If a single legacy Books Company exists without a Books Space, wrap it cleanly."""
	if not frappe.db.table_exists("Books Space") or not frappe.db.table_exists("Books Company"):
		return
	companies = frappe.get_all("Books Company", fields=["name", "company_name", "email"])
	for company in companies:
		if frappe.db.exists("Books Space", {"books_company": company.name}):
			continue
		from frappe_books.custom_modules.enterprise_spaces.doctype.books_space.books_space import (
			slugify_space,
		)

		base_slug = slugify_space(company.company_name or company.name)
		slug = base_slug
		counter = 2
		while frappe.db.exists("Books Space", slug):
			slug = f"{base_slug}-{counter}"
			counter += 1

		space = frappe.new_doc("Books Space")
		space.title = company.company_name or company.name
		space.space_slug = slug
		space.books_company = company.name
		space.email = company.email or None
		space.country = frappe.db.get_single_value("System Settings", "country") or None
		space.currency = frappe.db.get_single_value("System Settings", "currency") or None
		space.status = "Active"
		space.insert(ignore_permissions=True)
