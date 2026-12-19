<template>
  <aside
    class="sort-panel"
    :style="panelStyle"
  >
    <div class="sort-panel__head">
      <h2>Сортировка</h2>
    </div>
    <label class="sort-panel__field">
      Поле
      <select
        :value="sortKey"
        @change="onKeyChange"
      >
        <option
          v-for="column in sortableColumns"
          :key="column.key"
          :value="column.key"
        >
          {{ column.label }}
        </option>
      </select>
    </label>
    <div class="sort-panel__order">
      <button
        class="chip"
        :class="{ 'chip--active': sortOrder === 'asc' }"
        type="button"
        @click="$emit('update:sortOrder', 'asc')"
      >
        <AppIcon name="sorting-ascending" />
        По возрастанию
      </button>
      <button
        class="chip"
        :class="{ 'chip--active': sortOrder === 'desc' }"
        type="button"
        @click="$emit('update:sortOrder', 'desc')"
      >
        <AppIcon name="sorting-descending" />
        По убыванию
      </button>
    </div>
  </aside>
</template>

<script setup lang="ts">
import type { ColumnField, SortOrder } from '@/types/lawyer';

const props = defineProps<{
  columns: ColumnField[];
  sortKey: string;
  sortOrder: SortOrder;
  panelStyle?: Record<string, string>;
}>();

const emit = defineEmits<{
  'update:sortKey': [value: string];
  'update:sortOrder': [value: SortOrder];
}>();

const sortableColumns = computed(() => props.columns.filter((column) => column.sortable));

const onKeyChange = (event: Event): void => {
  const { target } = event;
  if (!(target instanceof HTMLSelectElement)) {
    return;
  }
  const { value } = target;
  emit('update:sortKey', value);
};
</script>

<script lang="ts">
export default {
  name: 'SortPanel',
};
</script>
