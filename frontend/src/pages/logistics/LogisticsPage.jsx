import { useCallback, useEffect, useState } from 'react';
import { MapPin, Plus, Thermometer, Truck } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_VEHICLE = {
  registration_number: '',
  vehicle_type: 'mini_truck',
  capacity_kg: 1500,
  is_refrigerated: false,
  driver_name: '',
  driver_phone: '',
  base_district: '',
  rate_per_km: 18,
};

const INITIAL_SHIPMENT = {
  vehicle_id: '',
  origin_location: '',
  destination_location: '',
  cargo_description: '',
  cargo_weight_kg: 500,
  distance_km: 80,
  requires_cold_chain: false,
  target_temp_c: 4,
  scheduled_pickup_at: '2026-12-08T08:00',
  expected_delivery_at: '2026-12-08T16:00',
};

const INITIAL_CHECKPOINT = {
  location_name: '',
  checkpoint_status: 'in_transit',
  temperature_c: '',
  notes: '',
};

export default function LogisticsPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('logistics:manage');

  const [activeTab, setActiveTab] = useState('shipments');
  const [analytics, setAnalytics] = useState(null);
  const [shipmentsData, setShipmentsData] = useState({ items: [], pagination: null });
  const [vehiclesData, setVehiclesData] = useState({ items: [], pagination: null });
  const [selectedShipment, setSelectedShipment] = useState(null);

  const [shipmentForm, setShipmentForm] = useState(INITIAL_SHIPMENT);
  const [vehicleForm, setVehicleForm] = useState(INITIAL_VEHICLE);
  const [checkpointForm, setCheckpointForm] = useState(INITIAL_CHECKPOINT);
  const [showShipmentForm, setShowShipmentForm] = useState(false);
  const [showVehicleForm, setShowVehicleForm] = useState(false);
  const [coldAlerts, setColdAlerts] = useState([]);
  const [quoteForm, setQuoteForm] = useState({ distance_km: '120', cargo_weight_kg: '1000', requires_cold_chain: true });
  const [routeQuote, setRouteQuote] = useState(null);

  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAll = useCallback(async (targetPage) => {
    const [anaRes, shpRes, vehRes] = await Promise.all([
      apiClient.get('/logistics/analytics'),
      apiClient.get('/logistics/shipments', { params: { page: targetPage, per_page: 10 } }),
      apiClient.get('/logistics/vehicles', { params: { page: 1, per_page: 50 } }),
    ]);
    setAnalytics(anaRes.data.data);
    setShipmentsData(shpRes.data.data);
    setVehiclesData(vehRes.data.data);
  }, []);

  useEffect(() => {
    if (authLoading) return;
    let active = true;
    (async () => {
      try {
        setLoading(true);
        await loadAll(page);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, 'Failed to load logistics data.'));
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [authLoading, page, loadAll]);

  const loadAlerts = useCallback(async () => {
    try {
      const res = await apiClient.get('/logistics/alerts');
      setColdAlerts(res.data.data || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load cold-chain alerts.'));
    }
  }, []);

  useEffect(() => {
    if (!authLoading && activeTab === 'alerts') {
      loadAlerts();
    }
  }, [authLoading, activeTab, loadAlerts]);

  const handleAcknowledgeAlert = async (alertId) => {
    try {
      await apiClient.post(`/logistics/alerts/${alertId}/acknowledge`, {
        resolution_notes: 'Checked from Logistics Console',
      });
      setSuccess('Cold-chain excursion alert acknowledged.');
      await loadAlerts();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to acknowledge alert.'));
    }
  };

  const handleEstimateQuote = async (e) => {
    e.preventDefault();
    try {
      const res = await apiClient.get('/logistics/estimate', {
        params: {
          distance_km: Number(quoteForm.distance_km),
          cargo_weight_kg: Number(quoteForm.cargo_weight_kg),
          requires_cold_chain: quoteForm.requires_cold_chain ? 'true' : 'false',
        },
      });
      setRouteQuote(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to estimate freight quote.'));
    }
  };

  const openShipment = async (shipmentId) => {
    try {
      const res = await apiClient.get(`/logistics/shipments/${shipmentId}`);
      setSelectedShipment(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load shipment timeline.'));
    }
  };

  const handleCreateVehicle = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      await apiClient.post('/logistics/vehicles', {
        ...vehicleForm,
        capacity_kg: Number(vehicleForm.capacity_kg),
        rate_per_km: Number(vehicleForm.rate_per_km),
      });
      setVehicleForm(INITIAL_VEHICLE);
      setShowVehicleForm(false);
      setSuccess('Transport vehicle registered successfully.');
      await loadAll(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to register vehicle.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateShipment = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const res = await apiClient.post('/logistics/shipments', {
        ...shipmentForm,
        vehicle_id: shipmentForm.vehicle_id ? Number(shipmentForm.vehicle_id) : null,
        cargo_weight_kg: Number(shipmentForm.cargo_weight_kg),
        distance_km: Number(shipmentForm.distance_km),
        target_temp_c: shipmentForm.requires_cold_chain ? Number(shipmentForm.target_temp_c) : null,
      });
      setSelectedShipment(res.data.data);
      setShipmentForm(INITIAL_SHIPMENT);
      setShowShipmentForm(false);
      setSuccess('Shipment dispatched and scheduled.');
      await loadAll(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create shipment.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleAddCheckpoint = async (e) => {
    e.preventDefault();
    if (!selectedShipment) return;
    setSubmitting(true);
    setError('');
    try {
      const res = await apiClient.post(`/logistics/shipments/${selectedShipment.id}/checkpoints`, {
        location_name: checkpointForm.location_name,
        checkpoint_status: checkpointForm.checkpoint_status,
        temperature_c: checkpointForm.temperature_c !== '' ? Number(checkpointForm.temperature_c) : null,
        notes: checkpointForm.notes || null,
      });
      setSelectedShipment(res.data.data);
      setCheckpointForm(INITIAL_CHECKPOINT);
      setSuccess(
        res.data.data.cold_chain_alert
          ? 'Checkpoint recorded with cold-chain temperature warning!'
          : 'Shipment checkpoint recorded.'
      );
      await loadAll(page);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to record checkpoint.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || authLoading) return <LoadingState message="Loading fleet and shipment tracker..." />;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Agricultural Logistics &amp; Cold-Chain Tracking</h1>
          <p className="muted">
            Coordinate produce fleet dispatch, GPS transit checkpoints, temperature logs, and on-time deliveries.
          </p>
        </div>
        {canManage && (
          <div className="header-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setShowVehicleForm((v) => !v)}
            >
              <Truck size={16} />
              <span>{showVehicleForm ? 'Close Fleet Form' : 'Register Vehicle'}</span>
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setShowShipmentForm((v) => !v)}
            >
              <Plus size={16} />
              <span>{showShipmentForm ? 'Close Dispatch' : 'Schedule Shipment'}</span>
            </button>
          </div>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {analytics && (
        <div className="stats-grid" style={{ marginBottom: '1.25rem' }}>
          <StatCard title="Available Fleet" value={`${analytics.available_vehicles} / ${analytics.total_vehicles}`} subtitle={`${analytics.refrigerated_vehicles} refrigerated`} icon={Truck} />
          <StatCard title="Active Shipments" value={analytics.active_shipments} subtitle={`${analytics.delivered_shipments} delivered`} icon={MapPin} />
          <StatCard title="On-Time Delivery" value={`${analytics.on_time_rate_pct}%`} subtitle={`${analytics.on_time_deliveries} on schedule`} icon={Thermometer} />
          <StatCard title="Cargo Moved" value={`${analytics.total_cargo_kg} kg`} subtitle={`Freight INR ${analytics.total_freight_cost}`} icon={Truck} />
        </div>
      )}

      {showVehicleForm && canManage && (
        <form className="card form-card" onSubmit={handleCreateVehicle} style={{ marginBottom: '1.25rem' }}>
          <h3>Register Transport Vehicle</h3>
          <div className="form-grid">
            <label>
              Registration No.
              <input value={vehicleForm.registration_number} onChange={(e) => setVehicleForm({ ...vehicleForm, registration_number: e.target.value })} required />
            </label>
            <label>
              Vehicle Type
              <select value={vehicleForm.vehicle_type} onChange={(e) => setVehicleForm({ ...vehicleForm, vehicle_type: e.target.value })}>
                <option value="pickup_van">Pickup Van</option>
                <option value="mini_truck">Mini Truck</option>
                <option value="refrigerated_van">Refrigerated Van</option>
                <option value="tractor_trailer">Tractor Trailer</option>
                <option value="heavy_truck">Heavy Truck</option>
              </select>
            </label>
            <label>
              Driver Name
              <input value={vehicleForm.driver_name} onChange={(e) => setVehicleForm({ ...vehicleForm, driver_name: e.target.value })} required />
            </label>
            <label>
              Capacity (kg)
              <input type="number" value={vehicleForm.capacity_kg} onChange={(e) => setVehicleForm({ ...vehicleForm, capacity_kg: e.target.value })} required />
            </label>
            <label>
              Rate / km (INR)
              <input type="number" value={vehicleForm.rate_per_km} onChange={(e) => setVehicleForm({ ...vehicleForm, rate_per_km: e.target.value })} required />
            </label>
            <label style={{ flexDirection: 'row', alignItems: 'center', gap: '0.5rem' }}>
              <input type="checkbox" checked={vehicleForm.is_refrigerated} onChange={(e) => setVehicleForm({ ...vehicleForm, is_refrigerated: e.target.checked })} />
              <span>Cold-Chain Refrigerated</span>
            </label>
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={submitting}>Save Vehicle</button>
          </div>
        </form>
      )}

      {showShipmentForm && canManage && (
        <form className="card form-card" onSubmit={handleCreateShipment} style={{ marginBottom: '1.25rem' }}>
          <h3>Dispatch New Shipment</h3>
          <div className="form-grid">
            <label>
              Origin
              <input value={shipmentForm.origin_location} onChange={(e) => setShipmentForm({ ...shipmentForm, origin_location: e.target.value })} required />
            </label>
            <label>
              Destination
              <input value={shipmentForm.destination_location} onChange={(e) => setShipmentForm({ ...shipmentForm, destination_location: e.target.value })} required />
            </label>
            <label>
              Cargo Description
              <input value={shipmentForm.cargo_description} onChange={(e) => setShipmentForm({ ...shipmentForm, cargo_description: e.target.value })} required />
            </label>
            <label>
              Assigned Vehicle
              <select value={shipmentForm.vehicle_id} onChange={(e) => setShipmentForm({ ...shipmentForm, vehicle_id: e.target.value })}>
                <option value="">Auto / Third-party Carrier</option>
                {vehiclesData.items.map((v) => (
                  <option key={v.id} value={v.id}>{v.vehicle_code} ({v.driver_name} - {v.capacity_kg}kg)</option>
                ))}
              </select>
            </label>
            <label>
              Weight (kg)
              <input type="number" value={shipmentForm.cargo_weight_kg} onChange={(e) => setShipmentForm({ ...shipmentForm, cargo_weight_kg: e.target.value })} required />
            </label>
            <label>
              Distance (km)
              <input type="number" value={shipmentForm.distance_km} onChange={(e) => setShipmentForm({ ...shipmentForm, distance_km: e.target.value })} required />
            </label>
            <label>
              Pickup Time
              <input type="datetime-local" value={shipmentForm.scheduled_pickup_at} onChange={(e) => setShipmentForm({ ...shipmentForm, scheduled_pickup_at: e.target.value })} required />
            </label>
            <label style={{ flexDirection: 'row', alignItems: 'center', gap: '0.5rem' }}>
              <input type="checkbox" checked={shipmentForm.requires_cold_chain} onChange={(e) => setShipmentForm({ ...shipmentForm, requires_cold_chain: e.target.checked })} />
              <span>Requires Cold Chain</span>
            </label>
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={submitting}>Confirm Dispatch</button>
          </div>
        </form>
      )}

      <div className="tabs" style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
        <button type="button" className={`btn ${activeTab === 'shipments' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setActiveTab('shipments')}>
          Shipments ({shipmentsData.items.length})
        </button>
        <button type="button" className={`btn ${activeTab === 'fleet' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setActiveTab('fleet')}>
          Fleet Vehicles ({vehiclesData.items.length})
        </button>
        <button type="button" className={`btn ${activeTab === 'alerts' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setActiveTab('alerts')}>
          Cold-Chain Alerts &amp; Quote
        </button>
      </div>

      {activeTab === 'shipments' && (
        <div className="grid-two" style={{ display: 'grid', gridTemplateColumns: selectedShipment ? '1.2fr 1fr' : '1fr', gap: '1rem' }}>
          <div className="card">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Route</th>
                  <th>Cargo</th>
                  <th>Cost</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {shipmentsData.items.map((shp) => (
                  <tr key={shp.id}>
                    <td>{shp.shipment_code}</td>
                    <td>{shp.origin_location} -&gt; {shp.destination_location}</td>
                    <td>{shp.cargo_description} ({shp.cargo_weight_kg} kg)</td>
                    <td>INR {shp.estimated_cost}</td>
                    <td><StatusBadge status={shp.status} /></td>
                    <td>
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => openShipment(shp.id)}>
                        Track ({shp.checkpoint_count})
                      </button>
                    </td>
                  </tr>
                ))}
                {shipmentsData.items.length === 0 && (
                  <tr>
                    <td colSpan={6} className="muted">No shipments scheduled yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
            <PaginationBar pagination={shipmentsData.pagination} onPageChange={setPage} />
          </div>

          {selectedShipment && (
            <div className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h3>{selectedShipment.shipment_code} Timeline</h3>
                <StatusBadge status={selectedShipment.status} />
              </div>
              <p className="muted">{selectedShipment.origin_location} -&gt; {selectedShipment.destination_location}</p>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', margin: '0.75rem 0' }}>
                {(selectedShipment.checkpoints || []).map((cp) => (
                  <div key={cp.id} className="card" style={{ padding: '0.6rem', background: 'var(--bg-subtle, #f8fafc)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <strong>{cp.location_name}</strong>
                      <StatusBadge status={cp.checkpoint_status} />
                    </div>
                    {cp.temperature_c !== null && <div className="muted">Temp: {cp.temperature_c} C</div>}
                    {cp.notes && <div>{cp.notes}</div>}
                  </div>
                ))}
              </div>
              {canManage && selectedShipment.status !== 'delivered' && selectedShipment.status !== 'cancelled' && (
                <form onSubmit={handleAddCheckpoint} className="form-grid" style={{ marginTop: '0.75rem' }}>
                  <label>
                    Checkpoint Location
                    <input value={checkpointForm.location_name} onChange={(e) => setCheckpointForm({ ...checkpointForm, location_name: e.target.value })} required />
                  </label>
                  <label>
                    Status Update
                    <select value={checkpointForm.checkpoint_status} onChange={(e) => setCheckpointForm({ ...checkpointForm, checkpoint_status: e.target.value })}>
                      <option value="picked_up">Picked Up</option>
                      <option value="in_transit">In Transit</option>
                      <option value="out_for_delivery">Out for Delivery</option>
                      <option value="delivered">Delivered</option>
                    </select>
                  </label>
                  <label>
                    Temp (C)
                    <input type="number" step="0.1" value={checkpointForm.temperature_c} onChange={(e) => setCheckpointForm({ ...checkpointForm, temperature_c: e.target.value })} />
                  </label>
                  <label>
                    Notes
                    <input value={checkpointForm.notes} onChange={(e) => setCheckpointForm({ ...checkpointForm, notes: e.target.value })} />
                  </label>
                  <button type="submit" className="btn btn-primary" disabled={submitting}>Log Checkpoint</button>
                </form>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === 'fleet' && (
        <div className="card">
          <table className="data-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Registration</th>
                <th>Type</th>
                <th>Driver</th>
                <th>Capacity</th>
                <th>Cold Chain</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {vehiclesData.items.map((v) => (
                <tr key={v.id}>
                  <td>{v.vehicle_code}</td>
                  <td>{v.registration_number}</td>
                  <td>{v.vehicle_type}</td>
                  <td>{v.driver_name}</td>
                  <td>{v.capacity_kg} kg</td>
                  <td>{v.is_refrigerated ? 'Yes' : 'Standard'}</td>
                  <td><StatusBadge status={v.status} /></td>
                </tr>
              ))}
              {vehiclesData.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted">No vehicles registered yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'alerts' && (
        <div className="page-stack">
          <section className="card">
            <h3>Route Freight &amp; Cold-Chain Estimator</h3>
            <form className="form-grid" onSubmit={handleEstimateQuote}>
              <label>
                Distance (km)
                <input type="number" value={quoteForm.distance_km} onChange={(e) => setQuoteForm({ ...quoteForm, distance_km: e.target.value })} required />
              </label>
              <label>
                Cargo Weight (kg)
                <input type="number" value={quoteForm.cargo_weight_kg} onChange={(e) => setQuoteForm({ ...quoteForm, cargo_weight_kg: e.target.value })} required />
              </label>
              <label style={{ flexDirection: 'row', alignItems: 'center', gap: '0.5rem' }}>
                <input type="checkbox" checked={quoteForm.requires_cold_chain} onChange={(e) => setQuoteForm({ ...quoteForm, requires_cold_chain: e.target.checked })} />
                <span>Refrigerated Carrier</span>
              </label>
              <button type="submit" className="btn btn-primary">Estimate Freight</button>
            </form>
            {routeQuote && (
              <p style={{ marginTop: '0.75rem' }}>
                <strong>Quote: INR {routeQuote.estimated_cost}</strong> ({routeQuote.rate_per_km}/km • Est. {routeQuote.estimated_transit_hours} hrs • {routeQuote.available_matching_vehicles} matching vehicles)
              </p>
            )}
          </section>

          <section className="card">
            <h3>Cold-Chain Temperature Excursion Alerts</h3>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Shipment</th>
                  <th>Recorded / Target</th>
                  <th>Severity</th>
                  <th>Status</th>
                  {canManage && <th>Action</th>}
                </tr>
              </thead>
              <tbody>
                {coldAlerts.map((a) => (
                  <tr key={a.id}>
                    <td>{a.shipment_code}</td>
                    <td>{a.recorded_temp_c} C (Target {a.target_temp_c} C)</td>
                    <td><StatusBadge status={a.severity} /></td>
                    <td><StatusBadge status={a.status} /></td>
                    {canManage && (
                      <td>
                        {a.status === 'open' && (
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleAcknowledgeAlert(a.id)}>
                            Acknowledge
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
                {coldAlerts.length === 0 && (
                  <tr>
                    <td colSpan={5} className="muted">No cold-chain excursions recorded.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>
        </div>
      )}
    </div>
  );
}
