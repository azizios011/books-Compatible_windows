<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <div class="flex items-center gap-3">
        <Button variant="ghost" size="sm" @click="$emit('back')">
          ← Back
        </Button>
        <div>
          <h1 class="text-lg font-semibold text-ink-gray-9">
            {{ docName || `New ${title}` }}
          </h1>
          <p v-if="form.status" class="text-xs text-ink-gray-5">
            Status: {{ form.status }}
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <Button
          v-if="docName && isSubmittable && form.docstatus === 1"
          variant="outline"
          @click="openPrint"
        >
          Print
        </Button>
        <Button
          v-if="docName && form.docstatus === 0"
          variant="ghost"
          theme="red"
          :loading="busy"
          @click="remove"
        >
          Delete
        </Button>
        <Button
          v-if="docName && isSubmittable && form.docstatus === 1"
          variant="outline"
          theme="red"
          :loading="busy"
          @click="cancel"
        >
          Cancel
        </Button>
        <Button
          v-if="docName && isSubmittable && form.docstatus === 0"
          variant="outline"
          :loading="busy"
          @click="submit"
        >
          Submit
        </Button>
        <Button
          v-if="!isSubmittedOrCancelled && doctype !== 'Print Format'"
          variant="solid"
          :loading="busy"
          @click="save"
        >
          Save
        </Button>
      </div>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
        Loading document...
      </div>

      <div v-else class="w-full space-y-6">
        <p v-if="errorMsg" class="rounded bg-surface-red-2 px-4 py-2 text-sm text-ink-red-3">
          {{ errorMsg }}
        </p>

        <!-- Print Format Preview Only -->
        <div
          v-if="doctype === 'Print Format'"
          class="rounded-xl border border-outline-gray-2 p-5 text-sm text-ink-gray-7"
        >
          <p><strong>Name:</strong> {{ form.name }}</p>
          <p class="mt-2"><strong>DocType:</strong> {{ form.doc_type }}</p>
          <p class="mt-2"><strong>Standard:</strong> {{ form.standard }}</p>
          <p class="mt-4 text-xs text-ink-gray-5">
            Print formats can be customized in Frappe Print Designer by firm managers.
          </p>
        </div>

        <!-- Party Forms (Customer / Supplier) -->
        <div
          v-else-if="doctype === 'Space Customer' || doctype === 'Space Supplier'"
          class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2"
        >
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Name *</label>
            <input
              v-model="partyNameValue"
              :disabled="!!docName"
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
            <label class="mb-1 block text-xs text-ink-gray-6">Phone</label>
            <input
              v-model="form.phone"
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
        </div>

        <!-- Space Item -->
        <div
          v-else-if="doctype === 'Space Item'"
          class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2"
        >
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Item Code *</label>
            <input
              v-model="form.item_code"
              :disabled="!!docName"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Item Name *</label>
            <input
              v-model="form.item_name"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Type</label>
            <select
              v-model="form.item_type"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="Product">Product</option>
              <option value="Service">Service</option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">UOM</label>
            <input
              v-model="form.uom"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Standard Rate</label>
            <input
              v-model.number="form.standard_rate"
              type="number"
              step="0.001"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Default Tax Template</label>
            <select
              v-model="form.tax_template"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="">None</option>
              <option v-for="t in bootstrap.tax_templates" :key="t.name" :value="t.name">
                {{ t.title }}
              </option>
            </select>
          </div>
        </div>

        <!-- Space Mode of Payment -->
        <div
          v-else-if="doctype === 'Space Mode of Payment'"
          class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2"
        >
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Mode Name *</label>
            <input
              v-model="form.mode_name"
              :disabled="!!docName"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Type</label>
            <select
              v-model="form.payment_type"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="Cash">Cash</option>
              <option value="Bank">Bank</option>
              <option value="General">General</option>
            </select>
          </div>
          <div class="sm:col-span-2">
            <label class="mb-1 block text-xs text-ink-gray-6">Default Account</label>
            <select
              v-model="form.default_account"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="">Select account...</option>
              <option
                v-for="a in leafAccounts"
                :key="a.name"
                :value="a.name"
              >
                {{ a.account_number ? `${a.account_number} - ` : '' }}{{ a.account_name }}
              </option>
            </select>
          </div>
        </div>

        <!-- Space Tax Template -->
        <div
          v-else-if="doctype === 'Space Tax Template'"
          class="space-y-4 rounded-xl border border-outline-gray-2 p-5"
        >
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Title *</label>
              <input
                v-model="form.title"
                :disabled="!!docName"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Applies To</label>
              <select
                v-model="form.tax_scope"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              >
                <option value="Both">Both</option>
                <option value="Sales">Sales</option>
                <option value="Purchases">Purchases</option>
              </select>
            </div>
          </div>
          <div>
            <div class="mb-2 flex items-center justify-between">
              <span class="text-xs font-medium text-ink-gray-6">Tax Rows</span>
              <Button size="sm" variant="outline" @click="addTaxRow">+ Add Row</Button>
            </div>
            <div class="space-y-2">
              <div
                v-for="(row, idx) in taxRows"
                :key="idx"
                class="grid grid-cols-12 items-center gap-2"
              >
                <select
                  v-model="row.account_head"
                  class="col-span-5 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-sm text-ink-gray-9"
                >
                  <option value="">Account...</option>
                  <option v-for="a in leafAccounts" :key="a.name" :value="a.name">
                    {{ a.account_name }}
                  </option>
                </select>
                <input
                  v-model="row.description"
                  placeholder="Description"
                  class="col-span-4 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-sm text-ink-gray-9"
                />
                <input
                  v-model.number="row.rate"
                  type="number"
                  step="0.1"
                  class="col-span-2 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-sm text-ink-gray-9"
                />
                <Button
                  class="col-span-1"
                  size="sm"
                  variant="ghost"
                  theme="red"
                  @click="taxRows.splice(idx, 1)"
                >
                  ×
                </Button>
              </div>
            </div>
          </div>
        </div>

        <!-- Space Sales Payment / Purchase Payment -->
        <div
          v-else-if="doctype === 'Space Sales Payment' || doctype === 'Space Purchase Payment'"
          class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2"
        >
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">
              {{ doctype === 'Space Sales Payment' ? 'Customer *' : 'Supplier *' }}
            </label>
            <select
              v-model="paymentParty"
              :disabled="isSubmittedOrCancelled"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="">Select...</option>
              <option
                v-for="p in doctype === 'Space Sales Payment' ? bootstrap.customers : bootstrap.suppliers"
                :key="p.name"
                :value="p.name"
              >
                {{ p.customer_name || p.supplier_name }}
              </option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Posting Date *</label>
            <input
              v-model="form.posting_date"
              type="date"
              :disabled="isSubmittedOrCancelled"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Mode of Payment *</label>
            <select
              v-model="form.mode_of_payment"
              :disabled="isSubmittedOrCancelled"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="">Select...</option>
              <option v-for="m in bootstrap.modes_of_payment" :key="m.name" :value="m.name">
                {{ m.mode_name }}
              </option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Amount *</label>
            <input
              v-model.number="form.amount"
              type="number"
              step="0.001"
              :disabled="isSubmittedOrCancelled"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Linked Invoice (optional)</label>
            <select
              v-model="paymentInvoice"
              :disabled="isSubmittedOrCancelled"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            >
              <option value="">None (on account)</option>
              <option v-for="inv in openInvoices" :key="String(inv.name)" :value="String(inv.name)">
                {{ inv.name }} ({{ inv.outstanding_amount }} due)
              </option>
            </select>
          </div>
          <div>
            <label class="mb-1 block text-xs text-ink-gray-6">Reference No</label>
            <input
              v-model="form.reference_no"
              :disabled="isSubmittedOrCancelled"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
            />
          </div>
        </div>

        <!-- Quotation / Sales Invoice / Purchase Invoice -->
        <template v-else>
          <div class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-3">
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">
                {{ isPurchase ? 'Supplier *' : 'Customer *' }}
              </label>
              <select
                v-model="invoiceParty"
                :disabled="isSubmittedOrCancelled"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              >
                <option value="">Select...</option>
                <option
                  v-for="p in isPurchase ? bootstrap.suppliers : bootstrap.customers"
                  :key="p.name"
                  :value="p.name"
                >
                  {{ p.customer_name || p.supplier_name }}
                </option>
              </select>
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Date *</label>
              <input
                v-model="form.posting_date"
                type="date"
                :disabled="isSubmittedOrCancelled"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Tax Template</label>
              <select
                v-model="form.tax_template"
                :disabled="isSubmittedOrCancelled"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              >
                <option value="">None (0%)</option>
                <option v-for="t in bootstrap.tax_templates" :key="t.name" :value="t.name">
                  {{ t.title }}
                </option>
              </select>
            </div>
          </div>

          <div class="rounded-xl border border-outline-gray-2 p-5">
            <div class="mb-3 flex items-center justify-between">
              <h2 class="text-sm font-semibold text-ink-gray-8">Items</h2>
              <Button
                v-if="!isSubmittedOrCancelled"
                size="sm"
                variant="outline"
                @click="addItemRow"
              >
                + Add Item
              </Button>
            </div>

            <div class="space-y-2">
              <div
                v-for="(row, idx) in itemRows"
                :key="idx"
                class="grid grid-cols-12 items-center gap-2"
              >
                <select
                  v-model="row.item"
                  :disabled="isSubmittedOrCancelled"
                  class="col-span-5 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-sm text-ink-gray-9"
                  @change="onPickItem(row)"
                >
                  <option value="">Select item...</option>
                  <option v-for="it in bootstrap.items" :key="it.name" :value="it.name">
                    {{ it.item_name }}
                  </option>
                </select>
                <input
                  v-model.number="row.qty"
                  type="number"
                  step="0.01"
                  placeholder="Qty"
                  :disabled="isSubmittedOrCancelled"
                  class="col-span-2 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-sm text-ink-gray-9"
                />
                <input
                  v-model.number="row.rate"
                  type="number"
                  step="0.001"
                  placeholder="Rate"
                  :disabled="isSubmittedOrCancelled"
                  class="col-span-2 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-sm text-ink-gray-9"
                />
                <div class="col-span-2 text-right text-sm tabular-nums text-ink-gray-8">
                  {{ ((row.qty || 0) * (row.rate || 0)).toFixed(3) }}
                </div>
                <Button
                  v-if="!isSubmittedOrCancelled"
                  class="col-span-1"
                  size="sm"
                  variant="ghost"
                  theme="red"
                  @click="itemRows.splice(idx, 1)"
                >
                  ×
                </Button>
              </div>
            </div>

            <div class="mt-5 flex justify-end border-t border-outline-gray-1 pt-4">
              <div class="w-64 space-y-1.5 text-sm">
                <div class="flex justify-between text-ink-gray-6">
                  <span>Net Total</span>
                  <span class="tabular-nums">{{ computedNet.toFixed(3) }}</span>
                </div>
                <div class="flex justify-between text-ink-gray-6">
                  <span>Taxes</span>
                  <span class="tabular-nums">{{ computedTax.toFixed(3) }}</span>
                </div>
                <div class="flex justify-between border-t border-outline-gray-1 pt-1.5 font-semibold text-ink-gray-9">
                  <span>Grand Total</span>
                  <span class="tabular-nums">{{ (computedNet + computedTax).toFixed(3) }}</span>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <Dialog v-model="showPrint" title="Print Preview" size="2xl">
      <div
        class="max-h-[70vh] overflow-y-auto rounded border border-outline-gray-2 bg-white p-4 text-black"
        v-html="printHtml"
      />
      <template #actions>
        <Button variant="subtle" @click="showPrint = false">Close</Button>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { Button, Dialog } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { computed, onMounted, ref, watch } from 'vue';
import {
  cancelSpaceDoc,
  deleteSpaceDoc,
  getSpaceDoc,
  getSpacePrintHtml,
  saveSpaceDoc,
  submitSpaceDoc,
  type SpaceBootstrap,
} from '../spaceApi';

const props = defineProps<{
  spaceSlug: string;
  doctype: string;
  title: string;
  docName: string;
  bootstrap: SpaceBootstrap;
}>();

const emit = defineEmits<{
  (e: 'back'): void;
  (e: 'saved', name: string): void;
  (e: 'refresh-bootstrap'): void;
}>();

const loading = ref(false);
const busy = ref(false);
const errorMsg = ref('');
const form = ref<Record<string, unknown>>({});
const itemRows = ref<Record<string, unknown>[]>([]);
const taxRows = ref<Record<string, unknown>[]>([]);
const openInvoices = ref<Record<string, unknown>[]>([]);
const showPrint = ref(false);
const printHtml = ref('');

const SUBMITTABLE = new Set([
  'Space Quotation',
  'Space Sales Invoice',
  'Space Sales Payment',
  'Space Purchase Invoice',
  'Space Purchase Payment',
]);

const isSubmittable = computed(() => SUBMITTABLE.has(props.doctype));
const isSubmittedOrCancelled = computed(
  () => Number(form.value.docstatus || 0) !== 0
);
const isPurchase = computed(
  () => props.doctype === 'Space Purchase Invoice'
);
const leafAccounts = computed(() =>
  props.bootstrap.accounts.filter((a) => !a.is_group)
);

const partyNameValue = computed({
  get: () =>
    String(
      props.doctype === 'Space Customer'
        ? form.value.customer_name || ''
        : form.value.supplier_name || ''
    ),
  set: (v: string) => {
    if (props.doctype === 'Space Customer') form.value.customer_name = v;
    else form.value.supplier_name = v;
  },
});

const invoiceParty = computed({
  get: () =>
    String(isPurchase.value ? form.value.supplier || '' : form.value.customer || ''),
  set: (v: string) => {
    if (isPurchase.value) form.value.supplier = v;
    else form.value.customer = v;
  },
});

const paymentParty = computed({
  get: () =>
    String(
      props.doctype === 'Space Sales Payment'
        ? form.value.customer || ''
        : form.value.supplier || ''
    ),
  set: (v: string) => {
    if (props.doctype === 'Space Sales Payment') form.value.customer = v;
    else form.value.supplier = v;
  },
});

const paymentInvoice = computed({
  get: () =>
    String(
      props.doctype === 'Space Sales Payment'
        ? form.value.sales_invoice || ''
        : form.value.purchase_invoice || ''
    ),
  set: (v: string) => {
    if (props.doctype === 'Space Sales Payment') form.value.sales_invoice = v;
    else form.value.purchase_invoice = v;
    const match = openInvoices.value.find((i) => i.name === v);
    if (match && !form.value.amount) {
      form.value.amount = Number(match.outstanding_amount || 0);
    }
  },
});

const computedNet = computed(() =>
  itemRows.value.reduce(
    (sum, r) => sum + Number(r.qty || 0) * Number(r.rate || 0),
    0
  )
);

const computedTax = computed(() => {
  const tpl = props.bootstrap.tax_templates.find(
    (t) => t.name === form.value.tax_template
  );
  if (!tpl) return 0;
  const pct = tpl.rows.reduce((s, r) => s + Number(r.rate || 0), 0);
  return (computedNet.value * pct) / 100;
});

function addItemRow() {
  itemRows.value.push({ item: '', item_name: '', qty: 1, rate: 0 });
}

function addTaxRow() {
  taxRows.value.push({ account_head: '', description: '', rate: 19 });
}

function onPickItem(row: Record<string, unknown>) {
  const found = props.bootstrap.items.find((i) => i.name === row.item);
  if (found) {
    row.item_name = found.item_name;
    row.rate = found.standard_rate;
    if (!form.value.tax_template && found.tax_template) {
      form.value.tax_template = found.tax_template;
    }
  }
}

async function initForm() {
  errorMsg.value = '';
  if (!props.docName) {
    const today = new Date().toISOString().slice(0, 10);
    form.value = {
      docstatus: 0,
      posting_date: today,
      item_type: 'Product',
      uom: 'Unit',
      standard_rate: 0,
      payment_type: 'Cash',
      tax_scope: 'Both',
      amount: 0,
    };
    itemRows.value = [{ item: '', item_name: '', qty: 1, rate: 0 }];
    taxRows.value = [{ account_head: '', description: 'TVA 19%', rate: 19 }];
    return;
  }
  loading.value = true;
  try {
    const doc = await getSpaceDoc(props.spaceSlug, props.doctype, props.docName);
    form.value = doc;
    itemRows.value = Array.isArray(doc.items)
      ? (doc.items as Record<string, unknown>[])
      : [];
    taxRows.value = Array.isArray(doc.taxes)
      ? (doc.taxes as Record<string, unknown>[])
      : [];
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    loading.value = false;
  }
}

watch(
  () => [props.doctype, props.docName],
  () => void initForm(),
  { immediate: true }
);

onMounted(async () => {
  if (
    props.doctype === 'Space Sales Payment' ||
    props.doctype === 'Space Purchase Payment'
  ) {
    const { listSpaceDocs } = await import('../spaceApi');
    const invType =
      props.doctype === 'Space Sales Payment'
        ? 'Space Sales Invoice'
        : 'Space Purchase Invoice';
    const all = await listSpaceDocs(props.spaceSlug, invType);
    openInvoices.value = all.filter((r) => Number(r.outstanding_amount || 0) > 0);
  }
});

async function save() {
  busy.value = true;
  errorMsg.value = '';
  try {
    const payload: Record<string, unknown> = { ...form.value };
    if (
      props.doctype === 'Space Quotation' ||
      props.doctype === 'Space Sales Invoice' ||
      props.doctype === 'Space Purchase Invoice'
    ) {
      payload.items = itemRows.value.filter((r) => r.item);
    }
    if (props.doctype === 'Space Tax Template') {
      payload.taxes = taxRows.value.filter((r) => r.account_head);
    }
    const saved = await saveSpaceDoc(props.spaceSlug, props.doctype, payload);
    form.value = saved;
    showToast({ type: 'success', message: 'Saved.' });
    emit('refresh-bootstrap');
    emit('saved', String(saved.name));
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    busy.value = false;
  }
}

async function submit() {
  if (!props.docName) return;
  busy.value = true;
  errorMsg.value = '';
  try {
    form.value = await submitSpaceDoc(
      props.spaceSlug,
      props.doctype,
      props.docName
    );
    showToast({ type: 'success', message: 'Submitted.' });
    emit('refresh-bootstrap');
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    busy.value = false;
  }
}

async function cancel() {
  if (!props.docName) return;
  busy.value = true;
  errorMsg.value = '';
  try {
    form.value = await cancelSpaceDoc(
      props.spaceSlug,
      props.doctype,
      props.docName
    );
    showToast({ type: 'success', message: 'Cancelled.' });
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    busy.value = false;
  }
}

async function remove() {
  if (!props.docName) return;
  busy.value = true;
  try {
    await deleteSpaceDoc(props.spaceSlug, props.doctype, props.docName);
    showToast({ type: 'success', message: 'Deleted.' });
    emit('refresh-bootstrap');
    emit('back');
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    busy.value = false;
  }
}

async function openPrint() {
  if (!props.docName) return;
  printHtml.value = await getSpacePrintHtml(
    props.spaceSlug,
    props.doctype,
    props.docName
  );
  showPrint.value = true;
}
</script>
