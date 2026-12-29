import { call } from 'src/web/api';
import type { EnterpriseSpace } from './types';

const BASE = 'frappe_books.custom_modules.enterprise_spaces.space_api';

export interface SpaceAccountRow {
  name: string;
  account_name: string;
  account_number?: string;
  parent_space_account?: string | null;
  root_type: 'Asset' | 'Liability' | 'Equity' | 'Income' | 'Expense';
  account_type?: string;
  is_group: 0 | 1;
}

export interface SpaceModeRow {
  name: string;
  mode_name: string;
  payment_type: string;
  default_account?: string | null;
}

export interface SpaceTaxRow {
  name: string;
  title: string;
  tax_scope: string;
  rows: { account_head: string; description?: string; rate: number }[];
}

export interface SpaceItemRow {
  name: string;
  item_code: string;
  item_name: string;
  item_type: string;
  uom?: string;
  standard_rate: number;
  tax_template?: string | null;
  income_account?: string | null;
  expense_account?: string | null;
}

export interface SpacePartyRow {
  name: string;
  customer_name?: string;
  client_name?: string;
  supplier_name?: string;
  fournisseur_name?: string;
  erpnext_fournisseur?: string | null;
  account?: string | null;
  erpnext_client?: string | null;
  tax_id?: string;
  receivable_account?: string | null;
  payable_account?: string | null;
}

export interface SpaceSettingsDoc {
  name: string;
  space: string;
  company_name: string;
  email?: string;
  country?: string;
  currency?: string;
  fiscal_year_start?: string;
  fiscal_year_end?: string;
  logo?: string | null;
  default_receivable_account?: string | null;
  default_payable_account?: string | null;
  default_income_account?: string | null;
  default_expense_account?: string | null;
  default_cash_account?: string | null;
  default_bank_account?: string | null;
  address?: string;
  tax_id?: string;
  footer_text?: string;
}

export interface SpaceExerciceOption {
  name: string;
  annee?: number;
  libelle?: string;
  date_debut?: string;
  date_fin?: string;
  status?: string;
}

export interface SpaceNumberSeriesRow {
  name: string;
  series_name: string;
  target_doctype: string;
  company_code: string;
  journal_code: string;
  current_value: number;
  is_default: 0 | 1;
  preview: string;
}

export interface SpacePrintFormatRow {
  name: string;
  format_name: string;
  target_doctype: string;
  is_default: 0 | 1;
}

export interface ErpnextCoaRow {
  name: string;
  account_number: string;
  account_name: string;
  parent_chart_of_account?: string | null;
  classe?: string;
  sens?: string;
  is_group: 0 | 1;
  is_standard?: 0 | 1;
  root_type?: string;
  account_type?: string;
}

export interface SpaceBootstrap {
  space: EnterpriseSpace;
  settings: SpaceSettingsDoc;
  exercices: SpaceExerciceOption[];
  active_exercice?: string | null;
  number_series: SpaceNumberSeriesRow[];
  print_formats: SpacePrintFormatRow[];
  accounts: SpaceAccountRow[];
  modes_of_payment: SpaceModeRow[];
  tax_templates: SpaceTaxRow[];
  items: SpaceItemRow[];
  customers: SpacePartyRow[];
  suppliers: SpacePartyRow[];
  erpnext_coa: ErpnextCoaRow[];
}

export interface SpaceDashboardData {
  currency: string;
  precision: number;
  paid_sales: number;
  unpaid_sales: number;
  paid_purchases: number;
  unpaid_purchases: number;
  recent_sales: Record<string, unknown>[];
  recent_purchases: Record<string, unknown>[];
}

export function getSpaceBootstrap(space_slug: string) {
  return call<SpaceBootstrap>(`${BASE}.get_space_bootstrap`, { space_slug });
}

export function listSpaceDocs(
  space_slug: string,
  doctype: string,
  search: string = '',
  exercice?: string | null
) {
  return call<Record<string, unknown>[]>(`${BASE}.list_space_docs`, {
    space_slug,
    doctype,
    search,
    exercice: exercice || undefined,
  });
}

export function getSpaceDoc(space_slug: string, doctype: string, name: string) {
  return call<Record<string, unknown>>(`${BASE}.get_space_doc`, {
    space_slug,
    doctype,
    name,
  });
}

export function saveSpaceDoc(
  space_slug: string,
  doctype: string,
  data: Record<string, unknown>
) {
  return call<Record<string, unknown>>(`${BASE}.save_space_doc`, {
    space_slug,
    doctype,
    data,
  });
}

export function submitSpaceDoc(
  space_slug: string,
  doctype: string,
  name: string
) {
  return call<Record<string, unknown>>(`${BASE}.submit_space_doc`, {
    space_slug,
    doctype,
    name,
  });
}

export function cancelSpaceDoc(
  space_slug: string,
  doctype: string,
  name: string
) {
  return call<Record<string, unknown>>(`${BASE}.cancel_space_doc`, {
    space_slug,
    doctype,
    name,
  });
}

export function deleteSpaceDoc(
  space_slug: string,
  doctype: string,
  name: string
) {
  return call<{ deleted: string }>(`${BASE}.delete_space_doc`, {
    space_slug,
    doctype,
    name,
  });
}

export function createSpaceAccount(payload: {
  space_slug: string;
  account_name: string;
  root_type: string;
  parent_space_account?: string | null;
  account_type?: string;
  is_group?: number;
  account_number?: string;
}) {
  return call<SpaceAccountRow>(`${BASE}.create_space_account`, payload);
}

export function getSpaceDashboard(space_slug: string) {
  return call<SpaceDashboardData>(`${BASE}.get_space_dashboard`, {
    space_slug,
  });
}

export function getSpaceReport(payload: {
  space_slug: string;
  report_name: 'General Ledger' | 'Trial Balance' | 'Balance Sheet';
  from_date?: string;
  to_date?: string;
  account?: string;
}) {
  return call<Record<string, unknown>>(`${BASE}.get_space_report`, payload);
}

export function getSpacePrintHtml(
  space_slug: string,
  doctype: string,
  name: string
) {
  return call<string>(`${BASE}.get_space_print_html`, {
    space_slug,
    doctype,
    name,
  });
}

const RS_BASE = 'frappe_books.custom_modules.enterprise_spaces.rs_vente_service';

export function selectSpaceExercice(space_slug: string, exercice: string) {
  return call<{ active_exercice: string }>(`${BASE}.select_space_exercice`, {
    space_slug,
    exercice,
  });
}

export function previewRsVente(payload: {
  space_slug: string;
  name?: string;
  doc_data?: Record<string, unknown>;
  format_name?: string;
}) {
  return call<{
    html: string;
    pdf_base64: string;
    pdf_error: string;
    format_name: string;
  }>(`${RS_BASE}.preview_rs_vente`, payload);
}

export function renderSpacePrintFormatPreview(payload: {
  space_slug: string;
  target_doctype: string;
  html_code: string;
  css_code?: string;
  doc_name?: string;
}) {
  return call<{ html: string }>(
    `${RS_BASE}.render_space_print_format_preview`,
    payload
  );
}

export interface RsSendDayBucket {
  date: string;
  total: number;
  unsent: number;
  docs: Record<string, unknown>[];
}

export interface RsSendMonthBucket {
  month: string;
  label: string;
  total: number;
  unsent: number;
  days: RsSendDayBucket[];
}

export interface RsSendSummary {
  total_count: number;
  unsent_count: number;
  months: RsSendMonthBucket[];
}

export function getRsVenteSendSummary(
  space_slug: string,
  exercice?: string | null
) {
  return call<RsSendSummary>(`${RS_BASE}.get_rs_vente_send_summary`, {
    space_slug,
    exercice: exercice || undefined,
  });
}

export function sendRsVenteToErpnext(payload: {
  space_slug: string;
  names?: string[];
  exercice?: string | null;
}) {
  return call<{
    sent: { name: string; erpnext_rs_vente: string; mvt: string }[];
    skipped: { name: string; erpnext_rs_vente: string }[];
    errors: { name: string; error: string }[];
  }>(`${RS_BASE}.send_rs_vente_to_erpnext`, payload);
}

const FV_BASE = 'frappe_books.custom_modules.enterprise_spaces.facture_vente_service';

export function previewFactureVente(payload: {
  space_slug: string;
  name?: string;
  doc_data?: Record<string, unknown>;
  format_name?: string;
}) {
  return call<{
    html: string;
    pdf_base64: string;
    pdf_error: string;
    format_name: string;
  }>(`${FV_BASE}.preview_facture_vente`, payload);
}

export function getFactureVenteSendSummary(
  space_slug: string,
  exercice?: string | null
) {
  return call<RsSendSummary>(`${FV_BASE}.get_facture_vente_send_summary`, {
    space_slug,
    exercice: exercice || undefined,
  });
}

export function sendFactureVenteToErpnext(payload: {
  space_slug: string;
  names?: string[];
  exercice?: string | null;
}) {
  return call<{
    sent: { name: string; erpnext_facture_vente: string; mvt: string }[];
    skipped: { name: string; erpnext_facture_vente: string }[];
    errors: { name: string; error: string }[];
  }>(`${FV_BASE}.send_facture_vente_to_erpnext`, payload);
}

const RV_BASE = 'frappe_books.custom_modules.enterprise_spaces.releve_vente_service';

export function previewReleveVente(payload: {
  space_slug: string;
  name?: string;
  doc_data?: Record<string, unknown>;
  format_name?: string;
}) {
  return call<{
    html: string;
    pdf_base64: string;
    pdf_error: string;
    format_name: string;
  }>(`${RV_BASE}.preview_releve_vente`, payload);
}

export function getReleveVenteSendSummary(
  space_slug: string,
  exercice?: string | null
) {
  return call<RsSendSummary>(`${RV_BASE}.get_releve_vente_send_summary`, {
    space_slug,
    exercice: exercice || undefined,
  });
}

export function sendReleveVenteToErpnext(payload: {
  space_slug: string;
  names?: string[];
  exercice?: string | null;
}) {
  return call<{
    sent: { name: string; erpnext_releve_vente: string; mvt: string }[];
    skipped: { name: string; erpnext_releve_vente: string }[];
    errors: { name: string; error: string }[];
  }>(`${RV_BASE}.send_releve_vente_to_erpnext`, payload);
}

export function syncSpaceClientToErpnext(space_slug: string, name: string) {
  return call<Record<string, unknown>>(`${BASE}.sync_space_client_to_erpnext`, {
    space_slug,
    name,
  });
}

const AC_BASE = 'frappe_books.custom_modules.enterprise_spaces.achat_service';

export function previewRsAchat(payload: { space_slug: string; name?: string; doc_data?: Record<string, unknown>; format_name?: string }) {
  return call<{ html: string; pdf_base64: string; pdf_error: string; format_name: string }>(`${AC_BASE}.preview_rs_achat`, payload);
}
export function getRsAchatSendSummary(space_slug: string, exercice?: string | null) {
  return call<RsSendSummary>(`${AC_BASE}.get_rs_achat_send_summary`, { space_slug, exercice: exercice || undefined });
}
export function sendRsAchatToErpnext(payload: { space_slug: string; names?: string[]; exercice?: string | null }) {
  return call<{ sent: { name: string; erpnext_doc: string; mvt: string }[]; skipped: { name: string; erpnext_doc: string }[]; errors: { name: string; error: string }[] }>(`${AC_BASE}.send_rs_achat_to_erpnext`, payload);
}

export function previewFactureAchat(payload: { space_slug: string; name?: string; doc_data?: Record<string, unknown>; format_name?: string }) {
  return call<{ html: string; pdf_base64: string; pdf_error: string; format_name: string }>(`${AC_BASE}.preview_facture_achat`, payload);
}
export function getFactureAchatSendSummary(space_slug: string, exercice?: string | null) {
  return call<RsSendSummary>(`${AC_BASE}.get_facture_achat_send_summary`, { space_slug, exercice: exercice || undefined });
}
export function sendFactureAchatToErpnext(payload: { space_slug: string; names?: string[]; exercice?: string | null }) {
  return call<{ sent: { name: string; erpnext_doc: string; mvt: string }[]; skipped: { name: string; erpnext_doc: string }[]; errors: { name: string; error: string }[] }>(`${AC_BASE}.send_facture_achat_to_erpnext`, payload);
}

export function previewReleveAchat(payload: { space_slug: string; name?: string; doc_data?: Record<string, unknown>; format_name?: string }) {
  return call<{ html: string; pdf_base64: string; pdf_error: string; format_name: string }>(`${AC_BASE}.preview_releve_achat`, payload);
}
export function getReleveAchatSendSummary(space_slug: string, exercice?: string | null) {
  return call<RsSendSummary>(`${AC_BASE}.get_releve_achat_send_summary`, { space_slug, exercice: exercice || undefined });
}
export function sendReleveAchatToErpnext(payload: { space_slug: string; names?: string[]; exercice?: string | null }) {
  return call<{ sent: { name: string; erpnext_doc: string; mvt: string }[]; skipped: { name: string; erpnext_doc: string }[]; errors: { name: string; error: string }[] }>(`${AC_BASE}.send_releve_achat_to_erpnext`, payload);
}

export function syncSpaceFournisseurToErpnext(space_slug: string, name: string) {
  return call<Record<string, unknown>>(`${AC_BASE}.sync_space_fournisseur_to_erpnext`, { space_slug, name });
}

export function createReleveVenteFromInvoices(payload: {
  space_slug: string;
  invoice_names: string[];
  period_label?: string;
  exercice?: string | null;
}) {
  return call<{ name: string; mvt: string; row_count: number; total_ttc: number }>(
    `${RV_BASE}.create_releve_vente_from_invoices`,
    payload
  );
}

export function createReleveAchatFromInvoices(payload: {
  space_slug: string;
  invoice_names: string[];
  period_label?: string;
  exercice?: string | null;
}) {
  return call<{ name: string; mvt: string; row_count: number; total_ttc: number }>(
    `${AC_BASE}.create_releve_achat_from_invoices`,
    payload
  );
}
