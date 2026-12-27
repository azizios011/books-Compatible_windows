from frappe.model.document import Document


class SpaceTaxTemplate(Document):
	def autoname(self):
		base = (self.title or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
