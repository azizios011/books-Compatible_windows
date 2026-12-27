import frappe
from frappe.model.document import Document


class SpacePrintFormat(Document):
	def autoname(self):
		base = (self.format_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base

	def validate(self):
		if self.is_default and self.space and self.target_doctype:
			frappe.db.set_value(
				"Space Print Format",
				{
					"space": self.space,
					"target_doctype": self.target_doctype,
					"name": ("!=", self.name or ""),
				},
				"is_default",
				0,
				update_modified=False,
			)
