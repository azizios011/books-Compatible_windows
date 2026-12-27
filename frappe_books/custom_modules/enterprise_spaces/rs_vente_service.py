# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""RS Vente services: default Jinja template, HTML/PDF preview, Month/Day summary, and ERPNext bridge."""

from __future__ import annotations

import base64
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_books.custom_modules.enterprise_spaces.context import require_space_access

DEFAULT_RS_VENTE_JINJA = """<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <style>
    @page { size: A4 portrait; margin: 10mm; }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 0; background: #fff; color: #111827; font-family: Arial, Helvetica, sans-serif; font-size: 11px; line-height: 1.35; }
    .cert-sheet { width: 100%; max-width: 820px; margin: 0 auto; background: #fff; padding: 24px 28px; }
    .cert-top { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }
    .cert-ministry { font-size: 13px; color: #0f172a; }
    .cert-title { text-align: center; font-weight: 700; font-size: 11.5px; margin-bottom: 14px; }
    .cert-table { width: 100%; border-collapse: collapse; font-size: 11px; margin-bottom: 12px; }
    .cert-table th, .cert-table td { border: 1px solid #1f2937; padding: 5px 7px; vertical-align: middle; }
    .cert-header-bar { background-color: #dde3ec; font-weight: 700; text-align: center; }
    .col-hdr { background-color: #dde3ec; font-weight: 700; text-align: center; font-size: 10px; }
    .cert-label-col { font-weight: 700; width: 34%; }
    .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .text-center { text-align: center; }
    .cert-meta-foot { margin-top: 12px; display: flex; justify-content: space-between; font-size: 9.5px; color: #6b7280; }
  </style>
</head>
<body>
  <main class="cert-sheet">
    <div class="cert-top">
      <div class="cert-ministry">
        <div>REPUBLIQUE TUNISIENNE</div>
        <div>MINISTERE DES FINANCES</div>
      </div>
      <div style="font-size: 11px; font-weight: 700;">{{ doc.mvt or doc.name }}</div>
    </div>

    <div class="cert-title">
      <div>DUPLICATA DU CERTIFICAT DE RETENUE A LA SOURCE</div>
      <div>AU TITRE DE LA TVA ET DE L'IMPOT SUR LE REVENU OU DE L'IMPOT SUR LES SOCIETES</div>
    </div>

    <table class="cert-table">
      <tbody>
        <tr>
          <td class="cert-label-col text-center">Référence TEJ</td>
          <td class="text-center">{{ doc.tej_uuid or doc.mvt or "" }}</td>
        </tr>
      </tbody>
    </table>

    <table class="cert-table">
      <thead>
        <tr>
          <th>Date pièce</th>
          <th>Numéro chez le déclarant</th>
          <th>Exercice de facturation</th>
          <th>Date de paiement</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td class="text-center">{{ doc.posting_date or "" }}</td>
          <td class="text-center">{{ doc.reference_number or "" }}</td>
          <td class="text-center">{{ doc.fiscal_year or "" }}</td>
          <td class="text-center">{{ doc.payment_date or "" }}</td>
        </tr>
      </tbody>
    </table>

    <table class="cert-table">
      <thead><tr><th colspan="2" class="cert-header-bar">Personne ou organisme Payeur</th></tr></thead>
      <tbody>
        <tr><td class="cert-label-col">Type identifiant</td><td>{{ doc.payer_id_type or "Matricule fiscal" }}</td></tr>
        <tr><td class="cert-label-col">Identifiant</td><td>{{ doc.payer_tax_id or "" }}</td></tr>
        <tr><td class="cert-label-col">Nom / Raison sociale</td><td>{{ doc.payer_name or "" }}</td></tr>
        <tr><td class="cert-label-col">Adresse</td><td>{{ doc.payer_address or "" }}</td></tr>
        <tr><td class="cert-label-col">Activité / Profession</td><td>{{ doc.payer_activity or "" }}</td></tr>
      </tbody>
    </table>

    <table class="cert-table">
      <thead><tr><th colspan="2" class="cert-header-bar">Bénéficiaire</th></tr></thead>
      <tbody>
        <tr><td class="cert-label-col">Type identifiant</td><td>{{ doc.beneficiary_id_type or "Matricule fiscal" }}</td></tr>
        <tr><td class="cert-label-col">Identifiant</td><td>{{ doc.beneficiary_tax_id or "" }}</td></tr>
        <tr><td class="cert-label-col">Nom / Raison sociale</td><td>{{ doc.beneficiary_name or "" }}</td></tr>
        <tr><td class="cert-label-col">Adresse</td><td>{{ doc.beneficiary_address or "" }}</td></tr>
        <tr><td class="cert-label-col">Activité / Profession</td><td>{{ doc.beneficiary_activity or "" }}</td></tr>
      </tbody>
    </table>

    <table class="cert-table">
      <thead>
        <tr>
          <th class="col-hdr">Nature de l'opération</th>
          <th class="col-hdr">Montant HT</th>
          <th class="col-hdr">TVA due</th>
          <th class="col-hdr">Total TTC</th>
          <th class="col-hdr">TVA RS</th>
          <th class="col-hdr">Taux %</th>
          <th class="col-hdr">Montant Retenue</th>
          <th class="col-hdr">Montant Servi</th>
        </tr>
      </thead>
      <tbody>
        {% for row in doc.lines or [] %}
        <tr>
          <td>{{ row.operation_nature or "" }}</td>
          <td class="num">{{ "%.3f"|format(row.amount_ht or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.tva_due or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.amount_ttc or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.tva_rs or 0) }}</td>
          <td class="num">{{ "%.1f"|format(row.rs_rate or 0) }}%</td>
          <td class="num">{{ "%.3f"|format(row.rs_amount or 0) }}</td>
          <td class="num">{{ "%.3f"|format(row.amount_served or 0) }}</td>
        </tr>
        {% else %}
        <tr><td colspan="8" class="text-center">Aucune ligne de retenue</td></tr>
        {% endfor %}
      </tbody>
      <tfoot>
        <tr class="cert-header-bar">
          <td>Total</td>
          <td class="num">{{ "%.3f"|format(doc.total_ht or 0) }}</td>
          <td class="num">{{ "%.3f"|format(doc.total_tva or 0) }}</td>
          <td class="num">{{ "%.3f"|format(doc.total_ttc or 0) }}</td>
          <td class="num">{{ "%.3f"|format(doc.total_tva_rs or 0) }}</td>
          <td></td>
          <td class="num">{{ "%.3f"|format(doc.total_retenue or 0) }}</td>
          <td class="num">{{ "%.3f"|format(doc.total_servi or 0) }}</td>
        </tr>
      </tfoot>
    </table>

    <div class="cert-meta-foot">
      <span>{{ space.title or "" }} · RS Vente</span>
      <span>Pièce : {{ doc.mvt or doc.name or "—" }}</span>
    </div>
  </main>
</body>
</html>"""


def ensure_rs_vente_print_format_and_series(space_slug: str) -> None:
	"""Idempotently seed default Space Number Series and RS Vente Jinja Print Format."""
	if frappe.db.table_exists("Space Number Series"):
		if not frappe.db.exists("Space Number Series", {"space": space_slug, "target_doctype": "Space RS Vente"}):
			company_code = frappe.db.get_value("Books Space", space_slug, "entreprise") or space_slug
			frappe.get_doc(
				{
					"doctype": "Space Number Series",
					"space": space_slug,
					"series_name": "RS Vente Default",
					"target_doctype": "Space RS Vente",
					"company_code": str(company_code).upper(),
					"journal_code": "AC",
					"include_year": 1,
					"digits": 5,
					"current_value": 0,
					"is_default": 1,
				}
			).insert(ignore_permissions=True)

	if frappe.db.table_exists("Space Print Format"):
		if not frappe.db.exists("Space Print Format", {"space": space_slug, "target_doctype": "Space RS Vente"}):
			frappe.get_doc(
				{
					"doctype": "Space Print Format",
					"space": space_slug,
					"format_name": "RS Vente Certificat TEJ",
					"target_doctype": "Space RS Vente",
					"is_default": 1,
					"html_code": DEFAULT_RS_VENTE_JINJA,
					"css_code": "",
				}
			).insert(ignore_permissions=True)


@frappe.whitelist()
def render_space_print_format_preview(
	space_slug: str,
	target_doctype: str = "Space RS Vente",
	html_code: str = "",
	css_code: str = "",
	doc_name: str = "",
) -> dict:
	"""Render a Jinja HTML template against an existing space doc or sample dataset."""
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug).as_dict()
	doc_dict: dict = {}

	if doc_name and frappe.db.exists(target_doctype, doc_name):
		doc = frappe.get_doc(target_doctype, doc_name)
		if doc.get("space") != space_slug:
			frappe.throw(_("Document does not belong to this space."), frappe.PermissionError)
		doc_dict = doc.as_dict()
	else:
		latest = frappe.get_all(
			target_doctype,
			filters={"space": space_slug},
			pluck="name",
			order_by="modified desc",
			limit_page_length=1,
		)
		if latest:
			doc_dict = frappe.get_doc(target_doctype, latest[0]).as_dict()
		else:
			doc_dict = {
				"name": f"{space_slug.upper()}-AC-2026-00001",
				"mvt": f"{space_slug.upper()}-AC-2026-00001",
				"posting_date": nowdate(),
				"reference_number": "RS-2026-001",
				"tej_uuid": "TEJ-SAMPLE-UUID-0001",
				"fiscal_year": "2026",
				"payment_date": nowdate(),
				"payer_id_type": "Matricule fiscal",
				"payer_tax_id": "1234567A/A/M/000",
				"payer_name": "Client Exemple SARL",
				"payer_address": "Tunis, Tunisie",
				"payer_activity": "Commerce",
				"beneficiary_id_type": "Matricule fiscal",
				"beneficiary_tax_id": "0000000X/A/M/000",
				"beneficiary_name": space.get("title"),
				"beneficiary_address": "Tunisie",
				"beneficiary_activity": "Entreprise",
				"lines": [
					{
						"operation_nature": "Honoraires / Prestations de services",
						"amount_ht": 1000.0,
						"tva_due": 190.0,
						"amount_ttc": 1190.0,
						"tva_rs": 0.0,
						"rs_rate": 3.0,
						"rs_amount": 35.7,
						"amount_served": 1154.3,
					}
				],
				"total_ht": 1000.0,
				"total_tva": 190.0,
				"total_ttc": 1190.0,
				"total_tva_rs": 0.0,
				"total_retenue": 35.7,
				"total_servi": 1154.3,
			}

	if target_doctype == "Space Sales Invoice" and not latest and not doc_name:
		doc_dict = {
			"name": f"{space_slug.upper()}-VT-2026-00001",
			"mvt": f"{space_slug.upper()}-VT-2026-00001",
			"posting_date": nowdate(),
			"reference_number": "FV-2026-001",
			"enterprise_name": space.get("title"),
			"client_name": "Client Exemple SARL",
			"client_mf": "1234567A/A/M/000",
			"fiscal_year": "2026",
			"payment_mode": "VIREMENT",
			"items": [{"ref": "ART-01", "designation": "Prestation", "unit": "Un.", "qty": 1, "pu_brut": 1000, "rem_pct": 0, "net_ht": 1000, "tva_pct": 19, "total_ttc": 1190}],
			"taxes": [{"charge_type": "TVA", "rate": 19, "base_amount": 1000, "tax_amount": 190}],
			"total_brut_ht": 1000, "total_remise": 0, "total_net_ht": 1000, "total_tva": 190, "timbre_fiscal": 1.0, "total_ttc": 1191.0,
		}
	template = html_code or DEFAULT_RS_VENTE_JINJA
	if css_code.strip():
		template = f"<style>{css_code}</style>\n{template}"

	html = frappe.render_template(template, {"doc": frappe._dict(doc_dict), "space": frappe._dict(space)})
	return {"html": html}


@frappe.whitelist(methods=["POST"])
def preview_rs_vente(
	space_slug: str,
	name: str = "",
	doc_data: dict | None = None,
	format_name: str = "",
) -> dict:
	"""Render HTML + PDF base64 for the RS Vente side preview panel."""
	from frappe.utils.pdf import get_pdf

	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug).as_dict()
	if doc_data:
		doc_dict = dict(doc_data)
		doc_dict["space"] = space_slug
	elif name:
		doc = frappe.get_doc("Space RS Vente", name)
		if doc.space != space_slug:
			frappe.throw(_("Document does not belong to this space."), frappe.PermissionError)
		doc_dict = doc.as_dict()
	else:
		frappe.throw(_("No RS Vente document provided."))

	tpl_doc = None
	if format_name and frappe.db.exists("Space Print Format", format_name):
		tpl_doc = frappe.get_doc("Space Print Format", format_name)
	else:
		default_name = frappe.db.get_value(
			"Space Print Format",
			{"space": space_slug, "target_doctype": "Space RS Vente", "is_default": 1},
			"name",
		) or frappe.db.get_value(
			"Space Print Format",
			{"space": space_slug, "target_doctype": "Space RS Vente"},
			"name",
		)
		if default_name:
			tpl_doc = frappe.get_doc("Space Print Format", default_name)

	template = (tpl_doc.html_code if tpl_doc and tpl_doc.html_code else DEFAULT_RS_VENTE_JINJA)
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
		"format_name": tpl_doc.format_name if tpl_doc else "Built-in TEJ",
	}


@frappe.whitelist()
def get_rs_vente_send_summary(space_slug: str, exercice: str | None = None) -> dict:
	"""Summary for the floating Send-to-ERPNext panel on the RS Vente list view (grouped by Month & Day)."""
	require_space_access(space_slug)
	filters: dict = {"space": space_slug}
	if exercice:
		filters["exercice"] = exercice

	docs = frappe.get_all(
		"Space RS Vente",
		filters=filters,
		fields=["name", "mvt", "posting_date", "payer_name", "total_retenue", "status", "erpnext_rs_vente"],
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
			by_month[mkey] = {"month": mkey, "label": mlabel, "total": 0, "unsent": 0, "days": defaultdict(lambda: {"date": "", "total": 0, "unsent": 0, "docs": []})}
		by_month[mkey]["total"] += 1
		is_unsent = not d.get("erpnext_rs_vente")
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
		"unsent_count": sum(1 for d in docs if not d.get("erpnext_rs_vente")),
		"months": months,
	}


def _resolve_erpnext_customer(space_doc, rs_doc) -> str:
	"""Find or create a matching ERPNext Customer so RS Vente's reqd Customer link passes."""
	payer = (rs_doc.payer_name or rs_doc.customer or "Client Divers").strip()
	existing = frappe.db.get_value("Customer", {"customer_name": payer}, "name") or frappe.db.get_value("Customer", payer, "name")
	if existing:
		return existing
	cust = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": payer,
			"customer_type": "Company",
		}
	)
	cust.insert(ignore_permissions=True)
	return cust.name


def _pick_open_exercice_for_date(entreprise: str, posting_date, preferred_exercice: str | None = None) -> str:
	if preferred_exercice and frappe.db.exists("Exercice", {"name": preferred_exercice, "entreprise": entreprise}):
		return preferred_exercice
	ex = frappe.db.get_value(
		"Exercice",
		{
			"entreprise": entreprise,
			"status": "Ouvert",
			"date_debut": ("<=", posting_date),
			"date_fin": (">=", posting_date),
		},
		"name",
	)
	if ex:
		return ex
	ex = frappe.db.get_value("Exercice", {"entreprise": entreprise, "status": "Ouvert"}, "name", order_by="date_debut desc")
	if not ex:
		frappe.throw(_("No open Exercice found in ERPNext for Entreprise {0}.").format(entreprise))
	return ex


@frappe.whitelist(methods=["POST"])
def send_rs_vente_to_erpnext(space_slug: str, names: list[str] | None = None, exercice: str | None = None) -> dict:
	"""Send one or more Space RS Vente documents directly into ERPNext Facturation / RS Vente."""
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug)
	if not space.entreprise or not frappe.db.exists("Entreprise", space.entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))

	if names:
		target_names = names
	else:
		filters: dict = {"space": space_slug, "erpnext_rs_vente": ("is", "not set")}
		if exercice:
			filters["exercice"] = exercice
		target_names = frappe.get_all("Space RS Vente", filters=filters, pluck="name")

	if not target_names:
		return {"sent": [], "skipped": [], "errors": []}

	prev_ent = frappe.defaults.get_user_default("axeane_entreprise")
	prev_ex = frappe.defaults.get_user_default("axeane_exercice")

	sent = []
	skipped = []
	errors = []

	try:
		for name in target_names:
			rs_doc = frappe.get_doc("Space RS Vente", name)
			if rs_doc.space != space_slug:
				continue
			if rs_doc.erpnext_rs_vente and frappe.db.exists("RS Vente", rs_doc.erpnext_rs_vente):
				skipped.append({"name": name, "erpnext_rs_vente": rs_doc.erpnext_rs_vente})
				continue

			try:
				target_ex = _pick_open_exercice_for_date(
					space.entreprise, rs_doc.posting_date, exercice or rs_doc.exercice
				)
				frappe.defaults.set_user_default("axeane_entreprise", space.entreprise)
				frappe.defaults.set_user_default("axeane_exercice", target_ex)

				erp_customer = _resolve_erpnext_customer(space, rs_doc)
				erp_rs = frappe.new_doc("RS Vente")
				erp_rs.entreprise = space.entreprise
				erp_rs.exercice = target_ex
				erp_rs.posting_date = rs_doc.posting_date
				erp_rs.transfer_date = nowdate()
				erp_rs.reference_number = rs_doc.reference_number or rs_doc.mvt
				erp_rs.tej_uuid = rs_doc.tej_uuid
				erp_rs.fiscal_year = rs_doc.fiscal_year or str(getdate(rs_doc.posting_date).year)
				erp_rs.payment_date = rs_doc.payment_date
				erp_rs.attachment = rs_doc.attachment
				erp_rs.customer = erp_customer
				erp_rs.payer_name = rs_doc.payer_name or erp_customer
				erp_rs.payer_id_type = rs_doc.payer_id_type or "Matricule fiscal"
				erp_rs.payer_tax_id = rs_doc.payer_tax_id
				erp_rs.payer_address = rs_doc.payer_address
				erp_rs.payer_activity = rs_doc.payer_activity
				erp_rs.beneficiary_name = rs_doc.beneficiary_name or space.title
				erp_rs.beneficiary_id_type = rs_doc.beneficiary_id_type or "Matricule fiscal"
				erp_rs.beneficiary_tax_id = rs_doc.beneficiary_tax_id
				erp_rs.beneficiary_address = rs_doc.beneficiary_address
				erp_rs.beneficiary_activity = rs_doc.beneficiary_activity
				erp_rs.qr_present = rs_doc.qr_present
				erp_rs.qr_payload = rs_doc.qr_payload
				erp_rs.description = f"Sent from Books Space {space_slug} ({rs_doc.mvt})\n{rs_doc.description or ''}".strip()
				erp_rs.sent_by = frappe.session.user
				for line in rs_doc.lines or []:
					erp_rs.append(
						"lines",
						{
							"operation_nature": line.operation_nature,
							"amount_ht": flt(line.amount_ht, 3),
							"tva_due": flt(line.tva_due, 3),
							"amount_ttc": flt(line.amount_ttc, 3),
							"tva_rs": flt(line.tva_rs, 3),
							"rs_rate": flt(line.rs_rate),
							"rs_amount": flt(line.rs_amount, 3),
							"amount_served": flt(line.amount_served, 3),
						},
					)
				erp_rs.insert(ignore_permissions=True)

				rs_doc.db_set(
					{
						"erpnext_rs_vente": erp_rs.name,
						"status": "Sent to Firm",
						"transfer_date": nowdate(),
						"sent_by": frappe.session.user,
						"exercice": target_ex,
					},
					update_modified=True,
				)
				sent.append({"name": name, "erpnext_rs_vente": erp_rs.name, "mvt": erp_rs.mvt})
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
