<template>
  <aside
    class="filter-panel"
    :style="panelStyle"
  >
    <div class="filter-panel__head">
      <h2>Фильтры</h2>
      <button
        class="icon-button"
        type="button"
        title="Сбросить"
        aria-label="Сбросить"
        @click="$emit('reset')"
      >
        <AppIcon name="refresh" />
      </button>
    </div>

    <div class="filter-panel__body">
      <nav class="filter-panel__nav">
        <div
          v-for="section in sections"
          :key="section.name"
          class="filter-panel__group"
        >
          <p class="filter-panel__group-title">
            {{ section.name }}
          </p>
          <button
            v-for="field in section.fields"
            :key="field.id"
            class="filter-panel__nav-item"
            :class="{
              'is-selected': activeFieldId === field.id,
              'is-filled': isFilled(field),
            }"
            type="button"
            @click="activeFieldId = field.id"
          >
            <span>{{ field.label }}</span>
            <AppIcon name="chevron-right" />
          </button>
        </div>
      </nav>

      <div
        v-if="activeField"
        class="filter-panel__content"
      >
        <h3>{{ activeField.label }}</h3>

        <div class="filter-panel__mode">
          <button
            class="chip"
            :class="{ 'chip--active': activeMode === 'include' }"
            type="button"
            @click="updateMode(activeField.id, 'include')"
          >
            Включить
          </button>
          <button
            class="chip"
            :class="{ 'chip--active': activeMode === 'exclude' }"
            type="button"
            @click="updateMode(activeField.id, 'exclude')"
          >
            Исключить
          </button>
        </div>

        <div
          v-if="activeField.type === 'range'"
          class="filter-panel__range"
        >
          <label>
            от
            <input
              :value="rangeFilter(activeField.id).min ?? ''"
              type="number"
              :min="activeField.min ?? undefined"
              :max="activeField.max ?? undefined"
              :placeholder="String(activeField.min ?? '')"
              @input="updateRange(activeField.id, 'min', $event)"
            />
          </label>
          <label>
            до
            <input
              :value="rangeFilter(activeField.id).max ?? ''"
              type="number"
              :min="activeField.min ?? undefined"
              :max="activeField.max ?? undefined"
              :placeholder="String(activeField.max ?? '')"
              @input="updateRange(activeField.id, 'max', $event)"
            />
          </label>
          <span
            v-if="activeField.unit"
            class="filter-panel__unit"
          >{{ activeField.unit }}</span>
        </div>

        <div
          v-else-if="activeField.type === 'boolean'"
          class="filter-panel__bool"
        >
          <button
            class="chip"
            :class="{ 'chip--active': booleanFilter(activeField.id).value === null }"
            type="button"
            @click="updateBoolean(activeField.id, null)"
          >
            Все
          </button>
          <button
            class="chip"
            :class="{ 'chip--active': booleanFilter(activeField.id).value === true }"
            type="button"
            @click="updateBoolean(activeField.id, true)"
          >
            Да
          </button>
          <button
            class="chip"
            :class="{ 'chip--active': booleanFilter(activeField.id).value === false }"
            type="button"
            @click="updateBoolean(activeField.id, false)"
          >
            Нет
          </button>
        </div>

        <div
          v-else
          class="filter-panel__options"
        >
          <input
            v-if="(activeField.options?.length ?? 0) > 8"
            :value="optionQuery[activeField.id] ?? ''"
            class="filter-panel__option-search"
            type="search"
            placeholder="Найти в списке"
            @input="setOptionQuery(activeField.id, $event)"
          />
          <label
            v-for="option in visibleOptions(activeField)"
            :key="option.value"
            class="filter-panel__option"
          >
            <input
              :checked="selectedValues(activeField.id).includes(option.value)"
              type="checkbox"
              @change="toggleOption(activeField.id, option.value)"
            />
            <span>{{ option.label }}</span>
          </label>
        </div>
      </div>
    </div>

    <div
      v-if="chips.length"
      class="filter-panel__chips"
    >
      <div class="filter-panel__chips-list">
        <div
          v-for="chip in chips"
          :key="chip.id"
          class="filter-chip"
        >
          <span>{{ chip.text }}: <strong>{{ chip.value }}</strong></span>
          <button
            class="filter-chip__close"
            type="button"
            title="Удалить"
            aria-label="Удалить"
            @click="deleteChip(chip)"
          >
            <AppIcon name="close" />
          </button>
        </div>
      </div>
      <p class="filter-panel__chips-count">
        Выбрано параметров: <strong>{{ chips.length }}</strong>
      </p>
    </div>
  </aside>
</template>

<script setup lang="ts">
import {
  isBooleanFilter,
  isFilterActive,
  isMultiselectFilter,
  isRangeFilter,
} from '@/utils/filters';
import type {
  AppliedFilters,
  BooleanFilter,
  FilterField,
  FilterMode,
  FilterSection,
  MultiselectFilter,
  RangeFilter,
} from '@/types/lawyer';

interface FilterChip {
  id: string;
  fieldId: string;
  text: string;
  value: string;
  option?: string;
}

const props = defineProps<{
  fields: FilterField[];
  modelValue: AppliedFilters;
  panelStyle?: Record<string, string>;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: AppliedFilters];
  reset: [];
}>();

const optionQuery = ref<Record<string, string>>({});
const activeFieldId = ref(props.fields[0]?.id ?? '');

const sections = computed<FilterSection[]>(() => props.fields.reduce<FilterSection[]>((acc, field) => {
  const current = acc.find((section) => section.name === field.section);
  if (current) {
    current.fields.push(field);
    return acc;
  }
  acc.push({ name: field.section, fields: [field] });
  return acc;
}, []));

const activeField = computed(() => props.fields.find((field) => field.id === activeFieldId.value) ?? props.fields[0] ?? null);

const activeMode = computed<FilterMode>(() => {
  if (!activeField.value) {
    return 'include';
  }
  return props.modelValue[activeField.value.id]?.mode ?? 'include';
});

const isFilled = (field: FilterField): boolean => isFilterActive(field, props.modelValue[field.id]);

const chips = computed<FilterChip[]>(() => props.fields.flatMap((field) => {
  const value = props.modelValue[field.id];
  if (!isFilterActive(field, value) || !value) {
    return [];
  }
  const prefix = value.mode === 'exclude' ? 'Исключить · ' : '';
  if (field.type === 'multiselect' && isMultiselectFilter(value)) {
    return value.values.map((option) => ({
      id: `${field.id}:${option}`,
      fieldId: field.id,
      text: `${prefix}${field.label}`,
      value: option,
      option,
    }));
  }
  if (field.type === 'range' && isRangeFilter(value)) {
    const parts = [
      value.min !== null ? `от ${value.min}` : '',
      value.max !== null ? `до ${value.max}` : '',
      field.unit ?? '',
    ].filter(Boolean);
    return [{
      id: field.id,
      fieldId: field.id,
      text: `${prefix}${field.label}`,
      value: parts.join(' '),
    }];
  }
  if (field.type === 'boolean' && isBooleanFilter(value) && value.value !== null) {
    return [{
      id: field.id,
      fieldId: field.id,
      text: `${prefix}${field.label}`,
      value: value.value ? 'Да' : 'Нет',
    }];
  }
  return [];
}));

watch(() => props.fields, (fields) => {
  if (!fields.some((field) => field.id === activeFieldId.value)) {
    activeFieldId.value = fields[0]?.id ?? '';
  }
});

const visibleOptions = (field: FilterField): NonNullable<FilterField['options']> => {
  const options = field.options ?? [];
  const query = (optionQuery.value[field.id] ?? '').trim().toLocaleLowerCase('ru-RU');
  if (!query) {
    return options;
  }
  return options.filter((option) => option.label.toLocaleLowerCase('ru-RU').includes(query));
};

const rangeFilter = (id: string): RangeFilter => {
  const value = props.modelValue[id];
  return isRangeFilter(value) ? value : { min: null, max: null, mode: 'include' };
};

const booleanFilter = (id: string): BooleanFilter => {
  const value = props.modelValue[id];
  return isBooleanFilter(value) ? value : { value: null, mode: 'include' };
};

const multiselectFilter = (id: string): MultiselectFilter => {
  const value = props.modelValue[id];
  return isMultiselectFilter(value) ? value : { values: [], mode: 'include' };
};

const selectedValues = (id: string): string[] => multiselectFilter(id).values;

const patch = (id: string, value: AppliedFilters[string]): void => {
  emit('update:modelValue', {
    ...props.modelValue,
    [id]: value,
  });
};

const readInputValue = (event: Event): string => {
  const { target } = event;
  if (!(target instanceof HTMLInputElement)) {
    return '';
  }
  const { value } = target;
  return value;
};

const setOptionQuery = (id: string, event: Event): void => {
  optionQuery.value = { ...optionQuery.value, [id]: readInputValue(event) };
};

const updateMode = (id: string, mode: FilterMode): void => {
  const current = props.modelValue[id];
  if (!current) {
    return;
  }
  patch(id, { ...current, mode });
};

const updateRange = (id: string, key: 'min' | 'max', event: Event): void => {
  const value = readInputValue(event);
  patch(id, {
    ...rangeFilter(id),
    [key]: value === '' ? null : Number(value),
  });
};

const updateBoolean = (id: string, value: boolean | null): void => {
  patch(id, {
    ...booleanFilter(id),
    value,
  });
};

const toggleOption = (id: string, option: string): void => {
  const current = multiselectFilter(id);
  patch(id, {
    ...current,
    values: current.values.includes(option)
      ? current.values.filter((item) => item !== option)
      : [...current.values, option],
  });
};

const deleteChip = (chip: FilterChip): void => {
  const field = props.fields.find((item) => item.id === chip.fieldId);
  if (!field) {
    return;
  }
  if (field.type === 'multiselect' && chip.option) {
    const current = multiselectFilter(field.id);
    patch(field.id, {
      ...current,
      values: current.values.filter((item) => item !== chip.option),
    });
    return;
  }
  if (field.type === 'range') {
    patch(field.id, { min: null, max: null, mode: 'include' });
    return;
  }
  patch(field.id, { value: null, mode: 'include' });
};
</script>

<script lang="ts">
export default {
  name: 'FilterSidePanel',
};
</script>
