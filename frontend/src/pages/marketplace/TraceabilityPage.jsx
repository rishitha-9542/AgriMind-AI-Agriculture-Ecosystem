import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Link2, PackageCheck, QrCode, Warehouse } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { supplyChainApi } from '../../api/supplyChain';
import {
  ErrorAlert,
  LoadingState,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

export default function TraceabilityPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canSell = hasPermission('marketplace:sell');

  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [lots, setLots] = useState([]);
  const [selectedLot, setSelectedLot] = useState(null);
  const [passportQuery, setPassportQuery] = useState('');
  const [passportResult, setPassportResult] = useState(null);

  const [lotForm, setLotForm] = useState({
    warehouse_name: 'Nashik Packhouse Cold Room B',
    crop_name: 'Grapes',
    variety: 'Thompson Seedless',
    storage_mode: 'cold_room',
    quantity_kg: 1800,
    target_temp_c: 2.0,
    current_temp_c: 2.4,
    humidity_pct: 88.0,
    stored_at: '2026-12-08',
  });

  const [eventForm, setEventForm] = useState({
    event_stage: 'packed',
    location_name: 'Nashik Packhouse Line 2',
    temperature_c: 2.6,
    notes: 'Export carton QR stickered cleanly.',
  });

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [farmsRes, lotsRes] = await Promise.all([
        apiClient.get('/farms', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
        supplyChainApi.listLots(selectedFarmId ? { farm_id: selectedFarmId } : {}),
      ]);
      setFarms(farmsRes);
      setLots(lotsRes || []);
      if (farmsRes.length > 0 && !selectedFarmId) {
        setSelectedFarmId(String(farmsRes[0].id));
      }
      if (lotsRes?.length) {
        setSelectedLot((prev) => lotsRes.find((l) => l.id === prev?.id) || lotsRes[0]);
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load Traceability & Storage Hub.'));
    } finally {
      setLoading(false);
    }
  }, [selectedFarmId]);

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace();
    }
  }, [authLoading, selectedFarmId]);

  const handleCreateLot = async (e) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const created = await supplyChainApi.createLot({
        farm_id: Number(selectedFarmId),
        warehouse_name: lotForm.warehouse_name,
        crop_name: lotForm.crop_name,
        variety: lotForm.variety || null,
        storage_mode: lotForm.storage_mode,
        quantity_kg: Number(lotForm.quantity_kg),
        target_temp_c: Number(lotForm.target_temp_c),
        current_temp_c: Number(lotForm.current_temp_c),
        humidity_pct: Number(lotForm.humidity_pct),
        stored_at: lotForm.stored_at,
      });
      setSelectedLot(created);
      setPassportQuery(created.batch_code);
      setSuccess(`Warehouse batch ${created.batch_code} stored with genesis custody hash.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to register warehouse batch.'));
    } finally {
      setBusy(false);
    }
  };

  const handleAddEvent = async (e) => {
    e.preventDefault();
    if (!selectedLot) return;
    setBusy(true);
    setError('');
    try {
      await supplyChainApi.addTraceEvent(selectedLot.id, {
        event_stage: eventForm.event_stage,
        location_name: eventForm.location_name,
        temperature_c: eventForm.temperature_c !== '' ? Number(eventForm.temperature_c) : null,
        notes: eventForm.notes || null,
      });
      setSuccess(`Traceability stage '${eventForm.event_stage}' chained cleanly to ${selectedLot.batch_code}.`);
      await loadWorkspace();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record custody event.'));
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyPassport = async (e) => {
    e.preventDefault();
    if (!passportQuery.trim()) return;
    setBusy(true);
    setError('');
    try {
      const res = await supplyChainApi.verifyPassport(passportQuery.trim());
      setPassportResult(res);
    } catch (err) {
      setPassportResult(null);
      setError(extractErrorMessage(err, 'Passport batch code not found.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && lots.length === 0 && farms.length === 0) {
    return <LoadingState message="Loading Cold Storage & Supply-Chain Traceability..." />;
  }

  const totalKg = lots.reduce((acc, l) => acc + Number(l.remaining_kg || 0), 0);
  const highSpoilage = lots.filter((l) => Number(l.spoilage_risk_pct || 0) >= 15).length;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Cold Storage & Traceability Passports</h1>
          <p className="muted">
            Monitor post-harvest warehouse storage conditions and append tamper-evident SHA-256 farm-to-fork custody records.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
            aria-label="Filter storage lots by farm"
          >
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <div className="stats-grid">
        <StatCard title="Warehouse Batches" value={lots.length} icon={Warehouse} />
        <StatCard title="Stored Volume" value={`${totalKg.toLocaleString()} kg`} icon={PackageCheck} />
        <StatCard title="High Spoilage Alerts" value={highSpoilage} icon={AlertTriangle} />
        <StatCard title="Active Passports" value={lots.length} icon={QrCode} />
      </div>

      <form className="card" style={{ marginBottom: '1rem' }} onSubmit={handleVerifyPassport}>
        <h3>
          <QrCode size={17} /> Verify Digital Traceability Passport
        </h3>
        <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
          <input
            style={{ flex: 1, minWidth: 220 }}
            placeholder="Enter Batch Code (e.g. LOT-8F12A0BC)"
            value={passportQuery}
            onChange={(e) => setPassportQuery(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Verify Integrity Chain
          </button>
        </div>
        {passportResult && (
          <div className="list-item" style={{ marginTop: '0.75rem', background: '#f8fbf9' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <strong>
                {passportResult.batch_code} — {passportResult.lot.crop_name} ({passportResult.lot.warehouse_name})
              </strong>
              <StatusBadge
                status={passportResult.chain_valid ? 'verified' : 'critical'}
                label={passportResult.chain_valid ? 'SHA-256 Chain Verified' : 'Integrity Mismatch'}
              />
            </div>
            <p className="muted-sm">
              Digest: <code>{passportResult.current_passport_hash.slice(0, 24)}...</code> · Events:{' '}
              {passportResult.lot.events?.length || 0}
            </p>
          </div>
        )}
      </form>

      <div className="split-grid">
        <div className="card">
          <h3>Stored Inventory Batches</h3>
          <div className="list-stack" style={{ marginBottom: '1rem' }}>
            {lots.map((l) => (
              <div
                key={l.id}
                className={`list-item ${selectedLot?.id === l.id ? 'selected' : ''}`}
                style={{ cursor: 'pointer' }}
                onClick={() => {
                  setSelectedLot(l);
                  setPassportQuery(l.batch_code);
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong>
                    <code>{l.batch_code}</code> — {l.crop_name} ({l.quantity_kg} kg)
                  </strong>
                  <StatusBadge status={l.status} />
                </div>
                <p className="muted-sm">
                  {l.warehouse_name} · Temp: {l.current_temp_c}°C (Target {l.target_temp_c}°C) · Spoilage Risk:{' '}
                  <strong>{l.spoilage_risk_pct}%</strong>
                </p>
              </div>
            ))}
          </div>

          {selectedLot && (
            <>
              <h4>
                <Link2 size={15} /> Custody Chain ({selectedLot.batch_code})
              </h4>
              <div className="list-stack" style={{ marginBottom: '1rem' }}>
                {(selectedLot.events || []).map((ev) => (
                  <div key={ev.id} className="list-item">
                    <strong className="capitalize">{ev.event_stage}</strong> @ {ev.location_name}{' '}
                    {ev.temperature_c != null ? `(${ev.temperature_c}°C)` : ''}
                    <div className="muted-sm">
                      Hash: <code>{ev.event_hash.slice(0, 18)}...</code>
                    </div>
                  </div>
                ))}
              </div>

              {canSell && (
                <form onSubmit={handleAddEvent}>
                  <h4>Append Custody Stage</h4>
                  <div className="form-grid">
                    <label>
                      Stage
                      <select
                        value={eventForm.event_stage}
                        onChange={(e) => setEventForm({ ...eventForm, event_stage: e.target.value })}
                      >
                        <option value="harvested">Harvested</option>
                        <option value="lab_graded">Lab Graded</option>
                        <option value="stored">Stored</option>
                        <option value="packed">Packed</option>
                        <option value="dispatched">Dispatched</option>
                        <option value="verified_retail">Verified Retail</option>
                      </select>
                    </label>
                    <label>
                      Facility / Checkpoint
                      <input
                        required
                        value={eventForm.location_name}
                        onChange={(e) => setEventForm({ ...eventForm, location_name: e.target.value })}
                      />
                    </label>
                    <label>
                      Temperature (°C)
                      <input
                        type="number"
                        step="0.1"
                        value={eventForm.temperature_c}
                        onChange={(e) => setEventForm({ ...eventForm, temperature_c: e.target.value })}
                      />
                    </label>
                  </div>
                  <div className="form-actions">
                    <button type="submit" className="btn btn-secondary" disabled={busy}>
                      <CheckCircle2 size={14} /> Record Custody Event
                    </button>
                  </div>
                </form>
              )}
            </>
          )}
        </div>

        {canSell && (
          <form className="card" onSubmit={handleCreateLot}>
            <h3>Intake Post-Harvest Storage Batch</h3>
            <div className="form-grid">
              <label>
                Warehouse / Cold Store *
                <input
                  required
                  value={lotForm.warehouse_name}
                  onChange={(e) => setLotForm({ ...lotForm, warehouse_name: e.target.value })}
                />
              </label>
              <label>
                Crop *
                <input
                  required
                  value={lotForm.crop_name}
                  onChange={(e) => setLotForm({ ...lotForm, crop_name: e.target.value })}
                />
              </label>
              <label>
                Storage Mode
                <select
                  value={lotForm.storage_mode}
                  onChange={(e) => setLotForm({ ...lotForm, storage_mode: e.target.value })}
                >
                  <option value="cold_room">Cold Room</option>
                  <option value="ambient_silo">Ambient Silo</option>
                  <option value="controlled_atmosphere">Controlled Atmosphere</option>
                  <option value="hermetic_bag">Hermetic Bag</option>
                </select>
              </label>
              <label>
                Quantity (kg) *
                <input
                  type="number"
                  required
                  min="1"
                  value={lotForm.quantity_kg}
                  onChange={(e) => setLotForm({ ...lotForm, quantity_kg: e.target.value })}
                />
              </label>
              <label>
                Target Temp (°C)
                <input
                  type="number"
                  step="0.5"
                  value={lotForm.target_temp_c}
                  onChange={(e) => setLotForm({ ...lotForm, target_temp_c: e.target.value })}
                />
              </label>
              <label>
                Current Temp (°C)
                <input
                  type="number"
                  step="0.5"
                  value={lotForm.current_temp_c}
                  onChange={(e) => setLotForm({ ...lotForm, current_temp_c: e.target.value })}
                />
              </label>
              <label>
                Stored Date *
                <input
                  type="date"
                  required
                  value={lotForm.stored_at}
                  onChange={(e) => setLotForm({ ...lotForm, stored_at: e.target.value })}
                />
              </label>
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={busy || !selectedFarmId}>
                Store Batch & Issue Passport
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
