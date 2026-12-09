import { useMemo, useState } from 'react';
import { Landmark } from 'lucide-react';
import { AGRI_SCHEMES_CATALOG, filterEligibleSchemes } from '../../data/agriSchemesCatalog';
import { schemesAdvisoryApi } from '../../api/schemesAdvisory';
import { ErrorAlert, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import DataTable from '../../components/common/DataTable';
import { formatInr } from '../../utils/formatters';

export default function SchemesEligibilityPage() {
  const [landHa, setLandHa] = useState(1.8);
  const [isFpoMember, setIsFpoMember] = useState(true);
  const [category, setCategory] = useState('');
  const [serverItems, setServerItems] = useState(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const localMatched = useMemo(
    () => filterEligibleSchemes({ landHa, isFpoMember, category }),
    [landHa, isFpoMember, category],
  );

  const categories = useMemo(
    () => Array.from(new Set(AGRI_SCHEMES_CATALOG.map((item) => item.category))).sort(),
    [],
  );

  const runServerMatch = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const res = await schemesAdvisoryApi.matchEligibility({
        land_area_ha: Number(landHa),
        is_fpo_member: isFpoMember,
        category: category || null,
      });
      setServerItems(res.data?.data?.items || []);
      setNotice(`Evaluated ${res.data?.data?.matched_count || 0} eligible schemes via backend rules engine.`);
    } catch (err) {
      setError(err?.response?.data?.message || 'Backend match fallback to local rule catalog.');
    }
  };

  const displayRows = serverItems
    ? serverItems.map((row) => ({
        schemeCode: row.scheme_code,
        name: row.name,
        category: row.category,
        subsidyPct: row.effective_subsidy_pct ?? row.subsidy_pct,
        maxGrantInr: row.max_grant_inr,
        requiredDocuments: row.required_documents || [],
        summary: row.summary,
      }))
    : localMatched;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <span className="eyebrow">Public Policy & Capital Subsidy Desk</span>
          <h1>Agricultural Schemes & Eligibility Engine</h1>
          <p>Screen Central, State, NABARD & FPO grants (PM-KUSUM, PMFBY, SMAM, MIDH, AIF, e-NWR) by holding size.</p>
        </div>
        <Landmark size={28} />
      </div>

      {error && <ErrorAlert message={error} />}
      {notice && <SuccessAlert message={notice} />}

      <div className="stats-grid">
        <StatCard label="Total Schemes Indexed" value={AGRI_SCHEMES_CATALOG.length} />
        <StatCard label="Eligible Programs" value={displayRows.length} />
        <StatCard
          label="Cumulative Ceiling"
          value={formatInr(displayRows.reduce((acc, r) => acc + Number(r.maxGrantInr || 0), 0))}
        />
      </div>

      <form className="panel form-grid" onSubmit={runServerMatch}>
        <label className="field">
          <span>Land Holding (Hectares)</span>
          <input type="number" step="0.1" value={landHa} onChange={(e) => setLandHa(e.target.value)} />
        </label>
        <label className="field">
          <span>Scheme Category</span>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c.replace('_', ' ')}</option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>FPO / Cooperative Membership</span>
          <select value={String(isFpoMember)} onChange={(e) => setIsFpoMember(e.target.value === 'true')}>
            <option value="true">Member of Registered FPO / FPC</option>
            <option value="false">Individual Farmer Only</option>
          </select>
        </label>
        <div className="field" style={{ justifyContent: 'flex-end' }}>
          <button type="submit" className="btn btn-primary">Evaluate Eligibility via API</button>
        </div>
      </form>

      <DataTable
        title="Eligible Subsidy & Credit Programs"
        rows={displayRows}
        columns={[
          { key: 'schemeCode', header: 'Code' },
          { key: 'name', header: 'Scheme Name' },
          { key: 'category', header: 'Category', render: (r) => <StatusBadge value={r.category} /> },
          { key: 'subsidyPct', header: 'Subsidy %', render: (r) => `${r.subsidyPct}%` },
          { key: 'maxGrantInr', header: 'Ceiling / Norm', render: (r) => formatInr(r.maxGrantInr) },
          { key: 'requiredDocuments', header: 'Required Docs', render: (r) => (r.requiredDocuments || []).join(', ') },
        ]}
      />
    </div>
  );
}
