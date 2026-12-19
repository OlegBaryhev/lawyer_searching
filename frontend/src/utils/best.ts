import type { BestWeights } from '@/types/lawyer';

export const DEFAULT_BEST_WEIGHTS: BestWeights = {
  rating: 8,
  reviewsCount: 6,
  experienceYears: 7,
  courtCases: 7,
  casePrice: 5,
  consultationPrice: 4,
  remoteAvailable: 3,
};

export const BEST_WEIGHT_FIELDS: Array<{ key: keyof BestWeights; label: string }> = [
  { key: 'rating', label: 'Рейтинг' },
  { key: 'reviewsCount', label: 'Отзывы' },
  { key: 'experienceYears', label: 'Стаж' },
  { key: 'courtCases', label: 'Дела в суде' },
  { key: 'casePrice', label: 'Цена за дело' },
  { key: 'consultationPrice', label: 'Консультация' },
  { key: 'remoteAvailable', label: 'Дистанционно' },
];
