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

      <label class="topbar__best">
        <input
          :checked="bestOnly"
          type="checkbox"
          @change="onBestOnly"
        />
        <span>Лучшие</span>
      </label>

      <div class="topbar__settings">
        <button
          ref="settingsButton"
          class="topbar__filter topbar__filter--icon"
          :class="{ 'is-open': settingsOpen }"
          type="button"
          title="Настройки важности"
          aria-label="Настройки важности"
          @click="$emit('toggle-settings')"
        >
          <AppIcon name="settings" />
        </button>
        <Teleport to="body">
          <slot
            name="settings"
            :panel-style="settingsPanelStyle"
          />
        </Teleport>
      </div>

      <label class="topbar__neural">
        <span>Нейросеть</span>
        <input
          :value="neuralWeight"
          type="range"
          min="0"
          max="100"
          step="1"
          @input="onNeural"
        />
        <strong>{{ neuralWeight }}</strong>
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
  settingsOpen: boolean;
  activeFilterCount: number;
  exportDisabled: boolean;
  sortOrder: SortOrder;
  bestOnly: boolean;
  neuralWeight: number;
}>();

const emit = defineEmits<{
  'update:search': [value: string];
  'update:bestOnly': [value: boolean];
  'update:neuralWeight': [value: number];
  'toggle-filters': [];
  'toggle-sort': [];
  'toggle-settings': [];
  'close-filters': [];
  'close-sort': [];
  'close-settings': [];
  export: [];
}>();

const root = ref<HTMLElement | null>(null);
const filterButton = ref<HTMLButtonElement | null>(null);
const sortButton = ref<HTMLButtonElement | null>(null);
const settingsButton = ref<HTMLButtonElement | null>(null);
const filterPanelStyle = ref<Record<string, string>>({});
const sortPanelStyle = ref<Record<string, string>>({});
const settingsPanelStyle = ref<Record<string, string>>({});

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
  if (props.settingsOpen) {
    settingsPanelStyle.value = placePanel(settingsButton.value, 320);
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

const onBestOnly = (event: Event): void => {
  const { target } = event;
  if (!(target instanceof HTMLInputElement)) {
    return;
  }
  emit('update:bestOnly', target.checked);
};

const onNeural = (event: Event): void => {
  const { target } = event;
  if (!(target instanceof HTMLInputElement)) {
    return;
  }
  emit('update:neuralWeight', Number(target.value));
};

const onPointerDown = (event: PointerEvent): void => {
  const { target } = event;
  if (!(target instanceof Node) || root.value?.contains(target)) {
    return;
  }
  if (target instanceof Element && (
    target.closest('.filter-panel')
    || target.closest('.sort-panel')
    || target.closest('.best-settings')
  )) {
    return;
  }
  if (props.filtersOpen) {
    emit('close-filters');
  }
  if (props.sortOpen) {
    emit('close-sort');
  }
  if (props.settingsOpen) {
    emit('close-settings');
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
  if (props.settingsOpen) {
    emit('close-settings');
  }
};

watch(() => [props.filtersOpen, props.sortOpen, props.settingsOpen], async () => {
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
