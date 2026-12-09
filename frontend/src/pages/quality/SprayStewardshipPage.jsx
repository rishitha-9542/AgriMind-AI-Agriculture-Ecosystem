import { useMemo, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { CROP_PROTECTION_MATRIX, checkPhiCompliance } from '../../data/pesticideRotationCatalog';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';

export default function SprayStewardshipPage() {
  const [moleculeCode, setMoleculeCode] = useState(CROP_PROTECTION_MATRIX[0].moleculeCode);
  const [sprayDate, setSprayDate] = useState('2026-12-01');
  const [harvestDate, setHarvestDate] = useState('2026-12-10');
  const [classFilter, setClassFilter] = useState('');

  const phiResult = useMemo(
    () => checkPhiCompliance({ moleculeCode, sprayDateIso: sprayDate, harvestDateIso: harvestDate }),
    [moleculeCode, sprayDate, harvestDate],
  );

  const filtered = useMemo(
    () => CROP_PROTECTION_MATRIX.filter((m) => (!classFilter ? true : m.pesticideClass === classFilter)),
    [classFilter],
  );

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <span className="eyebrow">Codex/EU MRL & Resistance Stewardship</span>
          <h1>Spray PHI & FRAC/IRAC Rotation Advisor</h1>
          <p>Validate Pre-Harvest Intervals, EU/Codex MRL residue limits, and Mode-of-Action rotation before spraying.</p>
        </div>
        <ShieldCheck size={28} />
      </div>

      <div className="stats-grid">
        <StatCard label="Registered Active Ingredients" value={CROP_PROTECTION_MATRIX.length} />
        <StatCard label="Zero-PHI Bio-Control Options" value={CROP_PROTECTION_MATRIX.filter((m) => m.phiDays === 0).length} />
        <StatCard label="Selected Molecule PHI" value={`${phiResult.phiDays ?? 0} days`} />
      </div>

      {phiResult.valid ? (
        <SuccessAlert message={`PHI Compliant (${phiResult.moaGroup}): Earliest safe harvest ${phiResult.earliestSafeDate}.`} />
      ) : (
        <ErrorAlert message={`PHI Violation Risk (${phiResult.moaGroup}): Wait until ${phiResult.earliestSafeDate} before harvest.`} />
      )}

      <div className="panel form-grid">
        <label className="field">
          <span>Active Molecule</span>
          <select value={moleculeCode} onChange={(e) => setMoleculeCode(e.target.value)}>
            {CROP_PROTECTION_MATRIX.map((m) => (
              <option key={m.moleculeCode} value={m.moleculeCode}>{m.formulationName} ({m.moaGroup})</option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Spray Date</span>
          <input type="date" value={sprayDate} onChange={(e) => setSprayDate(e.target.value)} />
        </label>
        <label className="field">
          <span>Planned Harvest Date</span>
          <input type="date" value={harvestDate} onChange={(e) => setHarvestDate(e.target.value)} />
        </label>
        <label className="field">
          <span>Filter Class</span>
          <select value={classFilter} onChange={(e) => setClassFilter(e.target.value)}>
            <option value="">All Classes</option>
            <option value="fungicide">Fungicide</option>
            <option value="insecticide">Insecticide</option>
            <option value="bio_fungicide">Bio-Fungicide</option>
            <option value="bio_insecticide">Bio-Insecticide</option>
            <option value="miticide">Miticide</option>
          </select>
        </label>
      </div>

      <DataTable
        title="MRL, PHI & MoA Stewardship Matrix"
        rows={filtered}
        columns={[
          { key: 'formulationName', header: 'Formulation' },
          { key: 'moaGroup', header: 'FRAC/IRAC/HRAC' },
          { key: 'phiDays', header: 'PHI (Days)' },
          { key: 'codexEuMrlPpm', header: 'MRL (ppm)' },
          { key: 'pollinatorRisk', header: 'Bee Hazard', render: (r) => <StatusBadge value={r.pollinatorRisk} /> },
          { key: 'stewardshipGuideline', header: 'Stewardship Note' },
        ]}
      />
    </div>
  );
}
