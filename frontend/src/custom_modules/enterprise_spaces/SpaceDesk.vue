<template>
  <div
    v-if="loading"
    class="flex h-screen items-center justify-center bg-surface-gray-1"
  >
    <FrappeSpinner size="lg" />
  </div>

  <div
    v-else-if="loadError"
    class="flex h-screen items-center justify-center bg-surface-gray-1 p-4"
  >
    <FrappeAlert
      class="max-w-xl"
      theme="red"
      title="Could not open Enterprise Space"
      :description="loadError"
      :primary-action="{ label: 'Back to Spaces', onClick: goToHub }"
    />
  </div>

  <FrappeDesktopShell
    v-else-if="bootstrap"
    :scroll="false"
    style="--w-sidebar: 14rem"
  >
    <template #sidebar>
      <FrappeSidebar
        :collapsible="false"
        width="var(--w-sidebar)"
        aria-label="Space Navigation"
      >
        <FrappeSidebarHeader
          :title="bootstrap.space.title"
          :subtitle="userName"
          :logo="bootstrap.settings.logo || undefined"
          :menu-items="headerMenu"
        />

        <!-- ERPNext Fiscal Year (Exercice) Selector — reads directly from ERPNext -->
        <div v-if="bootstrap.exercices.length" class="px-2 pb-2">
          <label class="mb-1 block px-1 text-[10px] font-medium uppercase tracking-wide text-ink-gray-4">
            Exercice (ERPNext)
          </label>
          <select
            :value="activeExercice || ''"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-8 outline-none"
            @change="onChangeExercice"
          >
            <option
              v-for="ex in bootstrap.exercices"
              :key="ex.name"
              :value="ex.name"
            >
              {{ ex.libelle || ex.name }} ({{ ex.status }})
            </option>
          </select>
        </div>

        <FrappeScrollArea class="min-h-0 flex-1" viewport-class="px-2 pt-0.5 pb-10">
          <div class="space-y-0.5">
            <FrappeSidebarItem
              label="Dashboard"
              icon="lucide-layout-dashboard"
              :active="view === 'dashboard'"
              @click="openView('dashboard')"
            />
            <FrappeSidebarItem
              label="Cabinet & Documents"
              icon="lucide-folder-lock"
              :active="view === 'cabinet'"
              @click="openView('cabinet')"
            />
            <FrappeSidebarItem
              label="Item"
              icon="lucide-package"
              :active="isDocActive('Space Item')"
              @click="openList('Space Item', 'Item')"
            />
          </div>

          <FrappeSidebarSection label="Sales">
            <FrappeSidebarItem
              label="RS Vente"
              icon="lucide-file-text"
              :active="view === 'rs_vente_list' || view === 'rs_vente_form'"
              @click="openView('rs_vente_list')"
            />
            <FrappeSidebarItem
              label="Sales Invoice"
              icon="lucide-receipt"
              :active="view === 'sales_invoice_list' || view === 'sales_invoice_form'"
              @click="openView('sales_invoice_list')"
            />
            <FrappeSidebarItem
              label="Sales Payment"
              icon="lucide-wallet"
              :active="isDocActive('Space Sales Payment')"
              @click="openList('Space Sales Payment', 'Sales Payment')"
            />
            <FrappeSidebarItem
              label="Customer"
              icon="lucide-circle-user"
              :active="isDocActive('Space Customer')"
              @click="openList('Space Customer', 'Customer')"
            />
          </FrappeSidebarSection>

          <FrappeSidebarSection label="Purchases">
            <FrappeSidebarItem
              label="Purchase Invoice"
              icon="lucide-receipt"
              :active="isDocActive('Space Purchase Invoice')"
              @click="openList('Space Purchase Invoice', 'Purchase Invoice')"
            />
            <FrappeSidebarItem
              label="Purchase Payment"
              icon="lucide-wallet"
              :active="isDocActive('Space Purchase Payment')"
              @click="openList('Space Purchase Payment', 'Purchase Payment')"
            />
            <FrappeSidebarItem
              label="Supplier"
              icon="lucide-building-2"
              :active="isDocActive('Space Supplier')"
              @click="openList('Space Supplier', 'Supplier')"
            />
          </FrappeSidebarSection>

          <FrappeSidebarSection label="Reports">
            <FrappeSidebarItem
              label="General Ledger"
              icon="lucide-chart-column"
              :active="view === 'report' && activeReport === 'General Ledger'"
              @click="openReport('General Ledger')"
            />
            <FrappeSidebarItem
              label="Balance Sheet"
              icon="lucide-chart-pie"
              :active="view === 'report' && activeReport === 'Balance Sheet'"
              @click="openReport('Balance Sheet')"
            />
            <FrappeSidebarItem
              label="Trial Balance"
              icon="lucide-scale"
              :active="view === 'report' && activeReport === 'Trial Balance'"
              @click="openReport('Trial Balance')"
            />
          </FrappeSidebarSection>

          <FrappeSidebarSection label="Setup">
            <FrappeSidebarItem
              label="Chart of Accounts"
              icon="lucide-list-tree"
              :active="view === 'coa'"
              @click="openView('coa')"
            />
            <FrappeSidebarItem
              label="Mode of Payment"
              icon="lucide-banknote"
              :active="isDocActive('Space Mode of Payment')"
              @click="openList('Space Mode of Payment', 'Mode of Payment')"
            />
            <FrappeSidebarItem
              label="Tax Template"
              icon="lucide-percent"
              :active="isDocActive('Space Tax Template')"
              @click="openList('Space Tax Template', 'Tax Template')"
            />
            <FrappeSidebarItem
              label="Number Series"
              icon="lucide-hash"
              :active="view === 'number_series'"
              @click="openView('number_series')"
            />
            <FrappeSidebarItem
              label="Print Format"
              icon="lucide-printer"
              :active="view === 'print_format'"
              @click="openView('print_format')"
            />
            <FrappeSidebarItem
              label="Settings"
              icon="lucide-settings"
              :active="view === 'settings'"
              @click="openView('settings')"
            />
          </FrappeSidebarSection>
        </FrappeScrollArea>
      </FrappeSidebar>
    </template>

    <div class="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden bg-surface-base">
      <SpaceDashboardView
        v-if="view === 'dashboard'"
        :space-slug="spaceSlug"
        @navigate="onNavigate"
      />
      <CabinetPage v-else-if="view === 'cabinet'" />
      <SpaceRsVenteListView
        v-else-if="view === 'rs_vente_list'"
        :space-slug="spaceSlug"
        :active-exercice="activeExercice"
        :bootstrap="bootstrap"
        @create="openRsForm('')"
        @open="openRsForm"
        @open-number-series="openView('number_series')"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceRsVenteFormView
        v-else-if="view === 'rs_vente_form'"
        :space-slug="spaceSlug"
        :doc-name="activeRsName"
        :active-exercice="activeExercice"
        :bootstrap="bootstrap"
        @back="openView('rs_vente_list')"
        @saved="(name) => (activeRsName = name)"
        @open-number-series="openView('number_series')"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceSalesInvoiceListView
        v-else-if="view === 'sales_invoice_list'"
        :space-slug="spaceSlug"
        :active-exercice="activeExercice"
        :bootstrap="bootstrap"
        @create="openSalesInvoiceForm('')"
        @open="openSalesInvoiceForm"
        @open-number-series="openView('number_series')"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceSalesInvoiceFormView
        v-else-if="view === 'sales_invoice_form'"
        :space-slug="spaceSlug"
        :doc-name="activeSalesInvoiceName"
        :active-exercice="activeExercice"
        :bootstrap="bootstrap"
        @back="openView('sales_invoice_list')"
        @saved="(name) => (activeSalesInvoiceName = name)"
        @open-number-series="openView('number_series')"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpacePrintFormatView
        v-else-if="view === 'print_format'"
        :space-slug="spaceSlug"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceNumberSeriesView
        v-else-if="view === 'number_series'"
        :space-slug="spaceSlug"
        :default-company-code="String(bootstrap.space.entreprise || spaceSlug).toUpperCase()"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceCoaView
        v-else-if="view === 'coa'"
        :space-slug="spaceSlug"
        :accounts="bootstrap.accounts"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceReportView
        v-else-if="view === 'report'"
        :space-slug="spaceSlug"
        :report-name="activeReport"
      />
      <SpaceSettingsView
        v-else-if="view === 'settings'"
        :space-slug="spaceSlug"
        :settings="bootstrap.settings"
        :accounts="bootstrap.accounts"
        @refresh-bootstrap="refreshBootstrap"
      />
      <SpaceListView
        v-else-if="view === 'list'"
        :space-slug="spaceSlug"
        :doctype="activeDoctype"
        :title="activeTitle"
        @create="openForm('')"
        @open="openForm"
      />
      <SpaceFormView
        v-else-if="view === 'form'"
        :space-slug="spaceSlug"
        :doctype="activeDoctype"
        :title="activeTitle"
        :doc-name="activeDocName"
        :bootstrap="bootstrap"
        @back="view = 'list'"
        @saved="(name) => (activeDocName = name)"
        @refresh-bootstrap="refreshBootstrap"
      />
    </div>
  </FrappeDesktopShell>
</template>

<script setup lang="ts">
import {
  Alert as FrappeAlert,
  DesktopShell as FrappeDesktopShell,
  ScrollArea as FrappeScrollArea,
  Sidebar as FrappeSidebar,
  SidebarHeader as FrappeSidebarHeader,
  SidebarItem as FrappeSidebarItem,
  SidebarSection as FrappeSidebarSection,
  Spinner as FrappeSpinner,
  type DropdownOptions,
} from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { deskTheme, setDeskTheme } from 'src/utils/theme';
import { computed, onMounted, ref } from 'vue';
import CabinetPage from './CabinetPage.vue';
import {
  getSpaceBootstrap,
  selectSpaceExercice,
  type SpaceBootstrap,
} from './spaceApi';
import SpaceCoaView from './views/SpaceCoaView.vue';
import SpaceDashboardView from './views/SpaceDashboardView.vue';
import SpaceFormView from './views/SpaceFormView.vue';
import SpaceListView from './views/SpaceListView.vue';
import SpaceNumberSeriesView from './views/SpaceNumberSeriesView.vue';
import SpacePrintFormatView from './views/SpacePrintFormatView.vue';
import SpaceReportView from './views/SpaceReportView.vue';
import SpaceRsVenteFormView from './views/SpaceRsVenteFormView.vue';
import SpaceRsVenteListView from './views/SpaceRsVenteListView.vue';
import SpaceSalesInvoiceFormView from './views/SpaceSalesInvoiceFormView.vue';
import SpaceSalesInvoiceListView from './views/SpaceSalesInvoiceListView.vue';
import SpaceSettingsView from './views/SpaceSettingsView.vue';

const props = defineProps<{ spaceSlug: string }>();

const loading = ref(true);
const loadError = ref('');
const bootstrap = ref<SpaceBootstrap | null>(null);
const activeExercice = ref<string | null>(null);

const view = ref<
  | 'dashboard'
  | 'cabinet'
  | 'rs_vente_list'
  | 'rs_vente_form'
  | 'sales_invoice_list'
  | 'sales_invoice_form'
  | 'print_format'
  | 'number_series'
  | 'list'
  | 'form'
  | 'coa'
  | 'report'
  | 'settings'
>('dashboard');
const activeDoctype = ref('Space Sales Invoice');
const activeTitle = ref('Sales Invoice');
const activeDocName = ref('');
const activeRsName = ref('');
const activeSalesInvoiceName = ref('');
const activeReport = ref<'General Ledger' | 'Trial Balance' | 'Balance Sheet'>('General Ledger');

const user = window.frappe.boot?.user?.name ?? '';
const userName = window.frappe.boot?.user_info?.[user]?.fullname ?? user;
const isFirmManager = Boolean(
  window.frappe.boot?.books?.enterprise_spaces?.is_firm_manager
);

function goToHub() {
  window.location.assign('/books');
}

const headerMenu = computed<DropdownOptions>(() => [
  {
    group: 'Navigation',
    hideLabel: true,
    options: [
      {
        label: 'All Enterprise Spaces',
        icon: 'lucide-arrow-left',
        onClick: goToHub,
      },
      ...(isFirmManager
        ? [
            {
              label: 'Open ERPNext Desk',
              icon: 'lucide-layout-grid',
              onClick: () => window.location.assign('/app'),
            },
          ]
        : []),
    ],
  },
  {
    group: 'Preferences',
    hideLabel: true,
    options: [
      {
        label: 'Theme',
        icon: 'lucide-sun-moon',
        submenu: (['Light', 'Dark', 'Automatic'] as const).map((theme) => ({
          label: theme,
          selected: deskTheme.value === theme,
          onClick: () => setDeskTheme(theme),
        })),
      },
      {
        label: 'Log out',
        icon: 'lucide-log-out',
        onClick: async () => {
          await fetch('/api/method/logout', { method: 'POST' });
          window.location.assign('/login');
        },
      },
    ],
  },
]);

function isDocActive(dt: string) {
  return (view.value === 'list' || view.value === 'form') && activeDoctype.value === dt;
}

function openView(
  target:
    | 'dashboard'
    | 'cabinet'
    | 'rs_vente_list'
    | 'sales_invoice_list'
    | 'print_format'
    | 'number_series'
    | 'coa'
    | 'settings'
) {
  view.value = target;
}

function openRsForm(name: string) {
  activeRsName.value = name;
  view.value = 'rs_vente_form';
}

function openSalesInvoiceForm(name: string) {
  activeSalesInvoiceName.value = name;
  view.value = 'sales_invoice_form';
}

function openList(dt: string, title: string) {
  activeDoctype.value = dt;
  activeTitle.value = title;
  activeDocName.value = '';
  view.value = 'list';
}

function openForm(name: string) {
  activeDocName.value = name;
  view.value = 'form';
}

function openReport(name: 'General Ledger' | 'Trial Balance' | 'Balance Sheet') {
  activeReport.value = name;
  view.value = 'report';
}

function onNavigate(target: Record<string, string>) {
  if (target.doctype === 'Space Sales Invoice') {
    if (target.view === 'list') openView('sales_invoice_list');
    else openSalesInvoiceForm(target.name || '');
    return;
  }
  if (target.view === 'list' && target.doctype) {
    openList(target.doctype, target.doctype.replace(/^Space /, ''));
  } else if (target.view === 'form' && target.doctype) {
    activeDoctype.value = target.doctype;
    activeTitle.value = target.doctype.replace(/^Space /, '');
    openForm(target.name || '');
  }
}

async function onChangeExercice(event: Event) {
  const val = (event.target as HTMLSelectElement).value;
  if (!val) return;
  const res = await selectSpaceExercice(props.spaceSlug, val);
  activeExercice.value = res.active_exercice;
  showToast({ type: 'success', message: `Switched Exercice to ${val}` });
}

async function refreshBootstrap() {
  bootstrap.value = await getSpaceBootstrap(props.spaceSlug);
  activeExercice.value = bootstrap.value.active_exercice ?? null;
}

onMounted(async () => {
  loading.value = true;
  loadError.value = '';
  try {
    await refreshBootstrap();
  } catch (err) {
    loadError.value = err instanceof Error ? err.message : String(err);
  } finally {
    loading.value = false;
  }
});
</script>
