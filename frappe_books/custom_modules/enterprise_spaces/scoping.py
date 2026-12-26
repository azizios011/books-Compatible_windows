# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Company scoping, zero-collision autonaming, and permission isolation for Books Spaces."""

from __future__ import annotations

import frappe
from frappe import _

from frappe_books.company import COMPANY_DOCTYPES
from frappe_books.custom_modules.enterprise_spaces.context import (
	CLIENT_ROLE,
	can_access_space,
	get_active_company,
	get_active_space_slug,
	is_admin,
)

# Master doctypes that originally had no `company` field; we add a Custom Field in setup.py.
EXTRA_COMPANY_DOCTYPES = (
	"Books Customer",
	"Books Supplier",
	"Books Item",
	"Books Item Group",
	"Books Price List",
	"Books Batch",
	"Books Coupon Code",
	"Books Item Price",
	"Books Number Series",
)

ALL_SCOPED_DOCTYPES = tuple(dict.fromkeys((*COMPANY_DOCTYPES, *EXTRA_COMPANY_DOCTYPES)))

# Doctypes whose original autoname is `field:<label_field>` (or Prompt) which would collide across companies.
SCOPED_AUTONAME_FIELDS = {
	"Books Account": "account_name",
	"Books Warehouse": "warehouse_name",
	"Books Customer": "customer_name",
	"Books Supplier": "supplier_name",
	"Books Item": "item_code",
	"Books Item Group": "item_group_name",
	"Books Price List": "price_list_name",
	"Books Batch": "batch_id",
	"Books Coupon Code": "coupon_code",
	"Books Number Series": "prefix",
}


def resolve_company_for_doc(doc) -> str | None:
	return doc.get("company") or get_active_company() or frappe.db.get_value("Books Company", {}, "name")


def set_doc_company(doc, method=None) -> None:
	"""Assign the active Space's Books Company before insert."""
	if not doc.get("company"):
		company = get_active_company() or frappe.db.get_value("Books Company", {}, "name")
		if company:
			doc.company = company


def autoname_scoped_doc(doc, method=None) -> None:
	"""Prevent primary-key collisions across spaces by suffixing ` - <abbr>` when needed."""
	if getattr(doc, "__books_explicit_name", False):
		return
	label_field = SCOPED_AUTONAME_FIELDS.get(doc.doctype)
	if not label_field:
		return
	raw = (doc.get(label_field) or "").strip()
	if not raw:
		return

	company = resolve_company_for_doc(doc)
	if not company:
		doc.name = raw
		return
	if not doc.get("company"):
		doc.company = company

	abbr = frappe.db.get_value("Books Company", company, "abbr")
	if not abbr:
		doc.name = raw
		return

	suffix = f" - {abbr}"
	if raw.endswith(suffix):
		doc.name = raw
		return

	# Keep unsuffixed names only if this is the single legacy company AND no other company owns that bare name,
	# or always suffix for non-legacy companies so spaces stay isolated.
	if not frappe.db.exists(doc.doctype, raw) and _is_legacy_first_company(company):
		doc.name = raw
	else:
		doc.name = f"{raw}{suffix}"


def _is_legacy_first_company(company: str) -> bool:
	first = frappe.db.get_value("Books Company", {}, "name", order_by="creation asc")
	return company == first


def _scoping_active_company(user: str | None = None) -> tuple[str | None, bool]:
	"""Return (active_company, enforce_strict).

	If the user is in a Space context (active_company is set), enforce strict scoping to it.
	If no Space is active: System Manager/Administrator in Desk/tests sees all; restricted users see nothing.
	"""
	user = user or frappe.session.user
	active = get_active_company(user)
	if active:
		return active, True
	if is_admin(user):
		return None, False
	return None, True


def company_permission_query(user: str | None = None, doctype: str | None = None) -> str:
	"""Filter list/search queries to the active Space's Books Company."""
	user = user or frappe.session.user
	active, enforce = _scoping_active_company(user)
	if not enforce:
		return ""
	if not active:
		return "1=0"
	table = f"`tab{doctype}`"
	if doctype == "Books Company":
		return f"{table}.`name` = {frappe.db.escape(active)}"
	return f"{table}.`company` = {frappe.db.escape(active)}"


def make_query_condition(doctype: str):
	def _condition(user: str | None = None) -> str:
		return company_permission_query(user=user, doctype=doctype)

	return _condition


def company_doc_has_permission(doc, ptype: str = "read", user: str | None = None) -> bool:
	"""Enforce space membership and prevent cross-space document access."""
	user = user or frappe.session.user
	active, enforce = _scoping_active_company(user)

	# Verify space access for enterprise clients even when active space is set.
	if CLIENT_ROLE in frappe.get_roles(user) and not is_admin(user):
		slug = get_active_space_slug(user)
		if not slug or not can_access_space(slug, user):
			return False

	if not enforce:
		return True
	if not active:
		return False
	if not doc or doc.is_new():
		return True

	if doc.doctype == "Books Company":
		return doc.name == active
	doc_company = doc.get("company")
	if not doc_company:
		return True
	return doc_company == active
