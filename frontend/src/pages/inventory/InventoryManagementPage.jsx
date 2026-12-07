import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Package, Plus, ShoppingCart, Truck } from 'lucide-react';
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

const INITIAL_SEED = {
  farm_id: '',
  crop_name: '',
  variety_name: '',
  batch_number: '',
  quantity_on_hand: '25',
  unit: 'kg',
  reorder_level: '10',
  unit_cost: '85',
};

const INITIAL_FERT = {
  farm_id: '',
  product_name: '',
  category: 'npk_complex',
  npk_ratio: '19-19-19',
  batch_number: '',
  quantity_on_hand: '50',
  unit: 'kg',
  reorder_level: '20',
  unit_cost: '32',
  hazard_level: 'caution',
};

const INITIAL_SUPPLIER = {
  farm_id: '',
  name: '',
  contact_person: '',
  phone: '',
  supply_categories: 'Seeds, Fertilizers',
};

export default function InventoryManagementPage() {
  const { loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('inventory:manage');

  const [activeTab, setActiveTab] = useState('analytics');
  const [farms, setFarms] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  const [seedsData, setSeedsData] = useState({ items: [], pagination: null });
  const [seedsPage, setSeedsPage] = useState(1);
  const [fertsData, setFertsData] = useState({ items: [], pagination: null });
  const [fertsPage, setFertsPage] = useState(1);
  const [suppliersData, setSuppliersData] = useState({ items: [], pagination: null });
  const [ordersData, setOrdersData] = useState({ items: [], pagination: null });

  const [seedForm, setSeedForm] = useState(INITIAL_SEED);
  const [fertForm, setFertForm] = useState(INITIAL_FERT);
  const [supForm, setSupForm] = useState(INITIAL_SUPPLIER);
  const [showSeedForm, setShowSeedForm] = useState(false);
  const [showFertForm, setShowFertForm] = useState(false);
  const [showSupForm, setShowSupForm] = useState(false);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadBase = useCallback(async () => {
    setLoading(true);
    try {
      const [anaRes, farmsRes] = await Promise.all([
        apiClient.get('/inventory/analytics'),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
      ]);
      setAnalytics(anaRes.data.data);
      const farmItems = farmsRes.data.data.items || [];
      setFarms(farmItems);
      if (farmItems.length > 0) {
        const fId = String(farmItems[0].id);
        setSeedForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
        setFertForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
        setSupForm((prev) => ({ ...prev, farm_id: prev.farm_id || fId }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load inventory analytics.'));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadLists = useCallback(async () => {
    try {
      const [sRes, fRes, supRes, poRes] = await Promise.all([
        apiClient.get('/inventory/seeds', { params: { page: seedsPage, per_page: 10 } }),
        apiClient.get('/inventory/fertilizers', { params: { page: fertsPage, per_page: 10 } }),
        apiClient.get('/inventory/suppliers', { params: { page: 1, per_page: 25 } }),
        apiClient.get('/inventory/purchase-orders', { params: { page: 1, per_page: 25 } }),
      ]);
      setSeedsData(sRes.data.data);
      setFertsData(fRes.data.data);
      setSuppliersData(supRes.data.data);
      setOrdersData(poRes.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load inventory tables.'));
    }
  }, [seedsPage, fertsPage]);

  useEffect(() => {
    if (!authLoading) {
      loadBase();
    }
  }, [authLoading, loadBase]);

  useEffect(() => {
    if (!authLoading) {
      loadLists();
    }
  }, [authLoading, loadLists]);

  const handleCreateSeed = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/inventory/seeds', {
        ...seedForm,
        farm_id: Number(seedForm.farm_id),
        quantity_on_hand: Number(seedForm.quantity_on_hand),
        reorder_level: Number(seedForm.reorder_level),
        unit_cost: Number(seedForm.unit_cost),
      });
      setSuccess('Seed lot registered.');
      setShowSeedForm(false);
      await Promise.all([loadBase(), loadLists()]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to save seed lot.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleAdjustStock = async (kind, id, txType, qty) => {
    setError('');
    try {
      await apiClient.post(`/inventory/${kind}/${id}/adjust`, {
        transaction_type: txType,
        quantity: qty,
      });
      setSuccess('Stock balance updated.');
      await Promise.all([loadBase(), loadLists()]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to adjust stock.'));
    }
  };

  const handleCreateFert = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/inventory/fertilizers', {
        ...fertForm,
        farm_id: Number(fertForm.farm_id),
        quantity_on_hand: Number(fertForm.quantity_on_hand),
        reorder_level: Number(fertForm.reorder_level),
        unit_cost: Number(fertForm.unit_cost),
      });
      setSuccess('Fertilizer lot registered.');
      setShowFertForm(false);
      await Promise.all([loadBase(), loadLists()]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to save fertilizer lot.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateSupplier = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/inventory/suppliers', {
        ...supForm,
        farm_id: Number(supForm.farm_id),
      });
      setSuccess('Supplier added.');
      setShowSupForm(false);
      await Promise.all([loadBase(), loadLists()]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to create supplier.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handlePoAction = async (poId, action) => {
    setError('');
    try {
      await apiClient.post(`/inventory/purchase-orders/${poId}/${action}`);
      setSuccess(`Purchase order ${action} completed.`);
      await Promise.all([loadBase(), loadLists()]);
    } catch (err) {
      setError(extractErrorMessage(err, `Failed to ${action} purchase order.`));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading inputs, inventory & procurement console..." />;
  }

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Seeds, Fertilizers & Procurement</h1>
          <p className="muted">
            Track farm stock lots, monitor expiry/low-stock alerts, and receive supplier purchase orders.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`btn ${activeTab === 'analytics' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('analytics')}
          >
            Analytics & Alerts
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'seeds' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('seeds')}
          >
            Seeds
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'fertilizers' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('fertilizers')}
          >
            Fertilizers
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'procurement' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('procurement')}
          >
            Suppliers & POs
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      {analytics && (
        <section className="stats-grid">
          <StatCard
            title="Total Inventory Value"
            value={`₹${Number(analytics.total_inventory_value).toLocaleString()}`}
            subtitle={`${analytics.seed_count} seed lots | ${analytics.fertilizer_count} fertilizer lots`}
            icon={Package}
          />
          <StatCard
            title="Low / Out of Stock"
            value={analytics.low_stock_count}
            subtitle={`${analytics.expired_count} expired items`}
            icon={AlertTriangle}
          />
          <StatCard
            title="Active Suppliers"
            value={analytics.supplier_count}
            subtitle={`${analytics.open_purchase_orders} open POs`}
            icon={Truck}
          />
          <StatCard
            title="Received PO Spend"
            value={`₹${Number(analytics.received_po_spend).toLocaleString()}`}
            subtitle="Verified deliveries"
            icon={ShoppingCart}
          />
        </section>
      )}

      {activeTab === 'analytics' && analytics && (
        <div className="two-col-grid">
          <section className="card">
            <h2>Low Stock & Expiry Alerts ({analytics.alerts?.total_alerts ?? 0})</h2>
            <div className="list-stack">
              {(analytics.alerts?.low_or_out_of_stock || []).map((item) => (
                <div key={`${item.item_type}-${item.id}`} className="list-row">
                  <div>
                    <strong>{item.label} ({item.sku_code})</strong>
                    <div className="muted-sm">
                      Remaining: {item.quantity_on_hand} {item.unit} (Reorder at {item.reorder_level})
                    </div>
                  </div>
                  <StatusBadge status={item.stock_status} />
                </div>
              ))}
              {(analytics.alerts?.expiring_or_expired || []).map((item) => (
                <div key={`exp-${item.item_type}-${item.id}`} className="list-row">
                  <div>
                    <strong>Expiring: {item.label}</strong>
                    <div className="muted-sm">Batch {item.batch_number} • Expiry: {item.expiry_date}</div>
                  </div>
                  <StatusBadge status="expired" label={item.expiry_date} />
                </div>
              ))}
              {analytics.alerts?.total_alerts === 0 && <p className="muted">All inventory stocks are healthy.</p>}
            </div>
          </section>

          <section className="card">
            <h2>Fertilizer Category Valuation</h2>
            <div className="list-stack">
              {Object.entries(analytics.fertilizer_category_breakdown || {}).map(([cat, stats]) => (
                <div key={cat} className="list-row">
                  <strong>{cat.replace('_', ' ')}</strong>
                  <span>{stats.count} lot(s) • ₹{Number(stats.total_value).toLocaleString()}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      {activeTab === 'seeds' && (
        <section className="card">
          <div className="card-header">
            <h2>Seed Lots</h2>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowSeedForm((v) => !v)}>
                <Plus size={16} /> Add Seed Lot
              </button>
            )}
          </div>
          {showSeedForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateSeed}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Farm *</span>
                  <select required value={seedForm.farm_id} onChange={(e) => setSeedForm({ ...seedForm, farm_id: e.target.value })}>
                    {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </label>
                <label className="field">
                  <span>Crop *</span>
                  <input type="text" required value={seedForm.crop_name} onChange={(e) => setSeedForm({ ...seedForm, crop_name: e.target.value })} />
                </label>
                <label className="field">
                  <span>Variety *</span>
                  <input type="text" required value={seedForm.variety_name} onChange={(e) => setSeedForm({ ...seedForm, variety_name: e.target.value })} />
                </label>
                <label className="field">
                  <span>Batch Number *</span>
                  <input type="text" required value={seedForm.batch_number} onChange={(e) => setSeedForm({ ...seedForm, batch_number: e.target.value })} />
                </label>
                <label className="field">
                  <span>Quantity ({seedForm.unit}) *</span>
                  <input type="number" required value={seedForm.quantity_on_hand} onChange={(e) => setSeedForm({ ...seedForm, quantity_on_hand: e.target.value })} />
                </label>
                <label className="field">
                  <span>Unit Cost (₹)</span>
                  <input type="number" value={seedForm.unit_cost} onChange={(e) => setSeedForm({ ...seedForm, unit_cost: e.target.value })} />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>Save Seed Lot</button>
            </form>
          )}
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Crop & Variety</th>
                  <th>On Hand</th>
                  <th>Value</th>
                  <th>Status</th>
                  {canManage && <th>Quick Adjust</th>}
                </tr>
              </thead>
              <tbody>
                {(seedsData.items || []).map((s) => (
                  <tr key={s.id}>
                    <td>{s.sku_code}</td>
                    <td>{s.crop_name} — {s.variety_name}</td>
                    <td>{s.quantity_on_hand} {s.unit}</td>
                    <td>₹{Number(s.total_value).toLocaleString()}</td>
                    <td><StatusBadge status={s.stock_status} /></td>
                    {canManage && (
                      <td className="action-row">
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleAdjustStock('seeds', s.id, 'stock_in', 10)}>
                          +10
                        </button>
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleAdjustStock('seeds', s.id, 'sowing_issue', 5)}>
                          Issue 5
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={seedsData.pagination} onPageChange={setSeedsPage} />
        </section>
      )}

      {activeTab === 'fertilizers' && (
        <section className="card">
          <div className="card-header">
            <h2>Fertilizers & Inputs</h2>
            {canManage && (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowFertForm((v) => !v)}>
                <Plus size={16} /> Add Fertilizer
              </button>
            )}
          </div>
          {showFertForm && canManage && (
            <form className="form-stack card-inset" onSubmit={handleCreateFert}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Farm *</span>
                  <select required value={fertForm.farm_id} onChange={(e) => setFertForm({ ...fertForm, farm_id: e.target.value })}>
                    {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </label>
                <label className="field">
                  <span>Product Name *</span>
                  <input type="text" required value={fertForm.product_name} onChange={(e) => setFertForm({ ...fertForm, product_name: e.target.value })} />
                </label>
                <label className="field">
                  <span>NPK Ratio</span>
                  <input type="text" value={fertForm.npk_ratio} onChange={(e) => setFertForm({ ...fertForm, npk_ratio: e.target.value })} />
                </label>
                <label className="field">
                  <span>Batch Number *</span>
                  <input type="text" required value={fertForm.batch_number} onChange={(e) => setFertForm({ ...fertForm, batch_number: e.target.value })} />
                </label>
                <label className="field">
                  <span>Quantity *</span>
                  <input type="number" required value={fertForm.quantity_on_hand} onChange={(e) => setFertForm({ ...fertForm, quantity_on_hand: e.target.value })} />
                </label>
                <label className="field">
                  <span>Unit Cost (₹)</span>
                  <input type="number" value={fertForm.unit_cost} onChange={(e) => setFertForm({ ...fertForm, unit_cost: e.target.value })} />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>Save Fertilizer</button>
            </form>
          )}
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Product (NPK)</th>
                  <th>On Hand</th>
                  <th>Hazard</th>
                  <th>Status</th>
                  {canManage && <th>Quick Apply</th>}
                </tr>
              </thead>
              <tbody>
                {(fertsData.items || []).map((f) => (
                  <tr key={f.id}>
                    <td>{f.sku_code}</td>
                    <td>{f.product_name} {f.npk_ratio ? `(${f.npk_ratio})` : ''}</td>
                    <td>{f.quantity_on_hand} {f.unit}</td>
                    <td>{f.hazard_level}</td>
                    <td><StatusBadge status={f.stock_status} /></td>
                    {canManage && (
                      <td className="action-row">
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleAdjustStock('fertilizers', f.id, 'field_use', 5)}>
                          Apply 5
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={fertsData.pagination} onPageChange={setFertsPage} />
        </section>
      )}

      {activeTab === 'procurement' && (
        <div className="page-stack">
          <section className="card">
            <div className="card-header">
              <h2>Registered Suppliers</h2>
              {canManage && (
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowSupForm((v) => !v)}>
                  <Plus size={16} /> New Supplier
                </button>
              )}
            </div>
            {showSupForm && canManage && (
              <form className="form-stack card-inset" onSubmit={handleCreateSupplier}>
                <div className="form-grid-3">
                  <label className="field">
                    <span>Farm *</span>
                    <select required value={supForm.farm_id} onChange={(e) => setSupForm({ ...supForm, farm_id: e.target.value })}>
                      {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                    </select>
                  </label>
                  <label className="field">
                    <span>Supplier Name *</span>
                    <input type="text" required value={supForm.name} onChange={(e) => setSupForm({ ...supForm, name: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>Categories</span>
                    <input type="text" value={supForm.supply_categories} onChange={(e) => setSupForm({ ...supForm, supply_categories: e.target.value })} />
                  </label>
                </div>
                <button type="submit" className="btn btn-primary" disabled={submitting}>Save Supplier</button>
              </form>
            )}
            <div className="list-stack">
              {(suppliersData.items || []).map((s) => (
                <div key={s.id} className="list-row">
                  <div>
                    <strong>{s.name} ({s.supplier_code})</strong>
                    <div className="muted-sm">{s.supply_categories || 'General Inputs'} • {s.phone || 'No phone'}</div>
                  </div>
                  <StatusBadge status={s.is_active ? 'active' : 'inactive'} />
                </div>
              ))}
            </div>
          </section>

          <section className="card">
            <h2>Purchase Orders</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>PO Number</th>
                    <th>Supplier</th>
                    <th>Order Date</th>
                    <th>Total Amount</th>
                    <th>Status</th>
                    {canManage && <th>Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {(ordersData.items || []).map((po) => (
                    <tr key={po.id}>
                      <td>{po.po_number}</td>
                      <td>{po.supplier_name}</td>
                      <td>{po.order_date}</td>
                      <td>₹{Number(po.total_amount).toLocaleString()}</td>
                      <td><StatusBadge status={po.status} /></td>
                      {canManage && (
                        <td className="action-row">
                          {(po.status === 'draft' || po.status === 'ordered') && (
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              onClick={() => handlePoAction(po.id, 'receive')}
                            >
                              <CheckCircle2 size={14} /> Receive Stock
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
