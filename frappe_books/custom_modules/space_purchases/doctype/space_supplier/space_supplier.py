from frappe.model.document import Document


class SpaceSupplier(Document):
	def autoname(self):
		base = (self.supplier_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
