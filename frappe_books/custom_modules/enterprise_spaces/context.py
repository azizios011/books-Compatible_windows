# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Active space context, access checks, and permission scoping for Enterprise Spaces."""

from __future__ import annotations

import frappe
from frappe import _

ACTIVE_SPACE_DEFAULT = "books_active_space"
FIRM_MANAGER_ROLES = ("System Manager", "Books Manager")
CLIENT_ROLE = "Books Enterprise Client"


def is_admin(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return "System Manager" in frappe.get_roles(user)


def is_firm_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	roles = frappe.get_roles(user)
	return any(role in roles for role in FIRM_MANAGER_ROLES)


def _entreprise_names_for_user(user: str) -> list[str]:
	if not frappe.db.table_exists("Entreprise User"):
		return []
	return frappe.get_all("Entreprise User", filters={"user": user}, pluck="parent")


def _space_names_from_space_users(user: str) -> list[str]:
	if not frappe.db.table_exists("Books Space User"):
		return []
	return frappe.get_all("Books Space User", filters={"user": user}, pluck="parent")


def get_accessible_space_names(user: str | None = None) -> list[str]:
	"""Return slugs of Books Space records accessible to `user`."""
	if not frappe.db.table_exists("Books Space"):
		return []
	user = user or frappe.session.user
	if user == "Guest":
		return []
	if is_admin(user):
		return frappe.get_all("Books Space", pluck="name", order_by="title asc")

	slugs: set[str] = set(_space_names_from_space_users(user))

	ent_names = _entreprise_names_for_user(user)
	if ent_names:
		linked = frappe.get_all(
			"Books Space",
			filters={"entreprise": ("in", ent_names)},
			pluck="name",
		)
		slugs.update(linked)

	if not slugs:
		return []
	return frappe.get_all(
		"Books Space",
		filters={"name": ("in", sorted(slugs))},
		pluck="name",
		order_by="title asc",
	)


def get_accessible_spaces(
	user: str | None = None,
	status: str = "all",
	search: str = "",
) -> list[dict]:
	names = get_accessible_space_names(user)
	if not names:
		return []
	filters: dict = {"name": ("in", names)}
	if status in ("Active", "Archived"):
		filters["status"] = status
	or_filters = None
	search = (search or "").strip()
	if search:
		like = f"%{search}%"
		or_filters = [
			["title", "like", like],
			["space_slug", "like", like],
			["entreprise", "like", like],
		]
	return frappe.get_all(
		"Books Space",
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name",
			"space_slug",
			"title",
			"status",
			"entreprise",
			"books_company",
			"portal_url",
			"country",
			"currency",
			"email",
			"bank_name",
			"chart_of_accounts",
			"fiscal_year_start",
			"fiscal_year_end",
			"logo",
			"creation",
			"modified",
		],
		order_by="creation desc",
	)


def can_access_space(space_slug: str, user: str | None = None) -> bool:
	if not space_slug:
		return False
	return space_slug in get_accessible_space_names(user)


def require_space_access(space_slug: str, user: str | None = None) -> None:
	if not can_access_space(space_slug, user):
		frappe.throw(_("You do not have access to this enterprise space."), frappe.PermissionError)


def require_firm_manager(user: str | None = None) -> None:
	if not is_firm_manager(user):
		frappe.throw(_("Only accounting firm managers can perform this action."), frappe.PermissionError)


def get_active_space_slug(user: str | None = None) -> str | None:
	"""Return the currently active space slug for `user`, self-healing if stale."""
	user = user or frappe.session.user
	if user == "Guest":
		return None

	override = getattr(frappe.local, "books_active_space", None)
	if override and can_access_space(override, user):
		return override

	saved = frappe.defaults.get_user_default(ACTIVE_SPACE_DEFAULT, user=user)
	if saved and can_access_space(saved, user):
		return saved

	if saved:
		frappe.defaults.clear_user_default(ACTIVE_SPACE_DEFAULT, user=user)
	return None


def get_active_company(user: str | None = None) -> str | None:
	"""Return the Books Company bound to the user's active space, if any."""
	slug = get_active_space_slug(user)
	if not slug:
		return None
	return frappe.db.get_value("Books Space", slug, "books_company")


def set_active_space(space_slug: str, user: str | None = None) -> dict:
	user = user or frappe.session.user
	require_space_access(space_slug, user)
	frappe.defaults.set_user_default(ACTIVE_SPACE_DEFAULT, space_slug, user=user)
	frappe.local.books_active_space = space_slug
	return frappe.db.get_value(
		"Books Space",
		space_slug,
		["name", "space_slug", "title", "status", "entreprise", "books_company", "portal_url"],
		as_dict=True,
	)


def space_permission_query_conditions(user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_admin(user):
		return ""
	names = get_accessible_space_names(user)
	if not names:
		return "1=0"
	escaped = ", ".join(frappe.db.escape(name) for name in names)
	return f"`tabBooks Space`.`name` in ({escaped})"


def space_has_permission(doc, ptype: str = "read", user: str | None = None) -> bool:
	user = user or frappe.session.user
	if is_admin(user):
		return True
	if not doc or doc.is_new():
		return is_firm_manager(user)
	if ptype in ("write", "delete", "create"):
		return is_firm_manager(user) and can_access_space(doc.name, user)
	return can_access_space(doc.name, user)


def get_active_space_bootinfo(user: str | None = None) -> dict:
	"""Small payload added to bootinfo.books for the Hub & space switcher."""
	user = user or frappe.session.user
	slug = get_active_space_slug(user)
	space = None
	if slug and frappe.db.exists("Books Space", slug):
		space = frappe.db.get_value(
			"Books Space",
			slug,
			["name", "space_slug", "title", "status", "entreprise", "books_company", "portal_url", "currency", "country"],
			as_dict=True,
		)
	accessible = get_accessible_space_names(user)
	default_space_url = None
	if len(accessible) == 1:
		default_space_url = frappe.db.get_value("Books Space", accessible[0], "portal_url")
	return {
		"active_space": space,
		"accessible_space_count": len(accessible),
		"default_space_url": default_space_url,
		"is_firm_manager": is_firm_manager(user),
		"is_enterprise_client": CLIENT_ROLE in frappe.get_roles(user) and not is_firm_manager(user),
	}


EXERCICE_DEFAULT = "books_active_exercice"


def get_space_exercices(space_slug: str) -> list[dict]:
	"""Read fiscal years directly from ERPNext Exercice for the space's Entreprise."""
	if not frappe.db.table_exists("Exercice"):
		return []
	entreprise = frappe.db.get_value("Books Space", space_slug, "entreprise")
	if not entreprise:
		return []
	return frappe.get_all(
		"Exercice",
		filters={"entreprise": entreprise},
		fields=["name", "annee", "libelle", "date_debut", "date_fin", "status"],
		order_by="date_debut desc",
	)


def get_active_exercice(space_slug: str, user: str | None = None) -> str | None:
	user = user or frappe.session.user
	exercices = get_space_exercices(space_slug)
	valid = {e["name"] for e in exercices}
	saved = frappe.defaults.get_user_default(f"{EXERCICE_DEFAULT}:{space_slug}", user=user)
	if saved and saved in valid:
		return saved
	# Pick latest Ouvert exercice if none explicitly chosen
	for ex in exercices:
		if ex.get("status") == "Ouvert":
			return ex["name"]
	return exercices[0]["name"] if exercices else None


def set_active_exercice(space_slug: str, exercice: str, user: str | None = None) -> str:
	user = user or frappe.session.user
	require_space_access(space_slug, user)
	valid = {e["name"] for e in get_space_exercices(space_slug)}
	if exercice not in valid:
		frappe.throw(_("Exercice {0} does not belong to this enterprise.").format(exercice))
	frappe.defaults.set_user_default(f"{EXERCICE_DEFAULT}:{space_slug}", exercice, user=user)
	return exercice
