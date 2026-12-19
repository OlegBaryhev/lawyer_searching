<template>
  <header
    ref="root"
    class="topbar"
  >
    <div class="topbar__title">
      <p>Агрегатор юридической помощи</p>
      <h1>Адвокаты по разделу общего имущества</h1>
    </div>
    <div class="topbar__row">
      <label class="topbar__search">
        <AppIcon name="search" />
        <input
          :value="search"
          type="search"
          placeholder="Поиск по ФИО, городу, специализации, достижениям"
          @input="onSearch"
        />
      </label>

      <div class="topbar__filters">
        <button
          ref="filterButton"
          class="topbar__filter"
          :class="{ 'is-open': filtersOpen }"
          type="button"
          @click="$emit('toggle-filters')"
        >
          <AppIcon name="filter" />
          <span>Фильтры</span>
          <span
            v-if="activeFilterCount"
            class="topbar__badge"
          >{{ activeFilterCount }}</span>
        </button>
        <Teleport to="body">
          <slot
            name="filters"
            :panel-style="filterPanelStyle"
          />
        </Teleport>
      </div>

      <div class="topbar__sort">
        <button
          ref="sortButton"
          class="topbar__filter"
          :class="{ 'is-open': sortOpen }"
          type="button"
          @click="$emit('toggle-sort')"
        >
          <AppIcon :name="sortOrder === 'asc' ? 'sorting-ascending' : 'sorting-descending'" />
          <span>Сортировка</span>
        </button>
        <Teleport to="body">
          <slot
            name="sort"
            :panel-style="sortPanelStyle"
          />
        </Teleport>
      </div>

      <div class="topbar__counts">
        <div class="topbar__count">
          <AppIcon name="users" />
          <strong>{{ total }}</strong>
          <span>в каталоге</span>
        </div>
        <div class="topbar__count">
          <strong>{{ visible }}</strong>
          <span>после фильтров</span>
        </div>
      </div>

      <button
        class="button button--icon"
        type="button"
        title="Excel"
        aria-label="Excel"
        :disabled="exportDisabled"
        @click="$emit('export')"
      >
        <AppIcon name="file-xls" />
      </button>
    </div>
  </header>
</template>

<script setup lang="ts">
import type { SortOrder } from '@/types/lawyer';

const props = defineProps<{
  search: string;
  total: number;
  visible: number;
  filtersOpen: boolean;
  sortOpen: boolean;
  activeFilterCount: number;
  exportDisabled: boolean;
  sortOrder: SortOrder;
}>();

const emit = defineEmits<{
  'update:search': [value: string];
  'toggle-filters': [];
  'toggle-sort': [];
  'close-filters': [];
  'close-sort': [];
  export: [];
}>();

const root = ref<HTMLElement | null>(null);
const filterButton = ref<HTMLButtonElement | null>(null);
const sortButton = ref<HTMLButtonElement | null>(null);
const filterPanelStyle = ref<Record<string, string>>({});
const sortPanelStyle = ref<Record<string, string>>({});

const placePanel = (button: HTMLButtonElement | null, width: number): Record<string, string> => {
  if (!button) {
    return {};
  }
  const rect = button.getBoundingClientRect();
  const panelWidth = Math.min(width, window.innerWidth - 48);
  let {left} = rect;
  if (left + panelWidth > window.innerWidth - 24) {
    left = window.innerWidth - 24 - panelWidth;
  }
  if (left < 24) {
    left = 24;
  }
  return {
    position: 'fixed',
    top: `${rect.bottom + 8}px`,
    left: `${left}px`,
    width: `${panelWidth}px`,
  };
};

const updatePanelPositions = (): void => {
  if (props.filtersOpen) {
    filterPanelStyle.value = placePanel(filterButton.value, 760);
  }
  if (props.sortOpen) {
    sortPanelStyle.value = placePanel(sortButton.value, 320);
  }
  if (root.value) {
    document.documentElement.style.setProperty('--topbar-height', `${root.value.offsetHeight}px`);
  }
};

const onSearch = (event: Event): void => {
  const { target } = event;
  if (!(target instanceof HTMLInputElement)) {
    return;
  }
  const { value } = target;
  emit('update:search', value);
};

const onPointerDown = (event: PointerEvent): void => {
  const { target } = event;
  if (!(target instanceof Node) || root.value?.contains(target)) {
    return;
  }
  if (target instanceof Element && (target.closest('.filter-panel') || target.closest('.sort-panel'))) {
    return;
  }
  if (props.filtersOpen) {
    emit('close-filters');
  }
  if (props.sortOpen) {
    emit('close-sort');
  }
};

const onKeydown = (event: KeyboardEvent): void => {
  if (event.key !== 'Escape') {
    return;
  }
  if (props.filtersOpen) {
    emit('close-filters');
  }
  if (props.sortOpen) {
    emit('close-sort');
  }
};

watch(() => [props.filtersOpen, props.sortOpen], async () => {
  await nextTick();
  updatePanelPositions();
});

onMounted(() => {
  document.addEventListener('pointerdown', onPointerDown);
  document.addEventListener('keydown', onKeydown);
  window.addEventListener('resize', updatePanelPositions);
  window.addEventListener('scroll', updatePanelPositions, true);
  updatePanelPositions();
});

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointerDown);
  document.removeEventListener('keydown', onKeydown);
  window.removeEventListener('resize', updatePanelPositions);
  window.removeEventListener('scroll', updatePanelPositions, true);
});
</script>

<script lang="ts">
export default {
  name: 'AppHeader',
};
</script>
