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


class SpacePurchasePayment(Document):
	def validate(self):
		if flt(self.amount) <= 0:
			frappe.throw(_("Payment amount must be greater than zero."))
		if not self.paid_from and self.mode_of_payment:
			self.paid_from = frappe.db.get_value(
				"Space Mode of Payment", self.mode_of_payment, "default_account"
			)

	def on_submit(self):
		if not self.paid_from:
			frappe.throw(_("Paid From Account is required before submitting."))
		settings = frappe.db.get_value(
			"Space Settings", self.space, "default_payable_account"
		)
		payable = (
			frappe.db.get_value("Space Supplier", self.supplier, "payable_account")
			or settings
		)
		if not payable:
			frappe.throw(_("Default Payable Account is missing in Space Settings."))

		precision = get_space_precision(self.space)
		amt = flt(self.amount, precision)
		post_gl_entries(
			self.space,
			str(self.posting_date),
			self.doctype,
			self.name,
			[
				{
					"account": payable,
					"debit": amt,
					"credit": 0,
					"party_type": "Space Supplier",
					"party": self.supplier,
				},
				{"account": self.paid_from, "debit": 0, "credit": amt},
			],
		)
		if self.purchase_invoice:
			update_invoice_outstanding("Space Purchase Invoice", self.purchase_invoice, -amt)
		self.db_set("status", "Submitted")

	def on_cancel(self):
		cancel_gl_entries(self.space, self.doctype, self.name)
		if self.purchase_invoice:
			update_invoice_outstanding("Space Purchase Invoice", self.purchase_invoice, flt(self.amount))
		self.db_set("status", "Cancelled")
