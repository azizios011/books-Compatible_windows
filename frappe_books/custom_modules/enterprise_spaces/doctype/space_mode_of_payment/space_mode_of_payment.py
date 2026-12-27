from frappe.model.document import Document


class SpaceModeofPayment(Document):
	def autoname(self):
		base = (self.mode_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
