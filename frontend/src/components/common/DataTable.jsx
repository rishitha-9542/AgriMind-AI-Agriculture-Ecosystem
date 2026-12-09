import { useMemo, useState } from 'react';
import { ArrowUpDown, Download, Search } from 'lucide-react';
import { exportRowsToCsv } from '../../utils/formatters';
import { PaginationBar } from './UiComponents';

export default function DataTable({
  columns = [],
  rows = [],
  rowKey = 'id',
  emptyMessage = 'No matching records found.',
  searchable = true,
  exportFilename = '',
  pagination = null,
  onPageChange = null,
}) {
  const [search, setSearch] = useState('');
  const [sortKey, setSortKey] = useState('');
  const [sortDir, setSortDir] = useState('asc');

  const filteredAndSorted = useMemo(() => {
    const q = search.trim().toLowerCase();
    let list = rows;
    if (q) {
      list = rows.filter((row) =>
        columns.some((col) => {
          const val = typeof col.accessor === 'function' ? col.accessor(row) : row[col.key];
          return String(val ?? '').toLowerCase().includes(q);
        })
      );
    }
    if (!sortKey) return list;
    const col = columns.find((c) => c.key === sortKey);
    if (!col) return list;
    return [...list].sort((a, b) => {
      const av = typeof col.accessor === 'function' ? col.accessor(a) : a[col.key];
      const bv = typeof col.accessor === 'function' ? col.accessor(b) : b[col.key];
      if (av === bv) return 0;
      if (av === null || av === undefined) return 1;
      if (bv === null || bv === undefined) return -1;
      const cmp = typeof av === 'number' && typeof bv === 'number' ? av - bv : String(av).localeCompare(String(bv));
      return sortDir === 'asc' ? cmp : -cmp;
    });
  }, [rows, columns, search, sortKey, sortDir]);

  const toggleSort = (key) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('asc');
    }
  };

  return (
    <div className="datatable-wrap">
      {(searchable || exportFilename) && (
        <div className="datatable-toolbar">
          {searchable && (
            <div className="search-input-wrap">
              <Search size={15} />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter table..."
                aria-label="Filter table"
              />
            </div>
          )}
          {exportFilename && filteredAndSorted.length > 0 && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => exportRowsToCsv(exportFilename, columns, filteredAndSorted)}
            >
              <Download size={14} /> Export CSV
            </button>
          )}
        </div>
      )}

      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              {columns.map((col) => (
                <th key={col.key}>
                  {col.sortable !== false ? (
                    <button type="button" className="sort-header-btn" onClick={() => toggleSort(col.key)}>
                      <span>{col.label}</span>
                      <ArrowUpDown size={13} />
                    </button>
                  ) : (
                    col.label
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filteredAndSorted.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="muted-sm">
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              filteredAndSorted.map((row, idx) => (
                <tr key={row[rowKey] ?? idx}>
                  {columns.map((col) => (
                    <td key={col.key}>
                      {col.render
                        ? col.render(row)
                        : typeof col.accessor === 'function'
                          ? col.accessor(row)
                          : row[col.key] ?? '—'}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {pagination && onPageChange && <PaginationBar pagination={pagination} onPageChange={onPageChange} />}
    </div>
  );
}
