<template>
  <div class="relative flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 px-6 py-4">
      <div>
        <h1 class="text-lg font-semibold text-ink-gray-9">{{ title }}</h1>
        <p class="text-xs text-ink-gray-5">{{ subtitle }} · Exercice: {{ activeExercice || 'All' }}</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <input v-model="search" type="text" placeholder="Search MVT, fournisseur, ref..." class="w-48 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none" />
        <input ref="importInput" type="file" accept=".json,.pdf,image/*" class="hidden" @change="handleImportFile" />
        <Button variant="outline" :loading="importing" @click="importInput?.click()">Import</Button>
        <Button variant="outline" @click="toggleSendPanel">
          Send to ERPNext
          <span v-if="summary && summary.unsent_count" class="ml-1.5 rounded bg-surface-gray-3 px-1.5 py-0.5 text-[10px]">{{ summary.unsent_count }}</span>
        </Button>
        <Button v-if="isFactureAchat && selectedNames.length" variant="outline" :loading="creatingReleve" @click="makeReleve">
          Create Relevé ({{ selectedNames.length }})
        </Button>
        <Button variant="solid" @click="$emit('create')">+ New {{ title }}</Button>
      </div>
    </div>

    <div class="flex-1 overflow-y-auto p-6">
      <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">Loading {{ title }}...</div>
      <div v-else-if="!rows.length" class="rounded-xl border border-dashed border-outline-gray-2 py-12 text-center text-sm text-ink-gray-5">
        No {{ title }} records yet. Click "+ New {{ title }}" or "Import".
      </div>
      <div v-else class="overflow-x-auto rounded-xl border border-outline-gray-2">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-outline-gray-1 bg-surface-gray-1 text-xs font-medium text-ink-gray-5">
            <tr>
              <th v-if="isFactureAchat" class="w-10 px-3 py-2.5" @click.stop>
                <input type="checkbox" :checked="allSelected" @change="toggleAll" class="rounded border-outline-gray-3" />
              </th>
              <th class="px-4 py-2.5">MVT</th>
              <th class="px-4 py-2.5">Date</th>
              <th class="px-4 py-2.5">{{ partyLabel }}</th>
              <th class="px-4 py-2.5">Référence</th>
              <th class="px-4 py-2.5 text-right">{{ amountLabel }}</th>
              <th class="px-4 py-2.5">Statut</th>
              <th class="px-4 py-2.5">ERPNext</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-gray-1">
            <tr v-for="row in rows" :key="String(row.name)" class="cursor-pointer transition-colors hover:bg-surface-gray-1" @click="$emit('open', String(row.name))">
              <td v-if="isFactureAchat" class="w-10 px-3 py-2.5" @click.stop>
                <input type="checkbox" :checked="selectedNames.includes(String(row.name))" @change="toggleRow(String(row.name))" class="rounded border-outline-gray-3" />
              </td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-9">{{ row.mvt || row.name }}</td>
              <td class="px-4 py-2.5 text-ink-gray-7">{{ row.posting_date }}</td>
              <td class="px-4 py-2.5 text-ink-gray-8">{{ row[partyField] || '—' }}</td>
              <td class="px-4 py-2.5 text-ink-gray-6">{{ row.reference_number || '—' }}</td>
              <td class="px-4 py-2.5 text-right tabular-nums font-medium text-ink-gray-9">{{ Number(row[amountField] || 0).toFixed(3) }}</td>
              <td class="px-4 py-2.5"><span class="rounded bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-7">{{ row.status || 'Draft' }}</span></td>
              <td class="px-4 py-2.5 font-mono text-xs text-ink-gray-5">{{ row[erpField] || 'Not sent' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="showSendPanel" class="fixed bottom-5 right-5 z-40 flex max-h-[80vh] w-[26rem] flex-col rounded-xl border border-outline-gray-3 bg-surface-base shadow-2xl">
      <div class="flex items-center justify-between border-b border-outline-gray-1 px-4 py-3">
        <div>
          <div class="text-sm font-semibold text-ink-gray-9">Send {{ title }} to ERPNext</div>
          <div class="text-[11px] text-ink-gray-5">Facturation / {{ erpTarget }} · Exercice {{ activeExercice || 'Auto' }}</div>
        </div>
        <Button size="sm" variant="ghost" @click="showSendPanel = false">×</Button>
      </div>
      <div class="flex-1 space-y-4 overflow-y-auto p-4">
        <div v-if="summary" class="grid grid-cols-2 gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3 text-xs">
          <div><div class="text-ink-gray-5">Total Documents</div><div class="text-lg font-semibold text-ink-gray-9">{{ summary.total_count }}</div></div>
          <div><div class="text-ink-gray-5">Ready to Send</div><div class="text-lg font-semibold text-ink-gray-9">{{ summary.unsent_count }}</div></div>
        </div>
        <div v-if="summary?.months?.length" class="space-y-3">
          <div v-for="m in summary.months" :key="m.month" class="rounded-lg border border-outline-gray-2 p-3">
            <div class="flex items-center justify-between text-xs font-semibold text-ink-gray-8">
              <span>{{ m.label }}</span><span>{{ m.total }} docs ({{ m.unsent }} unsent)</span>
            </div>
            <div class="mt-2 space-y-1.5 border-t border-outline-gray-1 pt-2">
              <div v-for="d in m.days" :key="d.date" class="flex items-center justify-between text-xs text-ink-gray-6">
                <span>{{ d.date }}</span><span>{{ d.total }} doc(s) · {{ d.unsent }} unsent</span>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="py-4 text-center text-xs text-ink-gray-5">No documents in this period.</div>
        <div class="rounded-lg border border-outline-gray-2 p-3">
          <div class="flex items-center justify-between">
            <span class="text-xs font-semibold text-ink-gray-8">Number Series (Ledger MVT)</span>
            <button type="button" class="text-[11px] text-ink-gray-6 underline hover:text-ink-gray-9" @click="$emit('open-number-series')">Manage Series</button>
          </div>
          <div v-if="defaultSeries" class="mt-1.5 font-mono text-[11px] text-ink-gray-6">{{ defaultSeries.preview }} ({{ defaultSeries.series_name }})</div>
        </div>
      </div>
      <div class="flex items-center justify-between border-t border-outline-gray-1 px-4 py-3">
        <span class="text-xs text-ink-gray-5">{{ sendFeedback || `Target: Facturation / ${erpTarget}` }}</span>
        <Button variant="solid" size="sm" :loading="sending" :disabled="!summary?.unsent_count" @click="sendAllUnsent">Send Unsent ({{ summary?.unsent_count || 0 }})</Button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { watchDebounced } from '@vueuse/core';
import { Button } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { getHeaders } from 'src/web/api';
import { computed, ref, watch } from 'vue';
import {
  createReleveAchatFromInvoices,
  getFactureAchatSendSummary,
  getReleveAchatSendSummary,
  getRsAchatSendSummary,
  listSpaceDocs,
  saveSpaceDoc,
  sendFactureAchatToErpnext,
  sendReleveAchatToErpnext,
  sendRsAchatToErpnext,
  type RsSendSummary,
  type SpaceBootstrap,
} from '../spaceApi';

const props = defineProps<{
  spaceSlug: string;
  doctype: 'Space RS Achat' | 'Space Purchase Invoice' | 'Space Releve Achat';
  activeExercice?: string | null;
  bootstrap: SpaceBootstrap;
}>();

const emit = defineEmits<{
  (e: 'create'): void;
  (e: 'open', name: string): void;
  (e: 'open-releve-achat', name: string): void;
  (e: 'open-number-series'): void;
  (e: 'refresh-bootstrap'): void;
}>();

const META = {
  'Space RS Achat': { title: 'RS Achat', subtitle: 'Certificats de Retenue à la Source (Achat)', erpTarget: 'RS Achat', partyLabel: 'Fournisseur', partyField: 'beneficiary_name', amountLabel: 'Retenue', amountField: 'total_retenue', erpField: 'erpnext_rs_achat' },
  'Space Purchase Invoice': { title: 'Facture Achat', subtitle: 'Factures Fournisseurs (TND + DC + TVA)', erpTarget: 'Facture Achat', partyLabel: 'Fournisseur', partyField: 'supplier_name_ocr', amountLabel: 'Total TTC', amountField: 'total_ttc', erpField: 'erpnext_facture_achat' },
  'Space Releve Achat': { title: 'Relevé Achat', subtitle: 'Relevés des Achats (RS ≥ 1000)', erpTarget: 'Releve Achat', partyLabel: 'Période', partyField: 'period_label', amountLabel: 'Total TTC', amountField: 'total_ttc', erpField: 'erpnext_releve_achat' },
};

const cfg = computed(() => META[props.doctype]);
const title = computed(() => cfg.value.title);
const subtitle = computed(() => cfg.value.subtitle);
const erpTarget = computed(() => cfg.value.erpTarget);
const partyLabel = computed(() => cfg.value.partyLabel);
const partyField = computed(() => cfg.value.partyField);
const amountLabel = computed(() => cfg.value.amountLabel);
const amountField = computed(() => cfg.value.amountField);
const erpField = computed(() => cfg.value.erpField);

const search = ref('');
const loading = ref(true);
const rows = ref<Record<string, unknown>[]>([]);
const importInput = ref<HTMLInputElement | null>(null);
const importing = ref(false);
const showSendPanel = ref(false);
const summary = ref<RsSendSummary | null>(null);
const sending = ref(false);
const sendFeedback = ref('');
const isFactureAchat = computed(() => props.doctype === 'Space Purchase Invoice');
const selectedNames = ref<string[]>([]);
const creatingReleve = ref(false);
const allSelected = computed(
  () => rows.value.length > 0 && rows.value.every((r) => selectedNames.value.includes(String(r.name)))
);
function toggleAll(e: Event) {
  const checked = (e.target as HTMLInputElement).checked;
  selectedNames.value = checked ? rows.value.map((r) => String(r.name)) : [];
}
function toggleRow(name: string) {
  if (selectedNames.value.includes(name)) {
    selectedNames.value = selectedNames.value.filter((n) => n !== name);
  } else {
    selectedNames.value = [...selectedNames.value, name];
  }
}
async function makeReleve() {
  if (!selectedNames.value.length) return;
  creatingReleve.value = true;
  try {
    const res = await createReleveAchatFromInvoices({
      space_slug: props.spaceSlug,
      invoice_names: selectedNames.value,
      exercice: props.activeExercice,
    });
    selectedNames.value = [];
    showToast({ type: 'success', message: `Created Relevé Achat ${res.mvt || res.name} (${res.row_count} invoices).` });
    emit('open-releve-achat', res.name);
  } catch (err) {
    showToast({ type: 'error', message: err instanceof Error ? err.message : String(err) });
  } finally {
    creatingReleve.value = false;
  }
}

const defaultSeries = computed(() =>
  props.bootstrap.number_series.find((s) => s.target_doctype === props.doctype && s.is_default) ??
  props.bootstrap.number_series.find((s) => s.target_doctype === props.doctype)
);

async function load() {
  loading.value = true;
  try {
    rows.value = await listSpaceDocs(props.spaceSlug, props.doctype, search.value, props.activeExercice);
  } finally {
    loading.value = false;
  }
}

async function loadSummary() {
  if (props.doctype === 'Space RS Achat') summary.value = await getRsAchatSendSummary(props.spaceSlug, props.activeExercice);
  else if (props.doctype === 'Space Purchase Invoice') summary.value = await getFactureAchatSendSummary(props.spaceSlug, props.activeExercice);
  else summary.value = await getReleveAchatSendSummary(props.spaceSlug, props.activeExercice);
}

function toggleSendPanel() {
  showSendPanel.value = !showSendPanel.value;
  if (showSendPanel.value) {
    sendFeedback.value = '';
    void loadSummary();
  }
}

async function sendAllUnsent() {
  sending.value = true;
  sendFeedback.value = '';
  try {
    const res =
      props.doctype === 'Space RS Achat'
        ? await sendRsAchatToErpnext({ space_slug: props.spaceSlug, exercice: props.activeExercice })
        : props.doctype === 'Space Purchase Invoice'
          ? await sendFactureAchatToErpnext({ space_slug: props.spaceSlug, exercice: props.activeExercice })
          : await sendReleveAchatToErpnext({ space_slug: props.spaceSlug, exercice: props.activeExercice });
    sendFeedback.value = `Sent ${res.sent.length}, errors ${res.errors.length}`;
    if (res.sent.length) showToast({ type: 'success', message: `Sent ${res.sent.length} ${title.value}(s) to ERPNext.` });
    if (res.errors.length) showToast({ type: 'error', message: res.errors[0].error });
    await Promise.all([load(), loadSummary()]);
  } finally {
    sending.value = false;
  }
}

async function handleImportFile(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  importing.value = true;
  try {
    if (file.name.toLowerCase().endsWith('.json')) {
      const parsed = JSON.parse(await file.text()) as Record<string, unknown>;
      parsed.exercice = props.activeExercice || parsed.exercice;
      const saved = await saveSpaceDoc(props.spaceSlug, props.doctype, parsed);
      showToast({ type: 'success', message: `Imported ${saved.name}` });
      emit('refresh-bootstrap');
      emit('open', String(saved.name));
      return;
    }
    const form = new FormData();
    form.append('file', file);
    form.append('is_private', '1');
    const headers = getHeaders();
    delete headers['Content-Type'];
    const up = await fetch('/api/method/upload_file', { method: 'POST', headers, body: form });
    const upJson = (await up.json()) as { message?: { file_url?: string } };
    const fileUrl = upJson.message?.file_url;
    if (!up.ok || !fileUrl) throw new Error('File upload failed');

    const stem = file.name.replace(/\.[^.]+$/, '');
    const payload: Record<string, unknown> = { posting_date: new Date().toISOString().slice(0, 10), exercice: props.activeExercice || undefined, attachment: fileUrl };
    if (props.doctype === 'Space Purchase Invoice') {
      payload.supplier_name_ocr = stem;
      payload.items = [{ designation: stem, qty: 1, pu_brut: 0, tva_pct: 19 }];
    } else if (props.doctype === 'Space RS Achat') {
      payload.beneficiary_name = stem;
    } else {
      payload.period_label = stem;
    }
    const saved = await saveSpaceDoc(props.spaceSlug, props.doctype, payload);
    showToast({ type: 'success', message: `Imported attachment into ${saved.name}` });
    emit('refresh-bootstrap');
    emit('open', String(saved.name));
  } catch (err) {
    showToast({ type: 'error', message: err instanceof Error ? err.message : String(err) });
  } finally {
    importing.value = false;
    input.value = '';
  }
}

watch(() => [props.doctype, props.activeExercice], () => {
  showSendPanel.value = false;
  selectedNames.value = [];
  void load();
});

watchDebounced(search, () => void load(), { debounce: 250, immediate: true });
</script>
