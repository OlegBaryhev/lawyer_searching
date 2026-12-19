import { isBooleanFilter, isFilterMode, isMultiselectFilter, isRangeFilter } from '@/utils/filters';
import type { AppliedFilters, FilterField, FilterMode, SortOrder } from '@/types/lawyer';

const parseNumber = (value: string | null): number | null => {
  if (value === null || value === '') {
    return null;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
};

const parseBoolean = (value: string | null): boolean | null => {
  if (value === 'true' || value === '1') {
    return true;
  }
  if (value === 'false' || value === '0') {
    return false;
  }
  return null;
};

const parseMode = (params: URLSearchParams, fieldId: string): FilterMode => {
  const mode = params.get(`${fieldId}Mode`);
  return isFilterMode(mode) ? mode : 'include';
};

export const readSearchParams = (): URLSearchParams => new URLSearchParams(window.location.search);

export const writeSearchParams = (params: URLSearchParams): void => {
  const query = params.toString();
  const next = query ? `${window.location.pathname}?${query}` : window.location.pathname;
  window.history.replaceState(null, '', next);
};

export const filtersFromParams = (fields: FilterField[], params: URLSearchParams): AppliedFilters => fields.reduce<AppliedFilters>((acc, field) => {
  const mode = parseMode(params, field.id);
  if (field.type === 'range') {
    acc[field.id] = {
      min: parseNumber(params.get(`${field.id}Min`)),
      max: parseNumber(params.get(`${field.id}Max`)),
      mode,
    };
    return acc;
  }
  if (field.type === 'multiselect') {
    acc[field.id] = {
      values: params.getAll(field.id).filter(Boolean),
      mode,
    };
    return acc;
  }
  acc[field.id] = {
    value: parseBoolean(params.get(field.id)),
    mode,
  };
  return acc;
}, {});

export const paramsFromState = (
  search: string,
  filters: AppliedFilters,
  fields: FilterField[],
  sortKey: string,
  sortOrder: SortOrder,
  bestOnly: boolean,
  neuralWeight: number,
): URLSearchParams => {
  const params = new URLSearchParams();
  if (search.trim()) {
    params.set('search', search.trim());
  }
  if (sortKey) {
    params.set('sort', sortKey);
  }
  params.set('order', sortOrder);
  if (bestOnly) {
    params.set('best', '1');
  }
  if (neuralWeight > 0) {
    params.set('neural', String(neuralWeight));
  }
  fields.forEach((field) => {
    const value = filters[field.id];
    if (field.type === 'range' && isRangeFilter(value)) {
      if (value.min !== null) {
        params.set(`${field.id}Min`, String(value.min));
      }
      if (value.max !== null) {
        params.set(`${field.id}Max`, String(value.max));
      }
      if (value.mode === 'exclude' && (value.min !== null || value.max !== null)) {
        params.set(`${field.id}Mode`, 'exclude');
      }
      return;
    }
    if (field.type === 'multiselect' && isMultiselectFilter(value)) {
      value.values.forEach((item) => {
        if (item) {
          params.append(field.id, item);
        }
      });
      if (value.mode === 'exclude' && value.values.length) {
        params.set(`${field.id}Mode`, 'exclude');
      }
      return;
    }
    if (isBooleanFilter(value) && typeof value.value === 'boolean') {
      params.set(field.id, String(value.value));
      if (value.mode === 'exclude') {
        params.set(`${field.id}Mode`, 'exclude');
      }
    }
  });
  if (![...params.keys()].some((key) => !['sort', 'order', 'best', 'neural'].includes(key))) {
    params.set('cityMode', 'include');
  }
  return params;
};

export const hasFilterParams = (params: URLSearchParams): boolean => [...params.keys()].some((key) => (
  !['sort', 'order', 'search', 'best', 'neural', 'cityMode'].includes(key)
  && !key.endsWith('Mode')
));

export const sortFromParams = (params: URLSearchParams): { sortKey: string; sortOrder: SortOrder } => ({
  sortKey: params.get('sort') || 'fullName',
  sortOrder: params.get('order') === 'asc' ? 'asc' : 'desc',
});
