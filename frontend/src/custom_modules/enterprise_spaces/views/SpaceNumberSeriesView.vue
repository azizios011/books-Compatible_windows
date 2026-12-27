<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4">
      <div>
        <h1 class="text-lg font-semibold text-ink-gray-9">Number Series (Ledger MVT)</h1>
        <p class="text-xs text-ink-gray-5">
          Format: company-JOURNAL-YEAR-ledgerMVT (e.g. SAVFRAI-AC-2026-00001)
        </p>
      </div>
      <Button variant="solid" @click="openNew">+ New Series</Button>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div class="overflow-x-auto rounded-xl border border-outline-gray-2">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-outline-gray-1 bg-surface-gray-1 text-xs text-ink-gray-5">
            <tr>
              <th class="px-4 py-2.5">Name</th>
              <th class="px-4 py-2.5">DocType</th>
              <th class="px-4 py-2.5">Company Code</th>
              <th class="px-4 py-2.5">Journal</th>
              <th class="px-4 py-2.5">Next Preview</th>
              <th class="px-4 py-2.5">Default</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-gray-1">
            <tr
              v-for="row in list"
              :key="String(row.name)"
              class="cursor-pointer hover:bg-surface-gray-1"
              @click="openEdit(row)"
            >
              <td class="px-4 py-2.5 font-medium text-ink-gray-9">{{ row.series_name }}</td>
              <td class="px-4 py-2.5 text-ink-gray-7">{{ row.target_doctype }}</td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-8">{{ row.company_code }}</td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-8">{{ row.journal_code }}</td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-9">{{ row.preview }}</td>
              <td class="px-4 py-2.5 text-ink-gray-6">{{ row.is_default ? 'Default' : '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <Dialog v-model="showDialog" :title="form.name ? 'Edit Number Series' : 'New Number Series'" size="md">
      <div class="space-y-3">
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Series Name *</label>
          <input
            v-model="form.series_name"
            :disabled="!!form.name"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Target DocType</label>
          <select
            v-model="form.target_doctype"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
          >
            <option value="Space RS Vente">Space RS Vente</option>
            <option value="Space Sales Invoice">Space Sales Invoice (Facture Vente)</option>
            <option value="Space Releve Vente">Space Releve Vente</option>
            <option value="Space RS Achat">Space RS Achat</option>
            <option value="Space Purchase Invoice">Space Purchase Invoice (Facture Achat)</option>
            <option value="Space Releve Achat">Space Releve Achat</option>
          </select>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Company Code *</label>
            <input
              v-model="form.company_code"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Journal Code (AC, RS, VT...)</label>
            <input
              v-model="form.journal_code"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Current Number</label>
            <input
              v-model.number="form.current_value"
              type="number"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Digits</label>
            <input
              v-model.number="form.digits"
              type="number"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
        </div>
        <label class="flex items-center gap-2 text-xs text-ink-gray-7">
          <input v-model="form.include_year" type="checkbox" :true-value="1" :false-value="0" />
          Include Year (e.g. 2026)
        </label>
        <label class="flex items-center gap-2 text-xs text-ink-gray-7">
          <input v-model="form.is_default" type="checkbox" :true-value="1" :false-value="0" />
          Default for this DocType
        </label>
      </div>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button variant="subtle" @click="showDialog = false">Cancel</Button>
          <Button variant="solid" :loading="saving" @click="save">Save</Button>
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { Button, Dialog } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { onMounted, ref } from 'vue';
import { listSpaceDocs, saveSpaceDoc } from '../spaceApi';

const props = defineProps<{ spaceSlug: string; defaultCompanyCode?: string }>();
const emit = defineEmits<{ (e: 'refresh-bootstrap'): void }>();

const list = ref<Record<string, unknown>[]>([]);
const showDialog = ref(false);
const saving = ref(false);
const form = ref<Record<string, unknown>>({});

async function load() {
  list.value = await listSpaceDocs(props.spaceSlug, 'Space Number Series');
}

function openNew() {
  form.value = {
    series_name: '',
    target_doctype: 'Space RS Vente',
    company_code: props.defaultCompanyCode || props.spaceSlug.toUpperCase(),
    journal_code: 'AC',
    include_year: 1,
    digits: 5,
    current_value: 0,
    is_default: 1,
  };
  showDialog.value = true;
}

function openEdit(row: Record<string, unknown>) {
  form.value = { ...row };
  showDialog.value = true;
}

async function save() {
  saving.value = true;
  try {
    await saveSpaceDoc(props.spaceSlug, 'Space Number Series', form.value);
    showDialog.value = false;
    showToast({ type: 'success', message: 'Number series saved.' });
    await load();
    emit('refresh-bootstrap');
  } finally {
    saving.value = false;
  }
}

onMounted(() => void load());
</script>
