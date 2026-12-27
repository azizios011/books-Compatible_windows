<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <h1 class="text-lg font-semibold text-ink-gray-9">{{ title }}</h1>
      <div class="flex items-center gap-2">
        <input
          v-model="search"
          type="text"
          placeholder="Search..."
          class="w-48 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
        />
        <Button
          v-if="doctype !== 'Print Format'"
          variant="solid"
          @click="$emit('create')"
        >
          + New
        </Button>
      </div>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
        Loading {{ title }}...
      </div>
      <div
        v-else-if="!rows.length"
        class="rounded-xl border border-dashed border-outline-gray-2 py-12 text-center text-sm text-ink-gray-5"
      >
        No {{ title }} records yet.
      </div>
      <div
        v-else
        class="overflow-x-auto rounded-xl border border-outline-gray-2"
      >
        <table class="w-full text-left text-sm">
          <thead
            class="border-b border-outline-gray-1 bg-surface-gray-1 text-xs font-medium text-ink-gray-5"
          >
            <tr>
              <th v-for="col in columns" :key="col.key" class="px-4 py-2.5">
                {{ col.label }}
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-gray-1">
            <tr
              v-for="row in rows"
              :key="String(row.name)"
              class="cursor-pointer transition-colors hover:bg-surface-gray-1"
              @click="$emit('open', String(row.name))"
            >
              <td
                v-for="col in columns"
                :key="col.key"
                class="px-4 py-2.5 text-ink-gray-8"
              >
                {{ formatCell(row[col.key]) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { watchDebounced } from '@vueuse/core';
import { Button } from 'frappe-ui';
import { computed, ref, watch } from 'vue';
import { listSpaceDocs } from '../spaceApi';

const props = defineProps<{
  spaceSlug: string;
  doctype: string;
  title: string;
}>();

defineEmits<{
  (e: 'create'): void;
  (e: 'open', name: string): void;
}>();

const search = ref('');
const loading = ref(true);
const rows = ref<Record<string, unknown>[]>([]);

const COLUMN_MAP: Record<string, { key: string; label: string }[]> = {
  'Space Quotation': [
    { key: 'name', label: 'ID' },
    { key: 'customer', label: 'Customer' },
    { key: 'posting_date', label: 'Date' },
    { key: 'grand_total', label: 'Total' },
    { key: 'status', label: 'Status' },
  ],
  'Space Sales Invoice': [
    { key: 'name', label: 'Invoice' },
    { key: 'customer', label: 'Customer' },
    { key: 'posting_date', label: 'Date' },
    { key: 'grand_total', label: 'Total' },
    { key: 'outstanding_amount', label: 'Outstanding' },
    { key: 'status', label: 'Status' },
  ],
  'Space Sales Payment': [
    { key: 'name', label: 'Payment' },
    { key: 'customer', label: 'Customer' },
    { key: 'posting_date', label: 'Date' },
    { key: 'mode_of_payment', label: 'Mode' },
    { key: 'amount', label: 'Amount' },
    { key: 'status', label: 'Status' },
  ],
  'Space Customer': [
    { key: 'customer_name', label: 'Name' },
    { key: 'tax_id', label: 'Matricule Fiscal' },
    { key: 'phone', label: 'Phone' },
    { key: 'email', label: 'Email' },
  ],
  'Space Purchase Invoice': [
    { key: 'name', label: 'Invoice' },
    { key: 'supplier', label: 'Supplier' },
    { key: 'posting_date', label: 'Date' },
    { key: 'grand_total', label: 'Total' },
    { key: 'outstanding_amount', label: 'Outstanding' },
    { key: 'status', label: 'Status' },
  ],
  'Space Purchase Payment': [
    { key: 'name', label: 'Payment' },
    { key: 'supplier', label: 'Supplier' },
    { key: 'posting_date', label: 'Date' },
    { key: 'mode_of_payment', label: 'Mode' },
    { key: 'amount', label: 'Amount' },
    { key: 'status', label: 'Status' },
  ],
  'Space Supplier': [
    { key: 'supplier_name', label: 'Name' },
    { key: 'tax_id', label: 'Matricule Fiscal' },
    { key: 'phone', label: 'Phone' },
    { key: 'email', label: 'Email' },
  ],
  'Space Item': [
    { key: 'item_code', label: 'Code' },
    { key: 'item_name', label: 'Name' },
    { key: 'item_type', label: 'Type' },
    { key: 'uom', label: 'UOM' },
    { key: 'standard_rate', label: 'Rate' },
  ],
  'Space Mode of Payment': [
    { key: 'mode_name', label: 'Mode' },
    { key: 'payment_type', label: 'Type' },
    { key: 'default_account', label: 'Account' },
  ],
  'Space Tax Template': [
    { key: 'title', label: 'Title' },
    { key: 'tax_scope', label: 'Applies To' },
  ],
  'Print Format': [
    { key: 'name', label: 'Format Name' },
    { key: 'doc_type', label: 'DocType' },
    { key: 'standard', label: 'Standard' },
  ],
};

const columns = computed(
  () =>
    COLUMN_MAP[props.doctype] || [
      { key: 'name', label: 'Name' },
      { key: 'modified', label: 'Modified' },
    ]
);

function formatCell(val: unknown) {
  if (val === null || val === undefined || val === '') return '—';
  if (typeof val === 'number') return Number.isInteger(val) ? String(val) : val.toFixed(3);
  return String(val);
}

async function load() {
  loading.value = true;
  try {
    rows.value = await listSpaceDocs(props.spaceSlug, props.doctype, search.value);
  } finally {
    loading.value = false;
  }
}

watch(() => props.doctype, () => {
  search.value = '';
  void load();
});

watchDebounced(search, () => void load(), { debounce: 250, immediate: true });
</script>
