import { useState } from 'react';

/**
 * Split a list into pages. Changing `resetKey` returns to the first page, for
 * example when a filter changes what the list contains.
 */
export function usePagination<Item>(items: Item[], pageSize: number, resetKey = '') {
  const [selected, setSelected] = useState({ page: 1, resetKey });

  const pageCount = Math.max(1, Math.ceil(items.length / pageSize));
  const page = selected.resetKey === resetKey ? Math.min(selected.page, pageCount) : 1;
  const start = (page - 1) * pageSize;

  return {
    page,
    pageCount,
    pageItems: items.slice(start, start + pageSize),
    firstItem: items.length === 0 ? 0 : start + 1,
    lastItem: Math.min(start + pageSize, items.length),
    totalItems: items.length,
    setPage: (nextPage: number) => setSelected({ page: nextPage, resetKey }),
  };
}

export type PaginationState = Omit<ReturnType<typeof usePagination>, 'pageItems'>;
