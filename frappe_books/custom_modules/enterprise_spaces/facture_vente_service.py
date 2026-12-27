# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Facture Vente (Space Sales Invoice) services: Jinja template, HTML/PDF preview, summary, and ERPNext bridge."""

from __future__ import annotations

import base64
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_books.custom_modules.enterprise_spaces.context import require_space_access

DEFAULT_FACTURE_VENTE_JINJA = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <style>
    @page { size: A4 portrait; margin: 10mm; }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 0; background: #fff; color: #111827; font-family: Arial, Helvetica, sans-serif; font-size: 11px; line-height: 1.35; }
    .inv-sheet { width: 100%; max-width: 820px; margin: 0 auto; background: #fff; padding: 24px 28px; }
    .inv-head { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #1f2937; padding-bottom: 12px; margin-bottom: 16px; }
    .inv-title { font-size: 18px; font-weight: 700; text-transform: uppercase; }
    .inv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 16px; }
    .inv-box { border: 1px solid #cbd5e1; border-radius: 4px; padding: 10px 12px; }
    .inv-box h4 { margin: 0 0 6px; font-size: 11px; text-transform: uppercase; color: #475569; }
    .inv-table { width: 100%; border-collapse: collapse; margin-bottom: 14px; font-size: 10.5px; }
    .inv-table th, .inv-table td { border: 1px solid #1f2937; padding: 5px 6px; }
    .inv-table th { background: #dde3ec; font-weight: 700; text-align: center; }
    .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .inv-foot { display: flex; justify-content: space-between; gap: 20px; margin-top: 12px; }
    .inv-totals { width: 270px; border-collapse: collapse; font-size: 11px; }
    .inv-totals td { border: 1px solid #1f2937; padding: 4px 8px; }
    .inv-total-row { background: #dde3ec; font-weight: 700; }
  </style>
</head>
<body>
  <main class="inv-sheet">
    <div class="inv-head">
      <div>
        <div style="font-size: 14px; font-weight: 700;">{{ doc.enterprise_name or space.title }}</div>
        <div v-if="doc.enterprise_mf">MF : {{ doc.enterprise_mf or "" }}</div>
        <div>R.C. : {{ doc.enterprise_rc or "—" }} · Tél : {{ doc.enterprise_tel or "—" }}</div>
      </div>
      <div style="text-align: right;">
        <div class="inv-title">FACTURE DE VENTE</div>
        <div><strong>N° :</strong> {{ doc.reference_number or doc.mvt or doc.name }}</div>
        <div><strong>Date :</strong> {{ doc.posting_date or "" }}</div>
        {% if doc.due_date %}<div><strong>Échéance :</strong> {{ doc.due_date }}</div>{% endif %}
      </div>
    </div>

    <div class="inv-grid">
      <div class="inv-box">
        <h4>Facturé à (Client)</h4>
        <div><strong>{{ doc.client_name or doc.customer or "" }}</strong></div>
        <div>Code : {{ doc.client_code or "—" }}</div>
        <div>MF : {{ doc.client_mf or "—" }}</div>
        <div>{{ doc.client_address or "" }}</div>
      </div>
      <div class="inv-box">
        <h4>Références</h4>
        <div><strong>Pièce MVT :</strong> {{ doc.mvt or doc.name }}</div>
        <div><strong>B.C. N° :</strong> {{ doc.nbc_numero or "—" }}</div>
        <div><strong>Mode de règlement :</strong> {{ doc.payment_mode or "—" }}</div>
        <div><strong>Exercice :</strong> {{ doc.fiscal_year or "" }}</div>
      </div>
    </div>

    <table class="inv-table">
      <thead>
        <tr>
          <th>Code Art.</th>
          <th>Désignation</th>
          <th>Un.</th>
          <th>Qté</th>
          <th>P.U. HT</th>
          <th>REM%</th>
          <th>Net HT</th>
          <th>TVA%</th>
          <th>Total TTC</th>
        </tr>
      </thead>
      <tbody>
        {% for row in doc.items or [] %}
        <tr>
          <td>{{ row.ref or "" }}</td>
          <td>{{ row.designation or "" }}</td>
          <td style="text-align:center;">{{ row.unit or "" }}</td>
          <td class="num">{{ "%.2f"|format(row.qty or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.pu_brut or 0) }}</td>
          <td class="num">{{ "%.1f"|format(row.rem_pct or 0) }}%</td>
          <td class="num">{{ "%.3f"|format(row.net_ht or 0) }}</td>
          <td class="num">{{ "%.1f"|format(row.tva_pct or 0) }}%</td>
          <td class="num">{{ "%.3f"|format(row.total_ttc or 0) }}</td>
        </tr>
        {% else %}
        <tr><td colspan="9" style="text-align:center;">Aucune ligne</td></tr>
        {% endfor %}
      </tbody>
    </table>

    <div class="inv-foot">
      <div style="flex:1;">
        <table class="inv-table">
          <thead><tr><th>Taxe</th><th>Taux</th><th>Base</th><th>Montant</th></tr></thead>
          <tbody>
            {% for t in doc.taxes or [] %}
            <tr>
              <td>{{ t.charge_type }}</td>
              <td class="num">{{ "%.1f"|format(t.rate or 0) }}%</td>
              <td class="num">{{ "%.3f"|format(t.base_amount or 0) }}</td>
              <td class="num">{{ "%.3f"|format(t.tax_amount or 0) }}</td>
            </tr>
            {% else %}
            <tr><td colspan="4" style="text-align:center;">Exonéré</td></tr>
            {% endfor %}
          </tbody>
        </table>
        {% if doc.amount_words %}
        <div style="font-size: 10.5px;"><strong>Arrêtée la présente facture à :</strong> {{ doc.amount_words }}</div>
        {% endif %}
      </div>

      <table class="inv-totals">
        <tr><td>TOTAL Brut HT</td><td class="num">{{ "%.3f"|format(doc.total_brut_ht or 0) }}</td></tr>
        <tr><td>TOTAL Remise</td><td class="num">{{ "%.3f"|format(doc.total_remise or 0) }}</td></tr>
        <tr><td>Total Net HT</td><td class="num">{{ "%.3f"|format(doc.total_net_ht or 0) }}</td></tr>
        <tr><td>TVA Collectée</td><td class="num">{{ "%.3f"|format(doc.total_tva or 0) }}</td></tr>
        <tr><td>Timbre Fiscal</td><td class="num">{{ "%.3f"|format(doc.timbre_fiscal or 0) }}</td></tr>
        <tr class="inv-total-row"><td>Net à payer (TTC)</td><td class="num">{{ "%.3f"|format(doc.total_ttc or 0) }} TND</td></tr>
      </table>
    </div>
  </main>
</body>
</html>"""


def ensure_facture_vente_print_format_and_series(space_slug: str) -> None:
	if frappe.db.table_exists("Space Number Series"):
		if not frappe.db.exists("Space Number Series", {"space": space_slug, "target_doctype": "Space Sales Invoice"}):
			company_code = frappe.db.get_value("Books Space", space_slug, "entreprise") or space_slug
			frappe.get_doc(
				{
					"doctype": "Space Number Series",
					"space": space_slug,
					"series_name": "Facture Vente Default",
					"target_doctype": "Space Sales Invoice",
					"company_code": str(company_code).upper(),
					"journal_code": "VT",
					"include_year": 1,
					"digits": 5,
					"current_value": 0,
					"is_default": 1,
				}
			).insert(ignore_permissions=True)

	if frappe.db.table_exists("Space Print Format"):
		if not frappe.db.exists("Space Print Format", {"space": space_slug, "target_doctype": "Space Sales Invoice"}):
			frappe.get_doc(
				{
					"doctype": "Space Print Format",
					"space": space_slug,
					"format_name": "Facture Vente Standard",
					"target_doctype": "Space Sales Invoice",
					"is_default": 1,
					"html_code": DEFAULT_FACTURE_VENTE_JINJA,
					"css_code": "",
				}
			).insert(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def preview_facture_vente(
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
		doc = frappe.get_doc("Space Sales Invoice", name)
		if doc.space != space_slug:
			frappe.throw(_("Document does not belong to this space."), frappe.PermissionError)
		doc_dict = doc.as_dict()
	else:
		frappe.throw(_("No Sales Invoice document provided."))

	tpl_doc = None
	if format_name and frappe.db.exists("Space Print Format", format_name):
		tpl_doc = frappe.get_doc("Space Print Format", format_name)
	else:
		default_name = frappe.db.get_value(
			"Space Print Format",
			{"space": space_slug, "target_doctype": "Space Sales Invoice", "is_default": 1},
			"name",
		) or frappe.db.get_value(
			"Space Print Format",
			{"space": space_slug, "target_doctype": "Space Sales Invoice"},
			"name",
		)
		if default_name:
			tpl_doc = frappe.get_doc("Space Print Format", default_name)

	template = tpl_doc.html_code if tpl_doc and tpl_doc.html_code else DEFAULT_FACTURE_VENTE_JINJA
	if tpl_doc and tpl_doc.css_code:
		template = f"<style>{tpl_doc.css_code}</style>\n{template}"

	html = frappe.render_template(template, {"doc": frappe._dict(doc_dict), "space": frappe._dict(space)})
	pdf_base64 = ""
	pdf_error = ""
	try:
		pdf_bytes = get_pdf(html, options={"page-size": "A4"})
		pdf_base64 = base64.b64encode(pdf_bytes).decode("ascii")
	except Exception as exc:
		pdf_error = str(exc).splitlines()[0][:240]

	return {
		"html": html,
		"pdf_base64": pdf_base64,
		"pdf_error": pdf_error,
		"format_name": tpl_doc.format_name if tpl_doc else "Built-in Facture Vente",
	}


@frappe.whitelist()
def get_facture_vente_send_summary(space_slug: str, exercice: str | None = None) -> dict:
	require_space_access(space_slug)
	filters: dict = {"space": space_slug}
	if exercice:
		filters["exercice"] = exercice

	docs = frappe.get_all(
		"Space Sales Invoice",
		filters=filters,
		fields=["name", "mvt", "posting_date", "client_name", "total_ttc", "status", "erpnext_facture_vente"],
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
		is_unsent = not d.get("erpnext_facture_vente")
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
		"unsent_count": sum(1 for d in docs if not d.get("erpnext_facture_vente")),
		"months": months,
	}


def _resolve_erpnext_customer(inv_doc) -> str:
	name = (inv_doc.client_name or inv_doc.customer or "Client Divers").strip()
	existing = frappe.db.get_value("Customer", {"customer_name": name}, "name") or frappe.db.get_value("Customer", name, "name")
	if existing:
		return existing
	cust = frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": "Company"})
	cust.insert(ignore_permissions=True)
	return cust.name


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
def send_facture_vente_to_erpnext(space_slug: str, names: list[str] | None = None, exercice: str | None = None) -> dict:
	"""Send one or more Space Sales Invoice documents directly into ERPNext Facturation / Facture Vente."""
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug)
	if not space.entreprise or not frappe.db.exists("Entreprise", space.entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))

	if names:
		target_names = names
	else:
		filters: dict = {"space": space_slug, "erpnext_facture_vente": ("is", "not set")}
		if exercice:
			filters["exercice"] = exercice
		target_names = frappe.get_all("Space Sales Invoice", filters=filters, pluck="name")

	if not target_names:
		return {"sent": [], "skipped": [], "errors": []}

	prev_ent = frappe.defaults.get_user_default("axeane_entreprise")
	prev_ex = frappe.defaults.get_user_default("axeane_exercice")

	sent, skipped, errors = [], [], []
	try:
		for name in target_names:
			inv_doc = frappe.get_doc("Space Sales Invoice", name)
			if inv_doc.space != space_slug:
				continue
			if inv_doc.erpnext_facture_vente and frappe.db.exists("Facture Vente", inv_doc.erpnext_facture_vente):
				skipped.append({"name": name, "erpnext_facture_vente": inv_doc.erpnext_facture_vente})
				continue

			try:
				target_ex = _pick_open_exercice_for_date(space.entreprise, inv_doc.posting_date, exercice or inv_doc.exercice)
				frappe.defaults.set_user_default("axeane_entreprise", space.entreprise)
				frappe.defaults.set_user_default("axeane_exercice", target_ex)

				erp_cust = _resolve_erpnext_customer(inv_doc)
				fv = frappe.new_doc("Facture Vente")
				fv.entreprise = space.entreprise
				fv.exercice = target_ex
				fv.posting_date = inv_doc.posting_date
				fv.due_date = inv_doc.due_date
				fv.transfer_date = nowdate()
				fv.reference_number = inv_doc.reference_number or inv_doc.mvt
				fv.nbc_numero = inv_doc.nbc_numero
				fv.attachment = inv_doc.attachment
				fv.enterprise_name = inv_doc.enterprise_name or space.title
				fv.enterprise_mf = inv_doc.enterprise_mf
				fv.enterprise_rc = inv_doc.enterprise_rc
				fv.enterprise_tel = inv_doc.enterprise_tel
				fv.enterprise_email = inv_doc.enterprise_email
				fv.customer = erp_cust
				fv.client_code = inv_doc.client_code
				fv.client_name = inv_doc.client_name or erp_cust
				fv.client_mf = inv_doc.client_mf
				fv.client_address = inv_doc.client_address
				fv.payment_mode = inv_doc.payment_mode
				fv.amount_words = inv_doc.amount_words
				fv.timbre_fiscal = flt(inv_doc.timbre_fiscal, 3)
				fv.sent_by = frappe.session.user
				fv.description = f"Sent from Books Space {space_slug} ({inv_doc.mvt})\n{inv_doc.description or ''}".strip()

				for row in inv_doc.items or []:
					fv.append(
						"items",
						{
							"ref": row.ref,
							"designation": row.designation,
							"unit": row.unit,
							"qty": flt(row.qty),
							"pu_brut": flt(row.pu_brut, 3),
							"rem_pct": flt(row.rem_pct),
							"net_ht": flt(row.net_ht, 3),
							"tva_pct": flt(row.tva_pct),
							"total_ttc": flt(row.total_ttc, 3),
						},
					)

				for trow in inv_doc.taxes or []:
					fv.append(
						"taxes",
						{
							"charge_type": trow.charge_type,
							"rate": flt(trow.rate),
							"base_amount": flt(trow.base_amount, 3),
							"tax_amount": flt(trow.tax_amount, 3),
						},
					)

				fv.insert(ignore_permissions=True)
				inv_doc.db_set(
					{
						"erpnext_facture_vente": fv.name,
						"transfer_date": nowdate(),
						"sent_by": frappe.session.user,
						"exercice": target_ex,
					},
					update_modified=True,
				)
				sent.append({"name": name, "erpnext_facture_vente": fv.name, "mvt": fv.mvt})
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
