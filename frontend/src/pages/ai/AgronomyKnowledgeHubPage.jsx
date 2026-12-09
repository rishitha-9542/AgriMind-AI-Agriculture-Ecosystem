import { useCallback, useEffect, useState } from 'react';
import { Sprout, Wrench } from 'lucide-react';
import { extractErrorMessage } from '../../api/client';
import { knowledgeHubApi } from '../../api/knowledgeHub';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard } from '../../components/common/UiComponents';
import { formatInr } from '../../utils/formatters';

export default function AgronomyKnowledgeHubPage() {
  const [crops, setCrops] = useState([]);
  const [commodities, setCommodities] = useState([]);
  const [zones, setZones] = useState([]);
  const [equipment, setEquipment] = useState([]);
  const [tab, setTab] = useState('crops');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [cRes, mRes, zRes, eRes] = await Promise.all([
        knowledgeHubApi.listCrops(),
        knowledgeHubApi.listCommodities(),
        knowledgeHubApi.listAgroZones(),
        knowledgeHubApi.listEquipmentSpecs(),
      ]);
      setCrops(cRes.data?.data?.items || []);
      setCommodities(mRes.data?.data?.items || []);
      setZones(zRes.data?.data?.items || []);
      setEquipment(eRes.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  if (loading) return <LoadingState message="Loading agronomy encyclopedia and standards..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Agronomy Knowledge &amp; Standards Hub</h1>
          <p className="muted">45-crop physiological database, AGMARK/EU MRL standards, agro-climatic zones &amp; machinery TCO specs.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="stats-grid">
        <StatCard title="Crop Profiles" value={crops.length} icon={Sprout} />
        <StatCard title="Commodity Standards" value={commodities.length} />
        <StatCard title="Agro-Climatic Zones" value={zones.length} />
        <StatCard title="Machinery Models" value={equipment.length} icon={Wrench} />
      </div>

      <div className="tabs-row">
        <button type="button" className={`tab-btn ${tab === 'crops' ? 'active' : ''}`} onClick={() => setTab('crops')}>Crop Encyclopedia</button>
        <button type="button" className={`tab-btn ${tab === 'commodities' ? 'active' : ''}`} onClick={() => setTab('commodities')}>AGMARK &amp; HSN</button>
        <button type="button" className={`tab-btn ${tab === 'zones' ? 'active' : ''}`} onClick={() => setTab('zones')}>Agro-Climatic Zones</button>
        <button type="button" className={`tab-btn ${tab === 'equipment' ? 'active' : ''}`} onClick={() => setTab('equipment')}>Machinery Specs</button>
      </div>

      {tab === 'crops' && (
        <div className="card">
          <DataTable
            rows={crops}
            rowKey="crop_key"
            exportFilename="crop-agronomy-catalog.csv"
            columns={[
              { key: 'crop_key', label: 'Crop' },
              { key: 'botanical_name', label: 'Botanical Name' },
              { key: 'category', label: 'Category' },
              { key: 'gdd_maturity', label: 'GDD Maturity' },
              { key: 'seasonal_water_mm', label: 'Water (mm)' },
              { key: 'max_ec_threshold_ds_m', label: 'Max EC (dS/m)' },
            ]}
          />
        </div>
      )}

      {tab === 'commodities' && (
        <div className="card">
          <DataTable
            rows={commodities}
            rowKey="commodity_key"
            exportFilename="commodity-standards.csv"
            columns={[
              { key: 'commodity_key', label: 'Commodity' },
              { key: 'hsn_code', label: 'HSN' },
              { key: 'gst_rate_pct', label: 'GST %' },
              { key: 'max_moisture_pct', label: 'Max Moist %' },
              { key: 'max_foreign_matter_pct', label: 'Max FM %' },
            ]}
          />
        </div>
      )}

      {tab === 'zones' && (
        <div className="card">
          <DataTable
            rows={zones}
            rowKey="zone_code"
            columns={[
              { key: 'zone_name', label: 'Zone' },
              { key: 'mean_annual_rainfall_mm', label: 'Rainfall (mm)' },
              { key: 'dominant_soil', label: 'Dominant Soil' },
              { key: 'primary_climate_risk', label: 'Key Risk' },
            ]}
          />
        </div>
      )}

      {tab === 'equipment' && (
        <div className="card">
          <DataTable
            rows={equipment}
            rowKey="model_code"
            columns={[
              { key: 'model_code', label: 'Model' },
              { key: 'name', label: 'Implement / Tractor' },
              { key: 'rated_kw', label: 'kW' },
              { key: 'field_capacity_ha_hr', label: 'ha/hr' },
              { key: 'capex_inr', label: 'Capex', render: (r) => formatInr(r.capex_inr, 0) },
            ]}
          />
        </div>
      )}
    </div>
  );
}
