import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from frappe_books.custom_modules.space_accounting.ledger import (
	cancel_gl_entries,
	get_space_precision,
	post_gl_entries,
	update_invoice_outstanding,
)


class SpaceSalesPayment(Document):
	def validate(self):
		if flt(self.amount) <= 0:
			frappe.throw(_("Payment amount must be greater than zero."))
		if not self.paid_to and self.mode_of_payment:
			self.paid_to = frappe.db.get_value(
				"Space Mode of Payment", self.mode_of_payment, "default_account"
			)

	def on_submit(self):
		if not self.paid_to:
			frappe.throw(_("Deposit Account is required before submitting."))
		settings = frappe.db.get_value(
			"Space Settings", self.space, "default_receivable_account"
		)
		receivable = (
			frappe.db.get_value("Space Customer", self.customer, "receivable_account")
			or settings
		)
		if not receivable:
			frappe.throw(_("Default Receivable Account is missing in Space Settings."))

		precision = get_space_precision(self.space)
		amt = flt(self.amount, precision)
		post_gl_entries(
			self.space,
			str(self.posting_date),
			self.doctype,
			self.name,
			[
				{"account": self.paid_to, "debit": amt, "credit": 0},
				{
					"account": receivable,
					"debit": 0,
					"credit": amt,
					"party_type": "Space Customer",
					"party": self.customer,
				},
			],
		)
		if self.sales_invoice:
			update_invoice_outstanding("Space Sales Invoice", self.sales_invoice, -amt)
		self.db_set("status", "Submitted")

	def on_cancel(self):
		cancel_gl_entries(self.space, self.doctype, self.name)
		if self.sales_invoice:
			update_invoice_outstanding("Space Sales Invoice", self.sales_invoice, flt(self.amount))
		self.db_set("status", "Cancelled")
