import { orderBy } from 'lodash';
import { isBooleanFilter, isFilterActive, isMultiselectFilter, isRangeFilter } from '@/utils/filters';
import type {
  AppliedFilterValue,
  FilterField,
  Lawyer,
  LawyerPrimitive,
  WorkerRequest,
  WorkerResponse,
} from '@/types/lawyer';

const SEARCH_KEYS = [
  'fullName',
  'phone',
  'email',
  'sourcePlatform',
  'achievements',
  'city',
  'region',
  'notes',
  'specialization',
];

const toSearchText = (value: LawyerPrimitive): string => {
  if (Array.isArray(value)) {
    return value.join(' ');
  }
  if (value === null || value === undefined) {
    return '';
  }
  return String(value);
};

const matchesSearch = (lawyer: Lawyer, search: string): boolean => {
  if (!search) {
    return true;
  }
  const needle = search.toLocaleLowerCase('ru-RU');
  const fromKnown = SEARCH_KEYS.some((key) => toSearchText(lawyer[key]).toLocaleLowerCase('ru-RU').includes(needle));
  if (fromKnown) {
    return true;
  }
  return Object.values(lawyer).some((value) => toSearchText(value).toLocaleLowerCase('ru-RU').includes(needle));
};

const matchesRange = (value: LawyerPrimitive, min: number | null, max: number | null): boolean => {
  if (typeof value !== 'number') {
    return min === null && max === null;
  }
  if (min !== null && value < min) {
    return false;
  }
  if (max !== null && value > max) {
    return false;
  }
  return true;
};

const matchesMultiselect = (value: LawyerPrimitive, selected: string[]): boolean => {
  if (!selected.length) {
    return true;
  }
  if (Array.isArray(value)) {
    return selected.some((item) => value.includes(item));
  }
  return typeof value === 'string' && selected.includes(value);
};

const applyMode = (matched: boolean, mode: 'include' | 'exclude'): boolean => (mode === 'exclude' ? !matched : matched);

const matchesFilter = (lawyer: Lawyer, field: FilterField, value: AppliedFilterValue | undefined): boolean => {
  if (!isFilterActive(field, value) || !value) {
    return true;
  }
  const lawyerValue = lawyer[field.id];
  if (field.type === 'range' && isRangeFilter(value)) {
    return applyMode(matchesRange(lawyerValue, value.min, value.max), value.mode);
  }
  if (field.type === 'multiselect' && isMultiselectFilter(value)) {
    return applyMode(matchesMultiselect(lawyerValue, value.values), value.mode);
  }
  if (field.type === 'boolean' && isBooleanFilter(value) && typeof value.value === 'boolean') {
    return applyMode(lawyerValue === value.value, value.mode);
  }
  return true;
};

const scoreSearch = (lawyer: Lawyer, search: string): number => {
  const needle = search.toLocaleLowerCase('ru-RU');
  if (!needle) {
    return 0;
  }
  const name = lawyer.fullName.toLocaleLowerCase('ru-RU');
  const specialization = lawyer.specialization.join(' ').toLocaleLowerCase('ru-RU');
  let score = 10;
  if (name === needle) {
    score = 100;
  } else if (name.startsWith(needle)) {
    score = 90;
  } else if (name.includes(needle)) {
    score = 80;
  } else if (
    lawyer.city.toLocaleLowerCase('ru-RU').includes(needle)
    || lawyer.region.toLocaleLowerCase('ru-RU').includes(needle)
  ) {
    score = 55;
  } else if (specialization.includes(needle)) {
    score = 50;
  } else if (
    lawyer.achievements.toLocaleLowerCase('ru-RU').includes(needle)
    || lawyer.notes.toLocaleLowerCase('ru-RU').includes(needle)
  ) {
    score = 35;
  } else if (lawyer.sourcePlatform.toLocaleLowerCase('ru-RU').includes(needle)) {
    score = 25;
  }
  return score + Math.round(lawyer.rating);
};

const sortValue = (lawyer: Lawyer, key: string): string | number => {
  const value = lawyer[key];
  if (typeof value === 'number') {
    return value;
  }
  if (typeof value === 'boolean') {
    return value ? 1 : 0;
  }
  if (Array.isArray(value)) {
    return value.join(', ').toLocaleLowerCase('ru-RU');
  }
  if (value === null || value === undefined) {
    return '';
  }
  return String(value).toLocaleLowerCase('ru-RU');
};

const applyQuery = (payload: WorkerRequest): WorkerResponse => {
  const search = payload.search.trim();
  const filtered = payload.lawyers.filter((lawyer) => {
    if (!matchesSearch(lawyer, search)) {
      return false;
    }
    return payload.filterFields.every((field) => matchesFilter(lawyer, field, payload.filters[field.id]));
  });
  const ranked = [...filtered].sort((left, right) => scoreSearch(right, search) - scoreSearch(left, search));
  const topScore = ranked[0] ? scoreSearch(ranked[0], search) : 0;
  const bestIds = search
    ? ranked
      .filter((lawyer) => scoreSearch(lawyer, search) >= topScore - 8)
      .slice(0, 5)
      .map((lawyer) => lawyer.id)
    : [];
  const items = payload.preferRelevance
    ? orderBy(filtered, [(lawyer) => scoreSearch(lawyer, search), (lawyer) => lawyer.rating], ['desc', 'desc'])
    : orderBy(filtered, [(lawyer) => sortValue(lawyer, payload.sortKey)], [payload.sortOrder]);
  return { items, bestIds };
};

self.onmessage = (event: MessageEvent<WorkerRequest>) => {
  self.postMessage(applyQuery(event.data));
};
