# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Strict `space` isolation for all custom_modules Space DocTypes."""

from __future__ import annotations

import frappe

from frappe_books.custom_modules.enterprise_spaces.context import (
	CLIENT_ROLE,
	can_access_space,
	get_accessible_space_names,
	get_active_space_slug,
	is_admin,
)

SPACE_SCOPED_DOCTYPES = (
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
)


def space_scoped_query_condition(user: str | None = None, doctype: str = "") -> str:
	user = user or frappe.session.user
	active = get_active_space_slug(user)
	table = f"`tab{doctype}`"
	if active:
		return f"{table}.`space` = {frappe.db.escape(active)}"
	if is_admin(user):
		return ""
	names = get_accessible_space_names(user)
	if not names:
		return "1=0"
	escaped = ", ".join(frappe.db.escape(n) for n in names)
	return f"{table}.`space` in ({escaped})"


def space_scoped_has_permission(doc, ptype: str = "read", user: str | None = None) -> bool:
	user = user or frappe.session.user
	if is_admin(user):
		active = get_active_space_slug(user)
		if active and doc and not doc.is_new() and doc.get("space"):
			return doc.get("space") == active
		return True
	if not doc or doc.is_new():
		return bool(get_accessible_space_names(user))
	space = doc.get("space")
	if not space or not can_access_space(space, user):
		return False
	active = get_active_space_slug(user)
	if active and space != active:
		return False
	if CLIENT_ROLE in frappe.get_roles(user) and doc.doctype == "Space GL Entry" and ptype != "read":
		return False
	return True
