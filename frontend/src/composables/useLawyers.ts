import { cloneDeep, debounce } from 'lodash';
import { getAiOpinion, getFilters, getLawyers } from '@/api/lawyers';
import { DEFAULT_BEST_WEIGHTS } from '@/utils/best';
import { createDefaultFilters, createEmptyFilters } from '@/utils/filters';
import {
  filtersFromParams,
  hasFilterParams,
  paramsFromState,
  readSearchParams,
  sortFromParams,
  writeSearchParams,
} from '@/utils/url';
import type {
  AiLawyerInput,
  AppliedFilters,
  BestWeights,
  ColumnField,
  FilterField,
  Lawyer,
  SortOrder,
  WorkerRequest,
  WorkerResponse,
} from '@/types/lawyer';

const toAiLawyer = (lawyer: Lawyer): AiLawyerInput => ({
  id: lawyer.id,
  fullName: lawyer.fullName,
  rating: lawyer.rating,
  reviewsCount: lawyer.reviewsCount,
  experienceYears: lawyer.experienceYears,
  courtCases: lawyer.courtCases,
  casePrice: lawyer.casePrice,
  consultationPrice: lawyer.consultationPrice,
  specialization: lawyer.specialization,
  achievements: lawyer.achievements,
  city: lawyer.city,
  remoteAvailable: lawyer.remoteAvailable,
  notes: lawyer.notes,
});

export const useLawyers = () => {
  const lawyers = shallowRef<Lawyer[]>([]);
  const visibleLawyers = shallowRef<Lawyer[]>([]);
  const filterFields = ref<FilterField[]>([]);
  const columns = ref<ColumnField[]>([]);
  const appliedFilters = ref<AppliedFilters>({});
  const search = ref('');
  const sortKey = ref('fullName');
  const sortOrder = ref<SortOrder>('asc');
  const sortTouched = ref(false);
  const bestIds = ref<string[]>([]);
  const candidateIds = ref<string[]>([]);
  const bestOnly = ref(false);
  const neuralWeight = ref(0);
  const neuralScores = ref<Record<string, number>>({});
  const neuralStatus = ref('');
  const weights = ref<BestWeights>({ ...DEFAULT_BEST_WEIGHTS });
  const loading = ref(false);
  const processing = ref(false);
  const urlReady = ref(false);
  const error = ref('');
  const selectedIds = ref<string[]>([]);
  const detailedLawyer = ref<Lawyer | null>(null);
  let neuralKey = '';

  const worker = new Worker(new URL('../workers/lawyers.worker.ts', import.meta.url), { type: 'module' });

  const runWorker = (): void => {
    processing.value = true;
    const payload: WorkerRequest = {
      lawyers: lawyers.value,
      search: search.value,
      sortKey: sortKey.value,
      sortOrder: sortOrder.value,
      filters: appliedFilters.value,
      filterFields: filterFields.value,
      preferRelevance: Boolean(search.value.trim()) && !bestOnly.value,
      bestOnly: bestOnly.value,
      weights: weights.value,
      neuralWeight: neuralWeight.value,
      neuralScores: neuralScores.value,
    };
    worker.postMessage(cloneDeep(payload));
  };

  const runWorkerDebounced = debounce(runWorker, 120);

  const requestNeuralOpinion = async (): Promise<void> => {
    if (neuralWeight.value <= 0 || !candidateIds.value.length) {
      neuralScores.value = {};
      neuralStatus.value = '';
      neuralKey = '';
      return;
    }
    const nextKey = [
      candidateIds.value.join(','),
      search.value.trim(),
      JSON.stringify(weights.value),
    ].join('|');
    if (nextKey === neuralKey && Object.keys(neuralScores.value).length) {
      return;
    }
    neuralStatus.value = 'Нейросеть оценивает кандидатов...';
    try {
      const selected = lawyers.value.filter((lawyer) => candidateIds.value.includes(lawyer.id)).map(toAiLawyer);
      const response = await getAiOpinion(selected, weights.value, search.value.trim());
      neuralScores.value = response.scores.reduce<Record<string, number>>((acc, item) => {
        acc[item.id] = item.score;
        return acc;
      }, {});
      neuralKey = nextKey;
      neuralStatus.value = '';
      runWorker();
    } catch {
      neuralStatus.value = 'Мнение нейросети временно недоступно';
    }
  };

  const requestNeuralOpinionDebounced = debounce(() => {
    requestNeuralOpinion();
  }, 600);

  worker.onmessage = (event: MessageEvent<WorkerResponse>) => {
    visibleLawyers.value = event.data.items;
    bestIds.value = event.data.bestIds;
    candidateIds.value = event.data.candidateIds;
    processing.value = false;
    if (neuralWeight.value > 0) {
      requestNeuralOpinionDebounced();
    }
  };

  worker.onerror = () => {
    processing.value = false;
    error.value = 'Не удалось обработать список адвокатов';
  };

  const loadCatalog = async (query: string): Promise<void> => {
    const lawyersResponse = await getLawyers(query);
    lawyers.value = lawyersResponse.items;
    if (!filterFields.value.length) {
      const filtersResponse = await getFilters();
      filterFields.value = filtersResponse.filters;
      columns.value = filtersResponse.columns;
    }
  };

  const load = async (): Promise<void> => {
    loading.value = true;
    error.value = '';
    try {
      const params = readSearchParams();
      search.value = params.get('search') ?? '';
      await loadCatalog(search.value);
      applyUrlState();
      urlReady.value = true;
      syncUrl();
      runWorker();
    } catch {
      error.value = 'Не удалось загрузить данные. Проверьте, что backend запущен.';
    } finally {
      loading.value = false;
    }
  };

  const reloadSearch = debounce(async () => {
    if (!urlReady.value) {
      return;
    }
    loading.value = true;
    error.value = '';
    try {
      await loadCatalog(search.value);
      runWorker();
    } catch {
      error.value = 'Не удалось загрузить данные. Проверьте, что backend запущен.';
    } finally {
      loading.value = false;
    }
  }, 350);

  const applyUrlState = (): void => {
    const params = readSearchParams();
    const sorting = sortFromParams(params);
    search.value = params.get('search') ?? '';
    sortKey.value = sorting.sortKey;
    sortOrder.value = sorting.sortOrder;
    sortTouched.value = Boolean(params.get('sort') || params.get('order'));
    bestOnly.value = params.get('best') === '1';
    neuralWeight.value = Math.min(100, Math.max(0, Number(params.get('neural') ?? 0) || 0));
    if (!hasFilterParams(params) && params.get('cityMode') !== 'include') {
      appliedFilters.value = createDefaultFilters(filterFields.value);
      return;
    }
    appliedFilters.value = {
      ...createEmptyFilters(filterFields.value),
      ...filtersFromParams(filterFields.value, params),
    };
  };

  const syncUrl = (): void => {
    if (!urlReady.value) {
      return;
    }
    writeSearchParams(paramsFromState(
      search.value,
      appliedFilters.value,
      filterFields.value,
      sortKey.value,
      sortOrder.value,
      bestOnly.value,
      neuralWeight.value,
    ));
  };

  const resetFilters = (): void => {
    appliedFilters.value = createEmptyFilters(filterFields.value);
  };

  const setSort = (key: string, order: SortOrder): void => {
    sortTouched.value = true;
    sortKey.value = key;
    sortOrder.value = order;
  };

  const toggleSort = (key: string): void => {
    sortTouched.value = true;
    if (sortKey.value === key) {
      sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc';
      return;
    }
    sortKey.value = key;
    sortOrder.value = 'asc';
  };

  const toggleSelected = (id: string): void => {
    selectedIds.value = selectedIds.value.includes(id)
      ? selectedIds.value.filter((item) => item !== id)
      : [...selectedIds.value, id].slice(-4);
  };

  const selectedLawyers = computed(() => lawyers.value.filter((lawyer) => selectedIds.value.includes(lawyer.id)));

  watch(search, (value) => {
    if (!value.trim() && !sortTouched.value) {
      sortKey.value = 'fullName';
      sortOrder.value = 'asc';
    }
    reloadSearch();
  });

  watch([search, appliedFilters, sortKey, sortOrder, sortTouched, bestOnly, weights], () => {
    runWorkerDebounced();
  }, { deep: true });

  watch(neuralWeight, (value) => {
    if (value <= 0) {
      neuralScores.value = {};
      neuralStatus.value = '';
      neuralKey = '';
    }
    runWorkerDebounced();
  });

  watch([search, appliedFilters, sortKey, sortOrder, bestOnly, neuralWeight], () => {
    syncUrl();
  }, { deep: true });

  const onPopState = (): void => {
    if (!urlReady.value) {
      return;
    }
    applyUrlState();
  };

  onMounted(() => {
    window.addEventListener('popstate', onPopState);
    load();
  });

  onBeforeUnmount(() => {
    window.removeEventListener('popstate', onPopState);
    runWorkerDebounced.cancel();
    reloadSearch.cancel();
    requestNeuralOpinionDebounced.cancel();
    worker.terminate();
  });

  return {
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
    processing,
    error,
    selectedIds,
    selectedLawyers,
    detailedLawyer,
    resetFilters,
    setSort,
    toggleSort,
    toggleSelected,
    load,
  };
};
