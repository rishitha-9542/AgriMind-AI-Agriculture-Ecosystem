import { useCallback, useEffect, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { extractErrorMessage } from '../../api/client';
import { securityComplianceApi } from '../../api/securityCompliance';
import DataTable from '../../components/common/DataTable';
import { ErrorAlert, LoadingState, StatCard, StatusBadge, SuccessAlert } from '../../components/common/UiComponents';

export default function SecurityCompliancePage() {
  const [consents, setConsents] = useState([]);
  const [keys, setKeys] = useState([]);
  const [issuedToken, setIssuedToken] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const [cForm, setCForm] = useState({ purpose_code: 'crop_insurance_claim', recipient_party: 'AIC Crop Insurance' });
  const [kForm, setKForm] = useState({ label: 'Field Weather Sync', scope: 'iot:read' });

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [cRes, kRes] = await Promise.all([
        securityComplianceApi.listConsents(),
        securityComplianceApi.listApiKeys(),
      ]);
      setConsents(cRes.data?.data?.items || []);
      setKeys(kRes.data?.data?.items || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleGrant = async (e) => {
    e.preventDefault();
    try {
      await securityComplianceApi.grantConsent(cForm);
      setNotice('DPDP consent recorded.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleRevokeConsent = async (id) => {
    try {
      await securityComplianceApi.revokeConsent(id);
      setNotice('Consent revoked.');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleIssueKey = async (e) => {
    e.preventDefault();
    try {
      const res = await securityComplianceApi.issueApiKey({ label: kForm.label, scopes: [kForm.scope] });
      setIssuedToken(res.data?.data?.raw_token_once || '');
      setNotice('Scoped API key issued (copy token now; hashed at rest).');
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingState message="Loading privacy consents and API keys..." />;

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>Privacy Consents (DPDP) &amp; Scoped API Keys</h1>
          <p className="muted">Farmer data-sharing governance, consent revocation &amp; least-privilege API tokens.</p>
        </div>
      </div>
      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={notice} onDismiss={() => setNotice('')} />
      {issuedToken && (
        <div className="card">
          <strong>One-Time API Token:</strong> <code>{issuedToken}</code>
        </div>
      )}

      <div className="stats-grid">
        <StatCard title="Active Consents" value={consents.filter((c) => c.granted).length} icon={ShieldCheck} />
        <StatCard title="Active API Keys" value={keys.filter((k) => k.is_active).length} />
      </div>

      <div className="grid-2">
        <form className="card form-grid" onSubmit={handleGrant}>
          <h3>Grant Data Sharing Consent</h3>
          <label>Purpose Code <input value={cForm.purpose_code} onChange={(e) => setCForm({ ...cForm, purpose_code: e.target.value })} required /></label>
          <label>Recipient Party <input value={cForm.recipient_party} onChange={(e) => setCForm({ ...cForm, recipient_party: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Record Consent</button>
        </form>

        <form className="card form-grid" onSubmit={handleIssueKey}>
          <h3>Issue Scoped API Key</h3>
          <label>Label <input value={kForm.label} onChange={(e) => setKForm({ ...kForm, label: e.target.value })} required /></label>
          <label>Scope <input value={kForm.scope} onChange={(e) => setKForm({ ...kForm, scope: e.target.value })} required /></label>
          <button type="submit" className="btn btn-primary">Generate Scoped Key</button>
        </form>
      </div>

      <div className="card">
        <h3>DPDP Consent Ledger</h3>
        <DataTable
          rows={consents}
          columns={[
            { key: 'purpose_code', label: 'Purpose' },
            { key: 'recipient_party', label: 'Recipient' },
            { key: 'granted', label: 'Status', render: (r) => <StatusBadge status={r.granted ? 'active' : 'revoked'} label={r.granted ? 'granted' : 'revoked'} /> },
            {
              key: 'rev',
              label: 'Action',
              sortable: false,
              render: (r) =>
                r.granted ? (
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleRevokeConsent(r.id)}>
                    Revoke
                  </button>
                ) : null,
            },
          ]}
        />
      </div>
    </div>
  );
}
