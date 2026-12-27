# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Provision an isolated Books Space + Books Company + COA + Warehouse from an ERPNext Entreprise."""

from __future__ import annotations

import re
from datetime import date

import frappe
from frappe import _
from frappe.utils import add_days, add_years

from frappe_books.coa import (
	DISCOUNT_ACCOUNT,
	STANDARD_CHART,
	bank_account_parent,
	chart_default_names,
	find_default_account,
	load_chart,
)
from frappe_books.custom_modules.enterprise_spaces.doctype.books_space.books_space import slugify_space
from frappe_books.setup_service import DEFAULT_ACCOUNTS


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
	base = cleaned[:5] or "ENT"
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
	max_day = 28 if mois == 2 else 30 if mois in (4, 6, 9, 11) else 31
	try:
		end_this_year = date(today.year, mois, min(jour, max_day))
	except ValueError:
		end_this_year = date(today.year, 12, 31)
	end_date = add_years(end_this_year, 1) if today > end_this_year else end_this_year
	start_date = add_days(add_years(end_date, -1), 1)
	return start_date, end_date


def _resolve_email(explicit_email: str | None, slug: str = "space") -> str:
	email = (explicit_email or "").strip()
	if email:
		return email
	user_email = frappe.db.get_value("User", frappe.session.user, "email") or ""
	if "@" in user_email:
		return user_email
	if "@" in frappe.session.user:
		return frappe.session.user
	return f"{slug}@enterprise.local"


def _scoped_name(label: str, abbr: str) -> str:
	suffix = f" - {abbr}"
	return label if label.endswith(suffix) else f"{label}{suffix}"


def _ensure_scoped_account(
	company_name: str,
	abbr: str,
	label: str,
	parent_label: str | None,
	root_type: str,
	account_type: str | None,
	is_group: bool,
) -> str:
	name = _scoped_name(label, abbr)
	if frappe.db.exists("Books Account", name):
		return name
	parent_name = _scoped_name(parent_label, abbr) if parent_label else None
	doc = frappe.get_doc(
		{
			"doctype": "Books Account",
			"account_name": label,
			"company": company_name,
			"parent_account": parent_name,
			"root_type": root_type,
			"account_type": account_type,
			"is_group": is_group,
		}
	)
	doc.__books_explicit_name = True
	doc.name = name
	doc.insert(ignore_permissions=True)
	return doc.name


def _seed_company_coa_and_defaults(
	company,
	chart_name: str,
	country: str | None,
	bank_name: str | None,
) -> dict[str, str]:
	"""Seed an isolated Chart of Accounts, Warehouse, and Mode of Payment mappings for `company`."""
	abbr = company.abbr
	chart = load_chart(chart_name)

	for account in chart:
		_ensure_scoped_account(
			company.name,
			abbr,
			account.name,
			account.parent,
			account.root_type,
			account.account_type,
			account.is_group,
		)

	# Default accounts for company
	names = chart_default_names(chart_name)
	defaults: dict[str, str] = {}
	for key, default in DEFAULT_ACCOUNTS.items():
		found = find_default_account(chart, default, names.get(key))
		if found:
			defaults[key] = _scoped_name(found, abbr)
			continue
		groups = [
			acc.name
			for acc in chart
			if default.account_type
			and acc.is_group
			and (acc.account_type, acc.root_type) == (default.account_type, default.root_type)
		]
		if groups:
			parent_label = groups[0]
		else:
			roots = [acc.name for acc in chart if acc.parent is None and acc.root_type == default.root_type]
			parent_label = roots[0] if roots else None
		defaults[key] = _ensure_scoped_account(
			company.name,
			abbr,
			default.name,
			parent_label,
			default.root_type,
			default.account_type,
			False,
		)

	# Discount account
	income_root = next((a.name for a in chart if a.parent is None and a.root_type == "Income"), None)
	indirect_income = next((a.name for a in chart if a.name == "Indirect Income" and a.is_group), None)
	discount_account = _ensure_scoped_account(
		company.name,
		abbr,
		DISCOUNT_ACCOUNT,
		indirect_income or income_root,
		"Income",
		"Income Account",
		False,
	)

	# Bank account
	bank_account = None
	if bank_name:
		bank_groups = [a.name for a in chart if a.is_group and a.account_type == "Bank"]
		if bank_groups:
			bank_parent_label = bank_groups[0]
		else:
			asset_root = next((a.name for a in chart if a.parent is None and a.root_type == "Asset"), None)
			_ensure_scoped_account(company.name, abbr, "Bank Accounts", asset_root, "Asset", "Bank", True)
			bank_parent_label = "Bank Accounts"
		bank_account = _ensure_scoped_account(
			company.name,
			abbr,
			bank_name,
			bank_parent_label,
			"Asset",
			"Bank",
			False,
		)

	# Default Warehouse
	warehouse_name = _scoped_name("Stores", abbr)
	if not frappe.db.exists("Books Warehouse", warehouse_name):
		wh = frappe.get_doc(
			{
				"doctype": "Books Warehouse",
				"warehouse_name": "Stores",
				"company": company.name,
			}
		)
		wh.__books_explicit_name = True
		wh.name = warehouse_name
		wh.insert(ignore_permissions=True)

	# Save defaults on Books Company
	company.update(
		{
			"default_receivable_account": defaults["receivable"],
			"default_payable_account": defaults["payable"],
			"default_income_account": defaults["income"],
			"write_off_account": defaults["write_off"],
			"round_off_account": defaults["round_off"],
			"exchange_gain_loss_account": defaults["exchange_gain_loss"],
			"default_discount_account": discount_account,
			"default_warehouse": warehouse_name,
			"default_inventory_account": defaults["stock_in_hand"],
			"stock_received_but_not_billed": defaults["stock_received_but_not_billed"],
			"default_expense_account": defaults["cost_of_goods_sold"],
			"stock_adjustment_account": defaults["stock_adjustment"],
		}
	)
	company.save(ignore_permissions=True)

	# Mode of Payment company account mappings
	for mode, account in (("Cash", defaults["cash"]), ("Bank", bank_account)):
		if not account or not frappe.db.exists("Books Mode of Payment", mode):
			continue
		mop = frappe.get_doc("Books Mode of Payment", mode)
		if not mop.get("accounts", {"company": company.name}):
			mop.append("accounts", {"company": company.name, "default_account": account})
			mop.save(ignore_permissions=True)

	return {"warehouse": warehouse_name, "bank_account": bank_account or ""}


def create_space_from_entreprise(
	entreprise: str,
	chart_of_accounts: str | None = None,
	bank_name: str | None = None,
	email: str | None = None,
	space_slug: str | None = None,
) -> dict:
	"""Create an isolated Books Space and Books Company for an ERPNext Entreprise."""
	if not frappe.db.exists("Entreprise", entreprise):
		frappe.throw(_("Entreprise {0} was not found.").format(entreprise), frappe.DoesNotExistError)

	existing = frappe.db.get_value("Books Space", {"entreprise": entreprise}, "name")
	if existing:
		frappe.throw(
			_("Entreprise {0} already has a Books Space ({1}).").format(entreprise, existing)
		)

	ent = frappe.get_doc("Entreprise", entreprise)
	title = (ent.get("raison_sociale") or ent.name).strip()
	slug = _unique_slug(space_slug or ent.get("code") or ent.name)
	resolved_email = _resolve_email(email, slug)
	company_name = _unique_company_name(title)
	abbr = _unique_abbr(ent.get("code") or title)
	fy_start, fy_end = _infer_fiscal_year(ent)
	chart_name = (chart_of_accounts or "").strip() or STANDARD_CHART
	resolved_bank = (bank_name or "").strip() or None

	company = frappe.new_doc("Books Company")
	company.flags.allow_multi_company = True
	company.company_name = company_name
	company.abbr = abbr
	company.email = resolved_email
	company.insert(ignore_permissions=True)

	_seed_company_coa_and_defaults(company, chart_name, ent.get("pays"), resolved_bank)

	space = frappe.new_doc("Books Space")
	space.title = title
	space.space_slug = slug
	space.entreprise = ent.name
	space.books_company = company.name
	space.status = "Active"
	space.country = ent.get("pays") or None
	space.currency = ent.get("devise") or None
	space.email = resolved_email
	space.chart_of_accounts = chart_name
	space.bank_name = resolved_bank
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
