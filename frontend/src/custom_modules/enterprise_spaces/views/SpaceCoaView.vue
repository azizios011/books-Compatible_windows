<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <h1 class="text-lg font-semibold text-ink-gray-9">Chart of Accounts</h1>
      <Button variant="solid" @click="showAdd = true">+ Add Account</Button>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div class="w-full rounded-xl border border-outline-gray-2 p-4">
        <div
          v-for="row in flattened"
          :key="row.account.name"
          class="flex items-center justify-between rounded px-2 py-1.5 hover:bg-surface-gray-1"
          :style="{ paddingLeft: `${row.depth * 20 + 8}px` }"
        >
          <div class="flex items-center gap-2">
            <span class="text-xs text-ink-gray-4">
              {{ row.account.is_group ? '▸' : '•' }}
            </span>
            <span
              class="text-sm"
              :class="
                row.account.is_group
                  ? 'font-semibold text-ink-gray-9'
                  : 'text-ink-gray-8'
              "
            >
              {{ row.account.account_number ? `${row.account.account_number} - ` : '' }}
              {{ row.account.account_name }}
            </span>
          </div>
          <span class="text-xs text-ink-gray-5">
            {{ row.account.account_type || row.account.root_type }}
          </span>
        </div>
      </div>
    </div>

    <Dialog v-model="showAdd" title="Add Account" size="md">
      <div class="space-y-3">
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Account Name *</label>
          <input
            v-model="accName"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Account Number</label>
          <input
            v-model="accNumber"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
          />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Parent Group *</label>
          <select
            v-model="parentAcc"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
          >
            <option v-for="g in groupAccounts" :key="g.name" :value="g.name">
              {{ g.account_name }} ({{ g.root_type }})
            </option>
          </select>
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Account Type</label>
          <select
            v-model="accType"
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
          >
            <option value="">None</option>
            <option value="Bank">Bank</option>
            <option value="Cash">Cash</option>
            <option value="Receivable">Receivable</option>
            <option value="Payable">Payable</option>
            <option value="Income Account">Income Account</option>
            <option value="Expense Account">Expense Account</option>
            <option value="Tax">Tax</option>
          </select>
        </div>
        <label class="flex items-center gap-2 text-xs text-ink-gray-7">
          <input v-model="isGroup" type="checkbox" /> Is Group Account
        </label>
      </div>
      <template #actions>
        <div class="flex justify-end gap-2">
          <Button variant="subtle" @click="showAdd = false">Cancel</Button>
          <Button variant="solid" :loading="saving" @click="create">Create</Button>
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { Button, Dialog } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { computed, ref } from 'vue';
import { createSpaceAccount, type SpaceAccountRow } from '../spaceApi';

const props = defineProps<{
  spaceSlug: string;
  accounts: SpaceAccountRow[];
}>();
const emit = defineEmits<{ (e: 'refresh-bootstrap'): void }>();

const showAdd = ref(false);
const saving = ref(false);
const accName = ref('');
const accNumber = ref('');
const parentAcc = ref('');
const accType = ref('');
const isGroup = ref(false);

const groupAccounts = computed(() =>
  props.accounts.filter((a) => a.is_group)
);

const flattened = computed(() => {
  const byParent = new Map<string, SpaceAccountRow[]>();
  for (const a of props.accounts) {
    const key = a.parent_space_account || '__root__';
    if (!byParent.has(key)) byParent.set(key, []);
    byParent.get(key)!.push(a);
  }
  const out: { account: SpaceAccountRow; depth: number }[] = [];
  function walk(parent: string, depth: number) {
    for (const child of byParent.get(parent) ?? []) {
      out.push({ account: child, depth });
      walk(child.name, depth + 1);
    }
  }
  walk('__root__', 0);
  return out;
});

async function create() {
  if (!accName.value.trim() || !parentAcc.value) return;
  const parent = props.accounts.find((a) => a.name === parentAcc.value);
  if (!parent) return;
  saving.value = true;
  try {
    await createSpaceAccount({
      space_slug: props.spaceSlug,
      account_name: accName.value.trim(),
      account_number: accNumber.value.trim(),
      parent_space_account: parent.name,
      root_type: parent.root_type,
      account_type: accType.value,
      is_group: isGroup.value ? 1 : 0,
    });
    showAdd.value = false;
    accName.value = '';
    accNumber.value = '';
    showToast({ type: 'success', message: 'Account added.' });
    emit('refresh-bootstrap');
  } finally {
    saving.value = false;
  }
}
</script>
