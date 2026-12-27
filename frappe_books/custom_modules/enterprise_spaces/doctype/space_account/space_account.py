from frappe.utils.nestedset import NestedSet


class SpaceAccount(NestedSet):
	nsm_parent_field = "parent_space_account"

	def autoname(self):
		base = (self.account_name or "").strip()
		if self.account_number and self.account_number not in base:
			base = f"{self.account_number} - {base}"
		self.name = f"{base} [{self.space}]" if self.space else base
