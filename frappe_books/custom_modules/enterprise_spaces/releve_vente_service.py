# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Releve Vente (Space Releve Vente) services: Jinja template, HTML/PDF preview, summary, and ERPNext bridge."""

from __future__ import annotations

import base64
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_books.custom_modules.enterprise_spaces.context import require_space_access

DEFAULT_RELEVE_VENTE_JINJA = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <style>
    @page { size: A4 landscape; margin: 10mm; }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 0; background: #fff; color: #111827; font-family: Arial, Helvetica, sans-serif; font-size: 10.5px; }
    .rv-sheet { width: 100%; margin: 0 auto; padding: 18px 22px; background: #fff; }
    .rv-head { display: flex; justify-content: space-between; border-bottom: 2px solid #1f2937; padding-bottom: 10px; margin-bottom: 12px; }
    .rv-table { width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 10px; }
    .rv-table th, .rv-table td { border: 1px solid #1f2937; padding: 4px 6px; }
    .rv-table th { background: #dde3ec; font-weight: 700; text-align: center; }
    .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .rv-foot { background: #dde3ec; font-weight: 700; }
  </style>
</head>
<body>
  <main class="rv-sheet">
    <div class="rv-head">
      <div>
        <div style="font-size: 14px; font-weight: 700;">{{ space.title or "" }}</div>
        <div>Période : {{ doc.period_label or "—" }} · Référence : {{ doc.reference_number or "—" }}</div>
      </div>
      <div style="text-align: right;">
        <div style="font-size: 15px; font-weight: 700;">RELEVE DES VENTES</div>
        <div><strong>Pièce :</strong> {{ doc.mvt or doc.name }} · <strong>Date :</strong> {{ doc.posting_date or "" }}</div>
      </div>
    </div>

    <table class="rv-table">
      <thead>
        <tr>
          <th>Date</th>
          <th>Code Client</th>
          <th>Nom Client</th>
          <th>Opération</th>
          <th>Référence</th>
          <th>HT</th>
          <th>Remise</th>
          <th>Net HT</th>
          <th>TVA %</th>
          <th>Montant TVA</th>
          <th>TTC</th>
        </tr>
      </thead>
      <tbody>
        {% for row in doc.details or [] %}
        <tr>
          <td>{{ row.date or "" }}</td>
          <td>{{ row.client_code or "" }}</td>
          <td>{{ row.client_name or "" }}</td>
          <td>{{ row.operation or "" }}</td>
          <td>{{ row.reference or "" }}</td>
          <td class="num">{{ "%.3f"|format(row.ht or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.remise or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.tot_net_ht or 0) }}</td>
          <td class="num">{{ "%.1f"|format(row.tva_percent or 0) }}%</td>
          <td class="num">{{ "%.3f"|format(row.montant_tva or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.ttc or 0) }}</td>
        </tr>
        {% else %}
        <tr><td colspan="11" style="text-align:center;">Aucune ligne</td></tr>
        {% endfor %}
      </tbody>
      <tfoot>
        <tr class="rv-foot">
          <td colspan="7">Totaux ({{ doc.row_count or 0 }} lignes)</td>
          <td class="num">{{ "%.3f"|format(doc.total_ht or 0) }}</td>
          <td></td>
          <td class="num">{{ "%.3f"|format(doc.total_tva or 0) }}</td>
          <td class="num">{{ "%.3f"|format(doc.total_ttc or 0) }}</td>
        </tr>
      </tfoot>
    </table>
  </main>
</body>
</html>"""


def ensure_releve_vente_print_format_and_series(space_slug: str) -> None:
	if frappe.db.table_exists("Space Number Series"):
		if not frappe.db.exists("Space Number Series", {"space": space_slug, "target_doctype": "Space Releve Vente"}):
			company_code = frappe.db.get_value("Books Space", space_slug, "entreprise") or space_slug
			frappe.get_doc(
				{
					"doctype": "Space Number Series",
					"space": space_slug,
					"series_name": "Releve Vente Default",
					"target_doctype": "Space Releve Vente",
					"company_code": str(company_code).upper(),
					"journal_code": "VT",
					"include_year": 1,
					"digits": 5,
					"current_value": 0,
					"is_default": 1,
				}
			).insert(ignore_permissions=True)

	if frappe.db.table_exists("Space Print Format"):
		if not frappe.db.exists("Space Print Format", {"space": space_slug, "target_doctype": "Space Releve Vente"}):
			frappe.get_doc(
				{
					"doctype": "Space Print Format",
					"space": space_slug,
					"format_name": "Releve Vente Standard",
					"target_doctype": "Space Releve Vente",
					"is_default": 1,
					"html_code": DEFAULT_RELEVE_VENTE_JINJA,
					"css_code": "",
				}
			).insert(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def preview_releve_vente(
	space_slug: str,
	name: str = "",
	doc_data: dict | None = None,
	format_name: str = "",
) -> dict:
	from frappe.utils.pdf import get_pdf

	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug).as_dict()
	if doc_data:
		doc_dict = dict(doc_data)
		doc_dict["space"] = space_slug
	elif name:
		doc = frappe.get_doc("Space Releve Vente", name)
		if doc.space != space_slug:
			frappe.throw(_("Document does not belong to this space."), frappe.PermissionError)
		doc_dict = doc.as_dict()
	else:
		frappe.throw(_("No Releve Vente document provided."))

	tpl_doc = None
	if format_name and frappe.db.exists("Space Print Format", format_name):
		tpl_doc = frappe.get_doc("Space Print Format", format_name)
	else:
		default_name = frappe.db.get_value(
			"Space Print Format",
			{"space": space_slug, "target_doctype": "Space Releve Vente", "is_default": 1},
			"name",
		) or frappe.db.get_value(
			"Space Print Format",
			{"space": space_slug, "target_doctype": "Space Releve Vente"},
			"name",
		)
		if default_name:
			tpl_doc = frappe.get_doc("Space Print Format", default_name)

	template = tpl_doc.html_code if tpl_doc and tpl_doc.html_code else DEFAULT_RELEVE_VENTE_JINJA
	if tpl_doc and tpl_doc.css_code:
		template = f"<style>{tpl_doc.css_code}</style>\n{template}"

	html = frappe.render_template(template, {"doc": frappe._dict(doc_dict), "space": frappe._dict(space)})
	pdf_base64 = ""
	pdf_error = ""
	try:
		pdf_bytes = get_pdf(html, options={"page-size": "A4", "orientation": "Landscape"})
		pdf_base64 = base64.b64encode(pdf_bytes).decode("ascii")
	except Exception as exc:
		pdf_error = str(exc).splitlines()[0][:240]

	return {
		"html": html,
		"pdf_base64": pdf_base64,
		"pdf_error": pdf_error,
		"format_name": tpl_doc.format_name if tpl_doc else "Built-in Releve Vente",
	}


@frappe.whitelist()
def get_releve_vente_send_summary(space_slug: str, exercice: str | None = None) -> dict:
	require_space_access(space_slug)
	filters: dict = {"space": space_slug}
	if exercice:
		filters["exercice"] = exercice

	docs = frappe.get_all(
		"Space Releve Vente",
		filters=filters,
		fields=["name", "mvt", "posting_date", "period_label", "total_ttc", "status", "erpnext_releve_vente"],
		order_by="posting_date desc, creation desc",
		limit_page_length=500,
	)

	by_month: dict[str, dict] = {}
	for d in docs:
		dt = getdate(d["posting_date"])
		mkey = dt.strftime("%Y-%m")
		mlabel = dt.strftime("%B %Y")
		dkey = dt.strftime("%Y-%m-%d")
		if mkey not in by_month:
			by_month[mkey] = {
				"month": mkey,
				"label": mlabel,
				"total": 0,
				"unsent": 0,
				"days": defaultdict(lambda: {"date": "", "total": 0, "unsent": 0, "docs": []}),
			}
		by_month[mkey]["total"] += 1
		is_unsent = not d.get("erpnext_releve_vente")
		if is_unsent:
			by_month[mkey]["unsent"] += 1
		day_bucket = by_month[mkey]["days"][dkey]
		day_bucket["date"] = dkey
		day_bucket["total"] += 1
		if is_unsent:
			day_bucket["unsent"] += 1
		day_bucket["docs"].append(d)

	months = []
	for mkey in sorted(by_month.keys(), reverse=True):
		m = by_month[mkey]
		days_list = [m["days"][dk] for dk in sorted(m["days"].keys(), reverse=True)]
		months.append({"month": m["month"], "label": m["label"], "total": m["total"], "unsent": m["unsent"], "days": days_list})

	return {
		"total_count": len(docs),
		"unsent_count": sum(1 for d in docs if not d.get("erpnext_releve_vente")),
		"months": months,
	}


def _pick_open_exercice_for_date(entreprise: str, posting_date, preferred_exercice: str | None = None) -> str:
	if preferred_exercice and frappe.db.exists("Exercice", {"name": preferred_exercice, "entreprise": entreprise}):
		return preferred_exercice
	ex = frappe.db.get_value(
		"Exercice",
		{"entreprise": entreprise, "status": "Ouvert", "date_debut": ("<=", posting_date), "date_fin": (">=", posting_date)},
		"name",
	)
	if ex:
		return ex
	ex = frappe.db.get_value("Exercice", {"entreprise": entreprise, "status": "Ouvert"}, "name", order_by="date_debut desc")
	if not ex:
		frappe.throw(_("No open Exercice found in ERPNext for Entreprise {0}.").format(entreprise))
	return ex


@frappe.whitelist(methods=["POST"])
def send_releve_vente_to_erpnext(space_slug: str, names: list[str] | None = None, exercice: str | None = None) -> dict:
	"""Send one or more Space Releve Vente documents directly into ERPNext Facturation / Releve Vente."""
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug)
	if not space.entreprise or not frappe.db.exists("Entreprise", space.entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))

	if names:
		target_names = names
	else:
		filters: dict = {"space": space_slug, "erpnext_releve_vente": ("is", "not set")}
		if exercice:
			filters["exercice"] = exercice
		target_names = frappe.get_all("Space Releve Vente", filters=filters, pluck="name")

	if not target_names:
		return {"sent": [], "skipped": [], "errors": []}

	prev_ent = frappe.defaults.get_user_default("axeane_entreprise")
	prev_ex = frappe.defaults.get_user_default("axeane_exercice")

	sent, skipped, errors = [], [], []
	try:
		for name in target_names:
			rv_doc = frappe.get_doc("Space Releve Vente", name)
			if rv_doc.space != space_slug:
				continue
			if rv_doc.erpnext_releve_vente and frappe.db.exists("Releve Vente", rv_doc.erpnext_releve_vente):
				skipped.append({"name": name, "erpnext_releve_vente": rv_doc.erpnext_releve_vente})
				continue

			try:
				target_ex = _pick_open_exercice_for_date(space.entreprise, rv_doc.posting_date, exercice or rv_doc.exercice)
				frappe.defaults.set_user_default("axeane_entreprise", space.entreprise)
				frappe.defaults.set_user_default("axeane_exercice", target_ex)

				erp_rv = frappe.new_doc("Releve Vente")
				erp_rv.entreprise = space.entreprise
				erp_rv.exercice = target_ex
				erp_rv.posting_date = rv_doc.posting_date
				erp_rv.transfer_date = nowdate()
				erp_rv.reference_number = rv_doc.reference_number or rv_doc.mvt
				erp_rv.period_label = rv_doc.period_label
				erp_rv.page_count = rv_doc.page_count
				erp_rv.attachment = rv_doc.attachment
				erp_rv.row_count = rv_doc.row_count
				erp_rv.total_ht = flt(rv_doc.total_ht, 3)
				erp_rv.total_tva = flt(rv_doc.total_tva, 3)
				erp_rv.total_ttc = flt(rv_doc.total_ttc, 3)
				erp_rv.pdf_ref_net_ht = flt(rv_doc.pdf_ref_net_ht, 3)
				erp_rv.pdf_ref_tva = flt(rv_doc.pdf_ref_tva, 3)
				erp_rv.sent_by = frappe.session.user
				erp_rv.description = f"Sent from Books Space {space_slug} ({rv_doc.mvt})\n{rv_doc.description or ''}".strip()
				erp_rv.insert(ignore_permissions=True)

				for row in rv_doc.details or []:
					frappe.get_doc(
						{
							"doctype": "Releve Vente Detail",
							"releve_vente": erp_rv.name,
							"client_code": row.client_code or "411000",
							"client_name": row.client_name,
							"operation": row.operation,
							"reference": row.reference,
							"date": row.date or rv_doc.posting_date,
							"ttc": flt(row.ttc, 3),
							"ht": flt(row.ht, 3),
							"remise": flt(row.remise, 3),
							"tot_net_ht": flt(row.tot_net_ht, 3),
							"tva_percent": flt(row.tva_percent),
							"montant_tva": flt(row.montant_tva, 3),
						}
					).insert(ignore_permissions=True)

				rv_doc.db_set(
					{
						"erpnext_releve_vente": erp_rv.name,
						"status": "Sent to Firm",
						"transfer_date": nowdate(),
						"sent_by": frappe.session.user,
						"exercice": target_ex,
					},
					update_modified=True,
				)
				sent.append({"name": name, "erpnext_releve_vente": erp_rv.name, "mvt": erp_rv.mvt})
			except Exception as exc:
				errors.append({"name": name, "error": str(exc)})
	finally:
		if prev_ent:
			frappe.defaults.set_user_default("axeane_entreprise", prev_ent)
		else:
			frappe.defaults.clear_user_default("axeane_entreprise")
		if prev_ex:
			frappe.defaults.set_user_default("axeane_exercice", prev_ex)
		else:
			frappe.defaults.clear_user_default("axeane_exercice")

	return {"sent": sent, "skipped": skipped, "errors": errors}

@frappe.whitelist(methods=["POST"])
def create_releve_vente_from_invoices(
	space_slug: str,
	invoice_names: list[str] | str,
	period_label: str = "",
	exercice: str | None = None,
) -> dict:
	"""Create a Space Releve Vente grouping the selected Space Sales Invoices."""
	import json

	require_space_access(space_slug)
	if isinstance(invoice_names, str):
		invoice_names = json.loads(invoice_names)
	names = list(dict.fromkeys(str(n).strip() for n in (invoice_names or []) if str(n).strip()))
	if not names:
		frappe.throw(_("Select at least one Facture Vente."))

	invoices = []
	for name in names:
		if not frappe.db.exists("Space Sales Invoice", {"name": name, "space": space_slug}):
			frappe.throw(_("Facture Vente {0} not found in this space.").format(name))
		invoices.append(frappe.get_doc("Space Sales Invoice", name))
	invoices.sort(key=lambda d: (str(d.posting_date or ""), d.name))

	dates = [str(d.posting_date) for d in invoices if d.posting_date]
	posting_date = max(dates) if dates else nowdate()
	if not period_label:
		if dates:
			min_d, max_d = min(dates), max(dates)
			period_label = min_d[:7] if min_d[:7] == max_d[:7] else f"{min_d} - {max_d}"
		else:
			period_label = posting_date[:7]

	exercices = {d.exercice for d in invoices if d.exercice}
	resolved_ex = exercice or (next(iter(exercices)) if len(exercices) == 1 else None)

	details = []
	for inv in invoices:
		ht = flt(inv.total_brut_ht, 3) or flt(inv.total_net_ht, 3) or flt(inv.net_total, 3)
		remise = flt(inv.total_remise, 3)
		net_ht = flt(inv.total_net_ht, 3) or flt(ht - remise, 3)
		tva = flt(inv.total_tva, 3) or flt(inv.total_taxes, 3)
		ttc = flt(inv.total_ttc, 3) or flt(inv.grand_total, 3) or flt(net_ht + tva, 3)
		tva_pct = round((tva / net_ht) * 100.0, 2) if net_ht else 0.0
		details.append({
			"client_code": inv.client_code or inv.customer or "CLI",
			"client_name": inv.client_name or inv.customer or "",
			"operation": "Facture",
			"reference": inv.reference_number or inv.mvt or inv.name,
			"date": inv.posting_date,
			"ht": ht,
			"remise": remise,
			"tot_net_ht": net_ht,
			"tva_percent": tva_pct,
			"montant_tva": tva,
			"ttc": ttc,
		})

	doc = frappe.get_doc({
		"doctype": "Space Releve Vente",
		"space": space_slug,
		"posting_date": posting_date,
		"exercice": resolved_ex,
		"period_label": period_label,
		"status": "Draft",
		"description": _("Generated from Facture Vente: {0}").format(", ".join(d.mvt or d.name for d in invoices)),
		"details": details,
	})
	doc.insert()
	return {
		"name": doc.name,
		"mvt": doc.mvt,
		"row_count": doc.row_count,
		"total_ttc": doc.total_ttc,
	}
