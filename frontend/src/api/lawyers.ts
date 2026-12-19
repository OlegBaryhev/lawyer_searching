import type { FiltersResponse, LawyersResponse } from '@/types/lawyer';

const request = async <T>(path: string): Promise<T> => {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
};

export const getLawyers = (): Promise<LawyersResponse> => request<LawyersResponse>('/api/lawyers');

export const getFilters = (): Promise<FiltersResponse> => request<FiltersResponse>('/api/filters');
