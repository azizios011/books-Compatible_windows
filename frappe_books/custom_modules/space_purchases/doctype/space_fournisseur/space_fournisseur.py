from frappe.model.document import Document


class SpaceFournisseur(Document):
	def autoname(self):
		base = (self.fournisseur_name or "").strip()
		self.name = f"{base} [{self.space}]" if self.space else base
