import * as XLSX from 'xlsx';
import { getLawyerValue, toExportValue } from '@/utils/format';
import type { ColumnField, Lawyer } from '@/types/lawyer';

export const exportLawyersToExcel = (lawyers: Lawyer[], columns: ColumnField[]): void => {
  const rows = lawyers.map((lawyer) => columns.reduce<Record<string, string | number>>((acc, column) => {
    acc[column.label] = toExportValue(getLawyerValue(lawyer, column.key), column.kind);
    return acc;
  }, {}));
  const worksheet = XLSX.utils.json_to_sheet(rows);
  const workbook = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(workbook, worksheet, 'Адвокаты');
  XLSX.writeFile(workbook, 'lawyers.xlsx');
};
