# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Idempotent setup helpers for Enterprise Spaces (run on after_migrate)."""

from __future__ import annotations

import frappe

CLIENT_ROLE = "Books Enterprise Client"


def after_migrate() -> None:
	"""Ensure client role exists, clear module cache, and wrap/seed existing spaces."""
	ensure_client_role()
	frappe.cache.delete_value("app_modules")
	frappe.cache.delete_value("installed_app_modules")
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


def ensure_existing_company_space() -> None:
	if not frappe.db.table_exists("Books Space") or not frappe.db.table_exists("Books Company"):
		return
	from frappe_books.custom_modules.enterprise_spaces.provisioning import seed_space_defaults

	for space_name in frappe.get_all("Books Space", pluck="name"):
		if frappe.db.table_exists("Space Settings") and not frappe.db.exists("Space Settings", space_name):
			seed_space_defaults(space_name)
