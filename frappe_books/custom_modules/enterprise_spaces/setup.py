# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Idempotent setup helpers for Enterprise Spaces (run on after_migrate)."""

import frappe

CLIENT_ROLE = "Books Enterprise Client"


def after_migrate() -> None:
	"""Ensure the restricted enterprise client role exists and backfill existing Books Company."""
	ensure_client_role()
	ensure_existing_company_space()


def ensure_client_role() -> None:
	if frappe.db.exists("Role", CLIENT_ROLE):
		return
	role = frappe.new_doc("Role")
	role.role_name = CLIENT_ROLE
	role.desk_access = 0
	role.is_custom = 1
	role.insert(ignore_permissions=True)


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
