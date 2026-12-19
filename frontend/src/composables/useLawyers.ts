import { cloneDeep, debounce } from 'lodash';
import { getFilters, getLawyers } from '@/api/lawyers';
import { createDefaultFilters, createEmptyFilters } from '@/utils/filters';
import {
  filtersFromParams,
  hasUrlState,
  paramsFromState,
  readSearchParams,
  sortFromParams,
  writeSearchParams,
} from '@/utils/url';
import type {
  AppliedFilters,
  ColumnField,
  FilterField,
  Lawyer,
  SortOrder,
  WorkerRequest,
  WorkerResponse,
} from '@/types/lawyer';

export const useLawyers = () => {
  const lawyers = shallowRef<Lawyer[]>([]);
  const visibleLawyers = shallowRef<Lawyer[]>([]);
  const filterFields = ref<FilterField[]>([]);
  const columns = ref<ColumnField[]>([]);
  const appliedFilters = ref<AppliedFilters>({});
  const search = ref('');
  const sortKey = ref('rating');
  const sortOrder = ref<SortOrder>('desc');
  const sortTouched = ref(false);
  const bestIds = ref<string[]>([]);
  const loading = ref(false);
  const processing = ref(false);
  const urlReady = ref(false);
  const error = ref('');
  const selectedIds = ref<string[]>([]);
  const detailedLawyer = ref<Lawyer | null>(null);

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
      preferRelevance: Boolean(search.value.trim()),
    };
    worker.postMessage(cloneDeep(payload));
  };

  const runWorkerDebounced = debounce(runWorker, 120);

  worker.onmessage = (event: MessageEvent<WorkerResponse>) => {
    visibleLawyers.value = event.data.items;
    bestIds.value = event.data.bestIds;
    processing.value = false;
  };

  worker.onerror = () => {
    processing.value = false;
    error.value = 'Не удалось обработать список адвокатов';
  };

  const load = async (): Promise<void> => {
    loading.value = true;
    error.value = '';
    try {
      const [lawyersResponse, filtersResponse] = await Promise.all([getLawyers(), getFilters()]);
      lawyers.value = lawyersResponse.items;
      filterFields.value = filtersResponse.filters;
      columns.value = filtersResponse.columns;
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

  const applyUrlState = (): void => {
    const params = readSearchParams();
    const sorting = sortFromParams(params);
    search.value = params.get('search') ?? '';
    sortKey.value = sorting.sortKey;
    sortOrder.value = sorting.sortOrder;
    sortTouched.value = !params.get('search') && Boolean(params.get('sort') || params.get('order'));
    if (!hasUrlState(params)) {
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
      sortKey.value = 'rating';
      sortOrder.value = 'desc';
    }
  });

  watch([search, appliedFilters, sortKey, sortOrder, sortTouched], () => {
    runWorkerDebounced();
  }, { deep: true });

  watch([search, appliedFilters, sortKey, sortOrder], () => {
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
