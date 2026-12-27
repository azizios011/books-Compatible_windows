<template>
<div class="relative flex h-full w-full flex-1 overflow-hidden bg-surface-base">
<div class="flex min-w-0 flex-1 flex-col overflow-hidden">
<div
class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-1 px-6 py-4"
>
<div class="flex items-center gap-3">
<Button variant="ghost" size="sm" @click="$emit('back')">← Back</Button>
<div>
<h1 class="text-lg font-semibold text-ink-gray-9">
{{ docName || 'New Relevé Vente' }}
</h1>
<p class="text-xs text-ink-gray-5">
Status: {{ form.status || 'Draft' }}
<span v-if="form.erpnext_releve_vente"> · ERPNext: {{ form.erpnext_releve_vente }}</span>
</p>
</div>
</div>
<div class="flex flex-wrap items-center gap-2">
      <input ref="importInput" type="file" accept=".json,.pdf,image/*" class="hidden" @change="handleImport" />
      <Button variant="outline" size="sm" @click="importInput?.click()">Import</Button>
      <Button variant="outline" size="sm" @click="togglePreview">
        {{ showPreview ? 'Hide Preview' : 'Preview (HTML / PDF)' }}
      </Button>
      <Button v-if="docName" variant="outline" size="sm" @click="showSendPanel = !showSendPanel">
        Send to ERPNext
      </Button>
      <Button v-if="docName && !form.erpnext_releve_vente" variant="ghost" size="sm" theme="red" :loading="busy" @click="remove">
        Delete
      </Button>
      <Button variant="solid" size="sm" :loading="busy" @click="save">Save</Button>
    </div>
  </div>

  <div class="flex-1 overflow-y-auto p-6">
    <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
      Loading Relevé Vente...
    </div>

    <div v-else class="w-full space-y-6">
      <p v-if="errorMsg" class="rounded bg-surface-red-2 px-4 py-2 text-sm text-ink-red-3">
        {{ errorMsg }}
      </p>

      <section class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-3">
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">N° Pièce (MVT)</label>
          <input :value="form.mvt || 'Auto on save'" readonly class="w-full rounded border border-outline-gray-2 bg-surface-gray-1 px-3 py-1.5 font-mono text-xs text-ink-gray-7" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Number Series</label>
          <select v-model="form.number_series" :disabled="!!docName" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9">
            <option value="">Default Series</option>
            <option v-for="s in rvSeries" :key="s.name" :value="s.name">
              {{ s.series_name }} ({{ s.preview }})
            </option>
          </select>
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Date pièce *</label>
          <input v-model="form.posting_date" type="date" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Reference Number</label>
          <input v-model="form.reference_number" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Période importée</label>
          <input v-model="form.period_label" placeholder="e.g. Décembre 2026" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Pages PDF</label>
          <input v-model.number="form.page_count" type="number" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs text-ink-gray-6">Attachment</label>
          <div class="flex items-center gap-2">
            <input :value="form.file_name || form.attachment || 'None'" readonly class="flex-1 rounded border border-outline-gray-2 bg-surface-gray-1 px-3 py-1.5 text-xs text-ink-gray-7" />
            <a v-if="form.attachment" :href="String(form.attachment)" target="_blank" class="rounded border border-outline-gray-2 px-2.5 py-1.5 text-xs text-ink-gray-8">Open</a>
          </div>
        </div>
        <div>
          <label class="mb-1 block text-xs text-ink-gray-6">Description</label>
          <input v-model="form.description" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" />
        </div>
      </section>

      <section class="rounded-xl border border-outline-gray-2 p-5">
        <div class="mb-3 flex items-center justify-between">
          <h2 class="text-sm font-semibold text-ink-gray-9">Lignes Relevé Vente</h2>
          <Button size="sm" variant="outline" @click="addLine">+ Add Line</Button>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="border-b border-outline-gray-1 text-ink-gray-5">
              <tr>
                <th class="w-24 py-2 pr-2">Date</th>
                <th class="w-24 py-2 pr-2">Code Client</th>
                <th class="py-2 pr-2">Client Name</th>
                <th class="py-2 pr-2">Operation</th>
                <th class="w-24 py-2 pr-2">Reference</th>
                <th class="w-24 py-2 pr-2">HT</th>
                <th class="w-20 py-2 pr-2">Remise</th>
                <th class="w-24 py-2 pr-2 text-right">Net HT</th>
                <th class="w-16 py-2 pr-2">TVA%</th>
                <th class="w-24 py-2 pr-2 text-right">TVA</th>
                <th class="w-24 py-2 pr-2 text-right">TTC</th>
                <th class="w-8"></th>
              </tr>
            </thead>
            <tbody class="divide-y divide-outline-gray-1">
              <tr v-for="(row, idx) in details" :key="idx">
                <td class="py-1.5 pr-2">
                  <input v-model="row.date" type="date" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" />
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model="row.client_code" placeholder="411000" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" />
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model="row.client_name" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" />
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model="row.operation" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" />
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model="row.reference" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" />
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model.number="row.ht" type="number" step="0.001" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9" @input="recalcRow(row)" />
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model.number="row.remise" type="number" step="0.001" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9" @input="recalcRow(row)" />
                </td>
                <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-8">
                  {{ Number(row.tot_net_ht || 0).toFixed(3) }}
                </td>
                <td class="py-1.5 pr-2">
                  <input v-model.number="row.tva_percent" type="number" step="0.1" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9" @input="recalcRow(row)" />
                </td>
                <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-8">
                  {{ Number(row.montant_tva || 0).toFixed(3) }}
                </td>
                <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-9">
                  {{ Number(row.ttc || 0).toFixed(3) }}
                </td>
                <td>
                  <Button size="sm" variant="ghost" theme="red" @click="details.splice(idx, 1)">×</Button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="mt-4 grid grid-cols-2 gap-3 border-t border-outline-gray-1 pt-4 text-xs sm:grid-cols-4">
          <div><span class="text-ink-gray-5">Lignes:</span> <strong>{{ details.length }}</strong></div>
          <div><span class="text-ink-gray-5">Total Net HT:</span> <strong>{{ totals.ht.toFixed(3) }}</strong></div>
          <div><span class="text-ink-gray-5">Total TVA:</span> <strong>{{ totals.tva.toFixed(3) }}</strong></div>
          <div><span class="text-ink-gray-5">Total TTC:</span> <strong>{{ totals.ttc.toFixed(3) }}</strong></div>
        </div>
      </section>
    </div>
  </div>
</div>

<!-- Sliding Side Preview Panel (HTML & PDF) -->
<aside
  v-if="showPreview"
  class="flex h-full w-[44%] min-w-[360px] flex-col border-l border-outline-gray-2 bg-surface-gray-1"
>
  <div class="flex items-center justify-between border-b border-outline-gray-2 bg-surface-base px-4 py-3">
    <div class="flex items-center gap-2">
      <span class="text-sm font-semibold text-ink-gray-9">Preview</span>
      <div class="flex rounded border border-outline-gray-2 p-0.5 text-xs">
        <button type="button" class="rounded px-2.5 py-0.5" :class="previewTab === 'html' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-5'" @click="previewTab = 'html'">HTML</button>
        <button type="button" class="rounded px-2.5 py-0.5" :class="previewTab === 'pdf' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-5'" @click="previewTab = 'pdf'">PDF</button>
      </div>
    </div>
    <div class="flex items-center gap-2">
      <Button size="sm" variant="outline" :loading="previewLoading" @click="refreshPreview">Refresh</Button>
      <Button size="sm" variant="ghost" @click="showPreview = false">×</Button>
    </div>
  </div>

  <div class="flex-1 overflow-auto p-3">
    <div v-if="previewLoading" class="py-12 text-center text-sm text-ink-gray-5">Rendering HTML &amp; PDF...</div>
    <div v-else-if="previewTab === 'html'" class="rounded border border-outline-gray-2 bg-white text-black shadow" v-html="previewHtml" />
    <div v-else class="h-full w-full">
      <p v-if="previewPdfError" class="p-4 text-xs text-ink-red-3">PDF Error: {{ previewPdfError }}</p>
      <iframe v-else-if="previewPdfUrl" :src="previewPdfUrl" class="h-full min-h-[75vh] w-full rounded border border-outline-gray-2 bg-white" />
    </div>
  </div>
</aside>

<!-- Floating Send Panel -->
<div v-if="showSendPanel && docName" class="fixed bottom-5 right-5 z-40 w-96 rounded-xl border border-outline-gray-3 bg-surface-base p-4 shadow-2xl">
  <div class="flex items-center justify-between border-b border-outline-gray-1 pb-2.5">
    <div class="text-sm font-semibold text-ink-gray-9">Send Relevé Vente to ERPNext</div>
    <Button size="sm" variant="ghost" @click="showSendPanel = false">×</Button>
  </div>
  <div class="mt-3 space-y-2 text-xs">
    <div class="flex justify-between"><span class="text-ink-gray-5">Document:</span><span class="font-mono text-ink-gray-9">{{ form.mvt || docName }}</span></div>
    <div class="flex justify-between"><span class="text-ink-gray-5">Status:</span><span class="font-medium text-ink-gray-9">{{ form.status || 'Draft' }}</span></div>
    <div class="flex justify-between"><span class="text-ink-gray-5">Exercice:</span><span class="text-ink-gray-8">{{ activeExercice || form.exercice || 'Auto' }}</span></div>
    <div class="flex justify-between"><span class="text-ink-gray-5">ERPNext Releve Vente:</span><span class="font-mono text-ink-gray-8">{{ form.erpnext_releve_vente || 'Not sent yet' }}</span></div>
    <div class="flex items-center justify-between border-t border-outline-gray-1 pt-2">
      <span class="text-ink-gray-5">Number Series:</span>
      <button type="button" class="underline text-ink-gray-7 hover:text-ink-gray-9" @click="$emit('open-number-series')">Configure Series</button>
    </div>
  </div>
  <div class="mt-4 flex justify-end gap-2">
    <Button size="sm" variant="subtle" @click="showSendPanel = false">Close</Button>
    <Button size="sm" variant="solid" :loading="sending" :disabled="!!form.erpnext_releve_vente" @click="sendCurrentNow">
      {{ form.erpnext_releve_vente ? 'Already Sent' : 'Send Now' }}
    </Button>
  </div>
</div>
</div>
</template>
<script setup lang="ts">
import { Button } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { getHeaders } from 'src/web/api';
import { computed, ref, watch } from 'vue';
import {
deleteSpaceDoc,
getSpaceDoc,
previewReleveVente,
saveSpaceDoc,
sendReleveVenteToErpnext,
type SpaceBootstrap,
} from '../spaceApi';

const props = defineProps<{
spaceSlug: string;
docName: string;
activeExercice?: string | null;
bootstrap: SpaceBootstrap;
}>();

const emit = defineEmits<{
(e: 'back'): void;
(e: 'saved', name: string): void;
(e: 'open-number-series'): void;
(e: 'refresh-bootstrap'): void;
}>();

const loading = ref(false);
const busy = ref(false);
const sending = ref(false);
const errorMsg = ref('');
const form = ref<Record<string, unknown>>({});
const details = ref<Record<string, unknown>[]>([]);
const importInput = ref<HTMLInputElement | null>(null);

const showPreview = ref(false);
const previewTab = ref<'html' | 'pdf'>('html');
const previewLoading = ref(false);
const previewHtml = ref('');
const previewPdfUrl = ref('');
const previewPdfError = ref('');
const showSendPanel = ref(false);

const rvSeries = computed(() =>
props.bootstrap.number_series.filter((s) => s.target_doctype === 'Space Releve Vente')
);

const totals = computed(() => {
let ht = 0, tva = 0, ttc = 0;
for (const r of details.value) {
ht += Number(r.tot_net_ht || 0);
tva += Number(r.montant_tva || 0);
ttc += Number(r.ttc || 0);
}
return { ht, tva, ttc };
});

function addLine() {
details.value.push({
date: new Date().toISOString().slice(0, 10),
client_code: '411000',
client_name: '',
operation: '',
reference: '',
ht: 0,
remise: 0,
tot_net_ht: 0,
tva_percent: 19,
montant_tva: 0,
ttc: 0,
});
}

function recalcRow(row: Record<string, unknown>) {
const net = Number(row.ht || 0) - Number(row.remise || 0);
const tva = net * (Number(row.tva_percent || 0) / 100);
row.tot_net_ht = Number(net.toFixed(3));
row.montant_tva = Number(tva.toFixed(3));
row.ttc = Number((net + tva).toFixed(3));
}

async function init() {
errorMsg.value = '';
if (!props.docName) {
form.value = {
posting_date: new Date().toISOString().slice(0, 10),
exercice: props.activeExercice || '',
status: 'Draft',
number_series: rvSeries.value[0]?.name || '',
};
details.value = [];
addLine();
return;
}
loading.value = true;
try {
const doc = await getSpaceDoc(props.spaceSlug, 'Space Releve Vente', props.docName);
form.value = doc;
details.value = Array.isArray(doc.details) ? (doc.details as Record<string, unknown>[]) : [];
} catch (err) {
errorMsg.value = err instanceof Error ? err.message : String(err);
} finally {
loading.value = false;
}
}

watch(() => props.docName, () => void init(), { immediate: true });

async function save() {
busy.value = true;
errorMsg.value = '';
try {
const payload = {
...form.value,
exercice: props.activeExercice || form.value.exercice,
details: details.value.filter((r) => r.client_code || r.client_name || Number(r.ttc || 0) > 0),
};
const saved = await saveSpaceDoc(props.spaceSlug, 'Space Releve Vente', payload);
form.value = saved;
showToast({ type: 'success', message: `Saved ${saved.name}` });
emit('refresh-bootstrap');
emit('saved', String(saved.name));
if (showPreview.value) void refreshPreview();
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
await deleteSpaceDoc(props.spaceSlug, 'Space Releve Vente', props.docName);
showToast({ type: 'success', message: 'Deleted.' });
emit('back');
} finally {
busy.value = false;
}
}

async function refreshPreview() {
previewLoading.value = true;
previewPdfError.value = '';
try {
const res = await previewReleveVente({
space_slug: props.spaceSlug,
name: props.docName || undefined,
doc_data: {
...form.value,
details: details.value,
row_count: details.value.length,
total_ht: totals.value.ht,
total_tva: totals.value.tva,
total_ttc: totals.value.ttc,
},
});
previewHtml.value = res.html;
previewPdfError.value = res.pdf_error;
previewPdfUrl.value = res.pdf_base64 ? `data:application/pdf;base64,${res.pdf_base64}` : '';
} finally {
previewLoading.value = false;
}
}

function togglePreview() {
showPreview.value = !showPreview.value;
if (showPreview.value) void refreshPreview();
}

async function sendCurrentNow() {
if (!props.docName) return;
sending.value = true;
try {
const res = await sendReleveVenteToErpnext({
space_slug: props.spaceSlug,
names: [props.docName],
exercice: props.activeExercice,
});
if (res.sent.length) {
showToast({ type: 'success', message: `Sent to ERPNext (${res.sent[0].erpnext_releve_vente})` });
await init();
} else if (res.errors.length) {
showToast({ type: 'error', message: res.errors[0].error });
}
} finally {
sending.value = false;
}
}

async function handleImport(event: Event) {
const input = event.target as HTMLInputElement;
const file = input.files?.[0];
if (!file) return;
try {
if (file.name.toLowerCase().endsWith('.json')) {
const parsed = JSON.parse(await file.text()) as Record<string, unknown>;
Object.assign(form.value, parsed);
if (Array.isArray(parsed.details)) details.value = parsed.details as Record<string, unknown>[];
showToast({ type: 'success', message: 'JSON loaded into form.' });
return;
}
const fd = new FormData();
fd.append('file', file);
fd.append('is_private', '1');
const headers = getHeaders();
delete headers['Content-Type'];
const up = await fetch('/api/method/upload_file', { method: 'POST', headers, body: fd });
const upJson = (await up.json()) as { message?: { file_url?: string } };
const url = upJson.message?.file_url;
if (!up.ok || !url) throw new Error('Upload failed');
form.value.attachment = url;
form.value.file_name = file.name;
showToast({ type: 'success', message: 'Attachment imported.' });
} catch (err) {
showToast({ type: 'error', message: err instanceof Error ? err.message : String(err) });
} finally {
input.value = '';
}
}
</script>
