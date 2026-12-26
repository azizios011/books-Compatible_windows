export interface EnterpriseSpace {
  name: string;
  space_slug: string;
  title: string;
  status: 'Active' | 'Archived';
  entreprise?: string | null;
  books_company?: string | null;
  portal_url: string;
  country?: string | null;
  currency?: string | null;
  email?: string | null;
  bank_name?: string | null;
  chart_of_accounts?: string | null;
  fiscal_year_start?: string | null;
  fiscal_year_end?: string | null;
  logo?: string | null;
  creation?: string;
  modified?: string;
  users?: SpaceUserRow[];
}

export interface SpaceUserRow {
  name?: string;
  user: string;
  access_level: 'Enterprise Client' | 'Firm Accountant' | 'Space Admin';
  read_only_firm_data?: 0 | 1 | boolean;
}

export interface AvailableEntreprise {
  name: string;
  code?: string;
  raison_sociale?: string;
  matricule_fiscal?: string;
  pays?: string;
  devise?: string;
  status?: string;
  jour_arrete?: number;
  mois_arrete?: string;
}

export interface EnterpriseSpacesBootInfo {
  active_space: EnterpriseSpace | null;
  accessible_space_count: number;
  is_firm_manager: boolean;
  is_enterprise_client: boolean;
}
