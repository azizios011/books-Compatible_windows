<template>
  <div class="relative flex h-full w-full flex-1 overflow-hidden bg-surface-base">
    <div class="flex min-w-0 flex-1 flex-col overflow-hidden">
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-1 px-6 py-4">
        <div class="flex items-center gap-3">
          <Button variant="ghost" size="sm" @click="$emit('back')">← Back</Button>
          <div>
            <h1 class="text-lg font-semibold text-ink-gray-9">{{ docName || 'New Relevé Achat' }}</h1>
            <p class="text-xs text-ink-gray-5">Status: {{ form.status || 'Draft' }}<span v-if="form.erpnext_releve_achat"> · ERPNext: {{ form.erpnext_releve_achat }}</span></p>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <input ref="importInput" type="file" accept=".json,.pdf,image/*" class="hidden" @change="handleImport" />
          <Button variant="outline" size="sm" @click="importInput?.click()">Import</Button>
          <Button variant="outline" size="sm" @click="togglePreview">{{ showPreview ? 'Hide Preview' : 'Preview (HTML / PDF)' }}</Button>
          <Button v-if="docName" variant="outline" size="sm" @click="showSendPanel = !showSendPanel">Send to ERPNext</Button>
          <Button v-if="docName && !form.erpnext_releve_achat" variant="ghost" size="sm" theme="red" :loading="busy" @click="remove">Delete</Button>
          <Button variant="solid" size="sm" :loading="busy" @click="save">Save</Button>
        </div>
      </div>

      <div class="flex-1 overflow-y-auto p-6">
        <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">Loading Relevé Achat...</div>
        <div v-else class="w-full space-y-6">
          <p v-if="errorMsg" class="rounded bg-surface-red-2 px-4 py-2 text-sm text-ink-red-3">{{ errorMsg }}</p>
          <section class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-3">
            <div><label class="mb-1 block text-xs text-ink-gray-6">N° Pièce (MVT)</label><input :value="form.mvt || 'Auto on save'" readonly class="w-full rounded border border-outline-gray-2 bg-surface-gray-1 px-3 py-1.5 font-mono text-xs text-ink-gray-7" /></div>
            <div><label class="mb-1 block text-xs text-ink-gray-6">Number Series</label><select v-model="form.number_series" :disabled="!!docName" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"><option value="">Default Series</option><option v-for="s in raSeries" :key="s.name" :value="s.name">{{ s.series_name }} ({{ s.preview }})</option></select></div>
            <div><label class="mb-1 block text-xs text-ink-gray-6">Date pièce *</label><input v-model="form.posting_date" type="date" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" /></div>
            <div><label class="mb-1 block text-xs text-ink-gray-6">Fournisseur</label><select v-model="form.supplier" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"><option value="">Select...</option><option v-for="s in bootstrap.suppliers" :key="s.name" :value="s.name">{{ s.fournisseur_name || s.supplier_name }}</option></select></div>
            <div><label class="mb-1 block text-xs text-ink-gray-6">Période cible</label><input v-model="form.period_label" placeholder="e.g. Décembre 2026" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" /></div>
            <div><label class="mb-1 block text-xs text-ink-gray-6">Reference Number</label><input v-model="form.reference_number" class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9" /></div>
          </section>

          <section class="rounded-xl border border-outline-gray-2 p-5">
            <div class="mb-3 flex items-center justify-between"><h2 class="text-sm font-semibold text-ink-gray-9">Lignes Relevé Achat</h2><Button size="sm" variant="outline" @click="addLine">+ Add Line</Button></div>
            <div class="overflow-x-auto">
              <table class="w-full text-left text-xs">
                <thead class="border-b border-outline-gray-1 text-ink-gray-5"><tr><th class="w-24 py-2 pr-2">Date</th><th class="w-24 py-2 pr-2">Code Frs</th><th class="py-2 pr-2">Fournisseur</th><th class="w-24 py-2 pr-2">Opération</th><th class="w-24 py-2 pr-2">Réf.</th><th class="w-24 py-2 pr-2">Net HT</th><th class="w-16 py-2 pr-2">TVA%</th><th class="w-24 py-2 pr-2 text-right">TVA Déd.</th><th class="w-24 py-2 pr-2 text-right">TTC</th><th class="w-16 py-2 text-center">RS≥1000</th><th class="w-8"></th></tr></thead>
                <tbody class="divide-y divide-outline-gray-1">
                  <tr v-for="(row, idx) in lines" :key="idx">
                    <td class="py-1.5 pr-2"><input v-model="row.date" type="date" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" /></td>
                    <td class="py-1.5 pr-2"><input v-model="row.supplier_code" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" /></td>
                    <td class="py-1.5 pr-2"><input v-model="row.supplier_name" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" /></td>
                    <td class="py-1.5 pr-2"><select v-model="row.operation" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9"><option value="Facture">Facture</option><option value="Avoir">Avoir</option></select></td>
                    <td class="py-1.5 pr-2"><input v-model="row.reference" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9" /></td>
                    <td class="py-1.5 pr-2"><input v-model.number="row.net_ht" type="number" step="0.001" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9" @input="recalcRow(row)" /></td>
                    <td class="py-1.5 pr-2"><input v-model.number="row.tva_pct" type="number" step="0.1" class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9" @input="recalcRow(row)" /></td>
                    <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-8">{{ Number(row.tva_deductible || 0).toFixed(3) }}</td>
                    <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-9">{{ Number(row.ttc || 0).toFixed(3) }}</td>
                    <td class="py-1.5 text-center text-ink-gray-7">{{ Math.abs(Number(row.ttc || 0)) >= 1000 ? '✓' : '—' }}</td>
                    <td><Button size="sm" variant="ghost" theme="red" @click="lines.splice(idx, 1)">×</Button></td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="mt-4 grid grid-cols-2 gap-3 border-t border-outline-gray-1 pt-4 text-xs sm:grid-cols-4">
              <div><span class="text-ink-gray-5">Lignes:</span> <strong>{{ lines.length }}</strong></div>
              <div><span class="text-ink-gray-5">Net HT:</span> <strong>{{ totals.ht.toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">TVA Déd.:</span> <strong>{{ totals.tva.toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">TTC:</span> <strong>{{ totals.ttc.toFixed(3) }}</strong> ({{ totals.rs }} RS≥1000)</div>
            </div>
          </section>
        </div>
      </div>
    </div>

    <aside v-if="showPreview" class="flex h-full w-[44%] min-w-[360px] flex-col border-l border-outline-gray-2 bg-surface-gray-1">
      <div class="flex items-center justify-between border-b border-outline-gray-2 bg-surface-base px-4 py-3">
        <div class="flex items-center gap-2"><span class="text-sm font-semibold text-ink-gray-9">Preview</span><div class="flex rounded border border-outline-gray-2 p-0.5 text-xs"><button type="button" class="rounded px-2.5 py-0.5" :class="previewTab === 'html' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-5'" @click="previewTab = 'html'">HTML</button><button type="button" class="rounded px-2.5 py-0.5" :class="previewTab === 'pdf' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-5'" @click="previewTab = 'pdf'">PDF</button></div></div>
        <div class="flex items-center gap-2"><Button size="sm" variant="outline" :loading="previewLoading" @click="refreshPreview">Refresh</Button><Button size="sm" variant="ghost" @click="showPreview = false">×</Button></div>
      </div>
      <div class="flex-1 overflow-auto p-3">
        <div v-if="previewLoading" class="py-12 text-center text-sm text-ink-gray-5">Rendering...</div>
        <div v-else-if="previewTab === 'html'" class="rounded border border-outline-gray-2 bg-white text-black shadow" v-html="previewHtml" />
        <div v-else class="h-full w-full"><p v-if="previewPdfError" class="p-4 text-xs text-ink-red-3">{{ previewPdfError }}</p><iframe v-else-if="previewPdfUrl" :src="previewPdfUrl" class="h-full min-h-[75vh] w-full rounded border border-outline-gray-2 bg-white" /></div>
      </div>
    </aside>

    <div v-if="showSendPanel && docName" class="fixed bottom-5 right-5 z-40 w-96 rounded-xl border border-outline-gray-3 bg-surface-base p-4 shadow-2xl">
      <div class="flex items-center justify-between border-b border-outline-gray-1 pb-2.5"><div class="text-sm font-semibold text-ink-gray-9">Send Relevé Achat to ERPNext</div><Button size="sm" variant="ghost" @click="showSendPanel = false">×</Button></div>
      <div class="mt-3 space-y-2 text-xs">
        <div class="flex justify-between"><span class="text-ink-gray-5">Document:</span><span class="font-mono text-ink-gray-9">{{ form.mvt || docName }}</span></div>
        <div class="flex justify-between"><span class="text-ink-gray-5">Status:</span><span class="font-medium text-ink-gray-9">{{ form.status || 'Draft' }}</span></div>
        <div class="flex justify-between"><span class="text-ink-gray-5">ERPNext Releve Achat:</span><span class="font-mono text-ink-gray-8">{{ form.erpnext_releve_achat || 'Not sent yet' }}</span></div>
        <div class="flex items-center justify-between border-t border-outline-gray-1 pt-2"><span class="text-ink-gray-5">Number Series:</span><button type="button" class="underline text-ink-gray-7 hover:text-ink-gray-9" @click="$emit('open-number-series')">Configure Series</button></div>
      </div>
      <div class="mt-4 flex justify-end gap-2"><Button size="sm" variant="subtle" @click="showSendPanel = false">Close</Button><Button size="sm" variant="solid" :loading="sending" :disabled="!!form.erpnext_releve_achat" @click="sendCurrentNow">{{ form.erpnext_releve_achat ? 'Already Sent' : 'Send Now' }}</Button></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { getHeaders } from 'src/web/api';
import { computed, ref, watch } from 'vue';
import { deleteSpaceDoc, getSpaceDoc, previewReleveAchat, saveSpaceDoc, sendReleveAchatToErpnext, type SpaceBootstrap } from '../spaceApi';

const props = defineProps<{ spaceSlug: string; docName: string; activeExercice?: string | null; bootstrap: SpaceBootstrap }>();
const emit = defineEmits<{ (e: 'back'): void; (e: 'saved', name: string): void; (e: 'open-number-series'): void; (e: 'refresh-bootstrap'): void }>();

const loading = ref(false), busy = ref(false), sending = ref(false), errorMsg = ref('');
const form = ref<Record<string, unknown>>({}), lines = ref<Record<string, unknown>[]>([]);
const importInput = ref<HTMLInputElement | null>(null);
const showPreview = ref(false), previewTab = ref<'html' | 'pdf'>('html'), previewLoading = ref(false), previewHtml = ref(''), previewPdfUrl = ref(''), previewPdfError = ref(''), showSendPanel = ref(false);

const raSeries = computed(() => props.bootstrap.number_series.filter((s) => s.target_doctype === 'Space Releve Achat'));
const totals = computed(() => {
  let ht = 0, tva = 0, ttc = 0, rs = 0;
  for (const r of lines.value) { ht += Number(r.net_ht || 0); tva += Number(r.tva_deductible || 0); ttc += Number(r.ttc || 0); if (Math.abs(Number(r.ttc || 0)) >= 1000) rs += 1; }
  return { ht, tva, ttc, rs };
});
function addLine() { lines.value.push({ date: new Date().toISOString().slice(0, 10), supplier_code: '401000', supplier_name: '', operation: 'Facture', reference: '', net_ht: 0, tva_pct: 19, tva_deductible: 0, ttc: 0, rs_eligible: 0 }); }
function recalcRow(row: Record<string, unknown>) {
  const net = Number(row.net_ht || 0), tva = net * (Number(row.tva_pct || 0) / 100), ttc = net + tva;
  row.tva_deductible = Number(tva.toFixed(3)); row.ttc = Number(ttc.toFixed(3)); row.rs_eligible = Math.abs(ttc) >= 1000 ? 1 : 0;
}
async function init() {
  errorMsg.value = '';
  if (!props.docName) { form.value = { posting_date: new Date().toISOString().slice(0, 10), exercice: props.activeExercice || '', status: 'Draft', number_series: raSeries.value[0]?.name || '' }; lines.value = []; addLine(); return; }
  loading.value = true;
  try { const doc = await getSpaceDoc(props.spaceSlug, 'Space Releve Achat', props.docName); form.value = doc; lines.value = Array.isArray(doc.lines) ? (doc.lines as Record<string, unknown>[]) : []; }
  catch (err) { errorMsg.value = err instanceof Error ? err.message : String(err); } finally { loading.value = false; }
}
watch(() => props.docName, () => void init(), { immediate: true });
async function save() {
  busy.value = true; errorMsg.value = '';
  try {
    const saved = await saveSpaceDoc(props.spaceSlug, 'Space Releve Achat', { ...form.value, exercice: props.activeExercice || form.value.exercice, lines: lines.value.filter((r) => r.supplier_name || r.supplier_code || Number(r.ttc || 0) > 0) });
    form.value = saved; showToast({ type: 'success', message: `Saved ${saved.name}` }); emit('refresh-bootstrap'); emit('saved', String(saved.name));
    if (showPreview.value) void refreshPreview();
  } catch (err) { errorMsg.value = err instanceof Error ? err.message : String(err); } finally { busy.value = false; }
}
async function remove() { if (!props.docName) return; busy.value = true; try { await deleteSpaceDoc(props.spaceSlug, 'Space Releve Achat', props.docName); emit('back'); } finally { busy.value = false; } }
async function refreshPreview() {
  previewLoading.value = true; previewPdfError.value = '';
  try {
    const res = await previewReleveAchat({ space_slug: props.spaceSlug, name: props.docName || undefined, doc_data: { ...form.value, lines: lines.value, row_count: lines.value.length, total_ht: totals.value.ht, total_tva: totals.value.tva, total_ttc: totals.value.ttc, rs_eligible_count: totals.value.rs } });
    previewHtml.value = res.html; previewPdfError.value = res.pdf_error; previewPdfUrl.value = res.pdf_base64 ? `data:application/pdf;base64,${res.pdf_base64}` : '';
  } finally { previewLoading.value = false; }
}
function togglePreview() { showPreview.value = !showPreview.value; if (showPreview.value) void refreshPreview(); }
async function sendCurrentNow() {
  if (!props.docName) return; sending.value = true;
  try {
    const res = await sendReleveAchatToErpnext({ space_slug: props.spaceSlug, names: [props.docName], exercice: props.activeExercice });
    if (res.sent.length) { showToast({ type: 'success', message: `Sent (${res.sent[0].erpnext_doc})` }); await init(); }
    else if (res.errors.length) showToast({ type: 'error', message: res.errors[0].error });
  } finally { sending.value = false; }
}
async function handleImport(event: Event) {
  const input = event.target as HTMLInputElement; const file = input.files?.[0]; if (!file) return;
  try {
    if (file.name.toLowerCase().endsWith('.json')) { const parsed = JSON.parse(await file.text()) as Record<string, unknown>; Object.assign(form.value, parsed); if (Array.isArray(parsed.lines)) lines.value = parsed.lines as Record<string, unknown>[]; return; }
    const fd = new FormData(); fd.append('file', file); fd.append('is_private', '1'); const headers = getHeaders(); delete headers['Content-Type'];
    const up = await fetch('/api/method/upload_file', { method: 'POST', headers, body: fd }); const uj = (await up.json()) as { message?: { file_url?: string } };
    if (up.ok && uj.message?.file_url) { form.value.attachment = uj.message.file_url; form.value.file_name = file.name; showToast({ type: 'success', message: 'Attachment imported.' }); }
  } finally { input.value = ''; }
}
</script>
