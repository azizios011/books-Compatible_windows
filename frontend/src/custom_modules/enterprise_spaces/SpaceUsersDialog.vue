<template>
  <Dialog
    v-model="open"
    :options="{
      title: space ? `Users — ${space.title}` : 'Space Users',
      size: 'lg',
    }"
  >
    <template #body-content>
      <div class="space-y-4">
        <div class="flex flex-col gap-2 sm:flex-row">
          <input
            v-model="newUser"
            type="email"
            placeholder="User email (must exist in Frappe)"
            class="flex-1 rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none focus:border-outline-gray-4"
          />
          <select
            v-model="newLevel"
            class="rounded border border-outline-gray-2 bg-surface-base px-3 py-1.5 text-sm text-ink-gray-8 outline-none"
          >
            <option value="Enterprise Client">Enterprise Client</option>
            <option value="Firm Accountant">Firm Accountant</option>
            <option value="Space Admin">Space Admin</option>
          </select>
          <Button
            variant="solid"
            :loading="saving"
            :disabled="!newUser.trim()"
            @click="addUser"
          >
            Add
          </Button>
        </div>

        <p v-if="errorMsg" class="text-sm text-ink-red-3">{{ errorMsg }}</p>

        <div class="rounded-lg border border-outline-gray-2">
          <div
            v-if="loading"
            class="px-4 py-6 text-center text-sm text-ink-gray-5"
          >
            Loading users...
          </div>
          <div
            v-else-if="!users.length"
            class="px-4 py-6 text-center text-sm text-ink-gray-5"
          >
            No users assigned yet.
          </div>
          <div
            v-for="row in users"
            :key="row.user"
            class="flex items-center justify-between border-b border-outline-gray-1 px-4 py-2.5 last:border-b-0"
          >
            <div>
              <div class="text-sm font-medium text-ink-gray-8">
                {{ row.user }}
              </div>
              <div class="text-xs text-ink-gray-5">
                {{ row.access_level }}
                <span v-if="row.read_only_firm_data">
                  · Read-only firm data
                </span>
              </div>
            </div>
            <Button
              variant="ghost"
              theme="red"
              size="sm"
              @click="removeUser(row.user)"
            >
              Remove
            </Button>
          </div>
        </div>
      </div>
    </template>

    <template #actions>
      <div class="flex w-full justify-end">
        <Button variant="subtle" @click="open = false">Done</Button>
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { Button, Dialog } from 'frappe-ui';
import { ref, watch } from 'vue';
import { addSpaceUser, getSpace, removeSpaceUser } from './api';
import type { EnterpriseSpace, SpaceUserRow } from './types';

const open = defineModel<boolean>({ default: false });
const props = defineProps<{ space: EnterpriseSpace | null }>();

const loading = ref(false);
const saving = ref(false);
const errorMsg = ref('');
const users = ref<SpaceUserRow[]>([]);
const newUser = ref('');
const newLevel = ref<'Enterprise Client' | 'Firm Accountant' | 'Space Admin'>(
  'Enterprise Client'
);

async function loadUsers() {
  if (!props.space) return;
  loading.value = true;
  errorMsg.value = '';
  try {
    const full = await getSpace(props.space.space_slug);
    users.value = full.users ?? [];
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    loading.value = false;
  }
}

async function addUser() {
  if (!props.space || !newUser.value.trim()) return;
  saving.value = true;
  errorMsg.value = '';
  try {
    const full = await addSpaceUser(
      props.space.space_slug,
      newUser.value.trim(),
      newLevel.value
    );
    users.value = full.users ?? [];
    newUser.value = '';
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  } finally {
    saving.value = false;
  }
}

async function removeUser(user: string) {
  if (!props.space) return;
  errorMsg.value = '';
  try {
    const full = await removeSpaceUser(props.space.space_slug, user);
    users.value = full.users ?? [];
  } catch (err) {
    errorMsg.value = err instanceof Error ? err.message : String(err);
  }
}

watch(open, (val) => {
  if (val && props.space) {
    void loadUsers();
  }
});
</script>
