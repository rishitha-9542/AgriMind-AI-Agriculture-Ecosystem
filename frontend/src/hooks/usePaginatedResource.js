import { useCallback, useEffect, useRef, useState } from 'react';
import { extractErrorMessage } from '../api/client';

export function usePaginatedResource(fetcher, initialParams = {}) {
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [params, setParams] = useState({ page: 1, per_page: 20, ...initialParams });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const requestSeq = useRef(0);

  const load = useCallback(
    async (overrideParams = null) => {
      const seq = ++requestSeq.current;
      const effective = overrideParams ? { ...params, ...overrideParams } : params;
      setLoading(true);
      setError('');
      try {
        const res = await fetcher(effective);
        if (seq !== requestSeq.current) return;
        const payload = res?.data?.data || res?.data || res;
        if (Array.isArray(payload)) {
          setItems(payload);
          setPagination(null);
        } else {
          setItems(payload?.items || []);
          setPagination(payload?.pagination || null);
        }
      } catch (err) {
        if (seq === requestSeq.current) {
          setError(extractErrorMessage(err));
        }
      } finally {
        if (seq === requestSeq.current) {
          setLoading(false);
        }
      }
    },
    [fetcher, params]
  );

  useEffect(() => {
    load();
  }, [load]);

  const updateParams = useCallback((patch) => {
    setParams((prev) => ({ ...prev, ...patch, page: patch.page ?? 1 }));
  }, []);

  const goToPage = useCallback((page) => {
    setParams((prev) => ({ ...prev, page }));
  }, []);

  return {
    items,
    pagination,
    params,
    loading,
    error,
    setError,
    updateParams,
    goToPage,
    reload: load,
  };
}
