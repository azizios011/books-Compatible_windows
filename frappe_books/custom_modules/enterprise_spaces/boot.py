# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Extend Books bootinfo and app access check for Enterprise Spaces."""

from __future__ import annotations

import frappe

from frappe_books.custom_modules.enterprise_spaces.context import (
	get_accessible_space_names,
	get_active_space_bootinfo,
	get_active_space_slug,
	set_active_space,
)
from frappe_books.permissions import has_app_permission as core_has_app_permission


def has_books_access() -> bool:
	"""Allow Desk/Books access if user can read core Books OR has an assigned Books Space."""
	if core_has_app_permission():
		return True
	return bool(get_accessible_space_names())


def extend_bootinfo(bootinfo) -> None:
	"""Attach Enterprise Spaces metadata to bootinfo.books without altering core boot.py."""
	books = getattr(bootinfo, "books", None)
	if not isinstance(books, dict):
		books = {}
		bootinfo.books = books

	# If the request arrived on /books/s/<space_slug>/..., bind that space for the session.
	requested_slug = (frappe.form_dict or {}).get("space_slug")
	if not requested_slug and getattr(frappe, "request", None):
		path = getattr(frappe.request, "path", "") or ""
		if path.startswith("/books/s/"):
			parts = path[len("/books/s/"):].split("/", 1)
			requested_slug = parts[0] or None
	if requested_slug and frappe.session.user != "Guest":
		try:
			set_active_space(requested_slug)
		except frappe.PermissionError:
			pass

	space_info = get_active_space_bootinfo()
	books["enterprise_spaces"] = space_info

	active = space_info.get("active_space")
	if active and active.get("books_company"):
		books["company"] = active["books_company"]
		books["active_space_slug"] = active["space_slug"]
	else:
		books["active_space_slug"] = get_active_space_slug()
