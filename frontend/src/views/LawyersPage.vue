<template>
  <div
    class="page"
    :class="{ 'is-detail-open': detailedLawyer }"
  >
    <AppHeader
      v-model:search="search"
      v-model:best-only="bestOnly"
      :total="lawyers.length"
      :visible="visibleLawyers.length"
      :filters-open="filtersOpen"
      :sort-open="sortOpen"
      :settings-open="settingsOpen"
      :active-filter-count="activeFilterCount"
      :export-disabled="!visibleLawyers.length"
      :sort-order="sortOrder"
      :neural-weight="neuralWeight"
      @toggle-filters="toggleFilters"
      @toggle-sort="toggleSortPanel"
      @toggle-settings="toggleSettings"
      @close-filters="filtersOpen = false"
      @close-sort="sortOpen = false"
      @close-settings="settingsOpen = false"
      @export="exportCurrent"
    >
      <template #filters="{ panelStyle }">
        <FilterSidePanel
          v-if="filtersOpen"
          v-model="appliedFilters"
          :fields="filterFields"
          :panel-style="panelStyle"
          @reset="resetFilters"
        />
      </template>
      <template #sort="{ panelStyle }">
        <SortPanel
          v-if="sortOpen"
          :columns="columns"
          :sort-key="sortKey"
          :sort-order="sortOrder"
          :panel-style="panelStyle"
          @update:sort-key="onSortKey"
          @update:sort-order="onSortOrder"
        />
      </template>
      <template #settings="{ panelStyle }">
        <BestSettingsPanel
          v-if="settingsOpen"
          v-model="weights"
          v-model:neural-weight="neuralWeight"
          :panel-style="panelStyle"
        />
      </template>
    </AppHeader>

    <p
      v-if="error"
      class="status status--error"
    >
      {{ error }}
    </p>
    <p
      v-else-if="loading"
      class="status"
    >
      Загрузка каталога...
    </p>
    <p
      v-else-if="neuralStatus"
      class="status"
    >
      {{ neuralStatus }}
    </p>
    <p
      v-else-if="bestIds.length"
      class="best-hint"
    >
      {{ bestOnly ? 'Показаны три лучших кандидата по выбранным параметрам' : 'Лучшие варианты подсвечены среди текущих результатов' }}
    </p>

    <main>
      <LawyerTable
        :lawyers="visibleLawyers"
        :columns="columns"
        :selected-ids="selectedIds"
        :best-ids="bestIds"
        :sort-key="sortKey"
        :sort-order="sortOrder"
        @sort="toggleSort"
        @open="openLawyer"
        @toggle="toggleSelected"
      />
      <ComparePanel :lawyers="selectedLawyers" />
    </main>

    <LawyerDetailPanel
      v-if="detailedLawyer"
      :lawyer="detailedLawyer"
      :columns="columns"
      @close="detailedLawyer = null"
    />
  </div>
</template>

<script setup lang="ts">
import { exportLawyersToExcel } from '@/utils/export';
import { isFilterActive } from '@/utils/filters';
import { useLawyers } from '@/composables/useLawyers';
import type { Lawyer, SortOrder } from '@/types/lawyer';

const {
  lawyers,
  visibleLawyers,
  filterFields,
  columns,
  appliedFilters,
  search,
  sortKey,
  sortOrder,
  bestIds,
  bestOnly,
  neuralWeight,
  neuralStatus,
  weights,
  loading,
  error,
  selectedIds,
  selectedLawyers,
  detailedLawyer,
  resetFilters,
  setSort,
  toggleSort,
  toggleSelected,
} = useLawyers();

const filtersOpen = ref(false);
const sortOpen = ref(false);
const settingsOpen = ref(false);

const activeFilterCount = computed(() => filterFields.value.filter((field) => isFilterActive(field, appliedFilters.value[field.id])).length);

const closePanels = (): void => {
  filtersOpen.value = false;
  sortOpen.value = false;
  settingsOpen.value = false;
};

const openLawyer = (lawyer: Lawyer): void => {
  closePanels();
  detailedLawyer.value = lawyer;
};

const toggleFilters = (): void => {
  filtersOpen.value = !filtersOpen.value;
  if (filtersOpen.value) {
    sortOpen.value = false;
    settingsOpen.value = false;
    detailedLawyer.value = null;
  }
};

const toggleSortPanel = (): void => {
  sortOpen.value = !sortOpen.value;
  if (sortOpen.value) {
    filtersOpen.value = false;
    settingsOpen.value = false;
    detailedLawyer.value = null;
  }
};

const toggleSettings = (): void => {
  settingsOpen.value = !settingsOpen.value;
  if (settingsOpen.value) {
    filtersOpen.value = false;
    sortOpen.value = false;
    detailedLawyer.value = null;
  }
};

const onSortKey = (key: string): void => {
  setSort(key, sortOrder.value);
};

const onSortOrder = (order: SortOrder): void => {
  setSort(sortKey.value, order);
};

const exportCurrent = (): void => {
  exportLawyersToExcel(visibleLawyers.value, columns.value);
};
</script>

<script lang="ts">
export default {
  name: 'LawyersPage',
};
</script>
