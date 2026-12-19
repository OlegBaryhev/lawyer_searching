<template>
  <aside class="detail-panel">
    <div class="detail-panel__head">
      <div>
        <p class="detail-panel__eyebrow">
          {{ lawyer.sourcePlatform }}
        </p>
        <h2>{{ lawyer.fullName }}</h2>
      </div>
      <button
        class="icon-button"
        type="button"
        title="Закрыть"
        aria-label="Закрыть"
        @click="$emit('close')"
      >
        <AppIcon name="close" />
      </button>
    </div>

    <dl class="detail-panel__list">
      <div
        v-for="column in columns"
        :key="column.key"
        class="detail-panel__item"
      >
        <dt>{{ column.label }}</dt>
        <dd>
          <a
            v-if="column.kind === 'link'"
            :href="String(getLawyerValue(lawyer, column.key) ?? '')"
            target="_blank"
            rel="noopener noreferrer"
          >
            Открыть источник
          </a>
          <span v-else>
            {{ formatCell(getLawyerValue(lawyer, column.key), column.kind) }}
          </span>
        </dd>
      </div>
    </dl>
  </aside>
</template>

<script setup lang="ts">
import { formatCell, getLawyerValue } from '@/utils/format';
import type { ColumnField, Lawyer } from '@/types/lawyer';

defineProps<{
  lawyer: Lawyer;
  columns: ColumnField[];
}>();

defineEmits<{
  close: [];
}>();
</script>

<script lang="ts">
export default {
  name: 'LawyerDetailPanel',
};
</script>
