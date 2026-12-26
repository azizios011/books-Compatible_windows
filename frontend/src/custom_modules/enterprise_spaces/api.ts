import { call } from 'src/web/api';
import type { AvailableEntreprise, EnterpriseSpace } from './types';

const BASE = 'frappe_books.custom_modules.enterprise_spaces.api';

export function listSpaces(status: string = 'all', search: string = '') {
  return call<EnterpriseSpace[]>(`${BASE}.list_spaces`, { status, search });
}

export function listAvailableEntreprises(search: string = '') {
  return call<AvailableEntreprise[]>(`${BASE}.list_available_entreprises`, {
    search,
  });
}

export function getSpace(space_slug: string) {
  return call<EnterpriseSpace>(`${BASE}.get_space`, { space_slug });
}

export function createSpace(payload: {
  entreprise: string;
  email?: string;
  bank_name?: string;
  chart_of_accounts?: string;
  space_slug?: string;
}) {
  return call<EnterpriseSpace>(`${BASE}.create_space`, payload);
}

export function toggleSpaceStatus(
  space_slug: string,
  status: 'Active' | 'Archived'
) {
  return call<EnterpriseSpace>(`${BASE}.toggle_space_status`, {
    space_slug,
    status,
  });
}

export function activateSpace(space_slug: string) {
  return call<EnterpriseSpace>(`${BASE}.activate_space`, { space_slug });
}

export function addSpaceUser(
  space_slug: string,
  user: string,
  access_level: 'Enterprise Client' | 'Firm Accountant' | 'Space Admin'
) {
  return call<EnterpriseSpace>(`${BASE}.add_space_user`, {
    space_slug,
    user,
    access_level,
  });
}

export function removeSpaceUser(space_slug: string, user: string) {
  return call<EnterpriseSpace>(`${BASE}.remove_space_user`, {
    space_slug,
    user,
  });
}

export function getFirmSummary(space_slug: string) {
  return call<import('./types').FirmSummaryResponse>(`${BASE}.get_firm_summary`, {
    space_slug,
  });
}

export function listEntrepriseDocuments(space_slug: string) {
  return call<import('./types').EntrepriseDocumentRow[]>(
    `${BASE}.list_entreprise_documents`,
    { space_slug }
  );
}

export function uploadEntrepriseDocument(payload: {
  space_slug: string;
  file_url: string;
  type_document?: string;
  libelle?: string;
}) {
  return call<import('./types').EntrepriseDocumentRow>(
    `${BASE}.upload_entreprise_document`,
    payload
  );
}
