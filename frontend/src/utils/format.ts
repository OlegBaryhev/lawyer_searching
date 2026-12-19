import type { ColumnKind, Lawyer, LawyerPrimitive } from '@/types/lawyer';

export const getLawyerValue = (lawyer: Lawyer, key: string): LawyerPrimitive => lawyer[key];

export const formatMoney = (value: number): string => `${new Intl.NumberFormat('ru-RU').format(value)} ₽`;

export const formatBoolean = (value: boolean): string => (value ? 'Да' : 'Нет');

export const formatList = (value: string[]): string => value.join(', ');

export const formatCell = (value: LawyerPrimitive, kind: ColumnKind): string => {
  if (value === null || value === undefined || value === '') {
    return '—';
  }
  if (kind === 'money' && typeof value === 'number') {
    return formatMoney(value);
  }
  if (kind === 'boolean' && typeof value === 'boolean') {
    return formatBoolean(value);
  }
  if (kind === 'list' && Array.isArray(value)) {
    return formatList(value);
  }
  if (kind === 'rating' && typeof value === 'number') {
    return value.toFixed(1);
  }
  if (Array.isArray(value)) {
    return formatList(value);
  }
  return String(value);
};

export const toExportValue = (value: LawyerPrimitive, kind: ColumnKind): string | number => {
  if (value === null || value === undefined) {
    return '';
  }
  if (kind === 'boolean' && typeof value === 'boolean') {
    return formatBoolean(value);
  }
  if (Array.isArray(value)) {
    return formatList(value);
  }
  if (typeof value === 'boolean') {
    return formatBoolean(value);
  }
  return value;
};
