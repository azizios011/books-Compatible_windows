<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4">
      <div>
        <h1 class="text-lg font-semibold text-ink-gray-9">Fournisseurs</h1>
        <p class="text-xs text-ink-gray-5">Linked to ERPNext Organization / Fournisseur &amp; Plan Comptable (401*)</p>
      </div>
      <div class="flex items-center gap-2">
        <input v-model="search" type="text" placeholder="Search fournisseurs..." class="w-48 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none" />
        <Button variant="solid" @click="openNew">+ New Fournisseur</Button>
      </div>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">Loading Fournisseurs...</div>
      <div v-else-if="!rows.length" class="rounded-xl border border-dashed border-outline-gray-2 py-12 text-center text-sm text-ink-gray-5">No Fournisseurs yet.</div>
      <div v-else class="overflow-x-auto rounded-xl border border-outline-gray-2">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-outline-gray-1 bg-surface-gray-1 text-xs text-ink-gray-5">
            <tr>
              <th class="px-4 py-2.5">Supplier Name</th>
              <th class="px-4 py-2.5">Compte (401*)</th>
              <th class="px-4 py-2.5">Tax ID</th>
              <th class="px-4 py-2.5">ERPNext Fournisseur</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-gray-1">
            <tr v-for="r in rows" :key="String(r.name)" class="cursor-pointer hover:bg-surface-gray-1" @click="openEdit(r)">
              <td class="px-4 py-2.5 font-medium text-ink-gray-9">{{ r.fournisseur_name }}</td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-7">{{ r.account || '—' }}</td>
              <td class="px-4 py-2.5 text-ink-gray-7">{{ r.tax_id || '—' }}</td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-5">{{ r.erpnext_fournisseur || 'Not synced' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <Dialog v-model="showDialog" :title="form.name ? 'Edit Fournisseur' : 'New Fournisseur'" size="md">
      <div class="space-y-3">
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Supplier Name *</label>
          <input v-model="form.fournisseur_name" :disabled="!!form.name" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Compte (ERPNext Chart of Account)</label>
          <select v-model="form.account" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9">
            <option value="">Select 401* account...</option>
            <option v-for="a in supplierAccounts" :key="a.name" :value="a.name">{{ a.account_number }} - {{ a.account_name }}</option>
          </select>
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Tax ID (Matricule Fiscal)</label>
          <input v-model="form.tax_id" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
        <p v-if="errorMsg" class="text-xs text-ink-red-3">{{ errorMsg }}</p>
      </div>
      <template #actions>
        <div class="flex w-full justify-between">
          <Button v-if="form.name && !form.erpnext_fournisseur" variant="outline" :loading="syncing" @click="syncToErpnext">Send to ERPNext</Button>
          <div class="ml-auto flex gap-2">
            <Button variant="subtle" @click="showDialog = false">Cancel</Button>
            <Button variant="solid" :loading="saving" @click="save">Save</Button>
          </div>
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { watchDebounced } from '@vueuse/core';
import { Button, Dialog } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { computed, ref } from 'vue';
import { listSpaceDocs, saveSpaceDoc, syncSpaceFournisseurToErpnext, type ErpnextCoaRow } from '../spaceApi';

const props = defineProps<{ spaceSlug: string; erpnextCoa: ErpnextCoaRow[] }>();
const emit = defineEmits<{ (e: 'refresh-bootstrap'): void }>();

const search = ref('');
const loading = ref(true);
const rows = ref<Record<string, unknown>[]>([]);
const showDialog = ref(false);
const saving = ref(false);
const syncing = ref(false);
const errorMsg = ref('');
const form = ref<Record<string, unknown>>({});

const supplierAccounts = computed(() => {
  const leaf = props.erpnextCoa.filter((a) => !a.is_group);
  const c401 = leaf.filter((a) => (a.account_number || '').startsWith('401'));
  return c401.length ? c401 : leaf;
});

async function load() {
  loading.value = true;
  try {
    rows.value = await listSpaceDocs(props.spaceSlug, 'Space Fournisseur', search.value);
  } finally {
    loading.value = false;
  }
}

function openNew() {
  errorMsg.value = '';
  form.value = { fournisseur_name: '', account: '', tax_id: '' };
  showDialog.value = true;
}

function openEdit(row: Record<string, unknown>) {
  errorMsg.value = '';
  form.value = { ...row };
  showDialog.value = true;
}

async function save() {
  saving.value = true;
  errorMsg.value = '';
  try {
    const saved = await saveSpaceDoc(props.spaceSlug, 'Space Fournisseur', form.value);
    form.value = saved;
    showDialog.value = false;
    showToast({ type: 'success', message: 'Fournisseur saved.' });
    await load();
    emit('refresh-bootstrap');
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    saving.value = false;
  }
}

async function syncToErpnext() {
  if (!form.value.name) return;
  syncing.value = true;
  errorMsg.value = '';
  try {
    const res = await syncSpaceFournisseurToErpnext(props.spaceSlug, String(form.value.name));
    form.value = res;
    showToast({ type: 'success', message: 'Fournisseur synced to ERPNext.' });
    await load();
    emit('refresh-bootstrap');
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    syncing.value = false;
  }
}

watchDebounced(search, () => void load(), { debounce: 250, immediate: true });
</script>
