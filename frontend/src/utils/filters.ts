import type {
  AppliedFilterValue,
  AppliedFilters,
  BooleanFilter,
  FilterField,
  FilterMode,
  MultiselectFilter,
  RangeFilter,
} from '@/types/lawyer';

export const DEFAULT_CITIES = [
  'Москва',
  'Санкт-Петербург',
  'Великий Новгород',
  'Петрозаводск',
  'Сыктывкар',
  'Архангельск',
  'Вологда',
  'Калининград',
  'Мурманск',
  'Псков',
];

export const isFilterMode = (value: string | null): value is FilterMode => value === 'include' || value === 'exclude';

export const isMultiselectFilter = (value: AppliedFilterValue | undefined): value is MultiselectFilter => Boolean(value)
  && typeof value === 'object'
  && 'values' in value
  && Array.isArray(value.values);

export const isRangeFilter = (value: AppliedFilterValue | undefined): value is RangeFilter => Boolean(value)
  && typeof value === 'object'
  && 'min' in value
  && 'max' in value;

export const isBooleanFilter = (value: AppliedFilterValue | undefined): value is BooleanFilter => Boolean(value)
  && typeof value === 'object'
  && 'value' in value
  && !('values' in value)
  && !('min' in value);

export const createEmptyFilter = (field: FilterField): AppliedFilterValue => {
  if (field.type === 'range') {
    return { min: null, max: null, mode: 'include' };
  }
  if (field.type === 'multiselect') {
    return { values: [], mode: 'include' };
  }
  return { value: null, mode: 'include' };
};

export const createEmptyFilters = (fields: FilterField[]): AppliedFilters => fields.reduce<AppliedFilters>((acc, field) => {
  acc[field.id] = createEmptyFilter(field);
  return acc;
}, {});

export const createDefaultFilters = (fields: FilterField[]): AppliedFilters => {
  const filters = createEmptyFilters(fields);
  if (fields.some((field) => field.id === 'city')) {
    filters.city = { values: [...DEFAULT_CITIES], mode: 'include' };
  }
  return filters;
};

export const isFilterActive = (field: FilterField, value: AppliedFilterValue | undefined): boolean => {
  if (field.type === 'range' && isRangeFilter(value)) {
    return value.min !== null || value.max !== null;
  }
  if (field.type === 'multiselect' && isMultiselectFilter(value)) {
    return value.values.length > 0;
  }
  return isBooleanFilter(value) && value.value !== null;
};
