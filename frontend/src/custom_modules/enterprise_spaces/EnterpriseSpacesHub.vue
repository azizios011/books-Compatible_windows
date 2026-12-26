<template>
  <!-- Visual layout borrowed from Frappe Studio's Home.vue -->
  <div class="isolate flex h-screen flex-col overflow-hidden bg-surface-base">
    <div
      class="sticky top-0 z-10 flex h-14 items-center justify-between border-b border-outline-gray-2 bg-surface-base px-4 py-2"
    >
      <Dropdown :options="menuOptions">
        <template #default="{ open: menuOpen }">
          <div class="flex cursor-pointer items-center gap-2">
            <img
              :src="booksIconUrl"
              alt="Books"
              class="h-7 w-7 rounded"
            />
            <div class="flex items-center gap-1.5">
              <h1 class="text-base font-semibold leading-none text-ink-gray-8">
                Books Spaces
              </h1>
              <span
                class="rounded border border-outline-gray-2 px-1.5 py-0.5 text-[9px] font-medium uppercase leading-none tracking-wide text-ink-gray-5"
              >
                Hub
              </span>
            </div>
            <span
              class="text-xs text-ink-gray-5"
              :class="menuOpen ? 'rotate-180' : ''"
            >
              ▾
            </span>
          </div>
        </template>
      </Dropdown>

      <Button
        v-if="isFirmManager"
        variant="solid"
        @click="showNewDialog = true"
      >
        + New Space
      </Button>
    </div>

    <div
      class="flex flex-1 flex-col items-center overflow-y-auto px-6 py-10 md:px-20"
    >
      <div class="w-full max-w-6xl">
        <div
          class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center"
        >
          <div class="text-lg font-semibold text-ink-gray-8">Enterprises</div>
          <div class="flex flex-wrap items-center gap-2">
            <TabButtons
              v-model="statusFilter"
              :options="[
                { label: 'All', value: 'all' },
                { label: 'Active', value: 'Active' },
                { label: 'Archived', value: 'Archived' },
              ]"
            />
            <input
              v-model="searchFilter"
              type="text"
              placeholder="Search"
              class="w-48 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
            />
          </div>
        </div>

        <section class="mt-6 w-full">
          <div
            v-if="loading"
            class="py-16 text-center text-sm text-ink-gray-5"
          >
            Loading enterprise spaces...
          </div>

          <div
            v-else-if="
              !spaces.length && !searchFilter && statusFilter === 'all'
            "
            class="rounded-xl border border-dashed border-outline-gray-2 px-6 py-12 text-center"
          >
            <p class="text-base text-ink-gray-6">
              You don't have any enterprise spaces yet.
            </p>
            <p v-if="isFirmManager" class="mt-1 text-sm text-ink-gray-5">
              Click "+ New Space" to connect an ERPNext entreprise and generate
              its portal link.
            </p>
          </div>

          <div v-else-if="!spaces.length" class="py-12 text-center">
            <p class="text-base text-ink-gray-5">No matching spaces found.</p>
          </div>

          <div
            v-else
            class="grid w-full grid-cols-[repeat(auto-fill,minmax(16rem,1fr))] gap-5"
          >
            <div
              v-for="space in spaces"
              :key="space.name"
              class="group flex min-w-0 cursor-pointer flex-col justify-between gap-3 rounded-xl border-2 border-outline-gray-2 bg-surface-base p-4 transition-colors hover:border-outline-gray-4"
              @click="openSpace(space)"
            >
              <div class="flex h-7 flex-row items-center justify-between gap-2">
                <div
                  class="truncate font-semibold text-ink-gray-8"
                  :title="space.title"
                >
                  {{ space.title }}
                </div>

                <div
                  class="flex shrink-0 items-center gap-1"
                  @click.stop
                >
                  <span
                    class="rounded px-1.5 py-0.5 text-[10px] font-medium"
                    :class="
                      space.status === 'Active'
                        ? 'bg-surface-green-2 text-ink-green-3'
                        : 'bg-surface-gray-2 text-ink-gray-5'
                    "
                  >
                    {{ space.status }}
                  </span>
                  <Dropdown
                    :options="cardOptions(space)"
                    :button="{ label: '⋯', variant: 'ghost', size: 'sm' }"
                  />
                </div>
              </div>

              <div class="space-y-1 text-xs text-ink-gray-5">
                <div v-if="space.entreprise" class="truncate">
                  ERPNext: {{ space.entreprise }}
                </div>
                <div class="flex items-center justify-between gap-2">
                  <span class="truncate font-mono text-[11px]">
                    {{ space.portal_url }}
                  </span>
                  <span
                    v-if="space.currency"
                    class="shrink-0 rounded bg-surface-gray-2 px-1.5 py-0.5 text-[10px] text-ink-gray-6"
                  >
                    {{ space.currency }}
                  </span>
                </div>
              </div>

              <div
                class="flex items-center justify-between border-t border-outline-gray-1 pt-2 text-[11px] text-ink-gray-4"
              >
                <span>Created {{ formatDate(space.creation) }}</span>
                <span
                  class="font-medium text-ink-gray-6 opacity-0 transition-opacity group-hover:opacity-100"
                >
                  Open →
                </span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <NewSpaceDialog
      v-model="showNewDialog"
      @created="loadSpaces"
      @open-space="openSpace"
    />
    <SpaceUsersDialog v-model="showUsersDialog" :space="selectedSpace" />
  </div>
</template>

<script setup lang="ts">
import { watchDebounced } from '@vueuse/core';
import { Button, Dropdown, TabButtons } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { deskTheme } from 'src/utils/theme';
import { computed, ref } from 'vue';
import { activateSpace, listSpaces, toggleSpaceStatus } from './api';
import NewSpaceDialog from './NewSpaceDialog.vue';
import SpaceUsersDialog from './SpaceUsersDialog.vue';
import type { EnterpriseSpace } from './types';

const booksIconUrl = '/assets/frappe_books/books-icon.png';
const bootInfo = window.frappe.boot?.books?.enterprise_spaces;
const isFirmManager = computed(() => Boolean(bootInfo?.is_firm_manager));

const statusFilter = ref<'all' | 'Active' | 'Archived'>('all');
const searchFilter = ref('');
const spaces = ref<EnterpriseSpace[]>([]);
const loading = ref(true);

const showNewDialog = ref(false);
const showUsersDialog = ref(false);
const selectedSpace = ref<EnterpriseSpace | null>(null);

const menuOptions = computed(() => [
  {
    label: 'Toggle Theme',
    onClick: () => {
      deskTheme.value = deskTheme.value === 'Dark' ? 'Light' : 'Dark';
    },
  },
  ...(isFirmManager.value
    ? [
        {
          label: 'Open ERPNext Desk',
          onClick: () => {
            window.location.href = '/app';
          },
        },
      ]
    : []),
  {
    label: 'Logout',
    onClick: async () => {
      await fetch('/api/method/logout', { method: 'POST' });
      window.location.href = '/login';
    },
  },
]);

async function loadSpaces() {
  loading.value = true;
  try {
    spaces.value = await listSpaces(statusFilter.value, searchFilter.value);
  } catch (err) {
    showToast({
      type: 'error',
      message: err instanceof Error ? err.message : String(err),
    });
  } finally {
    loading.value = false;
  }
}

watchDebounced([searchFilter, statusFilter], () => void loadSpaces(), {
  debounce: 250,
  immediate: true,
});

async function openSpace(space: EnterpriseSpace) {
  try {
    await activateSpace(space.space_slug);
    window.location.href = space.portal_url || `/books/s/${space.space_slug}/`;
  } catch (err) {
    showToast({
      type: 'error',
      message: err instanceof Error ? err.message : String(err),
    });
  }
}

async function copyPortalLink(space: EnterpriseSpace) {
  const url = `${window.location.origin}${space.portal_url}`;
  await navigator.clipboard.writeText(url);
  showToast({ type: 'success', message: 'Portal link copied.' });
}

async function setStatus(
  space: EnterpriseSpace,
  status: 'Active' | 'Archived'
) {
  try {
    await toggleSpaceStatus(space.space_slug, status);
    await loadSpaces();
  } catch (err) {
    showToast({
      type: 'error',
      message: err instanceof Error ? err.message : String(err),
    });
  }
}

function cardOptions(space: EnterpriseSpace) {
  const opts = [
    {
      label: 'Open Space',
      onClick: () => void openSpace(space),
    },
    {
      label: 'Copy Portal Link',
      onClick: () => void copyPortalLink(space),
    },
  ];
  if (isFirmManager.value) {
    opts.push({
      label: 'Manage Users',
      onClick: () => {
        selectedSpace.value = space;
        showUsersDialog.value = true;
      },
    });
    opts.push({
      label: space.status === 'Active' ? 'Archive' : 'Reactivate',
      onClick: () =>
        void setStatus(
          space,
          space.status === 'Active' ? 'Archived' : 'Active'
        ),
    });
  }
  return opts;
}

function formatDate(value?: string) {
  if (!value) return 'recently';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'recently';
  return date.toLocaleDateString();
}
</script>
