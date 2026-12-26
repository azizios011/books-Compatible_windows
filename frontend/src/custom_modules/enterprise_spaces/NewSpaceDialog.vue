<template>
  <Dialog
    v-model="open"
    :title="createdSpace ? 'Enterprise Space Ready' : 'New Enterprise Space'"
    size="lg"
  >
      <div v-if="createdSpace" class="space-y-4">
        <div
          class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4"
        >
          <p class="text-sm font-medium text-ink-gray-8">
            {{ createdSpace.title }}
          </p>
          <p class="mt-1 text-xs text-ink-gray-5">
            Share this link with the enterprise so they can access their space
            and send documents.
          </p>
          <div class="mt-3 flex items-center gap-2">
            <input
              readonly
              :value="fullPortalUrl"
              class="flex-1 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8"
            />
            <Button variant="outline" @click="copyLink">
              {{ copied ? 'Copied' : 'Copy Link' }}
            </Button>
          </div>
        </div>
      </div>

      <div v-else class="space-y-4">
        <div>
          <label class="mb-1 block text-xs font-medium text-ink-gray-6">
            Search ERPNext Entreprise
          </label>
          <input
            v-model="search"
            type="text"
            placeholder="Search by name, code, or matricule fiscal..."
            class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-2 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
            @input="loadEntreprises"
          />
        </div>

        <div
          class="max-h-52 overflow-y-auto rounded-lg border border-outline-gray-2"
        >
          <div
            v-if="loadingList"
            class="px-4 py-6 text-center text-sm text-ink-gray-5"
          >
            Loading entreprises...
          </div>
          <div
            v-else-if="!entreprises.length"
            class="px-4 py-6 text-center text-sm text-ink-gray-5"
          >
            <p>
              Empty — no unlinked ERPNext entreprises found.
            </p>
            <p class="mt-1 text-xs text-ink-gray-4">
              Enterprises can only be created through the Entreprise DocType in ERPNext.
            </p>
            <a
              href="/app/entreprise/new-entreprise-1"
              class="mt-3 inline-block rounded border border-outline-gray-2 px-3 py-1 text-xs font-medium text-ink-gray-8 hover:bg-surface-gray-2"
            >
              + Create Entreprise in ERPNext
            </a>
          </div>
          <button
            v-for="ent in entreprises"
            :key="ent.name"
            type="button"
            class="flex w-full items-center justify-between border-b border-outline-gray-1 px-4 py-2.5 text-left transition-colors last:border-b-0 hover:bg-surface-gray-1"
            :class="
              selected?.name === ent.name
                ? 'bg-surface-gray-2 ring-1 ring-inset ring-outline-gray-4'
                : ''
            "
            @click="selectEntreprise(ent)"
          >
            <div class="min-w-0">
              <div class="truncate text-sm font-medium text-ink-gray-8">
                {{ ent.raison_sociale || ent.name }}
              </div>
              <div class="text-xs text-ink-gray-5">
                {{ ent.code || ent.name }}
                <span v-if="ent.matricule_fiscal">
                  · MF {{ ent.matricule_fiscal }}
                </span>
              </div>
            </div>
            <span
              v-if="ent.devise"
              class="ml-3 shrink-0 rounded bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-6"
            >
              {{ ent.devise }}
            </span>
          </button>
        </div>

        <div v-if="selected" class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label class="mb-1 block text-xs font-medium text-ink-gray-6">
              Space URL Slug
            </label>
            <input
              v-model="slug"
              type="text"
              placeholder="e.g. pharma-nord"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
            />
            <p class="mt-1 text-[11px] text-ink-gray-5">
              /books/s/{{ slug || 'space' }}/
            </p>
          </div>
          <div>
            <label class="mb-1 block text-xs font-medium text-ink-gray-6">
              Contact Email
            </label>
            <input
              v-model="email"
              type="email"
              placeholder="contact@enterprise.tn"
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
            />
          </div>
          <div class="sm:col-span-2">
            <label class="mb-1 block text-xs font-medium text-ink-gray-6">
              Default Bank Name (optional)
            </label>
            <input
              v-model="bankName"
              type="text"
              placeholder="e.g. BIAT, Amen Bank..."
              class="w-full rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
            />
          </div>
        </div>

        <p v-if="errorMsg" class="text-sm text-ink-red-3">{{ errorMsg }}</p>
      </div>

    <template #actions>
      <div class="flex w-full justify-end gap-2">
        <Button variant="subtle" @click="open = false">
          {{ createdSpace ? 'Close' : 'Cancel' }}
        </Button>
        <Button
          v-if="createdSpace"
          variant="solid"
          @click="$emit('open-space', createdSpace)"
        >
          Open Space
        </Button>
        <Button
          v-else
          variant="solid"
          :loading="submitting"
          :disabled="!selected"
          @click="submit"
        >
          Create Space
        </Button>
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { Button, Dialog } from 'frappe-ui';
import { computed, ref, watch } from 'vue';
import { createSpace, listAvailableEntreprises } from './api';
import type { AvailableEntreprise, EnterpriseSpace } from './types';

const open = defineModel<boolean>({ default: false });
const emit = defineEmits<{
  (e: 'created', space: EnterpriseSpace): void;
  (e: 'open-space', space: EnterpriseSpace): void;
}>();

const search = ref('');
const loadingList = ref(false);
const entreprises = ref<AvailableEntreprise[]>([]);
const selected = ref<AvailableEntreprise | null>(null);
const slug = ref('');
const email = ref('');
const bankName = ref('');
const submitting = ref(false);
const errorMsg = ref('');
const createdSpace = ref<EnterpriseSpace | null>(null);
const copied = ref(false);

const fullPortalUrl = computed(() => {
  if (!createdSpace.value) return '';
  return `${window.location.origin}${createdSpace.value.portal_url}`;
});

function toSlug(val: string) {
  return val
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

function selectEntreprise(ent: AvailableEntreprise) {
  selected.value = ent;
  slug.value = toSlug(ent.code || ent.name);
  errorMsg.value = '';
}

async function loadEntreprises() {
  loadingList.value = true;
  errorMsg.value = '';
  try {
    entreprises.value = await listAvailableEntreprises(search.value);
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    loadingList.value = false;
  }
}

async function submit() {
  if (!selected.value) return;
  submitting.value = true;
  errorMsg.value = '';
  try {
    const space = await createSpace({
      entreprise: selected.value.name,
      space_slug: slug.value || undefined,
      email: email.value || undefined,
      bank_name: bankName.value || undefined,
    });
    createdSpace.value = space;
    emit('created', space);
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    submitting.value = false;
  }
}

async function copyLink() {
  if (!fullPortalUrl.value) return;
  await navigator.clipboard.writeText(fullPortalUrl.value);
  copied.value = true;
  setTimeout(() => {
    copied.value = false;
  }, 2000);
}

watch(open, (val) => {
  if (val) {
    search.value = '';
    selected.value = null;
    slug.value = '';
    email.value = '';
    bankName.value = '';
    errorMsg.value = '';
    createdSpace.value = null;
    copied.value = false;
    void loadEntreprises();
  }
});
</script>
