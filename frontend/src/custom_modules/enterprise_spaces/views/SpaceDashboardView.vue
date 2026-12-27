<template>
  <div class="flex h-full flex-col overflow-y-auto bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <h1 class="text-lg font-semibold text-ink-gray-9">Dashboard</h1>
      <span class="text-xs text-ink-gray-5">{{ currency }}</span>
    </div>

    <div class="mx-auto w-full max-w-6xl space-y-6 p-6">
      <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
        Loading dashboard...
      </div>

      <template v-else-if="data">
        <div
          class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2 lg:grid-cols-4"
        >
          <div>
            <div class="text-xs text-ink-gray-5">Paid sales</div>
            <div class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">
              {{ fmt(data.paid_sales) }}
            </div>
          </div>
          <div>
            <div class="text-xs text-ink-gray-5">Unpaid sales</div>
            <div class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">
              {{ fmt(data.unpaid_sales) }}
            </div>
          </div>
          <div>
            <div class="text-xs text-ink-gray-5">Paid purchases</div>
            <div class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">
              {{ fmt(data.paid_purchases) }}
            </div>
          </div>
          <div>
            <div class="text-xs text-ink-gray-5">Unpaid purchases</div>
            <div class="mt-1 text-2xl font-semibold tabular-nums text-ink-gray-9">
              {{ fmt(data.unpaid_purchases) }}
            </div>
          </div>
        </div>

        <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <section class="rounded-xl border border-outline-gray-2 p-5">
            <div class="mb-3 flex items-center justify-between">
              <h2 class="text-sm font-semibold text-ink-gray-8">
                Recent Sales Invoices
              </h2>
              <Button
                size="sm"
                variant="subtle"
                @click="$emit('navigate', { view: 'list', doctype: 'Space Sales Invoice' })"
              >
                View all
              </Button>
            </div>
            <div
              v-if="!data.recent_sales.length"
              class="py-6 text-center text-xs text-ink-gray-5"
            >
              No sales invoices yet.
            </div>
            <div v-else class="divide-y divide-outline-gray-1">
              <button
                v-for="row in data.recent_sales"
                :key="String(row.name)"
                type="button"
                class="flex w-full items-center justify-between py-2.5 text-left hover:bg-surface-gray-1"
                @click="
                  $emit('navigate', {
                    view: 'form',
                    doctype: 'Space Sales Invoice',
                    name: String(row.name),
                  })
                "
              >
                <div>
                  <div class="text-sm font-medium text-ink-gray-8">
                    {{ row.name }}
                  </div>
                  <div class="text-xs text-ink-gray-5">
                    {{ row.customer }} · {{ row.posting_date }}
                  </div>
                </div>
                <div class="text-right">
                  <div class="text-sm font-medium tabular-nums text-ink-gray-9">
                    {{ fmt(Number(row.grand_total || 0)) }}
                  </div>
                  <div class="text-[11px] text-ink-gray-5">{{ row.status }}</div>
                </div>
              </button>
            </div>
          </section>

          <section class="rounded-xl border border-outline-gray-2 p-5">
            <div class="mb-3 flex items-center justify-between">
              <h2 class="text-sm font-semibold text-ink-gray-8">
                Recent Purchase Invoices
              </h2>
              <Button
                size="sm"
                variant="subtle"
                @click="$emit('navigate', { view: 'list', doctype: 'Space Purchase Invoice' })"
              >
                View all
              </Button>
            </div>
            <div
              v-if="!data.recent_purchases.length"
              class="py-6 text-center text-xs text-ink-gray-5"
            >
              No purchase invoices yet.
            </div>
            <div v-else class="divide-y divide-outline-gray-1">
              <button
                v-for="row in data.recent_purchases"
                :key="String(row.name)"
                type="button"
                class="flex w-full items-center justify-between py-2.5 text-left hover:bg-surface-gray-1"
                @click="
                  $emit('navigate', {
                    view: 'form',
                    doctype: 'Space Purchase Invoice',
                    name: String(row.name),
                  })
                "
              >
                <div>
                  <div class="text-sm font-medium text-ink-gray-8">
                    {{ row.name }}
                  </div>
                  <div class="text-xs text-ink-gray-5">
                    {{ row.supplier }} · {{ row.posting_date }}
                  </div>
                </div>
                <div class="text-right">
                  <div class="text-sm font-medium tabular-nums text-ink-gray-9">
                    {{ fmt(Number(row.grand_total || 0)) }}
                  </div>
                  <div class="text-[11px] text-ink-gray-5">{{ row.status }}</div>
                </div>
              </button>
            </div>
          </section>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from 'frappe-ui';
import { computed, onMounted, ref } from 'vue';
import { getSpaceDashboard, type SpaceDashboardData } from '../spaceApi';

const props = defineProps<{ spaceSlug: string }>();
defineEmits<{
  (e: 'navigate', target: Record<string, string>): void;
}>();

const loading = ref(true);
const data = ref<SpaceDashboardData | null>(null);
const currency = computed(() => data.value?.currency || 'TND');

function fmt(val: number) {
  const prec = data.value?.precision ?? 3;
  return `${Number(val || 0).toFixed(prec)} ${currency.value}`;
}

onMounted(async () => {
  loading.value = true;
  try {
    data.value = await getSpaceDashboard(props.spaceSlug);
  } finally {
    loading.value = false;
  }
});
</script>
