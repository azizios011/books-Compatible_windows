from frappe.model.document import Document


class SpaceClient(Document):
	def autoname(self):
		base = (self.client_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
