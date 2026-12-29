# Copyright (c) 2026, Axeane Kompta and contributors
# For license information, please see license.txt

"""Achat services: RS Achat, Facture Achat, Releve Achat previews, summaries, and ERPNext bridges."""

from __future__ import annotations

import base64
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from frappe_books.custom_modules.enterprise_spaces.context import require_space_access

DEFAULT_RS_ACHAT_JINJA = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8" /><style>
@page { size: A4 portrait; margin: 10mm; }
body { margin: 0; font-family: Arial, sans-serif; font-size: 11px; color: #111827; background: #fff; }
.sheet { max-width: 820px; margin: 0 auto; padding: 24px 28px; }
.tbl { width: 100%; border-collapse: collapse; margin-bottom: 12px; }
.tbl th, .tbl td { border: 1px solid #1f2937; padding: 5px 7px; }
.hdr { background: #dde3ec; font-weight: 700; text-align: center; }
.num { text-align: right; white-space: nowrap; }
</style></head><body><main class="sheet">
<div style="display:flex;justify-content:space-between;margin-bottom:14px;">
  <div><div>REPUBLIQUE TUNISIENNE</div><div>MINISTERE DES FINANCES</div></div>
  <strong>{{ doc.mvt or doc.name }}</strong>
</div>
<div style="text-align:center;font-weight:700;margin-bottom:12px;">CERTIFICAT DE RETENUE A LA SOURCE — ACHAT</div>
<table class="tbl"><thead><tr><th colspan="2" class="hdr">Payeur (Notre Société)</th></tr></thead>
<tbody>
<tr><td style="width:34%;font-weight:700;">Identifiant</td><td>{{ doc.payer_tax_id or "" }}</td></tr>
<tr><td style="font-weight:700;">Raison sociale</td><td>{{ doc.payer_name or space.title }}</td></tr>
<tr><td style="font-weight:700;">Adresse</td><td>{{ doc.payer_address or "" }}</td></tr>
</tbody></table>
<table class="tbl"><thead><tr><th colspan="2" class="hdr">Bénéficiaire (Fournisseur)</th></tr></thead>
<tbody>
<tr><td style="width:34%;font-weight:700;">Identifiant</td><td>{{ doc.beneficiary_tax_id or "" }}</td></tr>
<tr><td style="font-weight:700;">Raison sociale</td><td>{{ doc.beneficiary_name or "" }}</td></tr>
<tr><td style="font-weight:700;">Adresse</td><td>{{ doc.beneficiary_address or "" }}</td></tr>
</tbody></table>
<table class="tbl"><thead><tr><th class="hdr">Nature</th><th class="hdr">HT</th><th class="hdr">TVA</th><th class="hdr">TTC</th><th class="hdr">Taux</th><th class="hdr">Retenue</th><th class="hdr">Net Servi</th></tr></thead>
<tbody>{% for r in doc.lines or [] %}<tr><td>{{ r.operation_nature or "" }}</td><td class="num">{{ "%.3f"|format(r.amount_ht or 0) }}</td><td class="num">{{ "%.3f"|format(r.tva_due or 0) }}</td><td class="num">{{ "%.3f"|format(r.amount_ttc or 0) }}</td><td class="num">{{ "%.1f"|format(r.rs_rate or 0) }}%</td><td class="num">{{ "%.3f"|format(r.rs_amount or 0) }}</td><td class="num">{{ "%.3f"|format(r.amount_served or 0) }}</td></tr>{% endfor %}</tbody>
<tfoot><tr class="hdr"><td colspan="3">Total</td><td class="num">{{ "%.3f"|format(doc.total_ttc or 0) }}</td><td></td><td class="num">{{ "%.3f"|format(doc.total_retenue or 0) }}</td><td class="num">{{ "%.3f"|format(doc.total_servi or 0) }}</td></tr></tfoot>
</table></main></body></html>"""

DEFAULT_FACTURE_ACHAT_JINJA = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8" /><style>
@page { size: A4 portrait; margin: 10mm; }
body { margin: 0; font-family: Arial, sans-serif; font-size: 11px; color: #111827; background: #fff; }
.sheet { max-width: 820px; margin: 0 auto; padding: 24px 28px; }
.tbl { width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 10.5px; }
.tbl th, .tbl td { border: 1px solid #1f2937; padding: 5px 6px; }
.tbl th { background: #dde3ec; font-weight: 700; text-align: center; }
.num { text-align: right; white-space: nowrap; }
</style></head><body><main class="sheet">
<div style="display:flex;justify-content:space-between;border-bottom:2px solid #1f2937;padding-bottom:10px;margin-bottom:14px;">
  <div><div style="font-size:14px;font-weight:700;">{{ doc.supplier_name_ocr or doc.supplier or "" }}</div><div>MF : {{ doc.supplier_mf or "—" }}</div><div>{{ doc.supplier_address or "" }}</div></div>
  <div style="text-align:right;"><div style="font-size:17px;font-weight:700;">FACTURE D'ACHAT</div><div><strong>N° :</strong> {{ doc.reference_number or doc.mvt }}</div><div><strong>Date :</strong> {{ doc.posting_date or "" }}</div></div>
</div>
<table class="tbl"><thead><tr><th>Réf.</th><th>Désignation</th><th>Qté</th><th>PU Brut HT</th><th>Rem%</th><th>Net HT</th><th>DC%</th><th>TVA%</th><th>TTC</th></tr></thead>
<tbody>{% for r in doc.items or [] %}<tr><td>{{ r.ref or "" }}</td><td>{{ r.designation or "" }}</td><td class="num">{{ "%.2f"|format(r.qty or 0) }}</td><td class="num">{{ "%.3f"|format(r.pu_brut or 0) }}</td><td class="num">{{ "%.1f"|format(r.rem_pct or 0) }}%</td><td class="num">{{ "%.3f"|format(r.net_ht or 0) }}</td><td class="num">{{ "%.1f"|format(r.dc_pct or 0) }}%</td><td class="num">{{ "%.1f"|format(r.tva_pct or 0) }}%</td><td class="num">{{ "%.3f"|format(r.total_ttc or 0) }}</td></tr>{% endfor %}</tbody></table>
<table class="tbl" style="width:280px;margin-left:auto;">
<tr><td>TOTAL BRUT HT</td><td class="num">{{ "%.3f"|format(doc.total_brut_ht or 0) }}</td></tr>
<tr><td>TOTAL REMISE</td><td class="num">{{ "%.3f"|format(doc.total_remise or 0) }}</td></tr>
<tr><td>NET HT</td><td class="num">{{ "%.3f"|format(doc.total_net_ht or 0) }}</td></tr>
<tr><td>DC</td><td class="num">{{ "%.3f"|format(doc.total_dc or 0) }}</td></tr>
<tr><td>TOTAL TVA</td><td class="num">{{ "%.3f"|format(doc.total_tva or 0) }}</td></tr>
<tr><td>TIMBRE</td><td class="num">{{ "%.3f"|format(doc.timbre_fiscal or 0) }}</td></tr>
<tr style="background:#dde3ec;font-weight:700;"><td>TOTAL TTC</td><td class="num">{{ "%.3f"|format(doc.total_ttc or 0) }} TND</td></tr>
</table></main></body></html>"""

DEFAULT_RELEVE_ACHAT_JINJA = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8" /><style>
@page { size: A4 landscape; margin: 10mm; }
body { margin: 0; font-family: Arial, sans-serif; font-size: 10.5px; color: #111827; background: #fff; }
.sheet { margin: 0 auto; padding: 18px 22px; }
.tbl { width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 10px; }
.tbl th, .tbl td { border: 1px solid #1f2937; padding: 4px 6px; }
.tbl th { background: #dde3ec; font-weight: 700; text-align: center; }
.num { text-align: right; white-space: nowrap; }
</style></head><body><main class="sheet">
<div style="display:flex;justify-content:space-between;border-bottom:2px solid #1f2937;padding-bottom:8px;margin-bottom:12px;">
  <div><strong>{{ space.title }}</strong> · Période : {{ doc.period_label or "—" }}</div>
  <div><strong>RELEVE DES ACHATS</strong> · {{ doc.mvt or doc.name }} · {{ doc.posting_date or "" }}</div>
</div>
<table class="tbl"><thead><tr><th>Date</th><th>Code Frs</th><th>Fournisseur</th><th>Opération</th><th>Référence</th><th>Net HT</th><th>TVA%</th><th>TVA Déd.</th><th>TTC</th><th>RS ≥ 1000</th></tr></thead>
<tbody>{% for r in doc.lines or [] %}<tr><td>{{ r.date or "" }}</td><td>{{ r.supplier_code or "" }}</td><td>{{ r.supplier_name or "" }}</td><td>{{ r.operation or "" }}</td><td>{{ r.reference or "" }}</td><td class="num">{{ "%.3f"|format(r.net_ht or 0) }}</td><td class="num">{{ "%.1f"|format(r.tva_pct or 0) }}%</td><td class="num">{{ "%.3f"|format(r.tva_deductible or 0) }}</td><td class="num">{{ "%.3f"|format(r.ttc or 0) }}</td><td style="text-align:center;">{{ "Oui" if r.rs_eligible else "" }}</td></tr>{% endfor %}</tbody>
<tfoot><tr style="background:#dde3ec;font-weight:700;"><td colspan="5">Totaux ({{ doc.row_count or 0 }} lignes · {{ doc.rs_eligible_count or 0 }} éligibles RS)</td><td class="num">{{ "%.3f"|format(doc.total_ht or 0) }}</td><td></td><td class="num">{{ "%.3f"|format(doc.total_tva or 0) }}</td><td class="num">{{ "%.3f"|format(doc.total_ttc or 0) }}</td><td></td></tr></tfoot>
</table></main></body></html>"""


def ensure_achat_defaults(space_slug: str) -> None:
	company_code = str(frappe.db.get_value("Books Space", space_slug, "entreprise") or space_slug).upper()
	if frappe.db.table_exists("Space Number Series"):
		for sname, dt, jc in (
			("RS Achat Default", "Space RS Achat", "RS"),
			("Facture Achat Default", "Space Purchase Invoice", "AC"),
			("Releve Achat Default", "Space Releve Achat", "AC"),
		):
			if not frappe.db.exists("Space Number Series", {"space": space_slug, "target_doctype": dt}):
				frappe.get_doc({
					"doctype": "Space Number Series",
					"space": space_slug,
					"series_name": sname,
					"target_doctype": dt,
					"company_code": company_code,
					"journal_code": jc,
					"include_year": 1,
					"digits": 5,
					"current_value": 0,
					"is_default": 1,
				}).insert(ignore_permissions=True)
	if frappe.db.table_exists("Space Print Format"):
		for fname, dt, tpl in (
			("RS Achat Certificat TEJ", "Space RS Achat", DEFAULT_RS_ACHAT_JINJA),
			("Facture Achat Standard", "Space Purchase Invoice", DEFAULT_FACTURE_ACHAT_JINJA),
			("Releve Achat Standard", "Space Releve Achat", DEFAULT_RELEVE_ACHAT_JINJA),
		):
			if not frappe.db.exists("Space Print Format", {"space": space_slug, "target_doctype": dt}):
				frappe.get_doc({
					"doctype": "Space Print Format",
					"space": space_slug,
					"format_name": fname,
					"target_doctype": dt,
					"is_default": 1,
					"html_code": tpl,
					"css_code": "",
				}).insert(ignore_permissions=True)


def _preview_doc(space_slug: str, doctype: str, default_tpl: str, landscape: bool, name: str = "", doc_data: dict | None = None, format_name: str = "") -> dict:
	from frappe.utils.pdf import get_pdf

	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug).as_dict()
	if doc_data:
		doc_dict = dict(doc_data)
		doc_dict["space"] = space_slug
	elif name:
		doc = frappe.get_doc(doctype, name)
		if doc.space != space_slug:
			frappe.throw(_("Document does not belong to this space."), frappe.PermissionError)
		doc_dict = doc.as_dict()
	else:
		frappe.throw(_("No document provided."))

	tpl_doc = None
	if format_name and frappe.db.exists("Space Print Format", format_name):
		tpl_doc = frappe.get_doc("Space Print Format", format_name)
	else:
		dn = frappe.db.get_value("Space Print Format", {"space": space_slug, "target_doctype": doctype, "is_default": 1}, "name") or frappe.db.get_value("Space Print Format", {"space": space_slug, "target_doctype": doctype}, "name")
		if dn:
			tpl_doc = frappe.get_doc("Space Print Format", dn)

	template = tpl_doc.html_code if tpl_doc and tpl_doc.html_code else default_tpl
	if tpl_doc and tpl_doc.css_code:
		template = f"<style>{tpl_doc.css_code}</style>\n{template}"

	html = frappe.render_template(template, {"doc": frappe._dict(doc_dict), "space": frappe._dict(space)})
	pdf_base64 = ""
	pdf_error = ""
	try:
		opts = {"page-size": "A4", "orientation": "Landscape"} if landscape else {"page-size": "A4"}
		pdf_base64 = base64.b64encode(get_pdf(html, options=opts)).decode("ascii")
	except Exception as exc:
		pdf_error = str(exc).splitlines()[0][:240]
	return {"html": html, "pdf_base64": pdf_base64, "pdf_error": pdf_error, "format_name": tpl_doc.format_name if tpl_doc else doctype}


def _send_summary(space_slug: str, doctype: str, erp_field: str, extra_fields: list[str], exercice: str | None = None) -> dict:
	require_space_access(space_slug)
	filters: dict = {"space": space_slug}
	if exercice:
		filters["exercice"] = exercice
	docs = frappe.get_all(doctype, filters=filters, fields=["name", "mvt", "posting_date", "status", erp_field, *extra_fields], order_by="posting_date desc, creation desc", limit_page_length=500)
	by_month: dict[str, dict] = {}
	for d in docs:
		dt = getdate(d["posting_date"])
		mkey, mlabel, dkey = dt.strftime("%Y-%m"), dt.strftime("%B %Y"), dt.strftime("%Y-%m-%d")
		if mkey not in by_month:
			by_month[mkey] = {"month": mkey, "label": mlabel, "total": 0, "unsent": 0, "days": defaultdict(lambda: {"date": "", "total": 0, "unsent": 0, "docs": []})}
		by_month[mkey]["total"] += 1
		is_unsent = not d.get(erp_field)
		if is_unsent:
			by_month[mkey]["unsent"] += 1
		db = by_month[mkey]["days"][dkey]
		db["date"] = dkey
		db["total"] += 1
		if is_unsent:
			db["unsent"] += 1
		db["docs"].append(d)
	months = [{"month": k, "label": by_month[k]["label"], "total": by_month[k]["total"], "unsent": by_month[k]["unsent"], "days": [by_month[k]["days"][dk] for dk in sorted(by_month[k]["days"].keys(), reverse=True)]} for k in sorted(by_month.keys(), reverse=True)]
	return {"total_count": len(docs), "unsent_count": sum(1 for d in docs if not d.get(erp_field)), "months": months}


def _resolve_erpnext_supplier(name_hint: str | None) -> str:
	name = (name_hint or "Fournisseur Divers").strip()
	existing = frappe.db.get_value("Supplier", {"supplier_name": name}, "name") or frappe.db.get_value("Supplier", name, "name")
	if existing:
		return existing
	sup = frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_type": "Company"})
	sup.insert(ignore_permissions=True)
	return sup.name


def _pick_open_exercice(entreprise: str, posting_date, preferred: str | None = None) -> str:
	if preferred and frappe.db.exists("Exercice", {"name": preferred, "entreprise": entreprise}):
		return preferred
	ex = frappe.db.get_value("Exercice", {"entreprise": entreprise, "status": "Ouvert", "date_debut": ("<=", posting_date), "date_fin": (">=", posting_date)}, "name")
	if ex:
		return ex
	ex = frappe.db.get_value("Exercice", {"entreprise": entreprise, "status": "Ouvert"}, "name", order_by="date_debut desc")
	if not ex:
		frappe.throw(_("No open Exercice found in ERPNext for Entreprise {0}.").format(entreprise))
	return ex


@frappe.whitelist(methods=["POST"])
def preview_rs_achat(space_slug: str, name: str = "", doc_data: dict | None = None, format_name: str = "") -> dict:
	return _preview_doc(space_slug, "Space RS Achat", DEFAULT_RS_ACHAT_JINJA, False, name, doc_data, format_name)


@frappe.whitelist()
def get_rs_achat_send_summary(space_slug: str, exercice: str | None = None) -> dict:
	return _send_summary(space_slug, "Space RS Achat", "erpnext_rs_achat", ["beneficiary_name", "total_retenue"], exercice)


@frappe.whitelist(methods=["POST"])
def send_rs_achat_to_erpnext(space_slug: str, names: list[str] | None = None, exercice: str | None = None) -> dict:
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug)
	if not space.entreprise or not frappe.db.exists("Entreprise", space.entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))
	targets = names or frappe.get_all("Space RS Achat", filters={"space": space_slug, "erpnext_rs_achat": ("is", "not set"), **({"exercice": exercice} if exercice else {})}, pluck="name")
	prev_ent, prev_ex = frappe.defaults.get_user_default("axeane_entreprise"), frappe.defaults.get_user_default("axeane_exercice")
	sent, skipped, errors = [], [], []
	try:
		for nm in targets:
			d = frappe.get_doc("Space RS Achat", nm)
			if d.space != space_slug:
				continue
			if d.erpnext_rs_achat and frappe.db.exists("RS Achat", d.erpnext_rs_achat):
				skipped.append({"name": nm, "erpnext_doc": d.erpnext_rs_achat})
				continue
			try:
				tex = _pick_open_exercice(space.entreprise, d.posting_date, exercice or d.exercice)
				frappe.defaults.set_user_default("axeane_entreprise", space.entreprise)
				frappe.defaults.set_user_default("axeane_exercice", tex)
				erp = frappe.new_doc("RS Achat")
				erp.entreprise, erp.exercice = space.entreprise, tex
				erp.posting_date, erp.transfer_date = d.posting_date, nowdate()
				erp.reference_number, erp.tej_uuid, erp.fiscal_year, erp.payment_date = d.reference_number or d.mvt, d.tej_uuid, d.fiscal_year or str(getdate(d.posting_date).year), d.payment_date
				erp.attachment, erp.sent_by = d.attachment, frappe.session.user
				erp.supplier = _resolve_erpnext_supplier(d.beneficiary_name or d.supplier)
				for fld in ("payer_name", "payer_id_type", "payer_tax_id", "payer_address", "payer_activity", "beneficiary_name", "beneficiary_id_type", "beneficiary_tax_id", "beneficiary_address", "beneficiary_activity", "qr_present", "qr_payload"):
					erp.set(fld, d.get(fld))
				erp.description = f"Sent from Books Space {space_slug} ({d.mvt})\n{d.description or ''}".strip()
				for l in d.lines or []:
					erp.append("lines", {"operation_nature": l.operation_nature, "amount_ht": flt(l.amount_ht, 3), "tva_due": flt(l.tva_due, 3), "amount_ttc": flt(l.amount_ttc, 3), "tva_rs": flt(l.tva_rs, 3), "rs_rate": flt(l.rs_rate), "rs_amount": flt(l.rs_amount, 3), "amount_served": flt(l.amount_served, 3)})
				erp.insert(ignore_permissions=True)
				d.db_set({"erpnext_rs_achat": erp.name, "status": "Sent to Firm", "transfer_date": nowdate(), "sent_by": frappe.session.user, "exercice": tex}, update_modified=True)
				sent.append({"name": nm, "erpnext_doc": erp.name, "mvt": erp.mvt})
			except Exception as exc:
				errors.append({"name": nm, "error": str(exc)})
	finally:
		frappe.defaults.set_user_default("axeane_entreprise", prev_ent) if prev_ent else frappe.defaults.clear_user_default("axeane_entreprise")
		frappe.defaults.set_user_default("axeane_exercice", prev_ex) if prev_ex else frappe.defaults.clear_user_default("axeane_exercice")
	return {"sent": sent, "skipped": skipped, "errors": errors}


@frappe.whitelist(methods=["POST"])
def preview_facture_achat(space_slug: str, name: str = "", doc_data: dict | None = None, format_name: str = "") -> dict:
	return _preview_doc(space_slug, "Space Purchase Invoice", DEFAULT_FACTURE_ACHAT_JINJA, False, name, doc_data, format_name)


@frappe.whitelist()
def get_facture_achat_send_summary(space_slug: str, exercice: str | None = None) -> dict:
	return _send_summary(space_slug, "Space Purchase Invoice", "erpnext_facture_achat", ["supplier_name_ocr", "total_ttc"], exercice)


@frappe.whitelist(methods=["POST"])
def send_facture_achat_to_erpnext(space_slug: str, names: list[str] | None = None, exercice: str | None = None) -> dict:
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug)
	if not space.entreprise or not frappe.db.exists("Entreprise", space.entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))
	targets = names or frappe.get_all("Space Purchase Invoice", filters={"space": space_slug, "erpnext_facture_achat": ("is", "not set"), **({"exercice": exercice} if exercice else {})}, pluck="name")
	prev_ent, prev_ex = frappe.defaults.get_user_default("axeane_entreprise"), frappe.defaults.get_user_default("axeane_exercice")
	sent, skipped, errors = [], [], []
	try:
		for nm in targets:
			d = frappe.get_doc("Space Purchase Invoice", nm)
			if d.space != space_slug:
				continue
			if d.erpnext_facture_achat and frappe.db.exists("Facture Achat", d.erpnext_facture_achat):
				skipped.append({"name": nm, "erpnext_doc": d.erpnext_facture_achat})
				continue
			try:
				tex = _pick_open_exercice(space.entreprise, d.posting_date, exercice or d.exercice)
				frappe.defaults.set_user_default("axeane_entreprise", space.entreprise)
				frappe.defaults.set_user_default("axeane_exercice", tex)
				erp = frappe.new_doc("Facture Achat")
				erp.entreprise, erp.exercice = space.entreprise, tex
				erp.posting_date, erp.due_date, erp.transfer_date = d.posting_date, d.due_date, nowdate()
				erp.reference_number = d.reference_number or d.mvt
				for fld in ("doc_subtype", "order_ref", "internal_stamp", "truck_code", "attachment", "supplier_name_ocr", "supplier_mf", "supplier_ets", "supplier_address", "client_name", "client_mf", "client_code", "client_address", "payment_mode", "amount_words"):
					erp.set(fld, d.get(fld))
				erp.supplier = _resolve_erpnext_supplier(d.supplier_name_ocr or d.supplier)
				erp.timbre_fiscal = flt(d.timbre_fiscal, 3)
				erp.sent_by = frappe.session.user
				erp.description = f"Sent from Books Space {space_slug} ({d.mvt})\n{d.description or ''}".strip()
				for r in d.items or []:
					erp.append("items", {"ref": r.ref, "designation": r.designation, "unit": r.unit, "qty": flt(r.qty), "pu_brut": flt(r.pu_brut, 3), "rem_pct": flt(r.rem_pct), "net_ht": flt(r.net_ht, 3), "dc_pct": flt(r.dc_pct), "tva_pct": flt(r.tva_pct), "total_ttc": flt(r.total_ttc, 3)})
				for t in d.taxes or []:
					erp.append("taxes", {"rate": flt(t.rate), "base_amount": flt(t.base_amount, 3), "tax_amount": flt(t.tax_amount, 3)})
				erp.insert(ignore_permissions=True)
				d.db_set({"erpnext_facture_achat": erp.name, "transfer_date": nowdate(), "sent_by": frappe.session.user, "exercice": tex}, update_modified=True)
				sent.append({"name": nm, "erpnext_doc": erp.name, "mvt": erp.mvt})
			except Exception as exc:
				errors.append({"name": nm, "error": str(exc)})
	finally:
		frappe.defaults.set_user_default("axeane_entreprise", prev_ent) if prev_ent else frappe.defaults.clear_user_default("axeane_entreprise")
		frappe.defaults.set_user_default("axeane_exercice", prev_ex) if prev_ex else frappe.defaults.clear_user_default("axeane_exercice")
	return {"sent": sent, "skipped": skipped, "errors": errors}


@frappe.whitelist(methods=["POST"])
def preview_releve_achat(space_slug: str, name: str = "", doc_data: dict | None = None, format_name: str = "") -> dict:
	return _preview_doc(space_slug, "Space Releve Achat", DEFAULT_RELEVE_ACHAT_JINJA, True, name, doc_data, format_name)


@frappe.whitelist()
def get_releve_achat_send_summary(space_slug: str, exercice: str | None = None) -> dict:
	return _send_summary(space_slug, "Space Releve Achat", "erpnext_releve_achat", ["period_label", "total_ttc"], exercice)


@frappe.whitelist(methods=["POST"])
def send_releve_achat_to_erpnext(space_slug: str, names: list[str] | None = None, exercice: str | None = None) -> dict:
	require_space_access(space_slug)
	space = frappe.get_doc("Books Space", space_slug)
	if not space.entreprise or not frappe.db.exists("Entreprise", space.entreprise):
		frappe.throw(_("This space is not linked to an ERPNext Entreprise."))
	targets = names or frappe.get_all("Space Releve Achat", filters={"space": space_slug, "erpnext_releve_achat": ("is", "not set"), **({"exercice": exercice} if exercice else {})}, pluck="name")
	prev_ent, prev_ex = frappe.defaults.get_user_default("axeane_entreprise"), frappe.defaults.get_user_default("axeane_exercice")
	sent, skipped, errors = [], [], []
	try:
		for nm in targets:
			d = frappe.get_doc("Space Releve Achat", nm)
			if d.space != space_slug:
				continue
			if d.erpnext_releve_achat and frappe.db.exists("Releve Achat", d.erpnext_releve_achat):
				skipped.append({"name": nm, "erpnext_doc": d.erpnext_releve_achat})
				continue
			try:
				tex = _pick_open_exercice(space.entreprise, d.posting_date, exercice or d.exercice)
				frappe.defaults.set_user_default("axeane_entreprise", space.entreprise)
				frappe.defaults.set_user_default("axeane_exercice", tex)
				erp = frappe.new_doc("Releve Achat")
				erp.entreprise, erp.exercice = space.entreprise, tex
				erp.posting_date, erp.transfer_date = d.posting_date, nowdate()
				erp.reference_number = d.reference_number or d.mvt
				erp.period_label, erp.page_count, erp.attachment = d.period_label, d.page_count, d.attachment
				erp.supplier = _resolve_erpnext_supplier(d.supplier)
				erp.row_count, erp.total_ht, erp.total_tva, erp.total_ttc, erp.rs_eligible_count = d.row_count, flt(d.total_ht, 3), flt(d.total_tva, 3), flt(d.total_ttc, 3), d.rs_eligible_count
				erp.sent_by = frappe.session.user
				erp.description = f"Sent from Books Space {space_slug} ({d.mvt})\n{d.description or ''}".strip()
				for r in d.lines or []:
					erp.append("lines", {"supplier_code": r.supplier_code, "supplier_name": r.supplier_name, "operation": r.operation or "Facture", "reference": r.reference, "date": r.date or d.posting_date, "net_ht": flt(r.net_ht, 3), "tva_pct": flt(r.tva_pct), "tva_deductible": flt(r.tva_deductible, 3), "ttc": flt(r.ttc, 3), "rs_eligible": 1 if r.rs_eligible else 0})
				erp.insert(ignore_permissions=True)
				d.db_set({"erpnext_releve_achat": erp.name, "status": "Sent to Firm", "transfer_date": nowdate(), "sent_by": frappe.session.user, "exercice": tex}, update_modified=True)
				sent.append({"name": nm, "erpnext_doc": erp.name, "mvt": erp.mvt})
			except Exception as exc:
				errors.append({"name": nm, "error": str(exc)})
	finally:
		frappe.defaults.set_user_default("axeane_entreprise", prev_ent) if prev_ent else frappe.defaults.clear_user_default("axeane_entreprise")
		frappe.defaults.set_user_default("axeane_exercice", prev_ex) if prev_ex else frappe.defaults.clear_user_default("axeane_exercice")
	return {"sent": sent, "skipped": skipped, "errors": errors}


@frappe.whitelist(methods=["POST"])
def sync_space_fournisseur_to_erpnext(space_slug: str, name: str) -> dict:
	require_space_access(space_slug)
	doc = frappe.get_doc("Space Fournisseur", name)
	if doc.space != space_slug:
		frappe.throw(_("Document does not belong to this space."), frappe.PermissionError)
	if doc.erpnext_fournisseur and frappe.db.exists("Fournisseur", doc.erpnext_fournisseur):
		return doc.as_dict()
	if not doc.account:
		frappe.throw(_("Select an ERPNext 401* Chart of Account before sending to ERPNext."))
	existing = frappe.db.get_value("Fournisseur", {"fournisseur_name": doc.fournisseur_name}, "name") or frappe.db.get_value("Fournisseur", {"account": doc.account}, "name")
	if existing:
		doc.db_set("erpnext_fournisseur", existing, update_modified=True)
		return doc.as_dict()
	erp_sup = frappe.get_doc({"doctype": "Fournisseur", "account": doc.account, "fournisseur_name": doc.fournisseur_name, "tax_id": doc.tax_id})
	erp_sup.insert(ignore_permissions=True)
	doc.db_set("erpnext_fournisseur", erp_sup.name, update_modified=True)
	return doc.as_dict()

@frappe.whitelist(methods=["POST"])
def create_releve_achat_from_invoices(
	space_slug: str,
	invoice_names: list[str] | str,
	period_label: str = "",
	exercice: str | None = None,
) -> dict:
	"""Create a Space Releve Achat grouping the selected Space Purchase Invoices."""
	import json

	require_space_access(space_slug)
	if isinstance(invoice_names, str):
		invoice_names = json.loads(invoice_names)
	names = list(dict.fromkeys(str(n).strip() for n in (invoice_names or []) if str(n).strip()))
	if not names:
		frappe.throw(_("Select at least one Facture Achat."))

	invoices = []
	for name in names:
		if not frappe.db.exists("Space Purchase Invoice", {"name": name, "space": space_slug}):
			frappe.throw(_("Facture Achat {0} not found in this space.").format(name))
		invoices.append(frappe.get_doc("Space Purchase Invoice", name))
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
	suppliers = {d.supplier for d in invoices if d.supplier}
	common_supplier = next(iter(suppliers)) if len(suppliers) == 1 else None

	lines = []
	for inv in invoices:
		net_ht = flt(inv.total_net_ht, 3) or flt(inv.total_brut_ht, 3) or flt(inv.net_total, 3)
		tva = flt(inv.total_tva, 3) or flt(inv.total_taxes, 3)
		ttc = flt(inv.total_ttc, 3) or flt(inv.grand_total, 3) or flt(net_ht + tva, 3)
		tva_pct = round((tva / net_ht) * 100.0, 2) if net_ht else 0.0
		lines.append({
			"supplier_code": inv.supplier or "",
			"supplier_name": inv.supplier_name_ocr or inv.supplier or "",
			"operation": "Facture",
			"reference": inv.reference_number or inv.mvt or inv.name,
			"date": inv.posting_date,
			"net_ht": net_ht,
			"tva_pct": tva_pct,
			"tva_deductible": tva,
			"ttc": ttc,
			"rs_eligible": 1 if abs(ttc) >= 1000.0 else 0,
		})

	doc = frappe.get_doc({
		"doctype": "Space Releve Achat",
		"space": space_slug,
		"posting_date": posting_date,
		"exercice": resolved_ex,
		"period_label": period_label,
		"supplier": common_supplier,
		"status": "Draft",
		"description": _("Generated from Facture Achat: {0}").format(", ".join(d.mvt or d.name for d in invoices)),
		"lines": lines,
	})
	doc.insert()
	return {
		"name": doc.name,
		"mvt": doc.mvt,
		"row_count": doc.row_count,
		"total_ttc": doc.total_ttc,
	}
