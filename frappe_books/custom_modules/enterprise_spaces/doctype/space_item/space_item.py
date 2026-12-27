from frappe.model.document import Document


class SpaceItem(Document):
	def before_validate(self):
		if not self.item_name:
			self.item_name = self.item_code

	def autoname(self):
		base = (self.item_code or self.item_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
