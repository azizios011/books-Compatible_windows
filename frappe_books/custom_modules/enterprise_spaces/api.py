# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Whitelisted API for the Enterprise Spaces Hub and read-only ERPNext bridge."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import today

from frappe_books.custom_modules.enterprise_spaces.context import (
	get_accessible_spaces,
	is_admin,
	require_firm_manager,
	require_space_access,
	set_active_space,
)
from frappe_books.custom_modules.enterprise_spaces.provisioning import create_space_from_entreprise


@frappe.whitelist()
def list_spaces(status: str = "all", search: str = "") -> list[dict]:
	"""List Books Spaces accessible to the current user."""
	return get_accessible_spaces(status=status, search=search)


@frappe.whitelist()
def list_available_entreprises(search: str = "") -> list[dict]:
	"""Return ERPNext Entreprises that do not yet have a Books Space."""
	require_firm_manager()
	if not frappe.db.table_exists("Entreprise"):
		return []

	used = set(
		frappe.get_all(
			"Books Space",
			filters={"entreprise": ("is", "set")},
			pluck="entreprise",
		)
	)

	filters: dict = {}
	if not is_admin() and frappe.db.table_exists("Entreprise User"):
		allowed = frappe.get_all(
			"Entreprise User",
			filters={"user": frappe.session.user},
			pluck="parent",
		)
		if not allowed:
			return []
		filters["name"] = ("in", allowed)

	if used:
		if "name" in filters:
			remaining = [n for n in filters["name"][1] if n not in used]
			if not remaining:
				return []
			filters["name"] = ("in", remaining)
		else:
			filters["name"] = ("not in", sorted(used))

	or_filters = None
	search = (search or "").strip()
	if search:
		like = f"%{search}%"
		or_filters = [
			["raison_sociale", "like", like],
			["code", "like", like],
			["matricule_fiscal", "like", like],
		]

	return frappe.get_all(
		"Entreprise",
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name",
			"code",
			"raison_sociale",
			"matricule_fiscal",
			"pays",
			"devise",
			"status",
			"jour_arrete",
			"mois_arrete",
		],
		order_by="raison_sociale asc",
		limit_page_length=50,
	)


@frappe.whitelist()
def get_space(space_slug: str) -> dict:
	"""Return a single Books Space with its assigned users."""
	require_space_access(space_slug)
	doc = frappe.get_doc("Books Space", space_slug)
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def create_space(
	entreprise: str,
	chart_of_accounts: str | None = None,
	bank_name: str | None = None,
	email: str | None = None,
	space_slug: str | None = None,
) -> dict:
	"""Create a new Books Space linked to an existing ERPNext Entreprise."""
	require_firm_manager()
	return create_space_from_entreprise(
		entreprise=entreprise,
		chart_of_accounts=chart_of_accounts,
		bank_name=bank_name,
		email=email,
		space_slug=space_slug,
	)


@frappe.whitelist(methods=["POST"])
def toggle_space_status(space_slug: str, status: str) -> dict:
	"""Archive or reactivate a Books Space."""
	require_firm_manager()
	require_space_access(space_slug)
	if status not in ("Active", "Archived"):
		frappe.throw(_("Invalid status. Use 'Active' or 'Archived'."))
	doc = frappe.get_doc("Books Space", space_slug)
	doc.status = status
	doc.save(ignore_permissions=True)
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def activate_space(space_slug: str) -> dict:
	"""Set the current user's active Books Space."""
	return set_active_space(space_slug)


@frappe.whitelist(methods=["POST"])
def add_space_user(
	space_slug: str,
	user: str,
	access_level: str = "Enterprise Client",
) -> dict:
	"""Grant a user access to a Books Space."""
	require_firm_manager()
	require_space_access(space_slug)
	if access_level not in ("Enterprise Client", "Firm Accountant", "Space Admin"):
		frappe.throw(_("Invalid access level."))
	if not frappe.db.exists("User", user):
		frappe.throw(_("User {0} does not exist.").format(user), frappe.DoesNotExistError)

	doc = frappe.get_doc("Books Space", space_slug)
	if any(row.user == user for row in doc.users or []):
		frappe.throw(_("User {0} already has access to this space.").format(user))
	doc.append(
		"users",
		{
			"user": user,
			"access_level": access_level,
			"read_only_firm_data": 1 if access_level == "Enterprise Client" else 0,
		},
	)
	doc.save(ignore_permissions=True)
	return doc.as_dict()


@frappe.whitelist(methods=["POST"])
def remove_space_user(space_slug: str, user: str) -> dict:
	"""Revoke a user's access from a Books Space."""
	require_firm_manager()
	require_space_access(space_slug)
	doc = frappe.get_doc("Books Space", space_slug)
	doc.users = [row for row in (doc.users or []) if row.user != user]
	doc.save(ignore_permissions=True)
	return doc.as_dict()


@frappe.whitelist()
def list_entreprise_documents(space_slug: str) -> list[dict]:
	"""Read-only view of documents attached to the linked ERPNext Entreprise."""
	require_space_access(space_slug)
	entreprise = frappe.db.get_value("Books Space", space_slug, "entreprise")
	if not entreprise or not frappe.db.exists("Entreprise", entreprise):
		return []
	return frappe.get_all(
		"Entreprise Document",
		filters={"parent": entreprise, "parenttype": "Entreprise"},
		fields=["name", "type_document", "libelle", "fichier", "date_ajout", "ajoute_par"],
		order_by="creation desc",
	)


@frappe.whitelist(methods=["POST"])
def upload_entreprise_document(
	space_slug: str,
	file_url: str,
	type_document: str = "Autre",
	libelle: str = "",
) -> dict:
	"""Allow an enterprise user to send a document to the firm's Entreprise Document table."""
	require_space_access(space_slug)
	if not file_url:
		frappe.throw(_("File URL is required."))
	entreprise = frappe.db.get_value("Books Space", space_slug, "entreprise")
	if not entreprise or not frappe.db.exists("Entreprise", entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))

	ent = frappe.get_doc("Entreprise", entreprise)
	row = ent.append(
		"documents",
		{
			"type_document": type_document or "Autre",
			"libelle": (libelle or "").strip(),
			"fichier": file_url,
			"date_ajout": today(),
			"ajoute_par": frappe.session.user,
		},
	)
	ent.save(ignore_permissions=True)
	return row.as_dict()


@frappe.whitelist()
def get_firm_summary(space_slug: str) -> dict:
	"""Read-only summary of accounting firm state for the space's linked Entreprise."""
	require_space_access(space_slug)
	space = frappe.db.get_value(
		"Books Space",
		space_slug,
		["name", "title", "entreprise", "books_company", "portal_url", "status"],
		as_dict=True,
	)
	entreprise = space.get("entreprise")
	if not entreprise or not frappe.db.exists("Entreprise", entreprise):
		return {"space": space, "linked": False}

	ent = frappe.db.get_value(
		"Entreprise",
		entreprise,
		["name", "code", "raison_sociale", "matricule_fiscal", "status", "pays", "devise", "param_paie"],
		as_dict=True,
	)
	doc_count = frappe.db.count(
		"Entreprise Document",
		filters={"parent": entreprise, "parenttype": "Entreprise"},
	)
	exercices = []
	if frappe.db.table_exists("Exercice"):
		exercices = frappe.get_all(
			"Exercice",
			filters={"entreprise": entreprise},
			fields=["name", "date_debut", "date_fin", "status"],
			order_by="date_debut desc",
			limit_page_length=5,
		)
	return {
		"space": space,
		"linked": True,
		"entreprise": ent,
		"document_count": doc_count,
		"exercices": exercices,
	}
