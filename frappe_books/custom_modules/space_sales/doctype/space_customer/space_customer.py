from frappe.model.document import Document


class SpaceCustomer(Document):
	def autoname(self):
		base = (self.customer_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
