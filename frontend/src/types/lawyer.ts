export type SortOrder = 'asc' | 'desc';

export type ColumnKind = 'text' | 'number' | 'money' | 'rating' | 'boolean' | 'list' | 'link';

export type FilterType = 'multiselect' | 'range' | 'boolean';

export type FilterMode = 'include' | 'exclude';

export type LawyerPrimitive = string | number | boolean | string[] | null | undefined;

export interface Lawyer {
  id: string;
  fullName: string;
  phone: string;
  email: string;
  sourceUrl: string;
  sourcePlatform: string;
  casePrice: number | null;
  consultationPrice: number | null;
  specialization: string[];
  achievements: string;
  rating: number | null;
  reviewsCount: number | null;
  city: string;
  region: string;
  remoteAvailable: boolean | null;
  notes: string;
  experienceYears: number | null;
  courtCases: number | null;
  [key: string]: LawyerPrimitive;
}

export interface FilterOption {
  value: string;
  label: string;
}

export interface FilterField {
  id: string;
  label: string;
  type: FilterType;
  section: string;
  options?: FilterOption[] | null;
  min?: number | null;
  max?: number | null;
  unit?: string | null;
}

export interface FilterSection {
  name: string;
  fields: FilterField[];
}

export interface ColumnField {
  key: string;
  label: string;
  sortable: boolean;
  kind: ColumnKind;
}

export interface FiltersResponse {
  filters: FilterField[];
  columns: ColumnField[];
}

export interface LawyersResponse {
  items: Lawyer[];
  total: number;
}

export type RangeValue = [number | null, number | null];

export interface MultiselectFilter {
  values: string[];
  mode: FilterMode;
}

export interface RangeFilter {
  min: number | null;
  max: number | null;
  mode: FilterMode;
}

export interface BooleanFilter {
  value: boolean | null;
  mode: FilterMode;
}

export type AppliedFilterValue = MultiselectFilter | RangeFilter | BooleanFilter;

export type AppliedFilters = Record<string, AppliedFilterValue>;

export interface BestWeights {
  rating: number;
  reviewsCount: number;
  experienceYears: number;
  courtCases: number;
  casePrice: number;
  consultationPrice: number;
  remoteAvailable: number;
}

export interface AiLawyerInput {
  id: string;
  fullName: string;
  rating: number | null;
  reviewsCount: number | null;
  experienceYears: number | null;
  courtCases: number | null;
  casePrice: number | null;
  consultationPrice: number | null;
  specialization: string[];
  achievements: string;
  city: string;
  remoteAvailable: boolean | null;
  notes: string;
}

export interface AiScore {
  id: string;
  score: number;
  reason: string;
}

export interface AiOpinionResponse {
  scores: AiScore[];
  model: string;
}

export interface WorkerRequest {
  lawyers: Lawyer[];
  search: string;
  sortKey: string;
  sortOrder: SortOrder;
  filters: AppliedFilters;
  filterFields: FilterField[];
  preferRelevance: boolean;
  bestOnly: boolean;
  weights: BestWeights;
  neuralWeight: number;
  neuralScores: Record<string, number>;
}

export interface WorkerResponse {
  items: Lawyer[];
  bestIds: string[];
  candidateIds: string[];
}
