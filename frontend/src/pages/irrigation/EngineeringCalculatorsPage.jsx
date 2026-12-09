import { useState } from 'react';
import { Compass } from 'lucide-react';
import apiClient, { extractErrorMessage } from '../../api/client';
import { ErrorAlert } from '../../components/common/UiComponents';

export default function EngineeringCalculatorsPage() {
  const [tool, setTool] = useState('penman-et0');
  const [et0, setEt0] = useState({ t_min_c: 19, t_max_c: 34, rh_min_pct: 32, rh_max_pct: 78, wind_speed_2m_ms: 2.2 });
  const [pump, setPump] = useState({ total_flow_lps: 5.5, static_lift_m: 18, operating_pressure_bar: 1.5, mainline_diameter_mm: 75, mainline_length_m: 160 });
  const [salinity, setSalinity] = useState({ ec_soil_ds_m: 2.8, na_meq_l: 22, ca_meq_l: 1.5, mg_meq_l: 0.8 });
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const runCalc = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = tool === 'penman-et0' ? et0 : tool === 'pump-hydraulics' ? pump : salinity;
      const res = await apiClient.post(`/calculators/${tool}`, payload);
      setResult(res.data?.data || null);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Precision Engineering &amp; Physics Studio</h1>
          <p className="muted">Interactive FAO-56 Penman ET₀, Drip Pump TDH Sizing &amp; Soil Salinity Gypsum Calculators.</p>
        </div>
        <Compass size={24} />
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="tabs-row">
        <button type="button" className={`tab-btn ${tool === 'penman-et0' ? 'active' : ''}`} onClick={() => { setTool('penman-et0'); setResult(null); }}>Penman-Monteith ET₀</button>
        <button type="button" className={`tab-btn ${tool === 'pump-hydraulics' ? 'active' : ''}`} onClick={() => { setTool('pump-hydraulics'); setResult(null); }}>Drip Pump Hydraulics</button>
        <button type="button" className={`tab-btn ${tool === 'salinity-gypsum' ? 'active' : ''}`} onClick={() => { setTool('salinity-gypsum'); setResult(null); }}>Salinity &amp; Gypsum</button>
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={runCalc}>
          {tool === 'penman-et0' && (
            <>
              <h3>FAO-56 Penman-Monteith Parameters</h3>
              <label>Tmin (°C) <input type="number" step="0.5" value={et0.t_min_c} onChange={(e) => setEt0({ ...et0, t_min_c: Number(e.target.value) })} /></label>
              <label>Tmax (°C) <input type="number" step="0.5" value={et0.t_max_c} onChange={(e) => setEt0({ ...et0, t_max_c: Number(e.target.value) })} /></label>
              <label>Wind 2m (m/s) <input type="number" step="0.2" value={et0.wind_speed_2m_ms} onChange={(e) => setEt0({ ...et0, wind_speed_2m_ms: Number(e.target.value) })} /></label>
            </>
          )}
          {tool === 'pump-hydraulics' && (
            <>
              <h3>Pump &amp; Mainline Hydraulics</h3>
              <label>Flow (L/s) <input type="number" step="0.5" value={pump.total_flow_lps} onChange={(e) => setPump({ ...pump, total_flow_lps: Number(e.target.value) })} /></label>
              <label>Static Lift (m) <input type="number" value={pump.static_lift_m} onChange={(e) => setPump({ ...pump, static_lift_m: Number(e.target.value) })} /></label>
              <label>Pipe Diameter (mm) <input type="number" value={pump.mainline_diameter_mm} onChange={(e) => setPump({ ...pump, mainline_diameter_mm: Number(e.target.value) })} /></label>
            </>
          )}
          {tool === 'salinity-gypsum' && (
            <>
              <h3>Soil Salinity &amp; Sodicity</h3>
              <label>Soil EC (dS/m) <input type="number" step="0.1" value={salinity.ec_soil_ds_m} onChange={(e) => setSalinity({ ...salinity, ec_soil_ds_m: Number(e.target.value) })} /></label>
              <label>Na (meq/L) <input type="number" step="0.5" value={salinity.na_meq_l} onChange={(e) => setSalinity({ ...salinity, na_meq_l: Number(e.target.value) })} /></label>
              <label>Ca (meq/L) <input type="number" step="0.5" value={salinity.ca_meq_l} onChange={(e) => setSalinity({ ...salinity, ca_meq_l: Number(e.target.value) })} /></label>
            </>
          )}
          <button type="submit" className="btn btn-primary">Compute Engineering Output</button>
        </form>

        <div className="card">
          <h3>Solver Output</h3>
          {result ? (
            <pre className="json-preview">{JSON.stringify(result, null, 2)}</pre>
          ) : (
            <p className="muted-sm">Submit parameters to run deterministic physical &amp; agronomic equations.</p>
          )}
        </div>
      </div>
    </div>
  );
}
