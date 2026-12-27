import os
from urllib.parse import urlparse

import frappe
from frappe.model.document import Document
from frappe.utils import flt, getdate


def _attachment_name(url: str | None) -> str:
	if not url:
		return ""
	return os.path.basename(urlparse(url).path)


class SpaceReleveVente(Document):
	def autoname(self):
		if self.mvt:
			self.name = self.mvt
			return
		series_name = self.number_series
		if not series_name and self.space:
			series_name = frappe.db.get_value(
				"Space Number Series",
				{"space": self.space, "target_doctype": "Space Releve Vente", "is_default": 1},
				"name",
			) or frappe.db.get_value(
				"Space Number Series",
				{"space": self.space, "target_doctype": "Space Releve Vente"},
				"name",
			)
		if series_name and frappe.db.exists("Space Number Series", series_name):
			series_doc = frappe.get_doc("Space Number Series", series_name)
			year = getdate(self.posting_date).year if self.posting_date else None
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
		rows = self.get("details") or []
		if rows:
			self.row_count = len(rows)
			sum_ht = sum_tva = sum_ttc = 0.0
			for r in rows:
				ht = flt(r.ht, 3)
				rem = flt(r.remise, 3)
				net_ht = flt(r.tot_net_ht, 3) or flt(ht - rem, 3)
				tva = flt(r.montant_tva, 3) or flt(net_ht * (flt(r.tva_percent) / 100.0), 3)
				ttc = flt(r.ttc, 3) or flt(net_ht + tva, 3)
				r.tot_net_ht = net_ht
				r.montant_tva = tva
				r.ttc = ttc
				sum_ht += net_ht
				sum_tva += tva
				sum_ttc += ttc
			self.total_ht = flt(sum_ht, 3)
			self.total_tva = flt(sum_tva, 3)
			self.total_ttc = flt(sum_ttc, 3)
