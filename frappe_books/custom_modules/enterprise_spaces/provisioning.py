# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Provision a Books Space + Books Company from an existing ERPNext Entreprise."""

from __future__ import annotations

import re
from datetime import date

import frappe
from frappe import _
from frappe.utils import add_days, add_years

from frappe_books.custom_modules.enterprise_spaces.doctype.books_space.books_space import slugify_space


def _unique_slug(base: str) -> str:
	slug = slugify_space(base)
	candidate = slug
	counter = 2
	while frappe.db.exists("Books Space", candidate):
		candidate = f"{slug}-{counter}"
		counter += 1
	return candidate


def _unique_abbr(code_or_name: str) -> str:
	cleaned = re.sub(r"[^A-Za-z0-9]", "", (code_or_name or "").upper())
	base = (cleaned[:5] or "ENT")
	candidate = base
	counter = 2
	while frappe.db.exists("Books Company", {"abbr": candidate}):
		candidate = f"{base[:3]}{counter}"
		counter += 1
	return candidate


def _unique_company_name(name: str) -> str:
	base = (name or "").strip()
	if not base:
		frappe.throw(_("Enterprise name is required to create a Books Company."))
	candidate = base
	counter = 2
	while frappe.db.exists("Books Company", candidate):
		candidate = f"{base} ({counter})"
		counter += 1
	return candidate


def _infer_fiscal_year(entreprise_doc) -> tuple[date | None, date | None]:
	"""Compute current fiscal year window from Entreprise closing day/month."""
	mois = int(entreprise_doc.get("mois_arrete") or 12)
	jour = int(entreprise_doc.get("jour_arrete") or 31)
	today = date.today()
	try:
		end_this_year = date(today.year, mois, min(jour, 28 if mois == 2 else 30 if mois in (4, 6, 9, 11) else 31))
	except ValueError:
		end_this_year = date(today.year, 12, 31)
	if today > end_this_year:
		end_date = add_years(end_this_year, 1)
	else:
		end_date = end_this_year
	start_date = add_days(add_years(end_date, -1), 1)
	return start_date, end_date


def _resolve_email(explicit_email: str | None) -> str:
	email = (explicit_email or "").strip()
	if email:
		return email
	user_email = frappe.db.get_value("User", frappe.session.user, "email") or ""
	if "@" in user_email:
		return user_email
	if "@" in frappe.session.user:
		return frappe.session.user
	frappe.throw(_("Please provide a valid contact email for the enterprise space."))


def create_space_from_entreprise(
	entreprise: str,
	chart_of_accounts: str | None = None,
	bank_name: str | None = None,
	email: str | None = None,
	space_slug: str | None = None,
) -> dict:
	"""Create a Books Space and its dedicated Books Company for an ERPNext Entreprise."""
	if not frappe.db.exists("Entreprise", entreprise):
		frappe.throw(_("Entreprise {0} was not found.").format(entreprise), frappe.DoesNotExistError)

	existing = frappe.db.get_value("Books Space", {"entreprise": entreprise}, "name")
	if existing:
		frappe.throw(
			_("Entreprise {0} already has a Books Space ({1}).").format(entreprise, existing)
		)

	ent = frappe.get_doc("Entreprise", entreprise)
	title = (ent.get("raison_sociale") or ent.name).strip()
	resolved_email = _resolve_email(email)
	slug = _unique_slug(space_slug or ent.get("code") or ent.name)
	company_name = _unique_company_name(title)
	abbr = _unique_abbr(ent.get("code") or title)
	fy_start, fy_end = _infer_fiscal_year(ent)

	company = frappe.new_doc("Books Company")
	company.company_name = company_name
	company.abbr = abbr
	company.email = resolved_email
	company.insert(ignore_permissions=True)

	space = frappe.new_doc("Books Space")
	space.title = title
	space.space_slug = slug
	space.entreprise = ent.name
	space.books_company = company.name
	space.status = "Active"
	space.country = ent.get("pays") or None
	space.currency = ent.get("devise") or None
	space.email = resolved_email
	space.chart_of_accounts = (chart_of_accounts or "").strip() or None
	space.bank_name = (bank_name or "").strip() or None
	space.fiscal_year_start = fy_start
	space.fiscal_year_end = fy_end

	seen_users: set[str] = set()
	for row in ent.get("assigned_staff") or []:
		if row.user and row.user not in seen_users:
			space.append(
				"users",
				{
					"user": row.user,
					"access_level": "Firm Accountant",
					"read_only_firm_data": 0,
				},
			)
			seen_users.add(row.user)

	space.insert(ignore_permissions=True)
	return space.as_dict()
