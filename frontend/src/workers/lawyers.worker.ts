import { orderBy } from 'lodash';
import { DEFAULT_BEST_WEIGHTS } from '@/utils/best';
import { isBooleanFilter, isFilterActive, isMultiselectFilter, isRangeFilter } from '@/utils/filters';
import type {
  AppliedFilterValue,
  BestWeights,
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
  return score + Math.round(lawyer.rating ?? 0);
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

const numericValue = (lawyer: Lawyer, key: keyof BestWeights): number => {
  if (key === 'remoteAvailable') {
    return lawyer.remoteAvailable ? 1 : 0;
  }
  const value = lawyer[key];
  return typeof value === 'number' ? value : 0;
};

const normalize = (value: number, min: number, max: number, invert: boolean): number => {
  if (max === min) {
    return 0.5;
  }
  const ratio = (value - min) / (max - min);
  return invert ? 1 - ratio : ratio;
};

const localScore = (
  lawyer: Lawyer,
  lawyers: Lawyer[],
  weights: BestWeights,
  search: string,
): number => {
  const keys = Object.keys(weights) as Array<keyof BestWeights>;
  const invertKeys = new Set<keyof BestWeights>(['casePrice', 'consultationPrice']);
  let weighted = 0;
  let totalWeight = 0;
  keys.forEach((key) => {
    const weight = weights[key];
    if (weight <= 0) {
      return;
    }
    const values = lawyers.map((item) => numericValue(item, key));
    const min = Math.min(...values);
    const max = Math.max(...values);
    weighted += normalize(numericValue(lawyer, key), min, max, invertKeys.has(key)) * weight;
    totalWeight += weight;
  });
  const quality = totalWeight ? (weighted / totalWeight) * 100 : 0;
  if (!search) {
    return quality;
  }
  return quality * 0.55 + scoreSearch(lawyer, search) * 0.45;
};

const combinedScore = (
  lawyer: Lawyer,
  lawyers: Lawyer[],
  weights: BestWeights,
  search: string,
  neuralWeight: number,
  neuralScores: Record<string, number>,
): number => {
  const local = localScore(lawyer, lawyers, weights, search);
  const neural = neuralScores[lawyer.id];
  if (neuralWeight <= 0 || neural === undefined) {
    return local;
  }
  const mix = Math.min(1, Math.max(0, neuralWeight / 100));
  return local * (1 - mix) + neural * mix;
};

const applyQuery = (payload: WorkerRequest): WorkerResponse => {
  const search = payload.search.trim();
  const weights = payload.weights ?? DEFAULT_BEST_WEIGHTS;
  const neuralWeight = payload.neuralWeight ?? 0;
  const neuralScores = payload.neuralScores ?? {};
  const filtered = payload.lawyers.filter((lawyer) => {
    if (!matchesSearch(lawyer, search)) {
      return false;
    }
    return payload.filterFields.every((field) => matchesFilter(lawyer, field, payload.filters[field.id]));
  });
  const ranked = orderBy(
    filtered,
    [(lawyer) => combinedScore(lawyer, filtered, weights, search, neuralWeight, neuralScores)],
    ['desc'],
  );
  const hasRating = payload.lawyers.some((lawyer) => typeof lawyer.rating === 'number');
  const bestIds = hasRating ? ranked.slice(0, 3).map((lawyer) => lawyer.id) : [];
  const candidateIds = ranked.slice(0, 12).map((lawyer) => lawyer.id);
  const items = payload.bestOnly
    ? ranked.slice(0, 3)
    : payload.preferRelevance
      ? orderBy(filtered, [(lawyer) => scoreSearch(lawyer, search), (lawyer) => lawyer.rating], ['desc', 'desc'])
      : orderBy(filtered, [(lawyer) => sortValue(lawyer, payload.sortKey)], [payload.sortOrder]);
  return { items, bestIds, candidateIds };
};

self.onmessage = (event: MessageEvent<WorkerRequest>) => {
  self.postMessage(applyQuery(event.data));
};
