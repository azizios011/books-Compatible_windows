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
              label="Quotation"
              icon="lucide-file-text"
              :active="isDocActive('Space Quotation')"
              @click="openList('Space Quotation', 'Quotation')"
            />
            <FrappeSidebarItem
              label="Sales Invoice"
              icon="lucide-receipt"
              :active="isDocActive('Space Sales Invoice')"
              @click="openList('Space Sales Invoice', 'Sales Invoice')"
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
              label="Print Format"
              icon="lucide-printer"
              :active="isDocActive('Print Format')"
              @click="openList('Print Format', 'Print Format')"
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
import { deskTheme, setDeskTheme } from 'src/utils/theme';
import { computed, onMounted, ref } from 'vue';
import CabinetPage from './CabinetPage.vue';
import { getSpaceBootstrap, type SpaceBootstrap } from './spaceApi';
import SpaceCoaView from './views/SpaceCoaView.vue';
import SpaceDashboardView from './views/SpaceDashboardView.vue';
import SpaceFormView from './views/SpaceFormView.vue';
import SpaceListView from './views/SpaceListView.vue';
import SpaceReportView from './views/SpaceReportView.vue';
import SpaceSettingsView from './views/SpaceSettingsView.vue';

const props = defineProps<{ spaceSlug: string }>();

const loading = ref(true);
const loadError = ref('');
const bootstrap = ref<SpaceBootstrap | null>(null);

const view = ref<'dashboard' | 'cabinet' | 'list' | 'form' | 'coa' | 'report' | 'settings'>('dashboard');
const activeDoctype = ref('Space Sales Invoice');
const activeTitle = ref('Sales Invoice');
const activeDocName = ref('');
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

function openView(target: 'dashboard' | 'cabinet' | 'coa' | 'settings') {
  view.value = target;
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
  if (target.view === 'list' && target.doctype) {
    openList(target.doctype, target.doctype.replace(/^Space /, ''));
  } else if (target.view === 'form' && target.doctype) {
    activeDoctype.value = target.doctype;
    activeTitle.value = target.doctype.replace(/^Space /, '');
    openForm(target.name || '');
  }
}

async function refreshBootstrap() {
  bootstrap.value = await getSpaceBootstrap(props.spaceSlug);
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
