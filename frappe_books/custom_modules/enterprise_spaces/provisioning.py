# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Provision an isolated Books Space using custom_modules DocTypes (Space Account, Space Settings, etc.)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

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


def _infer_fiscal_year(entreprise_doc) -> tuple[date | None, date | None]:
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


def _resolve_email(explicit_email: str | None, slug: str) -> str:
	email = (explicit_email or "").strip()
	if email:
		return email
	user_email = frappe.db.get_value("User", frappe.session.user, "email") or ""
	if "@" in user_email:
		return user_email
	if "@" in frappe.session.user:
		return frappe.session.user
	return f"{slug}@enterprise.local"


def _load_standard_chart_nodes() -> list[dict]:
	"""Load standard COA tree from frappe_books/data/charts/standardCOA.json."""
	from frappe_books.coa import CHART_DIRECTORY

	path = CHART_DIRECTORY / "standardCOA.json"
	tree = json.loads(path.read_text(encoding="utf-8"))
	meta_keys = {"accountType", "accountNumber", "rootType", "isGroup"}
	nodes: list[dict] = []

	def walk(subtree: dict, parent: str | None, root_type: str | None, acc_type: str | None):
		for label, val in subtree.items():
			if label in meta_keys or not isinstance(val, dict):
				continue
			rt = val.get("rootType") if parent is None else root_type
			at = val.get("accountType") or acc_type
			has_children = any(k not in meta_keys and isinstance(v, dict) for k, v in val.items())
			is_group = 1 if (has_children or val.get("isGroup")) else 0
			clean_label = label.strip()
			num = str(val.get("accountNumber") or "").strip()
			nodes.append(
				{
					"key": clean_label,
					"account_name": clean_label,
					"account_number": num,
					"parent_key": parent,
					"root_type": rt,
					"account_type": at if at in (
						"Bank", "Cash", "Receivable", "Payable", "Income Account",
						"Expense Account", "Tax", "Equity", "Fixed Asset", "Temporary"
					) else "",
					"is_group": is_group,
				}
			)
			walk(val, clean_label, rt, at)

	walk(tree, None, None, None)
	return nodes


def _create_space_account(
	space_slug: str,
	account_name: str,
	parent_name: str | None,
	root_type: str,
	account_type: str = "",
	is_group: int = 0,
	account_number: str = "",
) -> str:
	base = account_name.strip()
	if account_number and account_number not in base:
		base = f"{account_number} - {base}"
	expected_name = f"{base} [{space_slug}]"
	if frappe.db.exists("Space Account", expected_name):
		return expected_name

	doc = frappe.get_doc(
		{
			"doctype": "Space Account",
			"space": space_slug,
			"account_name": account_name.strip(),
			"account_number": account_number,
			"parent_space_account": parent_name,
			"root_type": root_type,
			"account_type": account_type,
			"is_group": is_group,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def seed_space_defaults(space_slug: str) -> None:
	"""Idempotently seed Space Account COA, Space Settings, Modes of Payment, and Tax Templates."""
	space = frappe.get_doc("Books Space", space_slug)
	from frappe_books.custom_modules.enterprise_spaces.rs_vente_service import ensure_rs_vente_print_format_and_series
	from frappe_books.custom_modules.enterprise_spaces.facture_vente_service import ensure_facture_vente_print_format_and_series

	ensure_rs_vente_print_format_and_series(space_slug)
	from frappe_books.custom_modules.enterprise_spaces.releve_vente_service import ensure_releve_vente_print_format_and_series

	ensure_facture_vente_print_format_and_series(space_slug)
	from frappe_books.custom_modules.enterprise_spaces.achat_service import ensure_achat_defaults

	ensure_releve_vente_print_format_and_series(space_slug)
	ensure_achat_defaults(space_slug)
	if frappe.db.exists("Space Settings", space_slug):
		return

	# 1. Seed COA into Space Account
	created_by_key: dict[str, str] = {}
	for node in _load_standard_chart_nodes():
		parent_doc_name = created_by_key.get(node["parent_key"]) if node["parent_key"] else None
		doc_name = _create_space_account(
			space_slug=space_slug,
			account_name=node["account_name"],
			parent_name=parent_doc_name,
			root_type=node["root_type"],
			account_type=node["account_type"],
			is_group=node["is_group"],
			account_number=node["account_number"],
		)
		created_by_key[node["key"]] = doc_name

	def pick_account(preferred: tuple[str, ...], account_type: str | None = None, root_type: str | None = None) -> str | None:
		for key in preferred:
			if key in created_by_key:
				return created_by_key[key]
		filters: dict = {"space": space_slug, "is_group": 0}
		if account_type:
			filters["account_type"] = account_type
		if root_type:
			filters["root_type"] = root_type
		return frappe.db.get_value("Space Account", filters, "name")

	receivable = pick_account(("Debtors",), "Receivable", "Asset")
	payable = pick_account(("Creditors",), "Payable", "Liability")
	income = pick_account(("Sales",), "Income Account", "Income") or pick_account((), None, "Income")
	expense = pick_account(("Cost of Goods Sold", "Administrative Expenses"), None, "Expense")
	cash = pick_account(("Cash",), "Cash", "Asset")

	# Ensure a Bank account exists
	bank = pick_account(("Main Bank", "Bank"), "Bank", "Asset")
	if not bank:
		bank_group = frappe.db.get_value(
			"Space Account", {"space": space_slug, "is_group": 1, "account_type": "Bank"}, "name"
		)
		if not bank_group:
			asset_root = frappe.db.get_value(
				"Space Account", {"space": space_slug, "is_group": 1, "root_type": "Asset", "parent_space_account": ("is", "not set")}, "name"
			)
			bank_group = _create_space_account(space_slug, "Bank Accounts", asset_root, "Asset", "Bank", 1)
		bank = _create_space_account(space_slug, "Main Bank", bank_group, "Asset", "Bank", 0)

	# Ensure a TVA Tax account exists
	tax_account = pick_account(("TVA", "Duties and Taxes"), "Tax", "Liability")
	if not tax_account:
		liab_root = frappe.db.get_value(
			"Space Account", {"space": space_slug, "is_group": 1, "root_type": "Liability", "parent_space_account": ("is", "not set")}, "name"
		)
		tax_account = _create_space_account(space_slug, "TVA Collectée / Déductible", liab_root, "Liability", "Tax", 0)

	# 2. Seed Space Settings
	tax_id = None
	address = None
	if space.entreprise and frappe.db.exists("Entreprise", space.entreprise):
		ent = frappe.db.get_value(
			"Entreprise",
			space.entreprise,
			["matricule_fiscal", "numero", "rue", "code_postal", "ville"],
			as_dict=True,
		)
		if ent:
			tax_id = ent.get("matricule_fiscal")
			parts = [p for p in (ent.get("numero"), ent.get("rue"), ent.get("code_postal"), ent.get("ville")) if p]
			address = ", ".join(parts) if parts else None

	settings = frappe.get_doc(
		{
			"doctype": "Space Settings",
			"space": space_slug,
			"company_name": space.title,
			"email": space.email,
			"country": space.country,
			"currency": space.currency or "TND",
			"fiscal_year_start": space.fiscal_year_start,
			"fiscal_year_end": space.fiscal_year_end,
			"logo": space.logo,
			"default_receivable_account": receivable,
			"default_payable_account": payable,
			"default_income_account": income,
			"default_expense_account": expense,
			"default_cash_account": cash,
			"default_bank_account": bank,
			"tax_id": tax_id,
			"address": address,
		}
	)
	settings.insert(ignore_permissions=True)

	# 3. Seed Space Mode of Payment
	for mode_name, ptype, acc in (
		("Cash", "Cash", cash),
		("Bank", "Bank", bank),
		("Cheque", "Bank", bank),
	):
		if not frappe.db.exists("Space Mode of Payment", f"{mode_name} [{space_slug}]"):
			frappe.get_doc(
				{
					"doctype": "Space Mode of Payment",
					"space": space_slug,
					"mode_name": mode_name,
					"payment_type": ptype,
					"default_account": acc,
					"enabled": 1,
				}
			).insert(ignore_permissions=True)

	# 4. Seed Tunisian Tax Templates
	if tax_account:
		for title, rate in (("TVA 19%", 19), ("TVA 13%", 13), ("TVA 7%", 7), ("Exonéré 0%", 0)):
			if not frappe.db.exists("Space Tax Template", f"{title} [{space_slug}]"):
				frappe.get_doc(
					{
						"doctype": "Space Tax Template",
						"space": space_slug,
						"title": title,
						"tax_scope": "Both",
						"taxes": [{"account_head": tax_account, "description": title, "rate": rate}],
					}
				).insert(ignore_permissions=True)


def create_space_from_entreprise(
	entreprise: str,
	chart_of_accounts: str | None = None,
	bank_name: str | None = None,
	email: str | None = None,
	space_slug: str | None = None,
) -> dict:
	"""Create an isolated Books Space from an ERPNext Entreprise and seed its custom_modules data."""
	if not frappe.db.exists("Entreprise", entreprise):
		frappe.throw(_("Entreprise {0} was not found.").format(entreprise), frappe.DoesNotExistError)

	existing = frappe.db.get_value("Books Space", {"entreprise": entreprise}, "name")
	if existing:
		frappe.throw(_("Entreprise {0} already has a Books Space ({1}).").format(entreprise, existing))

	ent = frappe.get_doc("Entreprise", entreprise)
	title = (ent.get("raison_sociale") or ent.name).strip()
	slug = _unique_slug(space_slug or ent.get("code") or ent.name)
	resolved_email = _resolve_email(email, slug)
	fy_start, fy_end = _infer_fiscal_year(ent)

	space = frappe.new_doc("Books Space")
	space.title = title
	space.space_slug = slug
	space.entreprise = ent.name
	space.status = "Active"
	space.country = ent.get("pays") or "Tunisia"
	space.currency = ent.get("devise") or "TND"
	space.email = resolved_email
	space.chart_of_accounts = (chart_of_accounts or "").strip() or "Standard Chart of Accounts"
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
	seed_space_defaults(space.space_slug)
	return space.as_dict()
