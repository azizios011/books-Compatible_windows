import os
from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from frappe_books.custom_modules.space_accounting.ledger import (
	cancel_gl_entries,
	post_gl_entries,
)


def _attachment_name(url: str | None) -> str:
	if not url:
		return ""
	return os.path.basename(urlparse(url).path)


class SpaceSalesInvoice(Document):
	def autoname(self):
		if self.mvt:
			self.name = self.mvt
			return
		series_name = self.number_series
		if not series_name and self.space:
			series_name = frappe.db.get_value(
				"Space Number Series",
				{"space": self.space, "target_doctype": "Space Sales Invoice", "is_default": 1},
				"name",
			) or frappe.db.get_value(
				"Space Number Series",
				{"space": self.space, "target_doctype": "Space Sales Invoice"},
				"name",
			)
		if series_name and frappe.db.exists("Space Number Series", series_name):
			series_doc = frappe.get_doc("Space Number Series", series_name)
			year = getdate(self.posting_date).year if self.posting_date else None
			if self.fiscal_year and str(self.fiscal_year).isdigit():
				year = int(self.fiscal_year)
			self.mvt = series_doc.next_number(year=year)
			self.number_series = series_name
			self.name = self.mvt
			return
		from frappe.model.naming import make_autoname

		yr = getdate(self.posting_date).year if self.posting_date else 2026
		prefix = (self.space or "ENT").upper()
		self.mvt = make_autoname(f"{prefix}-VT-{yr}-.#####")
		self.name = self.mvt

	def validate(self):
		self.file_name = _attachment_name(self.attachment)
		if not self.mvt:
			self.mvt = self.name
		settings = frappe.db.get_value(
			"Space Settings",
			self.space,
			[
				"company_name",
				"tax_id",
				"email",
				"default_receivable_account",
				"default_income_account",
			],
			as_dict=True,
		) or {}

		if not self.enterprise_name:
			self.enterprise_name = settings.get("company_name")
			self.enterprise_mf = self.enterprise_mf or settings.get("tax_id")
			self.enterprise_email = self.enterprise_email or settings.get("email")

		if self.customer and not self.client_name:
			cust = frappe.db.get_value(
				"Space Customer",
				self.customer,
				["customer_name", "tax_id", "address", "receivable_account"],
				as_dict=True,
			)
			if cust:
				self.client_name = cust.get("customer_name")
				self.client_mf = self.client_mf or cust.get("tax_id")
				self.client_address = self.client_address or cust.get("address")
				if not self.debit_to:
					self.debit_to = cust.get("receivable_account")

		if not self.debit_to:
			self.debit_to = settings.get("default_receivable_account")

		self._calculate_totals(default_income=settings.get("default_income_account"))

	def _calculate_totals(self, default_income: str | None = None):
		items = self.get("items") or []
		timbre = flt(self.timbre_fiscal, 3)

		if items:
			brut = remise = net_ht = tva = 0.0
			by_rate: dict[float, dict[str, float]] = {}

			for row in items:
				if row.get("item"):
					item_meta = frappe.db.get_value(
						"Space Item",
						row.item,
						["item_code", "item_name", "uom", "standard_rate", "income_account"],
						as_dict=True,
					)
					if item_meta:
						row.ref = row.ref or item_meta.item_code
						row.designation = row.designation or item_meta.item_name
						row.unit = row.unit or item_meta.uom
						if not flt(row.pu_brut):
							row.pu_brut = flt(item_meta.standard_rate, 3)
						if not row.income_account:
							row.income_account = item_meta.income_account or default_income
				elif not row.income_account and default_income:
					row.income_account = default_income

				qty = flt(row.qty)
				pu_brut = flt(row.pu_brut, 3)
				rem_pct = flt(row.rem_pct)
				tva_pct = flt(row.tva_pct)

				row_brut = qty * pu_brut
				row_rem = row_brut * (rem_pct / 100.0)
				row_net = row_brut - row_rem
				row_tva = row_net * (tva_pct / 100.0)
				row_ttc = row_net + row_tva

				row.net_ht = flt(row_net, 3)
				row.total_ttc = flt(row_ttc, 3)

				brut += row_brut
				remise += row_rem
				net_ht += row_net
				tva += row_tva

				rate_key = flt(tva_pct, 2)
				bucket = by_rate.setdefault(rate_key, {"base": 0.0, "tax": 0.0})
				bucket["base"] += row_net
				bucket["tax"] += row_tva

			self.total_brut_ht = flt(brut, 3)
			self.total_remise = flt(remise, 3)
			self.total_net_ht = flt(net_ht, 3)
			self.total_tva_base = flt(net_ht, 3)
			self.total_tva = flt(tva, 3)
			self.total_ttc = flt(net_ht + tva + timbre, 3)

			self.set("taxes", [])
			for rate_key in sorted(by_rate.keys()):
				bucket = by_rate[rate_key]
				self.append(
					"taxes",
					{
						"charge_type": "TVA",
						"rate": rate_key,
						"base_amount": flt(bucket["base"], 3),
						"tax_amount": flt(bucket["tax"], 3),
					},
				)

		self.net_total = flt(self.total_net_ht, 3)
		self.total_taxes = flt(flt(self.total_tva, 3) + timbre, 3)
		self.grand_total = flt(self.total_ttc, 3)
		if self.docstatus == 0:
			self.outstanding_amount = self.grand_total

	def on_submit(self):
		if not self.debit_to:
			frappe.throw(_("Receivable Account is required before submitting."))
		default_income = frappe.db.get_value(
			"Space Settings", self.space, "default_income_account"
		)
		tax_acc = frappe.db.get_value(
			"Space Account",
			{"space": self.space, "account_type": "Tax", "is_group": 0},
			"name",
		) or default_income

		entries = [
			{
				"account": self.debit_to,
				"debit": flt(self.grand_total, 3),
				"credit": 0,
				"party_type": "Space Customer",
				"party": self.customer or self.client_name,
			}
		]
		for row in self.items or []:
			acc = row.income_account or default_income
			if not acc:
				frappe.throw(_("Income Account is required on item row {0}.").format(row.idx))
			entries.append({"account": acc, "debit": 0, "credit": flt(row.net_ht, 3)})

		extra_taxes = flt(self.total_tva, 3) + flt(self.timbre_fiscal, 3)
		if extra_taxes > 0 and tax_acc:
			entries.append({"account": tax_acc, "debit": 0, "credit": extra_taxes})

		post_gl_entries(self.space, str(self.posting_date), self.doctype, self.name, entries)
		self.db_set({"status": "Unpaid", "outstanding_amount": flt(self.grand_total, 3)})

	def on_cancel(self):
		cancel_gl_entries(self.space, self.doctype, self.name)
		self.db_set({"status": "Cancelled", "outstanding_amount": 0})
