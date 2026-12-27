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


class SpaceSalesInvoice(Document):
	def validate(self):
		settings = frappe.db.get_value(
			"Space Settings",
			self.space,
			["default_receivable_account", "default_income_account"],
			as_dict=True,
		) or {}
		if not self.debit_to:
			cust_acc = frappe.db.get_value("Space Customer", self.customer, "receivable_account")
			self.debit_to = cust_acc or settings.get("default_receivable_account")
		compute_invoice_totals(
			self,
			item_account_field="income_account",
			default_account=settings.get("default_income_account"),
		)

	def on_submit(self):
		if not self.debit_to:
			frappe.throw(_("Receivable Account is required before submitting."))
		precision = get_space_precision(self.space)
		entries = [
			{
				"account": self.debit_to,
				"debit": flt(self.grand_total, precision),
				"credit": 0,
				"party_type": "Space Customer",
				"party": self.customer,
			}
		]
		for row in self.items or []:
			if not row.income_account:
				frappe.throw(_("Income Account is required on item row {0}.").format(row.idx))
			entries.append({"account": row.income_account, "debit": 0, "credit": flt(row.amount, precision)})
		for tax_acc, tax_amt in get_tax_breakdown(self, precision):
			entries.append({"account": tax_acc, "debit": 0, "credit": tax_amt})

		post_gl_entries(self.space, str(self.posting_date), self.doctype, self.name, entries)
		self.db_set({"status": "Unpaid", "outstanding_amount": flt(self.grand_total, precision)})

	def on_cancel(self):
		cancel_gl_entries(self.space, self.doctype, self.name)
		self.db_set({"status": "Cancelled", "outstanding_amount": 0})
