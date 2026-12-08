import { useCallback, useEffect, useMemo, useState } from 'react';
import { Activity, AlertTriangle, Cpu, Download, KeyRound, Plus, Radio, Trash2 } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { iotApi } from '../../api/iot';
import {
  ErrorAlert,
  LoadingState,
  PaginationBar,
  StatCard,
  StatusBadge,
  SuccessAlert,
} from '../../components/common/UiComponents';
import { useAuth } from '../../context/AuthContext';

const INITIAL_DEVICE_FORM = {
  farm_id: '',
  plot_id: '',
  device_uid: '',
  name: '',
  device_type: 'soil_moisture',
  manufacturer: 'AgriSense',
  firmware_version: '2.1.0',
  sampling_interval_sec: 900,
  calibration_offset: 0,
};

const INITIAL_TELEMETRY_FORM = {
  soil_moisture_pct: 42.5,
  soil_temp_c: 24.0,
  soil_ec_ds_m: 1.4,
  soil_ph: 6.7,
  air_temp_c: 28.5,
  humidity_pct: 64.0,
  battery_pct: 91.0,
  rssi_dbm: -68,
};

const INITIAL_RULE_FORM = {
  farm_id: '',
  device_id: '',
  name: '',
  metric_key: 'soil_moisture_pct',
  operator: 'lt',
  threshold_min: 25,
  threshold_max: '',
  severity: 'warning',
  cooldown_minutes: 60,
};

const INITIAL_AUTOMATION_FORM = {
  farm_id: '',
  plot_id: '',
  device_id: '',
  name: '',
  trigger_metric: 'soil_moisture_pct',
  operator: 'lt',
  threshold_value: 28,
  action_type: 'auto_irrigate',
  water_source: 'drip_tank',
  action_duration_minutes: 30,
  action_volume_liters: 450,
  cooldown_minutes: 120,
};

function MoistureTrendChart({ series }) {
  const points = useMemo(() => {
    const valid = (series || []).filter((s) => s.soil_moisture_pct != null);
    if (valid.length === 0) return null;
    const width = 480;
    const height = 140;
    const pad = 18;
    const coords = valid.map((item, idx) => {
      const x = valid.length === 1 ? width / 2 : pad + (idx / (valid.length - 1)) * (width - pad * 2);
      const val = Math.max(0, Math.min(100, Number(item.soil_moisture_pct)));
      const y = height - pad - (val / 100) * (height - pad * 2);
      return { x, y, val, anomaly: item.is_anomaly };
    });
    return {
      width,
      height,
      polyline: coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' '),
      coords,
    };
  }, [series]);

  if (!points) {
    return <p className="muted-sm">No moisture samples recorded yet for this node.</p>;
  }

  return (
    <svg
      viewBox={`0 0 ${points.width} ${points.height}`}
      style={{ width: '100%', maxHeight: 160, background: '#f8fbf9', borderRadius: 8 }}
      role="img"
      aria-label="Soil moisture telemetry trend"
    >
      <polyline fill="none" stroke="#2d6a4f" strokeWidth="2.5" points={points.polyline} />
      {points.coords.map((c, idx) => (
        <circle
          key={idx}
          cx={c.x}
          cy={c.y}
          r={c.anomaly ? 5 : 3.5}
          fill={c.anomaly ? '#b42318' : '#2d6a4f'}
        />
      ))}
    </svg>
  );
}

export default function IotTelemetryPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('iot:manage');

  const [activeTab, setActiveTab] = useState('devices');
  const [farms, setFarms] = useState([]);
  const [selectedFarmId, setSelectedFarmId] = useState('');
  const [devicesData, setDevicesData] = useState({ items: [], pagination: null });
  const [readingsData, setReadingsData] = useState({ items: [], pagination: null });
  const [rules, setRules] = useState([]);
  const [ruleAlerts, setRuleAlerts] = useState([]);
  const [gatewaySyncs, setGatewaySyncs] = useState([]);
  const [automations, setAutomations] = useState([]);
  const [automationExecutions, setAutomationExecutions] = useState([]);
  const [automationSummary, setAutomationSummary] = useState(null);
  const [fleetHealth, setFleetHealth] = useState(null);
  const [selectedDevice, setSelectedDevice] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [calibrations, setCalibrations] = useState([]);
  const [calForm, setCalForm] = useState({ reference_reading: 45.0, measured_reading: 42.5, notes: '' });
  const [anomaliesOnly, setAnomaliesOnly] = useState(false);

  const [showRegisterForm, setShowRegisterForm] = useState(false);
  const [deviceForm, setDeviceForm] = useState(INITIAL_DEVICE_FORM);
  const [telemetryForm, setTelemetryForm] = useState(INITIAL_TELEMETRY_FORM);
  const [ruleForm, setRuleForm] = useState(INITIAL_RULE_FORM);
  const [automationForm, setAutomationForm] = useState(INITIAL_AUTOMATION_FORM);
  const [issuedKeyBanner, setIssuedKeyBanner] = useState(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAnalytics = useCallback(async (device) => {
    if (!device) {
      setAnalytics(null);
      return;
    }
    try {
      const [data, calList] = await Promise.all([
        iotApi.getDeviceAnalytics(device.id, 24),
        Promise.resolve(iotApi.listCalibrations?.(device.id)).catch(() => []),
      ]);
      setAnalytics(data);
      setCalibrations(calList || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load device telemetry analytics.'));
    }
  }, []);

  const loadWorkspace = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError('');
      try {
        const params = { page, per_page: 12 };
        if (selectedFarmId) params.farm_id = selectedFarmId;

        const [farmsRes, devicesRes, readingsRes, rulesRes, autosRes, autoExecRes, autoSummaryRes, healthRes, ruleAlertsRes, gwSyncsRes] = await Promise.all([
          apiClient.get('/farms', { params: { per_page: 50 } }).then((r) => r.data.data.items || []),
          iotApi.listDevices(params),
          iotApi.listReadings({ ...params, anomalies_only: anomaliesOnly ? 'true' : undefined }),
          iotApi.listRules(selectedFarmId ? { farm_id: selectedFarmId } : {}),
          iotApi.listAutomations(selectedFarmId ? { farm_id: selectedFarmId } : {}),
          iotApi.listAutomationExecutions({ page: 1, per_page: 12, farm_id: selectedFarmId || undefined }),
          iotApi.getAutomationSummary(selectedFarmId ? { farm_id: selectedFarmId } : {}),
          Promise.resolve(iotApi.getFleetHealth?.(selectedFarmId ? { farm_id: selectedFarmId } : {})).catch(() => null),
          Promise.resolve(iotApi.listRuleAlerts?.(selectedFarmId ? { farm_id: selectedFarmId } : {})).catch(() => []),
          Promise.resolve(iotApi.listGatewaySyncs?.(selectedFarmId ? { farm_id: selectedFarmId } : {})).catch(() => []),
        ]);

        setFarms(farmsRes);
        setDevicesData(devicesRes);
        setReadingsData(readingsRes);
        setRules(rulesRes || []);
        setRuleAlerts(ruleAlertsRes || []);
        setGatewaySyncs(gwSyncsRes || []);
        setAutomations(autosRes || []);
        setAutomationExecutions(autoExecRes?.items || []);
        setAutomationSummary(autoSummaryRes || null);
        setFleetHealth(healthRes || null);

        if (farmsRes.length > 0) {
          const defaultFarm = selectedFarmId || String(farmsRes[0].id);
          setDeviceForm((prev) => ({ ...prev, farm_id: prev.farm_id || defaultFarm }));
          setRuleForm((prev) => ({ ...prev, farm_id: prev.farm_id || defaultFarm }));
          setAutomationForm((prev) => ({ ...prev, farm_id: prev.farm_id || defaultFarm }));
        }

        const firstDev = devicesRes.items?.[0] || null;
        const target = selectedDevice
          ? devicesRes.items?.find((d) => d.id === selectedDevice.id) || firstDev
          : firstDev;
        setSelectedDevice(target);
        if (target) {
          await loadAnalytics(target);
        } else {
          setAnalytics(null);
        }
      } catch (err) {
        setError(extractErrorMessage(err, 'Failed to load IoT Telemetry Hub.'));
      } finally {
        setLoading(false);
      }
    },
    [selectedFarmId, anomaliesOnly, selectedDevice, loadAnalytics]
  );

  useEffect(() => {
    if (!authLoading) {
      loadWorkspace(1);
    }
  }, [authLoading, selectedFarmId, anomaliesOnly]);

  const handleRegisterDevice = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const payload = {
        ...deviceForm,
        farm_id: Number(deviceForm.farm_id),
        plot_id: deviceForm.plot_id ? Number(deviceForm.plot_id) : null,
        sampling_interval_sec: Number(deviceForm.sampling_interval_sec),
        calibration_offset: Number(deviceForm.calibration_offset),
      };
      const created = await iotApi.registerDevice(payload);
      setIssuedKeyBanner({ device_uid: created.device_uid, api_key: created.api_key });
      setSuccess(`IoT sensor '${created.name}' provisioned cleanly.`);
      setShowRegisterForm(false);
      setDeviceForm((prev) => ({ ...INITIAL_DEVICE_FORM, farm_id: prev.farm_id }));
      setSelectedDevice(created);
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to register IoT device.'));
    } finally {
      setBusy(false);
    }
  };

  const handleIngestSample = async (e) => {
    e.preventDefault();
    if (!selectedDevice) return;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const payload = {
        device_id: selectedDevice.id,
        soil_moisture_pct: Number(telemetryForm.soil_moisture_pct),
        soil_temp_c: Number(telemetryForm.soil_temp_c),
        soil_ec_ds_m: Number(telemetryForm.soil_ec_ds_m),
        soil_ph: Number(telemetryForm.soil_ph),
        air_temp_c: Number(telemetryForm.air_temp_c),
        humidity_pct: Number(telemetryForm.humidity_pct),
        battery_pct: Number(telemetryForm.battery_pct),
        rssi_dbm: Number(telemetryForm.rssi_dbm),
      };
      const saved = await iotApi.ingestTelemetry(payload);
      const alertNotice = saved.is_anomaly ? ` Anomaly flagged: ${saved.anomaly_reason}` : '';
      setSuccess(`Telemetry recorded for ${selectedDevice.name}.${alertNotice}`);
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to ingest telemetry sample.'));
    } finally {
      setBusy(false);
    }
  };

  const handleRotateKey = async (device) => {
    setBusy(true);
    setError('');
    try {
      const rotated = await iotApi.rotateKey(device.id);
      setIssuedKeyBanner({ device_uid: rotated.device_uid, api_key: rotated.api_key });
      setSuccess(`API key rotated for ${rotated.device_uid}.`);
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to rotate device API key.'));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateRule = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const payload = {
        farm_id: Number(ruleForm.farm_id),
        device_id: ruleForm.device_id ? Number(ruleForm.device_id) : null,
        name: ruleForm.name,
        metric_key: ruleForm.metric_key,
        operator: ruleForm.operator,
        threshold_min: ruleForm.threshold_min !== '' ? Number(ruleForm.threshold_min) : null,
        threshold_max: ruleForm.threshold_max !== '' ? Number(ruleForm.threshold_max) : null,
        severity: ruleForm.severity,
        cooldown_minutes: Number(ruleForm.cooldown_minutes),
      };
      await iotApi.createRule(payload);
      setSuccess('IoT threshold alert rule created.');
      setRuleForm((prev) => ({ ...INITIAL_RULE_FORM, farm_id: prev.farm_id }));
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create threshold rule.'));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteRule = async (ruleId) => {
    setBusy(true);
    setError('');
    try {
      await iotApi.deleteRule(ruleId);
      setSuccess('Threshold rule removed.');
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to delete threshold rule.'));
    } finally {
      setBusy(false);
    }
  };

  const handleRuleAlertStatus = async (alertId, status) => {
    setBusy(true);
    setError('');
    try {
      await iotApi.updateRuleAlertStatus(alertId, status);
      setSuccess(`IoT alert marked ${status}.`);
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update rule alert status.'));
    } finally {
      setBusy(false);
    }
  };

  const handleRecordCalibration = async (e) => {
    e.preventDefault();
    if (!selectedDevice) return;
    setBusy(true);
    setError('');
    try {
      const rec = await iotApi.recordCalibration(selectedDevice.id, {
        reference_reading: Number(calForm.reference_reading),
        measured_reading: Number(calForm.measured_reading),
        notes: calForm.notes || undefined,
      });
      setSuccess(`Calibrated ${selectedDevice.name}: applied offset ${rec.computed_offset}.`);
      setCalForm((prev) => ({ ...prev, notes: '' }));
      await loadAnalytics(selectedDevice);
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to save probe calibration.'));
    } finally {
      setBusy(false);
    }
  };

  const handleExportCsv = async () => {
    try {
      const res = await iotApi.exportCsv(selectedFarmId ? { farm_id: selectedFarmId } : {});
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/csv' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'iot_telemetry_readings.csv';
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to export telemetry CSV.'));
    }
  };

  const handleHeartbeatSweep = async () => {
    setBusy(true);
    setError('');
    try {
      const res = await iotApi.runHeartbeatSweep(selectedFarmId ? { farm_id: Number(selectedFarmId) } : {});
      setSuccess(
        `Heartbeat sweep checked ${res.checked_count} node(s); marked ${res.marked_offline_count} stale node(s) offline.`
      );
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to run device heartbeat sweep.'));
    } finally {
      setBusy(false);
    }
  };

  const handleCreateAutomation = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      await iotApi.createAutomation({
        farm_id: Number(automationForm.farm_id),
        plot_id: automationForm.plot_id ? Number(automationForm.plot_id) : null,
        device_id: automationForm.device_id ? Number(automationForm.device_id) : null,
        name: automationForm.name,
        trigger_metric: automationForm.trigger_metric,
        operator: automationForm.operator,
        threshold_value: Number(automationForm.threshold_value),
        action_type: automationForm.action_type,
        water_source: automationForm.water_source,
        action_duration_minutes: Number(automationForm.action_duration_minutes),
        action_volume_liters: Number(automationForm.action_volume_liters),
        cooldown_minutes: Number(automationForm.cooldown_minutes),
      });
      setSuccess('IoT automation trigger created.');
      setAutomationForm((prev) => ({ ...INITIAL_AUTOMATION_FORM, farm_id: prev.farm_id }));
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to create automation trigger.'));
    } finally {
      setBusy(false);
    }
  };

  const handleSimulateAutomation = async (triggerId) => {
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const sim = await iotApi.simulateAutomation(triggerId);
      setSuccess(
        sim.would_fire
          ? `Dry-run MATCHED (observed ${sim.observed_value} vs ${sim.threshold_value}).`
          : `Dry-run did not fire (observed ${sim.observed_value} vs ${sim.threshold_value}).`
      );
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to simulate automation trigger.'));
    } finally {
      setBusy(false);
    }
  };

  const handleToggleAutomation = async (trigger) => {
    setBusy(true);
    setError('');
    try {
      await iotApi.updateAutomation(trigger.id, { is_active: !trigger.is_active });
      await loadWorkspace(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update automation trigger.'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && devicesData.items.length === 0) {
    return <LoadingState message="Loading Smart Farm IoT Telemetry Hub..." />;
  }

  const onlineCount = devicesData.items.filter((d) => d.status === 'online').length;
  const lowBatteryCount = devicesData.items.filter((d) => d.battery_pct !== null && d.battery_pct < 20).length;
  const anomalyCount = readingsData.items.filter((r) => r.is_anomaly).length;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Smart IoT Sensors & Telemetry Hub</h1>
          <p className="muted">
            Provision field sensor nodes, monitor soil & micro-climate streams, and automate anomaly alerts.
          </p>
        </div>
        <div className="header-actions">
          <select
            className="select-inline"
            value={selectedFarmId}
            onChange={(e) => setSelectedFarmId(e.target.value)}
            aria-label="Filter by farm"
          >
            <option value="">All Accessible Farms</option>
            {farms.map((farm) => (
              <option key={farm.id} value={farm.id}>
                {farm.name}
              </option>
            ))}
          </select>
          <button type="button" className="btn btn-secondary" onClick={handleExportCsv}>
            <Download size={16} /> Export CSV
          </button>
          {canManage && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setShowRegisterForm((v) => !v)}
            >
              <Plus size={16} /> Register Sensor
            </button>
          )}
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {issuedKeyBanner && (
        <div className="card" style={{ borderLeft: '4px solid #2d6a4f', marginBottom: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}>
            <div>
              <strong>Device Webhook Key Issued for {issuedKeyBanner.device_uid}</strong>
              <p className="muted-sm">
                Store this secret now — it is hashed at rest and will not be shown again:{' '}
                <code>{issuedKeyBanner.api_key}</code>
              </p>
            </div>
            <button type="button" className="btn btn-secondary" onClick={() => setIssuedKeyBanner(null)}>
              Dismiss
            </button>
          </div>
        </div>
      )}

      <div className="stats-grid">
        <StatCard title="Registered Nodes" value={devicesData.pagination?.total ?? devicesData.items.length} icon={Cpu} />
        <StatCard title="Online Nodes" value={onlineCount} icon={Radio} />
        <StatCard title="Low Battery (<20%)" value={lowBatteryCount} icon={Activity} />
        <StatCard title="Anomalies (Recent)" value={anomalyCount} icon={AlertTriangle} />
      </div>

      {fleetHealth && (
        <div className="card" style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <div className="muted-sm">
            <strong>Fleet Health Diagnostic:</strong> Avg Battery:{' '}
            {fleetHealth.avg_battery_pct != null ? `${fleetHealth.avg_battery_pct}%` : '—'} • Weak RSSI (&lt;-85 dBm):{' '}
            {fleetHealth.weak_signal_count} • Offline: {fleetHealth.offline_count} • Stale Online:{' '}
            <strong>{fleetHealth.stale_online_count}</strong>
          </div>
          {canManage && (
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleHeartbeatSweep} disabled={busy}>
              Run Heartbeat Sweep
            </button>
          )}
        </div>
      )}

      {showRegisterForm && canManage && (
        <form className="card form-card" onSubmit={handleRegisterDevice}>
          <h3>Provision Field IoT Node</h3>
          <div className="form-grid">
            <label>
              Farm *
              <select
                required
                value={deviceForm.farm_id}
                onChange={(e) => setDeviceForm({ ...deviceForm, farm_id: e.target.value })}
              >
                <option value="">Select farm</option>
                {farms.map((farm) => (
                  <option key={farm.id} value={farm.id}>
                    {farm.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Device UID *
              <input
                required
                placeholder="e.g. NODE-NORTH-01"
                value={deviceForm.device_uid}
                onChange={(e) => setDeviceForm({ ...deviceForm, device_uid: e.target.value })}
              />
            </label>
            <label>
              Display Name *
              <input
                required
                placeholder="North Plot Soil Moisture Probe"
                value={deviceForm.name}
                onChange={(e) => setDeviceForm({ ...deviceForm, name: e.target.value })}
              />
            </label>
            <label>
              Sensor Type
              <select
                value={deviceForm.device_type}
                onChange={(e) => setDeviceForm({ ...deviceForm, device_type: e.target.value })}
              >
                <option value="soil_moisture">Soil Moisture</option>
                <option value="weather_node">Weather Node</option>
                <option value="water_flow">Water Flow Meter</option>
                <option value="ec_ph_probe">EC / pH Probe</option>
                <option value="cold_storage_probe">Cold Storage Probe</option>
              </select>
            </label>
            <label>
              Sampling Interval (sec)
              <input
                type="number"
                min="10"
                max="86400"
                value={deviceForm.sampling_interval_sec}
                onChange={(e) => setDeviceForm({ ...deviceForm, sampling_interval_sec: e.target.value })}
              />
            </label>
            <label>
              Calibration Offset
              <input
                type="number"
                step="0.1"
                value={deviceForm.calibration_offset}
                onChange={(e) => setDeviceForm({ ...deviceForm, calibration_offset: e.target.value })}
              />
            </label>
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={busy}>
              Provision Device
            </button>
          </div>
        </form>
      )}

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'devices' ? 'active' : ''}`}
          onClick={() => setActiveTab('devices')}
        >
          Devices & Live Analytics
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'readings' ? 'active' : ''}`}
          onClick={() => setActiveTab('readings')}
        >
          Telemetry Log ({readingsData.pagination?.total ?? readingsData.items.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'rules' ? 'active' : ''}`}
          onClick={() => setActiveTab('rules')}
        >
          Alert Rules ({rules.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'automations' ? 'active' : ''}`}
          onClick={() => setActiveTab('automations')}
        >
          Field Automation ({automations.length})
        </button>
      </div>

      {activeTab === 'devices' && (
        <div className="split-grid">
          <div className="card">
            <h3>Sensor Fleet</h3>
            {devicesData.items.length === 0 ? (
              <p className="muted">No IoT nodes registered yet.</p>
            ) : (
              <div className="list-stack">
                {devicesData.items.map((dev) => (
                  <div
                    key={dev.id}
                    className={`list-item ${selectedDevice?.id === dev.id ? 'selected' : ''}`}
                    style={{ cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                    onClick={() => {
                      setSelectedDevice(dev);
                      loadAnalytics(dev);
                    }}
                  >
                    <div>
                      <strong>{dev.name}</strong>
                      <div className="muted-sm">
                        <code>{dev.device_uid}</code> · {dev.device_type} · {dev.farm_name}
                      </div>
                      <div className="muted-sm">
                        Battery: {dev.battery_pct != null ? `${dev.battery_pct}%` : '—'} · Readings: {dev.readings_count}
                      </div>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <StatusBadge status={dev.status} />
                      {canManage && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          title="Rotate Device API Key"
                          onClick={(ev) => {
                            ev.stopPropagation();
                            handleRotateKey(dev);
                          }}
                        >
                          <KeyRound size={14} />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="card">
            <h3>{selectedDevice ? `${selectedDevice.name} — Analytics & Ingest` : 'Select a Device'}</h3>
            {selectedDevice && (
              <>
                <MoistureTrendChart series={analytics?.series || []} />
                {analytics && (
                  <div className="muted-sm" style={{ marginTop: '0.6rem' }}>
                    Samples: <strong>{analytics.sample_count}</strong> · Anomaly Rate:{' '}
                    <strong>{analytics.anomaly_rate_pct}%</strong>
                    {analytics.metrics?.soil_moisture_pct && (
                      <>
                        {' '}
                        · Latest Moisture: <strong>{analytics.metrics.soil_moisture_pct.latest}%</strong> (avg{' '}
                        {analytics.metrics.soil_moisture_pct.avg}%)
                      </>
                    )}
                  </div>
                )}

                {canManage && (
                  <form onSubmit={handleIngestSample} style={{ marginTop: '1rem' }}>
                    <h4>Record Field Telemetry Reading</h4>
                    <div className="form-grid">
                      <label>
                        Soil Moisture (%)
                        <input
                          type="number"
                          step="0.1"
                          value={telemetryForm.soil_moisture_pct}
                          onChange={(e) => setTelemetryForm({ ...telemetryForm, soil_moisture_pct: e.target.value })}
                        />
                      </label>
                      <label>
                        Soil Temp (°C)
                        <input
                          type="number"
                          step="0.1"
                          value={telemetryForm.soil_temp_c}
                          onChange={(e) => setTelemetryForm({ ...telemetryForm, soil_temp_c: e.target.value })}
                        />
                      </label>
                      <label>
                        EC (dS/m)
                        <input
                          type="number"
                          step="0.01"
                          value={telemetryForm.soil_ec_ds_m}
                          onChange={(e) => setTelemetryForm({ ...telemetryForm, soil_ec_ds_m: e.target.value })}
                        />
                      </label>
                      <label>
                        Soil pH
                        <input
                          type="number"
                          step="0.1"
                          value={telemetryForm.soil_ph}
                          onChange={(e) => setTelemetryForm({ ...telemetryForm, soil_ph: e.target.value })}
                        />
                      </label>
                      <label>
                        Battery (%)
                        <input
                          type="number"
                          step="0.1"
                          value={telemetryForm.battery_pct}
                          onChange={(e) => setTelemetryForm({ ...telemetryForm, battery_pct: e.target.value })}
                        />
                      </label>
                      <label>
                        RSSI (dBm)
                        <input
                          type="number"
                          value={telemetryForm.rssi_dbm}
                          onChange={(e) => setTelemetryForm({ ...telemetryForm, rssi_dbm: e.target.value })}
                        />
                      </label>
                    </div>
                    <div className="form-actions">
                      <button type="submit" className="btn btn-primary" disabled={busy}>
                        Submit Reading
                      </button>
                    </div>
                  </form>
                )}

                {canManage && (
                  <form onSubmit={handleRecordCalibration} style={{ marginTop: '1rem', borderTop: '1px solid #e2e8f0', paddingTop: '0.85rem' }}>
                    <h4>Probe Calibration &amp; Offset Log (Current Offset: {selectedDevice.calibration_offset ?? 0})</h4>
                    <div className="form-grid">
                      <label>
                        Reference Lab Reading
                        <input
                          type="number"
                          step="0.01"
                          value={calForm.reference_reading}
                          onChange={(e) => setCalForm({ ...calForm, reference_reading: e.target.value })}
                        />
                      </label>
                      <label>
                        Raw Probe Reading
                        <input
                          type="number"
                          step="0.01"
                          value={calForm.measured_reading}
                          onChange={(e) => setCalForm({ ...calForm, measured_reading: e.target.value })}
                        />
                      </label>
                      <label>
                        Calibration Notes
                        <input
                          type="text"
                          placeholder="e.g. Lab gravimetric check"
                          value={calForm.notes}
                          onChange={(e) => setCalForm({ ...calForm, notes: e.target.value })}
                        />
                      </label>
                    </div>
                    <div className="form-actions">
                      <button type="submit" className="btn btn-secondary btn-sm" disabled={busy}>
                        Apply Calibration
                      </button>
                    </div>
                  </form>
                )}

                {calibrations.length > 0 && (
                  <div className="muted-sm" style={{ marginTop: '0.6rem' }}>
                    <strong>Recent Calibrations:</strong>{' '}
                    {calibrations
                      .slice(0, 3)
                      .map((c) => `Offset ${c.computed_offset} (ref ${c.reference_reading} vs ${c.measured_reading})`)
                      .join(' · ')}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {activeTab === 'readings' && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.8rem' }}>
            <h3>Telemetry History</h3>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <input
                type="checkbox"
                checked={anomaliesOnly}
                onChange={(e) => setAnomaliesOnly(e.target.checked)}
              />
              Anomalies Only
            </label>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Recorded</th>
                  <th>Node</th>
                  <th>Moisture %</th>
                  <th>Temp °C</th>
                  <th>EC</th>
                  <th>pH</th>
                  <th>Battery</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {readingsData.items.map((r) => (
                  <tr key={r.id}>
                    <td>{r.recorded_at?.slice(0, 19).replace('T', ' ')}</td>
                    <td>{r.device_name || r.device_uid}</td>
                    <td>{r.soil_moisture_pct ?? '—'}</td>
                    <td>{r.soil_temp_c ?? '—'}</td>
                    <td>{r.soil_ec_ds_m ?? '—'}</td>
                    <td>{r.soil_ph ?? '—'}</td>
                    <td>{r.battery_pct != null ? `${r.battery_pct}%` : '—'}</td>
                    <td>
                      {r.is_anomaly ? (
                        <span className="badge badge-danger" title={r.anomaly_reason || ''}>
                          Anomaly
                        </span>
                      ) : (
                        <span className="badge badge-success">Normal</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={readingsData.pagination} onPageChange={(p) => loadWorkspace(p)} />

          <div style={{ marginTop: '1rem', borderTop: '1px solid #e2e8f0', paddingTop: '0.85rem' }}>
            <h4>Edge LoRaWAN / MQTT Gateway Store-and-Forward Syncs</h4>
            {gatewaySyncs.length === 0 ? (
              <p className="muted-sm">No field edge gateway sync batches logged yet.</p>
            ) : (
              <div className="list-stack" style={{ marginTop: '0.5rem' }}>
                {gatewaySyncs.slice(0, 6).map((gw) => (
                  <div key={gw.id} className="list-item" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <strong>
                        <code>{gw.gateway_uid}</code> · Batch <code>{gw.sync_batch_uid}</code>
                      </strong>
                      <div className="muted-sm">
                        Ingested {gw.packets_ingested}/{gw.packets_received} packets · Anomalies: {gw.anomalies_detected} · Avg RSSI:{' '}
                        {gw.avg_rssi_dbm ?? '—'} dBm
                      </div>
                    </div>
                    <StatusBadge status={gw.status === 'completed' ? 'active' : 'warning'} label={gw.status} />
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'rules' && (
        <div className="split-grid">
          {canManage && (
            <form className="card" onSubmit={handleCreateRule}>
              <h3>Create Threshold Alert Rule</h3>
              <div className="form-grid">
                <label>
                  Farm *
                  <select
                    required
                    value={ruleForm.farm_id}
                    onChange={(e) => setRuleForm({ ...ruleForm, farm_id: e.target.value })}
                  >
                    <option value="">Select farm</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Rule Name *
                  <input
                    required
                    placeholder="Critical Dry Soil Moisture"
                    value={ruleForm.name}
                    onChange={(e) => setRuleForm({ ...ruleForm, name: e.target.value })}
                  />
                </label>
                <label>
                  Metric
                  <select
                    value={ruleForm.metric_key}
                    onChange={(e) => setRuleForm({ ...ruleForm, metric_key: e.target.value })}
                  >
                    <option value="soil_moisture_pct">Soil Moisture (%)</option>
                    <option value="soil_temp_c">Soil Temp (°C)</option>
                    <option value="soil_ec_ds_m">Soil EC (dS/m)</option>
                    <option value="soil_ph">Soil pH</option>
                    <option value="battery_pct">Battery (%)</option>
                  </select>
                </label>
                <label>
                  Operator
                  <select
                    value={ruleForm.operator}
                    onChange={(e) => setRuleForm({ ...ruleForm, operator: e.target.value })}
                  >
                    <option value="lt">Less than</option>
                    <option value="lte">Less or equal</option>
                    <option value="gt">Greater than</option>
                    <option value="gte">Greater or equal</option>
                    <option value="outside_range">Outside range</option>
                  </select>
                </label>
                <label>
                  Threshold Min
                  <input
                    type="number"
                    step="0.1"
                    value={ruleForm.threshold_min}
                    onChange={(e) => setRuleForm({ ...ruleForm, threshold_min: e.target.value })}
                  />
                </label>
                <label>
                  Threshold Max
                  <input
                    type="number"
                    step="0.1"
                    value={ruleForm.threshold_max}
                    onChange={(e) => setRuleForm({ ...ruleForm, threshold_max: e.target.value })}
                  />
                </label>
                <label>
                  Severity
                  <select
                    value={ruleForm.severity}
                    onChange={(e) => setRuleForm({ ...ruleForm, severity: e.target.value })}
                  >
                    <option value="info">Info</option>
                    <option value="warning">Warning</option>
                    <option value="critical">Critical</option>
                  </select>
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  Add Rule
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Active Threshold Rules</h3>
            {rules.length === 0 ? (
              <p className="muted">No threshold rules configured yet.</p>
            ) : (
              <div className="list-stack">
                {rules.map((rule) => (
                  <div
                    key={rule.id}
                    className="list-item"
                    style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                  >
                    <div>
                      <strong>{rule.name}</strong>
                      <div className="muted-sm">
                        <code>{rule.metric_key}</code> {rule.operator}{' '}
                        {rule.threshold_min != null ? `min=${rule.threshold_min}` : ''}{' '}
                        {rule.threshold_max != null ? `max=${rule.threshold_max}` : ''}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                      <StatusBadge status={rule.severity} />
                      {canManage && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleDeleteRule(rule.id)}
                          aria-label={`Delete rule ${rule.name}`}
                        >
                          <Trash2 size={14} />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            <h4 style={{ marginTop: '1rem' }}>Triggered Alert Incidents ({ruleAlerts.filter((a) => a.status === 'open').length} Open)</h4>
            {ruleAlerts.length === 0 ? (
              <p className="muted-sm">No threshold alert incidents recorded yet.</p>
            ) : (
              <div className="list-stack" style={{ marginTop: '0.5rem' }}>
                {ruleAlerts.slice(0, 8).map((ev) => (
                  <div
                    key={ev.id}
                    className="list-item"
                    style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}
                  >
                    <div>
                      <strong>{ev.rule_name || ev.metric_key}</strong>
                      <div className="muted-sm">{ev.message}</div>
                    </div>
                    <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                      <StatusBadge status={ev.status === 'resolved' ? 'active' : ev.severity} label={ev.status} />
                      {canManage && ev.status === 'open' && (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleRuleAlertStatus(ev.id, 'acknowledged')}
                        >
                          Acknowledge
                        </button>
                      )}
                      {canManage && ev.status !== 'resolved' && (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleRuleAlertStatus(ev.id, 'resolved')}
                        >
                          Resolve Alert
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'automations' && (
        <div className="split-grid">
          {canManage && (
            <form className="card" onSubmit={handleCreateAutomation}>
              <h3>Automated Field Trigger (Irrigation Bridge)</h3>
              <div className="form-grid">
                <label>
                  Farm *
                  <select
                    required
                    value={automationForm.farm_id}
                    onChange={(e) => setAutomationForm({ ...automationForm, farm_id: e.target.value })}
                  >
                    <option value="">Select farm</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Trigger Name *
                  <input
                    required
                    placeholder="Auto Drip Pulse below 28% moisture"
                    value={automationForm.name}
                    onChange={(e) => setAutomationForm({ ...automationForm, name: e.target.value })}
                  />
                </label>
                <label>
                  Device (Optional)
                  <select
                    value={automationForm.device_id}
                    onChange={(e) => setAutomationForm({ ...automationForm, device_id: e.target.value })}
                  >
                    <option value="">Any farm device</option>
                    {devicesData.items.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name} ({d.device_uid})
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Metric & Threshold
                  <div style={{ display: 'flex', gap: '0.4rem' }}>
                    <select
                      value={automationForm.operator}
                      onChange={(e) => setAutomationForm({ ...automationForm, operator: e.target.value })}
                    >
                      <option value="lt">&lt;</option>
                      <option value="lte">&lt;=</option>
                      <option value="gt">&gt;</option>
                      <option value="gte">&gt;=</option>
                    </select>
                    <input
                      type="number"
                      step="0.1"
                      required
                      value={automationForm.threshold_value}
                      onChange={(e) => setAutomationForm({ ...automationForm, threshold_value: e.target.value })}
                    />
                  </div>
                </label>
                <label>
                  Action Type
                  <select
                    value={automationForm.action_type}
                    onChange={(e) => setAutomationForm({ ...automationForm, action_type: e.target.value })}
                  >
                    <option value="auto_irrigate">Auto-Irrigate (Water Log)</option>
                    <option value="pump_shutoff">Pump Shutoff</option>
                    <option value="fertilizer_dosing_alert">Fertilizer Dosing Alert</option>
                    <option value="cold_storage_defrost">Cold Storage Defrost</option>
                  </select>
                </label>
                <label>
                  Dispatch Volume (Liters)
                  <input
                    type="number"
                    min="0"
                    value={automationForm.action_volume_liters}
                    onChange={(e) => setAutomationForm({ ...automationForm, action_volume_liters: e.target.value })}
                  />
                </label>
              </div>
              <div className="form-actions">
                <button type="submit" className="btn btn-primary" disabled={busy}>
                  Create Automation Trigger
                </button>
              </div>
            </form>
          )}

          <div className="card">
            <h3>Automation Rules & Execution History</h3>
            {automationSummary && (
              <p className="muted-sm" style={{ marginBottom: '0.7rem' }}>
                Active Triggers: <strong>{automationSummary.active_triggers}</strong> · Executed:{' '}
                <strong>{automationSummary.executed_actions}</strong> · Auto-Dispatched Water:{' '}
                <strong>{automationSummary.automated_water_liters} L</strong>
              </p>
            )}
            <div className="list-stack" style={{ marginBottom: '1rem' }}>
              {automations.map((auto) => (
                <div
                  key={auto.id}
                  className="list-item"
                  style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.6rem' }}
                >
                  <div>
                    <strong>{auto.name}</strong>
                    <div className="muted-sm">
                      {auto.trigger_metric} {auto.operator} {auto.threshold_value} → {auto.action_type} (
                      {auto.action_volume_liters} L) · Runs: {auto.execution_count}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                    <StatusBadge status={auto.is_active ? 'active' : 'paused'} />
                    {canManage && (
                      <>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleSimulateAutomation(auto.id)}
                        >
                          Simulate
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={() => handleToggleAutomation(auto)}
                        >
                          {auto.is_active ? 'Pause' : 'Enable'}
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
            <h4>Recent Executions</h4>
            <div className="list-stack">
              {automationExecutions.map((ex) => (
                <div key={ex.id} className="list-item">
                  <strong>{ex.trigger_name || ex.action_type}</strong> — <StatusBadge status={ex.status} />
                  <div className="muted-sm">{ex.summary}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
