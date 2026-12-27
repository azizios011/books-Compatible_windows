<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div
      class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 px-6 py-4"
    >
      <h1 class="text-lg font-semibold text-ink-gray-9">{{ reportName }}</h1>
      <div class="flex items-center gap-2">
        <input
          v-if="reportName !== 'Balance Sheet'"
          v-model="fromDate"
          type="date"
          class="rounded border border-outline-gray-2 bg-surface-base px-2.5 py-1 text-xs text-ink-gray-8"
        />
        <input
          v-model="toDate"
          type="date"
          class="rounded border border-outline-gray-2 bg-surface-base px-2.5 py-1 text-xs text-ink-gray-8"
        />
        <Button size="sm" variant="outline" @click="load">Refresh</Button>
      </div>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
        Loading {{ reportName }}...
      </div>

      <!-- Balance Sheet -->
      <div v-else-if="reportName === 'Balance Sheet'" class="w-full space-y-6">
        <section
          v-for="sec in (['Asset', 'Liability', 'Equity'] as const)"
          :key="sec"
          class="rounded-xl border border-outline-gray-2 p-5"
        >
          <div class="mb-3 flex justify-between border-b border-outline-gray-1 pb-2">
            <h2 class="text-sm font-semibold text-ink-gray-9">{{ sec }}</h2>
            <span class="text-sm font-semibold tabular-nums text-ink-gray-9">
              {{ Number(bsTotals[sec] || 0).toFixed(3) }}
            </span>
          </div>
          <div
            v-if="!(bsSections[sec] || []).length"
            class="text-xs text-ink-gray-5"
          >
            No entries.
          </div>
          <div v-else class="space-y-1.5">
            <div
              v-for="row in bsSections[sec]"
              :key="String(row.account)"
              class="flex justify-between text-sm text-ink-gray-8"
            >
              <span>{{ row.account_number ? `${row.account_number} - ` : '' }}{{ row.account_name }}</span>
              <span class="tabular-nums">{{ Number(row.balance || 0).toFixed(3) }}</span>
            </div>
          </div>
        </section>
      </div>

      <!-- General Ledger & Trial Balance -->
      <div
        v-else
        class="overflow-x-auto rounded-xl border border-outline-gray-2"
      >
        <div v-if="!rows.length" class="py-12 text-center text-sm text-ink-gray-5">
          No ledger entries in this period.
        </div>
        <table v-else class="w-full text-left text-sm">
          <thead
            class="border-b border-outline-gray-1 bg-surface-gray-1 text-xs font-medium text-ink-gray-5"
          >
            <tr v-if="reportName === 'General Ledger'">
              <th class="px-4 py-2.5">Date</th>
              <th class="px-4 py-2.5">Account</th>
              <th class="px-4 py-2.5">Voucher</th>
              <th class="px-4 py-2.5 text-right">Debit</th>
              <th class="px-4 py-2.5 text-right">Credit</th>
              <th class="px-4 py-2.5 text-right">Balance</th>
            </tr>
            <tr v-else>
              <th class="px-4 py-2.5">Account</th>
              <th class="px-4 py-2.5 text-right">Opening Dr</th>
              <th class="px-4 py-2.5 text-right">Opening Cr</th>
              <th class="px-4 py-2.5 text-right">Debit</th>
              <th class="px-4 py-2.5 text-right">Credit</th>
              <th class="px-4 py-2.5 text-right">Closing Dr</th>
              <th class="px-4 py-2.5 text-right">Closing Cr</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-gray-1">
            <template v-if="reportName === 'General Ledger'">
              <tr v-for="r in rows" :key="String(r.name)">
                <td class="px-4 py-2 text-ink-gray-8">{{ r.posting_date }}</td>
                <td class="px-4 py-2 text-ink-gray-8">{{ r.account }}</td>
                <td class="px-4 py-2 text-ink-gray-6">{{ r.voucher_no }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-8">{{ Number(r.debit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-8">{{ Number(r.credit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-9">{{ Number(r.balance || 0).toFixed(3) }}</td>
              </tr>
            </template>
            <template v-else>
              <tr v-for="r in rows" :key="String(r.account)">
                <td class="px-4 py-2 text-ink-gray-8">{{ r.account_name }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-8">{{ Number(r.opening_debit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-8">{{ Number(r.opening_credit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-8">{{ Number(r.debit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-8">{{ Number(r.credit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-9">{{ Number(r.closing_debit || 0).toFixed(3) }}</td>
                <td class="px-4 py-2 text-right tabular-nums text-ink-gray-9">{{ Number(r.closing_credit || 0).toFixed(3) }}</td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from 'frappe-ui';
import { ref, watch } from 'vue';
import { getSpaceReport } from '../spaceApi';

const props = defineProps<{
  spaceSlug: string;
  reportName: 'General Ledger' | 'Trial Balance' | 'Balance Sheet';
}>();

const loading = ref(true);
const fromDate = ref(`${new Date().getFullYear()}-01-01`);
const toDate = ref(new Date().toISOString().slice(0, 10));
const rows = ref<Record<string, unknown>[]>([]);
const bsSections = ref<Record<string, Record<string, unknown>[]>>({});
const bsTotals = ref<Record<string, number>>({});

async function load() {
  loading.value = true;
  try {
    const res = await getSpaceReport({
      space_slug: props.spaceSlug,
      report_name: props.reportName,
      from_date: fromDate.value,
      to_date: toDate.value,
    });
    if (props.reportName === 'Balance Sheet') {
      bsSections.value = (res.sections as Record<string, Record<string, unknown>[]>) || {};
      bsTotals.value = (res.totals as Record<string, number>) || {};
    } else {
      rows.value = (res.rows as Record<string, unknown>[]) || [];
    }
  } finally {
    loading.value = false;
  }
}

watch(() => props.reportName, () => void load(), { immediate: true });
</script>
