<template>
  <div class="flex h-full w-full flex-1 flex-col overflow-hidden bg-surface-base">
    <div
      class="flex items-center justify-between border-b border-outline-gray-1 px-6 py-4"
    >
      <div class="flex items-center gap-3">
        <Button v-if="editing" variant="ghost" size="sm" @click="editing = false">
          ← All Formats
        </Button>
        <h1 class="text-lg font-semibold text-ink-gray-9">
          {{ editing ? (form.format_name || 'New Print Format') : 'Print Formats' }}
        </h1>
      </div>

      <div v-if="!editing" class="flex items-center gap-2">
        <Button variant="solid" @click="openNew">+ New Print Format</Button>
      </div>
      <div v-else class="flex items-center gap-2">
        <Button variant="outline" :loading="previewing" @click="refreshPreview">
          Refresh Preview
        </Button>
        <Button variant="solid" :loading="saving" @click="save">Save</Button>
      </div>
    </div>

    <!-- List View -->
    <div v-if="!editing" class="flex-1 overflow-y-auto p-6">
      <div class="overflow-x-auto rounded-xl border border-outline-gray-2">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-outline-gray-1 bg-surface-gray-1 text-xs text-ink-gray-5">
            <tr>
              <th class="px-4 py-2.5">Format Name</th>
              <th class="px-4 py-2.5">Target DocType</th>
              <th class="px-4 py-2.5">Default</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-outline-gray-1">
            <tr
              v-for="row in list"
              :key="String(row.name)"
              class="cursor-pointer hover:bg-surface-gray-1"
              @click="openExisting(String(row.name))"
            >
              <td class="px-4 py-2.5 font-medium text-ink-gray-9">{{ row.format_name }}</td>
              <td class="px-4 py-2.5 text-ink-gray-7">{{ row.target_doctype }}</td>
              <td class="px-4 py-2.5 text-ink-gray-6">{{ row.is_default ? 'Default' : '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Two-Pane Editor (Jinja Code Left | Live Preview Right) -->
    <div v-else class="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div class="grid grid-cols-1 gap-3 border-b border-outline-gray-1 px-6 py-3 sm:grid-cols-4">
        <input
          v-model="form.format_name"
          placeholder="Format Name"
          :disabled="!!form.name"
          class="rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
        />
        <select
          v-model="form.target_doctype"
          class="rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-9"
        >
          <option value="Space RS Vente">Space RS Vente</option>
          <option value="Space Sales Invoice">Space Sales Invoice (Facture Vente)</option>
          <option value="Space Releve Vente">Space Releve Vente</option>
          <option value="Space RS Achat">Space RS Achat</option>
          <option value="Space Purchase Invoice">Space Purchase Invoice (Facture Achat)</option>
          <option value="Space Releve Achat">Space Releve Achat</option>
        </select>
        <label class="flex items-center gap-2 text-xs text-ink-gray-7">
          <input v-model="form.is_default" type="checkbox" :true-value="1" :false-value="0" />
          Set as Default Template
        </label>
        <span class="self-center text-right text-[11px] text-ink-gray-5">
          Jinja context: &#123;&#123; doc &#125;&#125;, &#123;&#123; space &#125;&#125;
        </span>
      </div>

      <div class="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-2">
        <!-- Left: HTML/Jinja & CSS Code -->
        <div class="flex min-h-0 flex-col border-r border-outline-gray-2">
          <div class="flex items-center gap-2 border-b border-outline-gray-1 bg-surface-gray-1 px-4 py-2 text-xs">
            <button
              type="button"
              class="rounded px-2.5 py-1"
              :class="codeTab === 'html' ? 'bg-surface-base font-semibold text-ink-gray-9' : 'text-ink-gray-5'"
              @click="codeTab = 'html'"
            >
              HTML / Jinja
            </button>
            <button
              type="button"
              class="rounded px-2.5 py-1"
              :class="codeTab === 'css' ? 'bg-surface-base font-semibold text-ink-gray-9' : 'text-ink-gray-5'"
              @click="codeTab = 'css'"
            >
              CSS
            </button>
          </div>
          <textarea
            v-if="codeTab === 'html'"
            v-model="form.html_code"
            spellcheck="false"
            class="min-h-0 flex-1 resize-none bg-surface-base p-4 font-mono text-xs leading-relaxed text-ink-gray-9 outline-none"
            placeholder="Paste your Jinja HTML template here..."
          />
          <textarea
            v-else
            v-model="form.css_code"
            spellcheck="false"
            class="min-h-0 flex-1 resize-none bg-surface-base p-4 font-mono text-xs leading-relaxed text-ink-gray-9 outline-none"
            placeholder="Optional extra CSS..."
          />
        </div>

        <!-- Right: Live Preview -->
        <div class="flex min-h-0 flex-col overflow-hidden bg-surface-gray-1">
          <div class="border-b border-outline-gray-1 bg-surface-gray-1 px-4 py-2 text-xs font-medium text-ink-gray-6">
            Live Preview
          </div>
          <div class="flex-1 overflow-auto p-4">
            <div
              class="rounded border border-outline-gray-2 bg-white text-black shadow"
              v-html="previewHtml"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { watchDebounced } from '@vueuse/core';
import { Button } from 'frappe-ui';
import { showToast } from 'src/utils/interactive';
import { onMounted, ref } from 'vue';
import {
  getSpaceDoc,
  listSpaceDocs,
  renderSpacePrintFormatPreview,
  saveSpaceDoc,
} from '../spaceApi';

const props = defineProps<{ spaceSlug: string }>();
const emit = defineEmits<{ (e: 'refresh-bootstrap'): void }>();

const list = ref<Record<string, unknown>[]>([]);
const editing = ref(false);
const saving = ref(false);
const previewing = ref(false);
const codeTab = ref<'html' | 'css'>('html');
const previewHtml = ref('');

const form = ref<{
  name?: string;
  format_name: string;
  target_doctype: string;
  is_default: 0 | 1;
  html_code: string;
  css_code: string;
}>({
  format_name: '',
  target_doctype: 'Space RS Vente',
  is_default: 1,
  html_code: '',
  css_code: '',
});

async function loadList() {
  list.value = await listSpaceDocs(props.spaceSlug, 'Space Print Format');
}

function openNew() {
  form.value = {
    format_name: '',
    target_doctype: 'Space RS Vente',
    is_default: 0,
    html_code: '<div>\n  <h2>{{ doc.mvt or doc.name }}</h2>\n  <p>{{ doc.payer_name }}</p>\n</div>',
    css_code: '',
  };
  editing.value = true;
  void refreshPreview();
}

async function openExisting(name: string) {
  const doc = await getSpaceDoc(props.spaceSlug, 'Space Print Format', name);
  form.value = {
    name: String(doc.name),
    format_name: String(doc.format_name || ''),
    target_doctype: String(doc.target_doctype || 'Space RS Vente'),
    is_default: (doc.is_default ? 1 : 0) as 0 | 1,
    html_code: String(doc.html_code || ''),
    css_code: String(doc.css_code || ''),
  };
  editing.value = true;
  void refreshPreview();
}

async function refreshPreview() {
  if (!editing.value) return;
  previewing.value = true;
  try {
    const res = await renderSpacePrintFormatPreview({
      space_slug: props.spaceSlug,
      target_doctype: form.value.target_doctype,
      html_code: form.value.html_code,
      css_code: form.value.css_code,
    });
    previewHtml.value = res.html;
  } catch (err) {
    previewHtml.value = `<pre style="color:red;padding:12px;">${err instanceof Error ? err.message : String(err)}</pre>`;
  } finally {
    previewing.value = false;
  }
}

watchDebounced(
  () => [form.value.html_code, form.value.css_code, form.value.target_doctype],
  () => void refreshPreview(),
  { debounce: 500 }
);

async function save() {
  saving.value = true;
  try {
    const saved = await saveSpaceDoc(props.spaceSlug, 'Space Print Format', form.value);
    form.value.name = String(saved.name);
    showToast({ type: 'success', message: 'Print format saved.' });
    await loadList();
    emit('refresh-bootstrap');
  } finally {
    saving.value = false;
  }
}

onMounted(() => void loadList());
</script>
