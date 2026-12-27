<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <h1 class="text-lg font-semibold text-ink-gray-9">Space Settings</h1>
      <Button variant="solid" :loading="saving" @click="save">Save</Button>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div class="w-full max-w-5xl space-y-6">
        <div class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Company Name</label>
            <input
              v-model="form.company_name"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Matricule Fiscal</label>
            <input
              v-model="form.tax_id"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Email</label>
            <input
              v-model="form.email"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Currency</label>
            <input
              v-model="form.currency"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div class="sm:col-span-2">
            <label class="mb-1 block text-xs text-ink-gray-6">Address</label>
            <textarea
              v-model="form.address"
              rows="2"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div class="sm:col-span-2">
            <label class="mb-1 block text-xs text-ink-gray-6">Print Footer</label>
            <textarea
              v-model="form.footer_text"
              rows="2"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
        </div>

        <div class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2">
          <div
            v-for="field in accountFields"
            :key="field.key"
          >
            <label class="mb-1 block text-xs text-ink-gray-6">{{ field.label }}</label>
            <select
              v-model="form[field.key]"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="">None</option>
              <option v-for="a in leafAccounts" :key="a.name" :value="a.name">
                {{ a.account_number ? `${a.account_number} - ` : '' }}{{ a.account_name }}
              </option>
            </select>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { computed, ref, watch } from 'vue';
import { saveSpaceDoc, type SpaceAccountRow, type SpaceSettingsDoc } from '../spaceApi';

const props = defineProps<{
  spaceSlug: string;
  settings: SpaceSettingsDoc;
  accounts: SpaceAccountRow[];
}>();
const emit = defineEmits<{ (e: 'refresh-bootstrap'): void }>();

const saving = ref(false);
const form = ref<Record<string, unknown>>({});

const leafAccounts = computed(() => props.accounts.filter((a) => !a.is_group));

const accountFields = [
  { key: 'default_receivable_account', label: 'Default Receivable Account' },
  { key: 'default_payable_account', label: 'Default Payable Account' },
  { key: 'default_income_account', label: 'Default Income Account' },
  { key: 'default_expense_account', label: 'Default Expense Account' },
  { key: 'default_cash_account', label: 'Default Cash Account' },
  { key: 'default_bank_account', label: 'Default Bank Account' },
];

watch(
  () => props.settings,
  (val) => {
    form.value = { ...val };
  },
  { immediate: true }
);

async function save() {
  saving.value = true;
  try {
    await saveSpaceDoc(props.spaceSlug, 'Space Settings', form.value);
    showToast({ type: 'success', message: 'Settings saved.' });
    emit('refresh-bootstrap');
  } finally {
    saving.value = false;
  }
}
</script>
