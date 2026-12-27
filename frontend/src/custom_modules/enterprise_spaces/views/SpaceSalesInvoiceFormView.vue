<template>
  <div class="relative flex h-full w-full flex-1 overflow-hidden bg-surface-base">
    <!-- Main Form Pane -->
    <div class="flex min-w-0 flex-1 flex-col overflow-hidden">
      <div
        class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-1 px-6 py-4"
      >
        <div class="flex items-center gap-3">
          <Button variant="ghost" size="sm" @click="$emit('back')">← Back</Button>
          <div>
            <h1 class="text-lg font-semibold text-ink-gray-9">
              {{ docName || 'New Sales Invoice (Facture Vente)' }}
            </h1>
            <p class="text-xs text-ink-gray-5">
              Status: {{ form.status || 'Draft' }}
              <span v-if="form.erpnext_facture_vente"> · ERPNext: {{ form.erpnext_facture_vente }}</span>
            </p>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <input
            ref="importInput"
            type="file"
            accept=".json,.pdf,image/*"
            class="hidden"
            @change="handleImport"
          />
          <Button variant="outline" size="sm" @click="importInput?.click()">
            Import
          </Button>
          <Button variant="outline" size="sm" @click="togglePreview">
            {{ showPreview ? 'Hide Preview' : 'Preview (HTML / PDF)' }}
          </Button>
          <Button
            v-if="docName"
            variant="outline"
            size="sm"
            @click="showSendPanel = !showSendPanel"
          >
            Send to ERPNext
          </Button>
          <Button
            v-if="docName && form.docstatus === 0"
            variant="ghost"
            size="sm"
            theme="red"
            :loading="busy"
            @click="remove"
          >
            Delete
          </Button>
          <Button
            v-if="docName && form.docstatus === 1"
            variant="outline"
            size="sm"
            theme="red"
            :loading="busy"
            @click="cancel"
          >
            Cancel
          </Button>
          <Button
            v-if="docName && form.docstatus === 0"
            variant="outline"
            size="sm"
            :loading="busy"
            @click="submit"
          >
            Submit
          </Button>
          <Button
            v-if="Number(form.docstatus || 0) === 0"
            variant="solid"
            size="sm"
            :loading="busy"
            @click="save"
          >
            Save
          </Button>
        </div>
      </div>

      <div class="flex-1 overflow-y-auto p-6">
        <div v-if="loading" class="py-12 text-center text-sm text-ink-gray-5">
          Loading Sales Invoice...
        </div>

        <div v-else class="w-full space-y-6">
          <p v-if="errorMsg" class="rounded bg-surface-red-2 px-4 py-2 text-sm text-ink-red-3">
            {{ errorMsg }}
          </p>

          <!-- Facture Vente Metadata -->
          <section class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-3">
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">N° Pièce (MVT)</label>
              <input
                :value="form.mvt || 'Auto on save'"
                readonly
                class="w-full rounded border border-outline-gray-2 bg-surface-gray-1 px-3 py-1.5 font-mono text-xs text-ink-gray-7"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Number Series</label>
              <select
                v-model="form.number_series"
                :disabled="!!docName"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              >
                <option value="">Default Series</option>
                <option v-for="s in vtSeries" :key="s.name" :value="s.name">
                  {{ s.series_name }} ({{ s.preview }})
                </option>
              </select>
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Date pièce *</label>
              <input
                v-model="form.posting_date"
                type="date"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Date échéance</label>
              <input
                v-model="form.due_date"
                type="date"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">N° B.L Facture</label>
              <input
                v-model="form.reference_number"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">N° Bon de commande</label>
              <input
                v-model="form.nbc_numero"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Mode de règlement</label>
              <select
                v-model="form.payment_mode"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              >
                <option value="">—</option>
                <option value="CHEQUE">CHEQUE</option>
                <option value="ESPECE">ESPECE</option>
                <option value="VIREMENT">VIREMENT</option>
                <option value="TRAITE">TRAITE</option>
              </select>
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Timbre Fiscal (TND)</label>
              <input
                v-model.number="form.timbre_fiscal"
                type="number"
                step="0.001"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Attachment</label>
              <div class="flex items-center gap-2">
                <input
                  :value="form.file_name || form.attachment || 'None'"
                  readonly
                  class="flex-1 rounded border border-outline-gray-2 bg-surface-gray-1 px-3 py-1.5 text-xs text-ink-gray-7"
                />
                <a
                  v-if="form.attachment"
                  :href="String(form.attachment)"
                  target="_blank"
                  class="rounded border border-outline-gray-2 px-2.5 py-1.5 text-xs text-ink-gray-8"
                >
                  Open
                </a>
              </div>
            </div>
          </section>

          <!-- Émetteur & Client -->
          <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section class="space-y-3 rounded-xl border border-outline-gray-2 p-5">
              <h2 class="text-sm font-semibold text-ink-gray-9">Entreprise (Émetteur)</h2>
              <div class="grid grid-cols-2 gap-3">
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Raison sociale</label>
                  <input
                    v-model="form.enterprise_name"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Matricule Fiscal</label>
                  <input
                    v-model="form.enterprise_mf"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">R.C.</label>
                  <input
                    v-model="form.enterprise_rc"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Tél</label>
                  <input
                    v-model="form.enterprise_tel"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
              </div>
            </section>

            <section class="space-y-3 rounded-xl border border-outline-gray-2 p-5">
              <h2 class="text-sm font-semibold text-ink-gray-9">Client (Facturé à)</h2>
              <div>
                <label class="mb-1 block text-xs text-ink-gray-6">Client (Space Customer)</label>
                <select
                  v-model="form.customer"
                  :disabled="isLocked"
                  class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  @change="onPickCustomer"
                >
                  <option value="">Manual / Unlinked</option>
                  <option v-for="c in bootstrap.customers" :key="c.name" :value="c.name">
                    {{ c.client_name || c.customer_name }}
                  </option>
                </select>
              </div>
              <div class="grid grid-cols-2 gap-3">
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Nom Client *</label>
                  <input
                    v-model="form.client_name"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Matricule Fiscal Client</label>
                  <input
                    v-model="form.client_mf"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Code Client (411*)</label>
                  <input
                    v-model="form.client_code"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
                <div>
                  <label class="mb-1 block text-xs text-ink-gray-6">Adresse Client</label>
                  <input
                    v-model="form.client_address"
                    :disabled="isLocked"
                    class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
                  />
                </div>
              </div>
            </section>
          </div>

          <!-- Lignes Articles -->
          <section class="rounded-xl border border-outline-gray-2 p-5">
            <div class="mb-3 flex items-center justify-between">
              <h2 class="text-sm font-semibold text-ink-gray-9">Lignes Articles</h2>
              <Button v-if="!isLocked" size="sm" variant="outline" @click="addLine">
                + Add Line
              </Button>
            </div>

            <div class="overflow-x-auto">
              <table class="w-full text-left text-xs">
                <thead class="border-b border-outline-gray-1 text-ink-gray-5">
                  <tr>
                    <th class="w-36 py-2 pr-2">Item</th>
                    <th class="w-24 py-2 pr-2">Code Art.</th>
                    <th class="py-2 pr-2">Désignation</th>
                    <th class="w-16 py-2 pr-2">Un.</th>
                    <th class="w-16 py-2 pr-2">Qté</th>
                    <th class="w-24 py-2 pr-2">P.U. HT</th>
                    <th class="w-16 py-2 pr-2">REM%</th>
                    <th class="w-24 py-2 pr-2 text-right">Net HT</th>
                    <th class="w-16 py-2 pr-2">TVA%</th>
                    <th class="w-24 py-2 pr-2 text-right">Total TTC</th>
                    <th class="w-8"></th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-outline-gray-1">
                  <tr v-for="(row, idx) in items" :key="idx">
                    <td class="py-1.5 pr-2">
                      <select
                        v-model="row.item"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9"
                        @change="onPickItem(row)"
                      >
                        <option value="">Manual</option>
                        <option v-for="it in bootstrap.items" :key="it.name" :value="it.name">
                          {{ it.item_name }}
                        </option>
                      </select>
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model="row.ref"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9"
                      />
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model="row.designation"
                        :disabled="isLocked"
                        placeholder="Désignation..."
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9"
                      />
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model="row.unit"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-xs text-ink-gray-9"
                      />
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model.number="row.qty"
                        type="number"
                        step="0.01"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9"
                        @input="recalcRow(row)"
                      />
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model.number="row.pu_brut"
                        type="number"
                        step="0.001"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9"
                        @input="recalcRow(row)"
                      />
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model.number="row.rem_pct"
                        type="number"
                        step="0.1"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9"
                        @input="recalcRow(row)"
                      />
                    </td>
                    <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-8">
                      {{ Number(row.net_ht || 0).toFixed(3) }}
                    </td>
                    <td class="py-1.5 pr-2">
                      <input
                        v-model.number="row.tva_pct"
                        type="number"
                        step="0.1"
                        :disabled="isLocked"
                        class="w-full rounded border border-outline-gray-2 bg-surface-base px-2 py-1 text-right text-xs text-ink-gray-9"
                        @input="recalcRow(row)"
                      />
                    </td>
                    <td class="py-1.5 pr-2 text-right font-mono text-ink-gray-9">
                      {{ Number(row.total_ttc || 0).toFixed(3) }}
                    </td>
                    <td>
                      <Button
                        v-if="!isLocked"
                        size="sm"
                        variant="ghost"
                        theme="red"
                        @click="items.splice(idx, 1)"
                      >
                        ×
                      </Button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div class="mt-4 grid grid-cols-2 gap-3 border-t border-outline-gray-1 pt-4 text-xs sm:grid-cols-6">
              <div><span class="text-ink-gray-5">Brut HT:</span> <strong>{{ totals.brut.toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">Remise:</span> <strong>{{ totals.remise.toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">Total HT:</span> <strong>{{ totals.net.toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">TVA:</span> <strong>{{ totals.tva.toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">Timbre:</span> <strong>{{ Number(form.timbre_fiscal || 0).toFixed(3) }}</strong></div>
              <div><span class="text-ink-gray-5">Net TTC:</span> <strong>{{ totals.ttc.toFixed(3) }}</strong></div>
            </div>
          </section>

          <section class="grid grid-cols-1 gap-4 rounded-xl border border-outline-gray-2 p-5 sm:grid-cols-2">
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Montant en Lettres</label>
              <input
                v-model="form.amount_words"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">Description</label>
              <input
                v-model="form.description"
                :disabled="isLocked"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
              />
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
            <button
              type="button"
              class="rounded px-2.5 py-0.5"
              :class="previewTab === 'html' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-5'"
              @click="previewTab = 'html'"
            >
              HTML
            </button>
            <button
              type="button"
              class="rounded px-2.5 py-0.5"
              :class="previewTab === 'pdf' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : 'text-ink-gray-5'"
              @click="previewTab = 'pdf'"
            >
              PDF
            </button>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <Button size="sm" variant="outline" :loading="previewLoading" @click="refreshPreview">
            Refresh
          </Button>
          <Button size="sm" variant="ghost" @click="showPreview = false">×</Button>
        </div>
      </div>

      <div class="flex-1 overflow-auto p-3">
        <div v-if="previewLoading" class="py-12 text-center text-sm text-ink-gray-5">
          Rendering HTML &amp; PDF...
        </div>
        <div
          v-else-if="previewTab === 'html'"
          class="rounded border border-outline-gray-2 bg-white text-black shadow"
          v-html="previewHtml"
        />
        <div v-else class="h-full w-full">
          <p v-if="previewPdfError" class="p-4 text-xs text-ink-red-3">
            PDF Error: {{ previewPdfError }}
          </p>
          <iframe
            v-else-if="previewPdfUrl"
            :src="previewPdfUrl"
            class="h-full min-h-[75vh] w-full rounded border border-outline-gray-2 bg-white"
          />
        </div>
      </div>
    </aside>

    <!-- Floating Send Panel for Single Sales Invoice -->
    <div
      v-if="showSendPanel && docName"
      class="fixed bottom-5 right-5 z-40 w-96 rounded-xl border border-outline-gray-3 bg-surface-base p-4 shadow-2xl"
    >
      <div class="flex items-center justify-between border-b border-outline-gray-1 pb-2.5">
        <div class="text-sm font-semibold text-ink-gray-9">Send Sales Invoice to ERPNext</div>
        <Button size="sm" variant="ghost" @click="showSendPanel = false">×</Button>
      </div>

      <div class="mt-3 space-y-2 text-xs">
        <div class="flex justify-between">
          <span class="text-ink-gray-5">Document:</span>
          <span class="font-mono text-ink-gray-9">{{ form.mvt || docName }}</span>
        </div>
        <div class="flex justify-between">
          <span class="text-ink-gray-5">Status:</span>
          <span class="font-medium text-ink-gray-9">{{ form.status || 'Draft' }}</span>
        </div>
        <div class="flex justify-between">
          <span class="text-ink-gray-5">Exercice:</span>
          <span class="text-ink-gray-8">{{ activeExercice || form.exercice || 'Auto' }}</span>
        </div>
        <div class="flex justify-between">
          <span class="text-ink-gray-5">ERPNext Facture Vente:</span>
          <span class="font-mono text-ink-gray-8">{{ form.erpnext_facture_vente || 'Not sent yet' }}</span>
        </div>
        <div class="flex items-center justify-between border-t border-outline-gray-1 pt-2">
          <span class="text-ink-gray-5">Number Series:</span>
          <button
            type="button"
            class="underline text-ink-gray-7 hover:text-ink-gray-9"
            @click="$emit('open-number-series')"
          >
            Configure Series
          </button>
        </div>
      </div>

      <div class="mt-4 flex justify-end gap-2">
        <Button size="sm" variant="subtle" @click="showSendPanel = false">Close</Button>
        <Button
          size="sm"
          variant="solid"
          :loading="sending"
          :disabled="!!form.erpnext_facture_vente"
          @click="sendCurrentNow"
        >
          {{ form.erpnext_facture_vente ? 'Already Sent' : 'Send Now' }}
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
  cancelSpaceDoc,
  deleteSpaceDoc,
  getSpaceDoc,
  previewFactureVente,
  saveSpaceDoc,
  sendFactureVenteToErpnext,
  submitSpaceDoc,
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
const items = ref<Record<string, unknown>[]>([]);
const importInput = ref<HTMLInputElement | null>(null);

const showPreview = ref(false);
const previewTab = ref<'html' | 'pdf'>('html');
const previewLoading = ref(false);
const previewHtml = ref('');
const previewPdfUrl = ref('');
const previewPdfError = ref('');
const showSendPanel = ref(false);

const isLocked = computed(() => Number(form.value.docstatus || 0) !== 0);
const vtSeries = computed(() =>
  props.bootstrap.number_series.filter(
    (s) => s.target_doctype === 'Space Sales Invoice'
  )
);

const totals = computed(() => {
  let brut = 0, remise = 0, net = 0, tva = 0;
  for (const r of items.value) {
    const q = Number(r.qty || 0);
    const pu = Number(r.pu_brut || 0);
    const remPct = Number(r.rem_pct || 0);
    const tvaPct = Number(r.tva_pct || 0);
    const rb = q * pu;
    const rr = rb * (remPct / 100);
    const rn = rb - rr;
    const rt = rn * (tvaPct / 100);
    brut += rb;
    remise += rr;
    net += rn;
    tva += rt;
  }
  const timbre = Number(form.value.timbre_fiscal || 0);
  return { brut, remise, net, tva, ttc: net + tva + timbre };
});

function addLine() {
  items.value.push({
    item: '',
    ref: '',
    designation: '',
    unit: 'Un.',
    qty: 1,
    pu_brut: 0,
    rem_pct: 0,
    net_ht: 0,
    tva_pct: 19,
    total_ttc: 0,
  });
}

function recalcRow(row: Record<string, unknown>) {
  const rb = Number(row.qty || 0) * Number(row.pu_brut || 0);
  const rn = rb * (1 - Number(row.rem_pct || 0) / 100);
  const rt = rn * (Number(row.tva_pct || 0) / 100);
  row.net_ht = Number(rn.toFixed(3));
  row.total_ttc = Number((rn + rt).toFixed(3));
}

function onPickItem(row: Record<string, unknown>) {
  const it = props.bootstrap.items.find((x) => x.name === row.item);
  if (it) {
    row.ref = it.item_code;
    row.designation = it.item_name;
    row.unit = it.uom || 'Un.';
    row.pu_brut = it.standard_rate || 0;
    recalcRow(row);
  }
}

function onPickCustomer() {
  const c = props.bootstrap.customers.find((x) => x.name === form.value.customer);
  if (c) {
    form.value.client_name = c.client_name || c.customer_name || '';
    if (c.tax_id) form.value.client_mf = c.tax_id;
  }
}

async function init() {
  errorMsg.value = '';
  if (!props.docName) {
    form.value = {
      docstatus: 0,
      posting_date: new Date().toISOString().slice(0, 10),
      fiscal_year: String(new Date().getFullYear()),
      exercice: props.activeExercice || '',
      timbre_fiscal: 1.0,
      enterprise_name: props.bootstrap.settings.company_name || props.bootstrap.space.title,
      enterprise_mf: props.bootstrap.settings.tax_id || '',
      enterprise_email: props.bootstrap.settings.email || '',
      status: 'Draft',
      number_series: vtSeries.value[0]?.name || '',
    };
    items.value = [];
    addLine();
    return;
  }
  loading.value = true;
  try {
    const doc = await getSpaceDoc(props.spaceSlug, 'Space Sales Invoice', props.docName);
    form.value = doc;
    items.value = Array.isArray(doc.items) ? (doc.items as Record<string, unknown>[]) : [];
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
      items: items.value.filter((r) => r.designation || r.item),
    };
    const saved = await saveSpaceDoc(props.spaceSlug, 'Space Sales Invoice', payload);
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

async function submit() {
  if (!props.docName) return;
  busy.value = true;
  errorMsg.value = '';
  try {
    form.value = await submitSpaceDoc(props.spaceSlug, 'Space Sales Invoice', props.docName);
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
  try {
    form.value = await cancelSpaceDoc(props.spaceSlug, 'Space Sales Invoice', props.docName);
    showToast({ type: 'success', message: 'Cancelled.' });
  } finally {
    busy.value = false;
  }
}

async function remove() {
  if (!props.docName) return;
  busy.value = true;
  try {
    await deleteSpaceDoc(props.spaceSlug, 'Space Sales Invoice', props.docName);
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
    const payload = {
      ...form.value,
      items: items.value,
      total_brut_ht: totals.value.brut,
      total_remise: totals.value.remise,
      total_net_ht: totals.value.net,
      total_tva: totals.value.tva,
      total_ttc: totals.value.ttc,
    };
    const res = await previewFactureVente({
      space_slug: props.spaceSlug,
      name: props.docName || undefined,
      doc_data: payload,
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
    const res = await sendFactureVenteToErpnext({
      space_slug: props.spaceSlug,
      names: [props.docName],
      exercice: props.activeExercice,
    });
    if (res.sent.length) {
      showToast({
        type: 'success',
        message: `Sent to ERPNext (${res.sent[0].erpnext_facture_vente})`,
      });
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
      if (Array.isArray(parsed.items)) {
        items.value = parsed.items as Record<string, unknown>[];
      }
      showToast({ type: 'success', message: 'JSON data loaded into form.' });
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
    showToast({
      type: 'error',
      message: err instanceof Error ? err.message : String(err),
    });
  } finally {
    input.value = '';
  }
}
</script>
