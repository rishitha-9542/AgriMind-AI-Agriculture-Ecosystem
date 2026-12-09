import { useCallback, useEffect, useMemo, useState } from 'react';
import { Package, ThermometerSnowflake, Truck } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { packhouseApi } from '../../api/packhouse';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { GaugeMeter, StackedBarChart } from '../../components/charts';

export default function PackhouseOpsPage() {
  const [farms, setFarms] = useState([]);
  const [facilities, setFacilities] = useState([]);
  const [batches, setBatches] = useState([]);
  const [manifests, setManifests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [facForm, setFacForm] = useState({ farm_id: '', name: '', chamber_count: 3, capacity_tonnes: 100 });
  const [batchForm, setBatchForm] = useState({ facility_id: '', commodity: 'tomato', mass_tonnes: 6, pulp_entry_temp_c: 27 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, facRes, bRes, mRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        packhouseApi.listFacilities(),
        packhouseApi.listBatches(),
        packhouseApi.listManifests(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const facRows = facRes.data?.data?.items || [];
      setFarms(farmRows);
      setFacilities(facRows);
      setBatches(bRes.data?.data?.items || []);
      setManifests(mRes.data?.data?.items || []);
      if (farmRows.length && !facForm.farm_id) setFacForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (facRows.length && !batchForm.facility_id) setBatchForm((p) => ({ ...p, facility_id: String(facRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [batchForm.facility_id, facForm.farm_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateFacility = async (e) => {
    e.preventDefault();
    try {
      await packhouseApi.createFacility({
        ...facForm,
        farm_id: Number(facForm.farm_id),
        chamber_count: Number(facForm.chamber_count),
        capacity_tonnes: Number(facForm.capacity_tonnes),
      });
      setNotice('Packhouse facility registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCreateBatch = async (e) => {
    e.preventDefault();
    try {
      await packhouseApi.createBatch({
        ...batchForm,
        facility_id: Number(batchForm.facility_id),
        mass_tonnes: Number(batchForm.mass_tonnes),
        pulp_entry_temp_c: Number(batchForm.pulp_entry_temp_c),
      });
      setNotice('Pre-cooling batch logged with Q10 kinetic projection.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDispatch = async (batchId) => {
    try {
      await packhouseApi.dispatchBatch(batchId, { buyer_destination: 'Regional Cold Distribution Hub' });
      setNotice('FEFO dispatch manifest generated.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const avgQuality = useMemo(() => {
    if (!batches.length) return 100;
    return batches.reduce((a, b) => a + b.quality_score_pct, 0) / batches.length;
  }, [batches]);

  if (loading) return <LoadingState message="Loading packhouse cold-chain operations..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Packhouse &amp; Pre-Cooling Cold Chain</h1>
          <p className="muted">Field-heat removal, Q10 kinetic shelf-life monitoring &amp; FEFO reefer dispatch.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="Packhouses" value={facilities.length} icon={Package} />
        <StatCard title="Active Cooling Batches" value={batches.filter((b) => b.status !== 'dispatched').length} icon={ThermometerSnowflake} />
        <StatCard title="FEFO Manifests" value={manifests.length} icon={Truck} />
        <StatCard title="Urgent FEFO Lots" value={batches.filter((b) => b.dispatch_priority === 'urgent_fefo').length} />
      </div>

      <div className="grid-2">
        <GaugeMeter title="Average Batch Quality Index" value={avgQuality} subtitle="Q10 kinetic retention %" />
        <StackedBarChart
          title="Remaining Shelf Life by Batch (Days)"
          items={batches.slice(0, 6).map((b) => ({
            label: b.batch_code,
            days: b.remaining_shelf_days,
          }))}
          keys={[{ key: 'days', label: 'Remaining Days' }]}
        />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateFacility}>
          <h3>Register Cold Packhouse</h3>
          <label>Farm
            <select value={facForm.farm_id} onChange={(e) => setFacForm({ ...facForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Name <input value={facForm.name} onChange={(e) => setFacForm({ ...facForm, name: e.target.value })} required /></label>
          <label>Capacity (Tonnes) <input type="number" value={facForm.capacity_tonnes} onChange={(e) => setFacForm({ ...facForm, capacity_tonnes: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Add Facility</button>
        </form>

        <form className="card form-grid" onSubmit={handleCreateBatch}>
          <h3>Start Pre-Cooling Batch</h3>
          <label>Packhouse
            <select value={batchForm.facility_id} onChange={(e) => setBatchForm({ ...batchForm, facility_id: e.target.value })}>
              {facilities.map((f) => <option key={f.id} value={f.id}>{f.name} ({f.facility_code})</option>)}
            </select>
          </label>
          <label>Commodity
            <select value={batchForm.commodity} onChange={(e) => setBatchForm({ ...batchForm, commodity: e.target.value })}>
              <option value="tomato">Tomato</option>
              <option value="mango">Mango</option>
              <option value="potato">Potato</option>
              <option value="onion">Onion</option>
              <option value="banana">Banana</option>
              <option value="grape">Grape</option>
            </select>
          </label>
          <label>Mass (Tonnes) <input type="number" step="0.5" value={batchForm.mass_tonnes} onChange={(e) => setBatchForm({ ...batchForm, mass_tonnes: e.target.value })} required /></label>
          <label>Pulp Entry Temp (°C) <input type="number" step="0.5" value={batchForm.pulp_entry_temp_c} onChange={(e) => setBatchForm({ ...batchForm, pulp_entry_temp_c: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Log Pre-Cooling Batch</button>
        </form>
      </div>

      <div className="card">
        <h3>FEFO Pre-Cooling Queue</h3>
        <DataTable
          rows={batches}
          exportFilename="packhouse-batches.csv"
          columns={[
            { key: 'batch_code', label: 'Batch' },
            { key: 'commodity', label: 'Commodity' },
            { key: 'mass_tonnes', label: 'Mass (t)' },
            { key: 'remaining_shelf_days', label: 'Shelf Days' },
            { key: 'quality_score_pct', label: 'Quality %' },
            { key: 'dispatch_priority', label: 'Priority', render: (r) => <StatusBadge status={r.dispatch_priority} /> },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            {
              key: 'act',
              label: 'FEFO Dispatch',
              sortable: false,
              render: (r) =>
                r.status !== 'dispatched' ? (
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleDispatch(r.id)}>
                    Dispatch
                  </button>
                ) : null,
            },
          ]}
        />
      </div>
    </div>
  );
}
