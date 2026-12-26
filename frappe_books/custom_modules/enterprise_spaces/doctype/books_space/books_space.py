# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document


def slugify_space(value: str) -> str:
	"""Convert an enterprise code or name into a clean lowercase URL slug."""
	slug = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower()).strip("-")
	return slug or "space"


class BooksSpace(Document):
	def before_validate(self):
		if not self.space_slug:
			self.space_slug = slugify_space(self.entreprise or self.title)
		else:
			self.space_slug = slugify_space(self.space_slug)
		self.portal_url = f"/books/s/{self.space_slug}/"

	def validate(self):
		if self.fiscal_year_start and self.fiscal_year_end:
			if self.fiscal_year_start > self.fiscal_year_end:
				frappe.throw(_("Fiscal Year Start cannot be after Fiscal Year End."))
		self._validate_unique_users()

	def _validate_unique_users(self):
		seen: set[str] = set()
		for row in self.users or []:
			if row.user in seen:
				frappe.throw(_("User {0} is listed more than once in this space.").format(row.user))
			seen.add(row.user)
