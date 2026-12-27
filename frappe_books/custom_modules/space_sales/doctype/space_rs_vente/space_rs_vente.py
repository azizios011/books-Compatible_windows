import math
import os
from urllib.parse import urlparse

import frappe
from frappe.model.document import Document
from frappe.utils import flt, getdate


def _attachment_name(url: str | None) -> str:
	if not url:
		return ""
	return os.path.basename(urlparse(url).path)


class SpaceRSVente(Document):
	def autoname(self):
		if self.mvt:
			self.name = self.mvt
			return
		series_name = self.number_series
		if not series_name and self.space:
			series_name = frappe.db.get_value(
				"Space Number Series",
				{"space": self.space, "target_doctype": "Space RS Vente", "is_default": 1},
				"name",
			) or frappe.db.get_value(
				"Space Number Series",
				{"space": self.space, "target_doctype": "Space RS Vente"},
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
		self.mvt = make_autoname(f"{prefix}-AC-{yr}-.#####")
		self.name = self.mvt

	def validate(self):
		self.file_name = _attachment_name(self.attachment)
		if not self.mvt:
			self.mvt = self.name
		self._autofill_parties()
		self._calculate_totals()

	def _autofill_parties(self):
		if self.customer and not self.payer_name:
			cust = frappe.db.get_value(
				"Space Customer",
				self.customer,
				["customer_name", "tax_id", "address"],
				as_dict=True,
			)
			if cust:
				self.payer_name = cust.get("customer_name")
				self.payer_tax_id = self.payer_tax_id or cust.get("tax_id")
				self.payer_address = self.payer_address or cust.get("address")

		if self.space and not self.beneficiary_name:
			settings = frappe.db.get_value(
				"Space Settings",
				self.space,
				["company_name", "tax_id", "address"],
				as_dict=True,
			)
			if settings:
				self.beneficiary_name = settings.get("company_name")
				self.beneficiary_tax_id = self.beneficiary_tax_id or settings.get("tax_id")
				self.beneficiary_address = self.beneficiary_address or settings.get("address")

	def _calculate_totals(self):
		lines = self.get("lines") or []
		if not lines:
			return
		sum_ht = sum_tva = sum_ttc = sum_tva_rs = sum_rs = sum_servi = 0.0
		for row in lines:
			ht = flt(row.amount_ht, 3)
			tva_due = flt(row.tva_due, 3)
			ttc = flt(row.amount_ttc, 3) or flt(ht + tva_due, 3)
			tva_rs = flt(row.tva_rs, 3)
			rate = flt(row.rs_rate)
			rs_amt = flt(row.rs_amount, 3)
			if not rs_amt and ttc and rate:
				rs_amt = math.floor((ttc * (rate / 100.0)) * 1000.0 + 1e-9) / 1000.0
			served = flt(row.amount_served, 3)
			if not served and ttc:
				served = flt(ttc - rs_amt - tva_rs, 3)

			row.amount_ttc = ttc
			row.rs_amount = flt(rs_amt, 3)
			row.amount_served = served

			sum_ht += ht
			sum_tva += tva_due
			sum_ttc += ttc
			sum_tva_rs += tva_rs
			sum_rs += flt(rs_amt, 3)
			sum_servi += served

		self.total_ht = flt(sum_ht, 3)
		self.total_tva = flt(sum_tva, 3)
		self.total_ttc = flt(sum_ttc, 3)
		self.total_tva_rs = flt(sum_tva_rs, 3)
		self.total_retenue = flt(sum_rs, 3)
		self.total_servi = flt(sum_servi, 3)
