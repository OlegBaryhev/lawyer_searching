<template>
  <section
    v-if="lawyers.length"
    class="compare-panel"
  >
    <div class="compare-panel__head">
      <h2>Сравнение выбранных адвокатов</h2>
      <p>Можно выбрать до четырёх специалистов</p>
    </div>
    <div class="compare-panel__grid">
      <article
        v-for="lawyer in lawyers"
        :key="lawyer.id"
        class="compare-card"
      >
        <h3>{{ lawyer.fullName }}</h3>
        <p>{{ lawyer.city }}, {{ lawyer.region }}</p>
        <p>Дело: {{ lawyer.casePrice === null ? '—' : formatMoney(lawyer.casePrice) }}</p>
        <p>Консультация: {{ lawyer.consultationPrice === null ? '—' : formatMoney(lawyer.consultationPrice) }}</p>
        <p>Рейтинг: {{ lawyer.rating === null ? '—' : lawyer.rating.toFixed(1) }} · {{ lawyer.reviewsCount ?? '—' }} отзывов</p>
        <p>{{ lawyer.specialization.join(', ') }}</p>
        <a
          :href="lawyer.sourceUrl"
          target="_blank"
          rel="noopener noreferrer"
        >
          Источник: {{ lawyer.sourcePlatform }}
        </a>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
import { formatMoney } from '@/utils/format';
import type { Lawyer } from '@/types/lawyer';

defineProps<{
  lawyers: Lawyer[];
}>();
</script>

<script lang="ts">
export default {
  name: 'ComparePanel',
};
</script>
