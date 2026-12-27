# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Shared calculation, GL posting, and invoice settlement helpers for Space modules."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import flt


def get_space_precision(space: str) -> int:
	currency = frappe.db.get_value("Books Space", space, "currency")
	if currency == "TND":
		return 3
	return 2


def compute_invoice_totals(doc, item_account_field: str | None = None, default_account: str | None = None) -> None:
	precision = get_space_precision(doc.space)
	net_total = 0.0
	for row in doc.items or []:
		if row.item and (not row.item_name or not flt(row.rate)):
			item_meta = frappe.db.get_value(
				"Space Item",
				row.item,
				["item_name", "standard_rate", "income_account", "expense_account"],
				as_dict=True,
			)
			if item_meta:
				if not row.item_name:
					row.item_name = item_meta.item_name
				if not flt(row.rate):
					row.rate = flt(item_meta.standard_rate)
				if item_account_field and not row.get(item_account_field):
					row.set(item_account_field, item_meta.get(item_account_field) or default_account)
		elif item_account_field and not row.get(item_account_field) and default_account:
			row.set(item_account_field, default_account)

		row.amount = flt(flt(row.qty) * flt(row.rate), precision)
		net_total += row.amount

	doc.net_total = flt(net_total, precision)

	total_taxes = 0.0
	if doc.get("tax_template"):
		tax_rows = frappe.get_all(
			"Space Tax Template Row",
			filters={"parent": doc.tax_template, "parenttype": "Space Tax Template"},
			fields=["rate"],
		)
		for trow in tax_rows:
			total_taxes += flt(doc.net_total * flt(trow.rate) / 100.0, precision)

	doc.total_taxes = flt(total_taxes, precision)
	doc.grand_total = flt(doc.net_total + doc.total_taxes, precision)
	if hasattr(doc, "outstanding_amount") and doc.docstatus == 0:
		doc.outstanding_amount = doc.grand_total


def get_tax_breakdown(doc, precision: int) -> list[tuple[str, float]]:
	if not doc.get("tax_template"):
		return []
	tax_rows = frappe.get_all(
		"Space Tax Template Row",
		filters={"parent": doc.tax_template, "parenttype": "Space Tax Template"},
		fields=["account_head", "rate"],
	)
	out = []
	for trow in tax_rows:
		amt = flt(flt(doc.net_total) * flt(trow.rate) / 100.0, precision)
		if amt and trow.account_head:
			out.append((trow.account_head, amt))
	return out


def post_gl_entries(
	space: str,
	posting_date: str,
	voucher_type: str,
	voucher_no: str,
	entries: list[dict],
) -> None:
	precision = get_space_precision(space)
	cleaned = []
	total_dr = 0.0
	total_cr = 0.0
	for row in entries:
		dr = flt(row.get("debit"), precision)
		cr = flt(row.get("credit"), precision)
		if dr == 0 and cr == 0:
			continue
		if not row.get("account"):
			frappe.throw(_("Account is missing for GL posting on {0}.").format(voucher_no))
		total_dr += dr
		total_cr += cr
		cleaned.append(
			{
				"doctype": "Space GL Entry",
				"space": space,
				"posting_date": posting_date,
				"account": row["account"],
				"debit": dr,
				"credit": cr,
				"voucher_type": voucher_type,
				"voucher_no": voucher_no,
				"party_type": row.get("party_type"),
				"party": row.get("party"),
				"is_cancelled": 0,
			}
		)

	if not cleaned:
		return
	diff = flt(total_dr - total_cr, precision)
	if abs(diff) > 0.01:
		frappe.throw(
			_("GL Entry is unbalanced for {0} (Debit {1} vs Credit {2}).").format(
				voucher_no, total_dr, total_cr
			)
		)
	if diff != 0:
		# Absorb tiny rounding remainder on the last entry.
		if cleaned[-1]["credit"] > 0:
			cleaned[-1]["credit"] = flt(cleaned[-1]["credit"] + diff, precision)
		else:
			cleaned[-1]["debit"] = flt(cleaned[-1]["debit"] - diff, precision)

	for row in cleaned:
		frappe.get_doc(row).insert(ignore_permissions=True)


def cancel_gl_entries(space: str, voucher_type: str, voucher_no: str) -> None:
	frappe.db.set_value(
		"Space GL Entry",
		{"space": space, "voucher_type": voucher_type, "voucher_no": voucher_no, "is_cancelled": 0},
		"is_cancelled",
		1,
		update_modified=False,
	)


def update_invoice_outstanding(doctype: str, invoice_name: str, delta: float) -> None:
	if not invoice_name or not frappe.db.exists(doctype, invoice_name):
		return
	inv = frappe.get_doc(doctype, invoice_name)
	if inv.docstatus != 1:
		return
	precision = get_space_precision(inv.space)
	new_outstanding = max(0.0, min(flt(inv.grand_total, precision), flt(inv.outstanding_amount + delta, precision)))
	if new_outstanding <= 0.001:
		new_outstanding = 0.0
		status = "Paid"
	elif new_outstanding < flt(inv.grand_total, precision):
		status = "Partly Paid"
	else:
		status = "Unpaid"
	frappe.db.set_value(
		doctype,
		invoice_name,
		{"outstanding_amount": new_outstanding, "status": status},
		update_modified=True,
	)
