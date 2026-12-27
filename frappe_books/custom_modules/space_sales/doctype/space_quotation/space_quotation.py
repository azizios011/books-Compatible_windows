import frappe
from frappe.model.document import Document

from frappe_books.custom_modules.space_accounting.ledger import compute_invoice_totals


class SpaceQuotation(Document):
	def validate(self):
		compute_invoice_totals(self)

	def on_submit(self):
		self.db_set("status", "Open")

	def on_cancel(self):
		self.db_set("status", "Cancelled")
