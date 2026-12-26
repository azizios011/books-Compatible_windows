<template>
  <div class="flex h-full flex-col overflow-y-auto bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <div>
        <h1 class="text-lg font-semibold text-ink-gray-9">
          Cabinet &amp; Documents
        </h1>
        <p class="text-xs text-ink-gray-5">
          Read-only view of accounting firm status and document exchange.
        </p>
      </div>
      <span
        class="rounded border border-outline-gray-2 bg-surface-gray-1 px-2.5 py-1 text-xs font-medium text-ink-gray-6"
      >
        Firm Data: Read-Only
      </span>
    </div>

    <div class="mx-auto w-full max-w-5xl space-y-6 p-6">
      <div
        v-if="loading"
        class="py-12 text-center text-sm text-ink-gray-5"
      >
        Loading accounting firm summary...
      </div>

      <template v-else>
        <!-- Read-only Firm Summary -->
        <section
          class="rounded-xl border border-outline-gray-2 bg-surface-base p-5"
        >
          <div class="mb-4 flex items-center justify-between">
            <h2 class="text-sm font-semibold text-ink-gray-8">
              Accounting Firm File (ERPNext)
            </h2>
            <span
              v-if="summary?.entreprise?.status"
              class="rounded bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-7"
            >
              {{ summary.entreprise.status }}
            </span>
          </div>

          <div
            v-if="!summary?.linked"
            class="text-sm text-ink-gray-5"
          >
            This Books space is not linked to an ERPNext Entreprise yet.
          </div>

          <div v-else class="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <div class="text-xs text-ink-gray-5">Raison Sociale</div>
              <div class="mt-0.5 text-sm font-medium text-ink-gray-9">
                {{ summary.entreprise?.raison_sociale || summary.entreprise?.name }}
              </div>
            </div>
            <div>
              <div class="text-xs text-ink-gray-5">Matricule Fiscal</div>
              <div class="mt-0.5 text-sm font-medium text-ink-gray-9">
                {{ summary.entreprise?.matricule_fiscal || '—' }}
              </div>
            </div>
            <div>
              <div class="text-xs text-ink-gray-5">Currency / Country</div>
              <div class="mt-0.5 text-sm font-medium text-ink-gray-9">
                {{ summary.entreprise?.devise || '—' }} ·
                {{ summary.entreprise?.pays || '—' }}
              </div>
            </div>
          </div>

          <div v-if="summary?.exercices?.length" class="mt-5 border-t border-outline-gray-1 pt-4">
            <div class="mb-2 text-xs font-medium text-ink-gray-6">
              Fiscal Exercices (Read-Only)
            </div>
            <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <div
                v-for="ex in summary.exercices"
                :key="ex.name"
                class="flex items-center justify-between rounded-lg border border-outline-gray-1 bg-surface-gray-1 px-3 py-2 text-xs"
              >
                <span class="font-medium text-ink-gray-8">{{ ex.name }}</span>
                <span class="text-ink-gray-5">
                  {{ ex.date_debut }} → {{ ex.date_fin }}
                  <span v-if="ex.status">({{ ex.status }})</span>
                </span>
              </div>
            </div>
          </div>
        </section>

        <!-- Upload Document to Accounting Firm -->
        <section
          v-if="summary?.linked"
          class="rounded-xl border border-outline-gray-2 bg-surface-base p-5"
        >
          <h2 class="mb-3 text-sm font-semibold text-ink-gray-8">
            Send Document to Accounting Firm
          </h2>
          <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">
                Document Type
              </label>
              <select
                v-model="docType"
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none"
              >
                <option value="Autre">Autre</option>
                <option value="Plan comptable">Plan comptable</option>
                <option value="Statuts">Statuts</option>
                <option value="Registre de commerce">Registre de commerce</option>
                <option value="Attestation fiscale">Attestation fiscale</option>
              </select>
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">
                Label / Note
              </label>
              <input
                v-model="docLabel"
                type="text"
                placeholder="e.g. Factures Décembre, Relevé BIAT..."
                class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none"
              />
            </div>
            <div>
              <label class="mb-1 block text-xs text-ink-gray-6">
                File
              </label>
              <input
                ref="fileInput"
                type="file"
                class="w-full text-xs text-ink-gray-7"
                @change="onFileSelect"
              />
            </div>
          </div>
          <div class="mt-3 flex items-center justify-between">
            <p v-if="uploadError" class="text-xs text-ink-red-3">
              {{ uploadError }}
            </p>
            <span v-else class="text-xs text-ink-gray-5">
              Files are attached directly to the firm's Entreprise file.
            </span>
            <Button
              variant="solid"
              :loading="uploading"
              :disabled="!selectedFile"
              @click="sendDocument"
            >
              Send to Firm
            </Button>
          </div>
        </section>

        <!-- Document History -->
        <section
          v-if="summary?.linked"
          class="rounded-xl border border-outline-gray-2 bg-surface-base p-5"
        >
          <h2 class="mb-3 text-sm font-semibold text-ink-gray-8">
            Shared Documents ({{ documents.length }})
          </h2>
          <div
            v-if="!documents.length"
            class="py-6 text-center text-sm text-ink-gray-5"
          >
            No documents exchanged yet.
          </div>
          <div v-else class="divide-y divide-outline-gray-1">
            <div
              v-for="doc in documents"
              :key="doc.name"
              class="flex items-center justify-between gap-4 py-2.5"
            >
              <div class="min-w-0">
                <div class="truncate text-sm font-medium text-ink-gray-8">
                  {{ doc.libelle || doc.fichier.split('/').pop() }}
                </div>
                <div class="text-xs text-ink-gray-5">
                  {{ doc.type_document || 'Autre' }}
                  <span v-if="doc.date_ajout"> · {{ doc.date_ajout }}</span>
                  <span v-if="doc.ajoute_par"> · {{ doc.ajoute_par }}</span>
                </div>
              </div>
              <a
                :href="doc.fichier"
                target="_blank"
                rel="noopener noreferrer"
                class="shrink-0 rounded border border-outline-gray-2 px-2.5 py-1 text-xs font-medium text-ink-gray-7 hover:bg-surface-gray-1"
              >
                Open
              </a>
            </div>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { getHeaders } from 'src/web/api';
import { onMounted, ref } from 'vue';
import {
  getFirmSummary,
  listEntrepriseDocuments,
  uploadEntrepriseDocument,
} from './api';
import type { EntrepriseDocumentRow, FirmSummaryResponse } from './types';

const spaceSlug =
  window.frappe.boot?.books?.active_space_slug ||
  window.frappe.boot?.books?.enterprise_spaces?.active_space?.space_slug ||
  '';

const loading = ref(true);
const summary = ref<FirmSummaryResponse | null>(null);
const documents = ref<EntrepriseDocumentRow[]>([]);

const docType = ref('Autre');
const docLabel = ref('');
const selectedFile = ref<File | null>(null);
const fileInput = ref<HTMLInputElement | null>(null);
const uploading = ref(false);
const uploadError = ref('');

function onFileSelect(event: Event) {
  const target = event.target as HTMLInputElement;
  selectedFile.value = target.files?.[0] ?? null;
  uploadError.value = '';
}

async function loadAll() {
  if (!spaceSlug) {
    loading.value = false;
    return;
  }
  loading.value = true;
  try {
    const [sum, docs] = await Promise.all([
      getFirmSummary(spaceSlug),
      listEntrepriseDocuments(spaceSlug),
    ]);
    summary.value = sum;
    documents.value = docs;
  } catch (err) {
    showToast({
      type: 'error',
      message: err instanceof Error ? err.message : String(err),
    });
  } finally {
    loading.value = false;
  }
}

async function sendDocument() {
  if (!spaceSlug || !selectedFile.value) return;
  uploading.value = true;
  uploadError.value = '';
  try {
    const form = new FormData();
    form.append('file', selectedFile.value);
    form.append('is_private', '1');

    const headers = getHeaders();
    delete headers['Content-Type'];

    const uploadRes = await fetch('/api/method/upload_file', {
      method: 'POST',
      headers,
      body: form,
    });
    const uploadJson = (await uploadRes.json()) as {
      message?: { file_url?: string };
      exception?: string;
    };
    const fileUrl = uploadJson.message?.file_url;
    if (!uploadRes.ok || !fileUrl) {
      throw new Error(uploadJson.exception || 'File upload failed.');
    }

    await uploadEntrepriseDocument({
      space_slug: spaceSlug,
      file_url: fileUrl,
      type_document: docType.value,
      libelle: docLabel.value,
    });

    docLabel.value = '';
    selectedFile.value = null;
    if (fileInput.value) fileInput.value.value = '';
    showToast({ type: 'success', message: 'Document sent to accounting firm.' });
    documents.value = await listEntrepriseDocuments(spaceSlug);
  } catch (err) {
    uploadError.value = err instanceof Error ? err.message : String(err);
  } finally {
    uploading.value = false;
  }
}

onMounted(() => void loadAll());
</script>
