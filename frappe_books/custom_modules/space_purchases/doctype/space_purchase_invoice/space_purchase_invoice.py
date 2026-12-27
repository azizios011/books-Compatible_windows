import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from frappe_books.custom_modules.space_accounting.ledger import (
	cancel_gl_entries,
	compute_invoice_totals,
	get_space_precision,
	get_tax_breakdown,
	post_gl_entries,
)


class SpacePurchaseInvoice(Document):
	def validate(self):
		settings = frappe.db.get_value(
			"Space Settings",
			self.space,
			["default_payable_account", "default_expense_account"],
			as_dict=True,
		) or {}
		if not self.credit_to:
			sup_acc = frappe.db.get_value("Space Supplier", self.supplier, "payable_account")
			self.credit_to = sup_acc or settings.get("default_payable_account")
		compute_invoice_totals(
			self,
			item_account_field="expense_account",
			default_account=settings.get("default_expense_account"),
		)

	def on_submit(self):
		if not self.credit_to:
			frappe.throw(_("Payable Account is required before submitting."))
		precision = get_space_precision(self.space)
		entries = [
			{
				"account": self.credit_to,
				"debit": 0,
				"credit": flt(self.grand_total, precision),
				"party_type": "Space Supplier",
				"party": self.supplier,
			}
		]
		for row in self.items or []:
			if not row.expense_account:
				frappe.throw(_("Expense Account is required on item row {0}.").format(row.idx))
			entries.append({"account": row.expense_account, "debit": flt(row.amount, precision), "credit": 0})
		for tax_acc, tax_amt in get_tax_breakdown(self, precision):
			entries.append({"account": tax_acc, "debit": tax_amt, "credit": 0})

		post_gl_entries(self.space, str(self.posting_date), self.doctype, self.name, entries)
		self.db_set({"status": "Unpaid", "outstanding_amount": flt(self.grand_total, precision)})

	def on_cancel(self):
		cancel_gl_entries(self.space, self.doctype, self.name)
		self.db_set({"status": "Cancelled", "outstanding_amount": 0})
