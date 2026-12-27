<template>
<div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
<div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 px-6 py-4">
<div>
<h1 class="text-lg font-semibold text-ink-gray-9">Chart of Accounts (ERPNext)</h1>
<p class="text-xs text-ink-gray-5">
Plan Comptable Tunisien · {{ erpnextCoa.length }} comptes (Read-only from ERPNext)
</p>
</div>
<input
v-model="search"
type="text"
placeholder="Search code or label..."
class="w-60 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none"
/>
</div>
<div class="flex-1 overflow-y-auto p-6">
  <div v-if="!erpnextCoa.length" class="rounded-xl border border-dashed border-outline-gray-2 py-12 text-center text-sm text-ink-gray-5">
    No Chart of Account found in ERPNext for this Entreprise.
  </div>
  <div v-else class="w-full rounded-xl border border-outline-gray-2 p-4">
    <div
      v-for="row in visibleRows"
      :key="row.account.name"
      class="flex items-center justify-between rounded px-2 py-1.5 hover:bg-surface-gray-1"
      :style="{ paddingLeft: `${row.depth * 18 + 8}px` }"
    >
      <div class="flex items-center gap-2 min-w-0">
        <span class="text-xs text-ink-gray-4">
          {{ row.account.is_group ? '▸' : '•' }}
        </span>
        <span class="font-mono text-xs text-ink-gray-6">
          {{ row.account.account_number }}
        </span>
        <span
          class="truncate text-sm"
          :class="row.account.is_group ? 'font-semibold text-ink-gray-9' : 'text-ink-gray-8'"
        >
          {{ row.account.account_name }}
        </span>
      </div>
      <div class="flex items-center gap-3 shrink-0 text-xs text-ink-gray-5">
        <span v-if="row.account.sens">{{ row.account.sens }}</span>
        <span>{{ row.account.account_type || row.account.root_type || (row.account.classe ? `Classe ${row.account.classe}` : '') }}</span>
      </div>
    </div>
  </div>
</div>
</div>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue';
import type { ErpnextCoaRow } from '../spaceApi';

const props = defineProps<{
spaceSlug: string;
erpnextCoa: ErpnextCoaRow[];
}>();

const search = ref('');

const flattened = computed(() => {
const byParent = new Map<string, ErpnextCoaRow[]>();
const knownNames = new Set(props.erpnextCoa.map((a) => a.name));
for (const a of props.erpnextCoa) {
const key = a.parent_chart_of_account && knownNames.has(a.parent_chart_of_account)
? a.parent_chart_of_account
: '__root__';
if (!byParent.has(key)) byParent.set(key, []);
byParent.get(key)!.push(a);
}
const out: { account: ErpnextCoaRow; depth: number }[] = [];
function walk(parent: string, depth: number) {
for (const child of byParent.get(parent) ?? []) {
out.push({ account: child, depth });
walk(child.name, depth + 1);
}
}
walk('__root__', 0);
return out;
});

const visibleRows = computed(() => {
const q = search.value.trim().toLowerCase();
if (!q) return flattened.value;
return flattened.value.filter(
({ account }) =>
account.account_number.toLowerCase().includes(q) ||
account.account_name.toLowerCase().includes(q)
);
});
</script>
