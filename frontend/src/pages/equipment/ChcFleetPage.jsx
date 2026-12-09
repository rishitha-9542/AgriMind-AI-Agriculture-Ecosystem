import { useCallback, useEffect, useState } from 'react';
import { Wrench } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { chcFleetApi } from '../../api/chcFleet';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';
import { formatInr } from '../../utils/formatters';

export default function ChcFleetPage() {
  const [farms, setFarms] = useState([]);
  const [centers, setCenters] = useState([]);
  const [dispatches, setDispatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [cForm, setCForm] = useState({ farm_id: '', center_name: '', drone_units: 2, tractor_units: 4 });
  const [dForm, setDForm] = useState({ center_id: '', service_type: 'drone_spray', operator_name: '', acres_serviced: 10 });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fRes, cRes, dRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }),
        chcFleetApi.listCenters(),
        chcFleetApi.listDispatches(),
      ]);
      const farmRows = fRes.data?.data?.items || [];
      const centerRows = cRes.data?.data?.items || [];
      setFarms(farmRows);
      setCenters(centerRows);
      setDispatches(dRes.data?.data?.items || []);
      if (farmRows.length && !cForm.farm_id) setCForm((p) => ({ ...p, farm_id: String(farmRows[0].id) }));
      if (centerRows.length && !dForm.center_id) setDForm((p) => ({ ...p, center_id: String(centerRows[0].id) }));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [cForm.farm_id, dForm.center_id]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateCenter = async (e) => {
    e.preventDefault();
    try {
      await chcFleetApi.createCenter({
        ...cForm,
        farm_id: Number(cForm.farm_id),
        drone_units: Number(cForm.drone_units),
        tractor_units: Number(cForm.tractor_units),
      });
      setCForm((p) => ({ ...p, center_name: '' }));
      setNotice('CHC hub registered.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleCreateDispatch = async (e) => {
    e.preventDefault();
    try {
      await chcFleetApi.createDispatch({
        ...dForm,
        center_id: Number(dForm.center_id),
        acres_serviced: Number(dForm.acres_serviced),
      });
      setDForm((p) => ({ ...p, operator_name: '' }));
      setNotice('CHC job dispatched.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleComplete = async (id) => {
    try {
      await chcFleetApi.completeDispatch(id);
      setNotice('Service completed and expense posted.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading Custom Hiring Center fleet..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Custom Hiring Center &amp; Drone Fleet</h1>
          <p className="muted">Village machinery hubs, drone-as-a-service dispatches &amp; per-acre billing.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />

      <div className="stats-grid">
        <StatCard title="CHC Hubs" value={centers.length} icon={Wrench} />
        <StatCard title="Scheduled Jobs" value={dispatches.filter((d) => d.status === 'scheduled').length} />
        <StatCard title="Completed Jobs" value={dispatches.filter((d) => d.status === 'completed').length} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleCreateCenter}>
          <h3>Register CHC Service Center</h3>
          <label>Farm
            <select value={cForm.farm_id} onChange={(e) => setCForm({ ...cForm, farm_id: e.target.value })}>
              {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
            </select>
          </label>
          <label>Center Name <input value={cForm.center_name} onChange={(e) => setCForm({ ...cForm, center_name: e.target.value })} required /></label>
          <label>Drone Units <input type="number" value={cForm.drone_units} onChange={(e) => setCForm({ ...cForm, drone_units: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Register CHC</button>
        </form>

        <form className="card form-grid" onSubmit={handleCreateDispatch}>
          <h3>Dispatch Operator Job</h3>
          <label>CHC Hub
            <select value={dForm.center_id} onChange={(e) => setDForm({ ...dForm, center_id: e.target.value })}>
              {centers.map((c) => <option key={c.id} value={c.id}>{c.center_name} ({c.hub_code})</option>)}
            </select>
          </label>
          <label>Service Type
            <select value={dForm.service_type} onChange={(e) => setDForm({ ...dForm, service_type: e.target.value })}>
              <option value="drone_spray">Drone Spray</option>
              <option value="combine_harvest">Combine Harvest</option>
              <option value="laser_levelling">Laser Levelling</option>
              <option value="zero_till_sowing">Zero-Till Sowing</option>
            </select>
          </label>
          <label>Operator Name <input value={dForm.operator_name} onChange={(e) => setDForm({ ...dForm, operator_name: e.target.value })} required /></label>
          <label>Acres Serviced <input type="number" step="0.5" value={dForm.acres_serviced} onChange={(e) => setDForm({ ...dForm, acres_serviced: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Create Dispatch</button>
        </form>
      </div>

      <div className="card">
        <h3>Operator Dispatch Ledger</h3>
        <DataTable
          rows={dispatches}
          exportFilename="chc-dispatches.csv"
          columns={[
            { key: 'dispatch_code', label: 'Dispatch' },
            { key: 'service_type', label: 'Service' },
            { key: 'operator_name', label: 'Operator' },
            { key: 'acres_serviced', label: 'Acres' },
            { key: 'total_fee_inr', label: 'Fee', render: (r) => formatInr(r.total_fee_inr) },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            {
              key: 'act',
              label: 'Action',
              sortable: false,
              render: (r) =>
                r.status !== 'completed' ? (
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleComplete(r.id)}>
                    Complete
                  </button>
                ) : null,
            },
          ]}
        />
      </div>
    </div>
  );
}
