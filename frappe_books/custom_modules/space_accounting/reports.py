# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Dashboard & Accounting reports (General Ledger, Trial Balance, Balance Sheet — no P&L)."""

from __future__ import annotations

from collections import defaultdict

import frappe
from frappe.utils import flt, today

from frappe_books.custom_modules.space_accounting.ledger import get_space_precision


def get_space_dashboard_data(space: str) -> dict:
	precision = get_space_precision(space)
	sales = frappe.get_all(
		"Space Sales Invoice",
		filters={"space": space, "docstatus": 1},
		fields=["grand_total", "outstanding_amount"],
	)
	purchases = frappe.get_all(
		"Space Purchase Invoice",
		filters={"space": space, "docstatus": 1},
		fields=["grand_total", "outstanding_amount"],
	)

	paid_sales = sum(flt(r.grand_total) - flt(r.outstanding_amount) for r in sales)
	unpaid_sales = sum(flt(r.outstanding_amount) for r in sales)
	paid_purchases = sum(flt(r.grand_total) - flt(r.outstanding_amount) for r in purchases)
	unpaid_purchases = sum(flt(r.outstanding_amount) for r in purchases)

	recent_sales = frappe.get_all(
		"Space Sales Invoice",
		filters={"space": space},
		fields=["name", "mvt", "customer", "client_name", "posting_date", "grand_total", "outstanding_amount", "status"],
		order_by="modified desc",
		limit_page_length=6,
	)
	recent_purchases = frappe.get_all(
		"Space Purchase Invoice",
		filters={"space": space},
		fields=["name", "supplier", "posting_date", "grand_total", "outstanding_amount", "status"],
		order_by="modified desc",
		limit_page_length=6,
	)
	currency = frappe.db.get_value("Books Space", space, "currency") or "TND"
	return {
		"currency": currency,
		"precision": precision,
		"paid_sales": flt(paid_sales, precision),
		"unpaid_sales": flt(unpaid_sales, precision),
		"paid_purchases": flt(paid_purchases, precision),
		"unpaid_purchases": flt(unpaid_purchases, precision),
		"recent_sales": recent_sales,
		"recent_purchases": recent_purchases,
	}


def get_general_ledger_rows(
	space: str,
	from_date: str | None = None,
	to_date: str | None = None,
	account: str | None = None,
) -> list[dict]:
	filters: dict = {"space": space, "is_cancelled": 0}
	if from_date and to_date:
		filters["posting_date"] = ["between", [from_date, to_date]]
	elif from_date:
		filters["posting_date"] = [">=", from_date]
	elif to_date:
		filters["posting_date"] = ["<=", to_date]
	if account:
		filters["account"] = account

	rows = frappe.get_all(
		"Space GL Entry",
		filters=filters,
		fields=[
			"name",
			"posting_date",
			"account",
			"debit",
			"credit",
			"voucher_type",
			"voucher_no",
			"party_type",
			"party",
		],
		order_by="posting_date asc, creation asc",
		limit_page_length=500,
	)
	precision = get_space_precision(space)
	running = 0.0
	for r in rows:
		running = flt(running + flt(r["debit"]) - flt(r["credit"]), precision)
		r["balance"] = running
	return rows


def get_trial_balance_rows(
	space: str,
	from_date: str | None = None,
	to_date: str | None = None,
) -> list[dict]:
	precision = get_space_precision(space)
	accounts = frappe.get_all(
		"Space Account",
		filters={"space": space, "is_group": 0},
		fields=["name", "account_name", "account_number", "root_type"],
		order_by="account_number asc, account_name asc",
	)
	gl_rows = frappe.get_all(
		"Space GL Entry",
		filters={"space": space, "is_cancelled": 0},
		fields=["account", "posting_date", "debit", "credit"],
		limit_page_length=5000,
	)
	totals: dict[str, dict[str, float]] = defaultdict(
		lambda: {"opening": 0.0, "debit": 0.0, "credit": 0.0}
	)
	for g in gl_rows:
		pdate = str(g["posting_date"])
		if from_date and pdate < from_date:
			totals[g["account"]]["opening"] += flt(g["debit"]) - flt(g["credit"])
		elif (not from_date or pdate >= from_date) and (not to_date or pdate <= to_date):
			totals[g["account"]]["debit"] += flt(g["debit"])
			totals[g["account"]]["credit"] += flt(g["credit"])

	result = []
	for acc in accounts:
		t = totals.get(acc["name"])
		if not t:
			continue
		opening = flt(t["opening"], precision)
		dr = flt(t["debit"], precision)
		cr = flt(t["credit"], precision)
		closing = flt(opening + dr - cr, precision)
		result.append(
			{
				"account": acc["name"],
				"account_name": acc["account_name"],
				"account_number": acc["account_number"],
				"root_type": acc["root_type"],
				"opening_debit": opening if opening > 0 else 0.0,
				"opening_credit": -opening if opening < 0 else 0.0,
				"debit": dr,
				"credit": cr,
				"closing_debit": closing if closing > 0 else 0.0,
				"closing_credit": -closing if closing < 0 else 0.0,
			}
		)
	return result


def get_balance_sheet_data(space: str, to_date: str | None = None) -> dict:
	precision = get_space_precision(space)
	to_date = to_date or today()
	accounts = frappe.get_all(
		"Space Account",
		filters={"space": space, "is_group": 0, "root_type": ["in", ["Asset", "Liability", "Equity"]]},
		fields=["name", "account_name", "account_number", "root_type"],
		order_by="root_type asc, account_number asc, account_name asc",
	)
	gl_rows = frappe.get_all(
		"Space GL Entry",
		filters={"space": space, "is_cancelled": 0, "posting_date": ["<=", to_date]},
		fields=["account", "debit", "credit"],
		limit_page_length=5000,
	)
	net_by_account: dict[str, float] = defaultdict(float)
	for g in gl_rows:
		net_by_account[g["account"]] += flt(g["debit"]) - flt(g["credit"])

	sections = {"Asset": [], "Liability": [], "Equity": []}
	section_totals = {"Asset": 0.0, "Liability": 0.0, "Equity": 0.0}
	for acc in accounts:
		raw = net_by_account.get(acc["name"], 0.0)
		if abs(raw) < 0.001:
			continue
		bal = flt(raw if acc["root_type"] == "Asset" else -raw, precision)
		sections[acc["root_type"]].append(
			{
				"account": acc["name"],
				"account_name": acc["account_name"],
				"account_number": acc["account_number"],
				"balance": bal,
			}
		)
		section_totals[acc["root_type"]] = flt(section_totals[acc["root_type"]] + bal, precision)

	return {
		"to_date": to_date,
		"sections": sections,
		"totals": section_totals,
	}
