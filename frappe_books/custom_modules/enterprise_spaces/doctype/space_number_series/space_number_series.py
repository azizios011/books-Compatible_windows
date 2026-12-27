from datetime import date

import frappe
from frappe.model.document import Document
from frappe.utils import cint


class SpaceNumberSeries(Document):
	def autoname(self):
		base = (self.series_name or f"{self.company_code}-{self.journal_code}").strip()
		self.name = f"{base} [{self.space}]" if self.space else base

	def before_validate(self):
		self.company_code = (self.company_code or self.space or "ENT").strip().upper()
		self.journal_code = (self.journal_code or "AC").strip().upper()
		self.digits = max(2, min(10, cint(self.digits or 5)))
		self.preview = self.format_number(cint(self.current_value or 0) + 1, date.today().year)

	def validate(self):
		if self.is_default and self.space and self.target_doctype:
			frappe.db.set_value(
				"Space Number Series",
				{
					"space": self.space,
					"target_doctype": self.target_doctype,
					"name": ("!=", self.name or ""),
				},
				"is_default",
				0,
				update_modified=False,
			)

	def format_number(self, seq: int, year: int | None = None) -> str:
		yr = year or date.today().year
		padded = str(seq).zfill(self.digits or 5)
		if self.include_year:
			return f"{self.company_code}-{self.journal_code}-{yr}-{padded}"
		return f"{self.company_code}-{self.journal_code}-{padded}"

	def next_number(self, year: int | None = None) -> str:
		next_seq = cint(self.current_value or 0) + 1
		value = self.format_number(next_seq, year)
		self.current_value = next_seq
		self.preview = self.format_number(next_seq + 1, year)
		self.db_set({"current_value": next_seq, "preview": self.preview}, update_modified=False)
		return value
