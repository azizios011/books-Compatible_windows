<template>
  <div v-if="loading" class="flex h-screen items-center justify-center bg-surface-gray-1"><FrappeSpinner size="lg" /></div>
  <div v-else-if="loadError" class="flex h-screen items-center justify-center bg-surface-gray-1 p-4">
    <FrappeAlert class="max-w-xl" theme="red" title="Could not open Enterprise Space" :description="loadError" :primary-action="{ label: 'Back to Spaces', onClick: goToHub }" />
  </div>
  <FrappeDesktopShell v-else-if="bootstrap" :scroll="false" style="--w-sidebar: 14rem">
    <template #sidebar>
      <FrappeSidebar :collapsible="false" width="var(--w-sidebar)" aria-label="Space Navigation">
        <FrappeSidebarHeader :title="bootstrap.space.title" :subtitle="activeExercice ? `${userName} · ${activeExercice}` : userName" :logo="bootstrap.settings.logo || undefined" :menu-items="headerMenu" />
        <FrappeScrollArea class="min-h-0 flex-1" viewport-class="px-2 pt-0.5 pb-10">
          <div class="space-y-0.5">
            <FrappeSidebarItem label="Dashboard" icon="lucide-layout-dashboard" :active="view === 'dashboard'" @click="openView('dashboard')" />
            <FrappeSidebarItem label="Item" icon="lucide-package" :active="isDocActive('Space Item')" @click="openList('Space Item', 'Item')" />
          </div>

          <FrappeSidebarSection label="Vente">
            <FrappeSidebarItem label="RS Vente" icon="lucide-file-text" :active="view === 'rs_vente_list' || view === 'rs_vente_form'" @click="openView('rs_vente_list')" />
            <FrappeSidebarItem label="Facture Vente" icon="lucide-receipt" :active="view === 'sales_invoice_list' || view === 'sales_invoice_form'" @click="openView('sales_invoice_list')" />
            <FrappeSidebarItem label="Relevé Vente" icon="lucide-file-spreadsheet" :active="view === 'releve_vente_list' || view === 'releve_vente_form'" @click="openView('releve_vente_list')" />
            <FrappeSidebarItem label="Clients" icon="lucide-circle-user" :active="view === 'clients'" @click="openView('clients')" />
          </FrappeSidebarSection>

          <FrappeSidebarSection label="Achat">
            <FrappeSidebarItem label="RS Achat" icon="lucide-file-text" :active="isAchatActive('Space RS Achat')" @click="openAchatList('Space RS Achat')" />
            <FrappeSidebarItem label="Facture Achat" icon="lucide-receipt" :active="isAchatActive('Space Purchase Invoice')" @click="openAchatList('Space Purchase Invoice')" />
            <FrappeSidebarItem label="Relevé Achat" icon="lucide-file-spreadsheet" :active="isAchatActive('Space Releve Achat')" @click="openAchatList('Space Releve Achat')" />
            <FrappeSidebarItem label="Fournisseurs" icon="lucide-building-2" :active="view === 'fournisseurs'" @click="openView('fournisseurs')" />
          </FrappeSidebarSection>

          <FrappeSidebarSection label="Reports">
            <FrappeSidebarItem label="General Ledger" icon="lucide-chart-column" :active="view === 'report' && activeReport === 'General Ledger'" @click="openReport('General Ledger')" />
            <FrappeSidebarItem label="Balance Sheet" icon="lucide-chart-pie" :active="view === 'report' && activeReport === 'Balance Sheet'" @click="openReport('Balance Sheet')" />
            <FrappeSidebarItem label="Trial Balance" icon="lucide-scale" :active="view === 'report' && activeReport === 'Trial Balance'" @click="openReport('Trial Balance')" />
          </FrappeSidebarSection>

          <FrappeSidebarSection label="Setup">
            <FrappeSidebarItem label="Chart of Accounts" icon="lucide-list-tree" :active="view === 'coa'" @click="openView('coa')" />
            <FrappeSidebarItem label="Mode of Payment" icon="lucide-banknote" :active="isDocActive('Space Mode of Payment')" @click="openList('Space Mode of Payment', 'Mode of Payment')" />
            <FrappeSidebarItem label="Tax Template" icon="lucide-percent" :active="isDocActive('Space Tax Template')" @click="openList('Space Tax Template', 'Tax Template')" />
            <FrappeSidebarItem label="Number Series" icon="lucide-hash" :active="view === 'number_series'" @click="openView('number_series')" />
            <FrappeSidebarItem label="Print Format" icon="lucide-printer" :active="view === 'print_format'" @click="openView('print_format')" />
            <FrappeSidebarItem label="Settings" icon="lucide-settings" :active="view === 'settings'" @click="openView('settings')" />
          </FrappeSidebarSection>
        </FrappeScrollArea>
      </FrappeSidebar>
    </template>

    <div class="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-surface-base">
      <SpaceDashboardView v-if="view === 'dashboard'" :space-slug="spaceSlug" @navigate="onNavigate" />
      <SpaceRsVenteListView v-else-if="view === 'rs_vente_list'" :space-slug="spaceSlug" :active-exercice="activeExercice" :bootstrap="bootstrap" @create="openRsForm('')" @open="openRsForm" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceRsVenteFormView v-else-if="view === 'rs_vente_form'" :space-slug="spaceSlug" :doc-name="activeRsName" :active-exercice="activeExercice" :bootstrap="bootstrap" @back="openView('rs_vente_list')" @saved="(n) => (activeRsName = n)" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceSalesInvoiceListView v-else-if="view === 'sales_invoice_list'" :space-slug="spaceSlug" :active-exercice="activeExercice" :bootstrap="bootstrap" @create="openSalesInvoiceForm('')" @open="openSalesInvoiceForm" @open-releve="openReleveForm" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceSalesInvoiceFormView v-else-if="view === 'sales_invoice_form'" :space-slug="spaceSlug" :doc-name="activeSalesInvoiceName" :active-exercice="activeExercice" :bootstrap="bootstrap" @back="openView('sales_invoice_list')" @saved="(n) => (activeSalesInvoiceName = n)" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceReleveVenteListView v-else-if="view === 'releve_vente_list'" :space-slug="spaceSlug" :active-exercice="activeExercice" :bootstrap="bootstrap" @create="openReleveForm('')" @open="openReleveForm" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceReleveVenteFormView v-else-if="view === 'releve_vente_form'" :space-slug="spaceSlug" :doc-name="activeReleveName" :active-exercice="activeExercice" :bootstrap="bootstrap" @back="openView('releve_vente_list')" @saved="(n) => (activeReleveName = n)" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceClientsView v-else-if="view === 'clients'" :space-slug="spaceSlug" :erpnext-coa="bootstrap.erpnext_coa" @refresh-bootstrap="refreshBootstrap" />
      <SpaceAchatDocListView v-else-if="view === 'achat_list'" :space-slug="spaceSlug" :doctype="activeAchatDoctype" :active-exercice="activeExercice" :bootstrap="bootstrap" @create="openAchatForm('')" @open="openAchatForm" @open-releve-achat="openReleveAchatForm" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceRsAchatFormView v-else-if="view === 'achat_form' && activeAchatDoctype === 'Space RS Achat'" :space-slug="spaceSlug" :doc-name="activeAchatName" :active-exercice="activeExercice" :bootstrap="bootstrap" @back="view = 'achat_list'" @saved="(n) => (activeAchatName = n)" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceFactureAchatFormView v-else-if="view === 'achat_form' && activeAchatDoctype === 'Space Purchase Invoice'" :space-slug="spaceSlug" :doc-name="activeAchatName" :active-exercice="activeExercice" :bootstrap="bootstrap" @back="view = 'achat_list'" @saved="(n) => (activeAchatName = n)" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceReleveAchatFormView v-else-if="view === 'achat_form' && activeAchatDoctype === 'Space Releve Achat'" :space-slug="spaceSlug" :doc-name="activeAchatName" :active-exercice="activeExercice" :bootstrap="bootstrap" @back="view = 'achat_list'" @saved="(n) => (activeAchatName = n)" @open-number-series="openView('number_series')" @refresh-bootstrap="refreshBootstrap" />
      <SpaceFournisseursView v-else-if="view === 'fournisseurs'" :space-slug="spaceSlug" :erpnext-coa="bootstrap.erpnext_coa" @refresh-bootstrap="refreshBootstrap" />
      <SpacePrintFormatView v-else-if="view === 'print_format'" :space-slug="spaceSlug" @refresh-bootstrap="refreshBootstrap" />
      <SpaceNumberSeriesView v-else-if="view === 'number_series'" :space-slug="spaceSlug" :default-company-code="String(bootstrap.space.entreprise || spaceSlug).toUpperCase()" @refresh-bootstrap="refreshBootstrap" />
      <SpaceCoaView v-else-if="view === 'coa'" :space-slug="spaceSlug" :erpnext-coa="bootstrap.erpnext_coa" />
      <SpaceReportView v-else-if="view === 'report'" :space-slug="spaceSlug" :report-name="activeReport" />
      <SpaceSettingsView v-else-if="view === 'settings'" :space-slug="spaceSlug" :settings="bootstrap.settings" :accounts="bootstrap.accounts" @refresh-bootstrap="refreshBootstrap" />
      <SpaceListView v-else-if="view === 'list'" :space-slug="spaceSlug" :doctype="activeDoctype" :title="activeTitle" @create="openForm('')" @open="openForm" />
      <SpaceFormView v-else-if="view === 'form'" :space-slug="spaceSlug" :doctype="activeDoctype" :title="activeTitle" :doc-name="activeDocName" :bootstrap="bootstrap" @back="view = 'list'" @saved="(n) => (activeDocName = n)" @refresh-bootstrap="refreshBootstrap" />
    </div>
  </FrappeDesktopShell>
</template>

<script setup lang="ts">
import {
  Alert as FrappeAlert, DesktopShell as FrappeDesktopShell, ScrollArea as FrappeScrollArea,
  Sidebar as FrappeSidebar, SidebarHeader as FrappeSidebarHeader, SidebarItem as FrappeSidebarItem,
  SidebarSection as FrappeSidebarSection, Spinner as FrappeSpinner, type DropdownOptions,
} from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { deskTheme, setDeskTheme } from 'src/utils/theme';
import { computed, onMounted, ref } from 'vue';
import { getSpaceBootstrap, selectSpaceExercice, type SpaceBootstrap } from './spaceApi';
import SpaceAchatDocListView from './views/SpaceAchatDocListView.vue';
import SpaceClientsView from './views/SpaceClientsView.vue';
import SpaceCoaView from './views/SpaceCoaView.vue';
import SpaceDashboardView from './views/SpaceDashboardView.vue';
import SpaceFactureAchatFormView from './views/SpaceFactureAchatFormView.vue';
import SpaceFormView from './views/SpaceFormView.vue';
import SpaceFournisseursView from './views/SpaceFournisseursView.vue';
import SpaceListView from './views/SpaceListView.vue';
import SpaceNumberSeriesView from './views/SpaceNumberSeriesView.vue';
import SpacePrintFormatView from './views/SpacePrintFormatView.vue';
import SpaceReleveAchatFormView from './views/SpaceReleveAchatFormView.vue';
import SpaceReleveVenteFormView from './views/SpaceReleveVenteFormView.vue';
import SpaceReleveVenteListView from './views/SpaceReleveVenteListView.vue';
import SpaceReportView from './views/SpaceReportView.vue';
import SpaceRsAchatFormView from './views/SpaceRsAchatFormView.vue';
import SpaceRsVenteFormView from './views/SpaceRsVenteFormView.vue';
import SpaceRsVenteListView from './views/SpaceRsVenteListView.vue';
import SpaceSalesInvoiceFormView from './views/SpaceSalesInvoiceFormView.vue';
import SpaceSalesInvoiceListView from './views/SpaceSalesInvoiceListView.vue';
import SpaceSettingsView from './views/SpaceSettingsView.vue';

const props = defineProps<{ spaceSlug: string }>();
const loading = ref(true), loadError = ref(''), bootstrap = ref<SpaceBootstrap | null>(null), activeExercice = ref<string | null>(null);
const view = ref<'dashboard' | 'rs_vente_list' | 'rs_vente_form' | 'sales_invoice_list' | 'sales_invoice_form' | 'releve_vente_list' | 'releve_vente_form' | 'clients' | 'achat_list' | 'achat_form' | 'fournisseurs' | 'print_format' | 'number_series' | 'list' | 'form' | 'coa' | 'report' | 'settings'>('dashboard');
const activeDoctype = ref('Space Item'), activeTitle = ref('Item'), activeDocName = ref('');
const activeRsName = ref(''), activeSalesInvoiceName = ref(''), activeReleveName = ref('');
const activeAchatDoctype = ref<'Space RS Achat' | 'Space Purchase Invoice' | 'Space Releve Achat'>('Space Purchase Invoice'), activeAchatName = ref('');
const activeReport = ref<'General Ledger' | 'Trial Balance' | 'Balance Sheet'>('General Ledger');

const user = window.frappe.boot?.user?.name ?? '';
const userName = window.frappe.boot?.user_info?.[user]?.fullname ?? user;
const isFirmManager = Boolean(window.frappe.boot?.books?.enterprise_spaces?.is_firm_manager);

function goToHub() { window.location.assign('/books'); }
async function chooseExercice(exName: string) { const res = await selectSpaceExercice(props.spaceSlug, exName); activeExercice.value = res.active_exercice; showToast({ type: 'success', message: `Exercice: ${exName}` }); }

const headerMenu = computed<DropdownOptions>(() => [
  { group: 'Navigation', hideLabel: true, options: [{ label: 'All Enterprise Spaces', icon: 'lucide-arrow-left', onClick: goToHub }, ...(isFirmManager ? [{ label: 'Open ERPNext Desk', icon: 'lucide-layout-grid', onClick: () => window.location.assign('/app') }] : [])] },
  {
    group: 'Preferences', hideLabel: true,
    options: [
      ...(bootstrap.value?.exercices?.length ? [{ label: activeExercice.value ? `Exercice: ${activeExercice.value}` : 'Exercice (ERPNext)', icon: 'lucide-calendar', submenu: bootstrap.value.exercices.map((ex) => ({ label: `${ex.libelle || ex.name} (${ex.status})`, selected: activeExercice.value === ex.name, onClick: () => void chooseExercice(ex.name) })) }] : []),
      { label: 'Theme', icon: 'lucide-sun-moon', submenu: (['Light', 'Dark', 'Automatic'] as const).map((theme) => ({ label: theme, selected: deskTheme.value === theme, onClick: () => setDeskTheme(theme) })) },
      { label: 'Log out', icon: 'lucide-log-out', onClick: async () => { await fetch('/api/method/logout', { method: 'POST' }); window.location.assign('/login'); } },
    ],
  },
]);

function isDocActive(dt: string) { return (view.value === 'list' || view.value === 'form') && activeDoctype.value === dt; }
function isAchatActive(dt: string) { return (view.value === 'achat_list' || view.value === 'achat_form') && activeAchatDoctype.value === dt; }
function openView(target: 'dashboard' | 'rs_vente_list' | 'sales_invoice_list' | 'releve_vente_list' | 'clients' | 'fournisseurs' | 'print_format' | 'number_series' | 'coa' | 'settings') { view.value = target; }
function openRsForm(n: string) { activeRsName.value = n; view.value = 'rs_vente_form'; }
function openSalesInvoiceForm(n: string) { activeSalesInvoiceName.value = n; view.value = 'sales_invoice_form'; }
function openReleveForm(n: string) { activeReleveName.value = n; view.value = 'releve_vente_form'; }
function openAchatList(dt: 'Space RS Achat' | 'Space Purchase Invoice' | 'Space Releve Achat') { activeAchatDoctype.value = dt; activeAchatName.value = ''; view.value = 'achat_list'; }
function openAchatForm(n: string) { activeAchatName.value = n; view.value = 'achat_form'; }
function openReleveAchatForm(n: string) { activeAchatDoctype.value = 'Space Releve Achat'; activeAchatName.value = n; view.value = 'achat_form'; }
function openList(dt: string, t: string) { activeDoctype.value = dt; activeTitle.value = t; activeDocName.value = ''; view.value = 'list'; }
function openForm(n: string) { activeDocName.value = n; view.value = 'form'; }
function openReport(n: 'General Ledger' | 'Trial Balance' | 'Balance Sheet') { activeReport.value = n; view.value = 'report'; }

function onNavigate(target: Record<string, string>) {
  if (target.doctype === 'Space Sales Invoice') { target.view === 'list' ? openView('sales_invoice_list') : openSalesInvoiceForm(target.name || ''); return; }
  if (target.doctype === 'Space Purchase Invoice') { activeAchatDoctype.value = 'Space Purchase Invoice'; target.view === 'list' ? openAchatList('Space Purchase Invoice') : openAchatForm(target.name || ''); return; }
  if (target.view === 'list' && target.doctype) openList(target.doctype, target.doctype.replace(/^Space /, ''));
  else if (target.view === 'form' && target.doctype) { activeDoctype.value = target.doctype; activeTitle.value = target.doctype.replace(/^Space /, ''); openForm(target.name || ''); }
}

async function refreshBootstrap() { bootstrap.value = await getSpaceBootstrap(props.spaceSlug); activeExercice.value = bootstrap.value.active_exercice ?? null; }
onMounted(async () => { loading.value = true; loadError.value = ''; try { await refreshBootstrap(); } catch (err) { loadError.value = err instanceof Error ? err.message : String(err); } finally { loading.value = false; } });
</script>
