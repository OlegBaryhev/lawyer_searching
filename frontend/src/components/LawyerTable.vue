<template>
  <div class="lawyer-table">
    <table>
      <thead>
        <tr>
          <th class="lawyer-table__check">
            Сравнить
          </th>
          <th
            v-for="column in columns"
            :key="column.key"
            :class="{ 'is-sortable': column.sortable }"
            @click="column.sortable && $emit('sort', column.key)"
          >
            <span>{{ column.label }}</span>
            <span
              v-if="sortKey === column.key"
              class="lawyer-table__sort"
            >{{ sortOrder === 'asc' ? '↑' : '↓' }}</span>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="lawyer in lawyers"
          :key="lawyer.id"
          :class="{
            'is-selected': selectedIds.includes(lawyer.id),
            'is-best': bestIds.includes(lawyer.id),
          }"
          @click="$emit('open', lawyer)"
        >
          <td
            class="lawyer-table__check"
            @click.stop
          >
            <input
              :checked="selectedIds.includes(lawyer.id)"
              type="checkbox"
              @change="$emit('toggle', lawyer.id)"
            />
          </td>
          <td
            v-for="column in columns"
            :key="`${lawyer.id}-${column.key}`"
          >
            <a
              v-if="column.kind === 'link'"
              :href="String(getLawyerValue(lawyer, column.key) ?? '')"
              target="_blank"
              rel="noopener noreferrer"
              @click.stop
            >
              Профиль
            </a>
            <span
              v-else-if="column.key === 'fullName'"
              class="lawyer-name"
            >
              {{ formatCell(getLawyerValue(lawyer, column.key), column.kind) }}
              <span
                v-if="bestIds.includes(lawyer.id)"
                class="best-badge"
              >Лучшее совпадение</span>
            </span>
            <span
              v-else-if="column.kind === 'rating'"
              class="rating"
            >
              {{ formatCell(getLawyerValue(lawyer, column.key), column.kind) }}
            </span>
            <span v-else>
              {{ formatCell(getLawyerValue(lawyer, column.key), column.kind) }}
            </span>
          </td>
        </tr>
      </tbody>
    </table>
    <p
      v-if="!lawyers.length"
      class="lawyer-table__empty"
    >
      По текущим условиям адвокаты не найдены
    </p>
  </div>
</template>

<script setup lang="ts">
import { formatCell, getLawyerValue } from '@/utils/format';
import type { ColumnField, Lawyer, SortOrder } from '@/types/lawyer';

defineProps<{
  lawyers: Lawyer[];
  columns: ColumnField[];
  selectedIds: string[];
  bestIds: string[];
  sortKey: string;
  sortOrder: SortOrder;
}>();

defineEmits<{
  sort: [key: string];
  open: [lawyer: Lawyer];
  toggle: [id: string];
}>();
</script>

<script lang="ts">
export default {
  name: 'LawyerTable',
};
</script>
