import type {
  AiLawyerInput,
  AiOpinionResponse,
  BestWeights,
  FiltersResponse,
  LawyersResponse,
} from '@/types/lawyer';

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(path, init);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
};

export const getLawyers = (search = ''): Promise<LawyersResponse> => {
  const query = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : '';
  return request<LawyersResponse>(`/api/lawyers${query}`);
};

export const getFilters = (): Promise<FiltersResponse> => request<FiltersResponse>('/api/filters');

export const getAiOpinion = (
  lawyers: AiLawyerInput[],
  weights: BestWeights,
  search: string,
): Promise<AiOpinionResponse> => request<AiOpinionResponse>('/api/ai/opinion', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ lawyers, weights, search }),
});
