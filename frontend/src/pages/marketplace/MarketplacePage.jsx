import { useCallback, useEffect, useState } from 'react';
import { CreditCard, PackageCheck, Plus, ShoppingBag, Store } from 'lucide-react';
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

const INITIAL_LISTING = {
  farm_id: '',
  title: '',
  crop_name: '',
  category: 'grains',
  quality_grade: 'Grade A',
  available_quantity: '200',
  min_order_quantity: '10',
  unit: 'kg',
  price_per_unit: '55',
  is_organic_certified: false,
};

export default function MarketplacePage() {
  const { user, loading: authLoading, hasPermission } = useAuth();
  const canSell = hasPermission('marketplace:sell');
  const canBuy = hasPermission('marketplace:buy');

  const [activeTab, setActiveTab] = useState('catalog');
  const [farms, setFarms] = useState([]);
  const [listingsData, setListingsData] = useState({ items: [], pagination: null });
  const [listingsPage, setListingsPage] = useState(1);
  const [ordersData, setOrdersData] = useState({ items: [], pagination: null });
  const [ordersPage, setOrdersPage] = useState(1);
  const [paymentsData, setPaymentsData] = useState({ items: [], pagination: null });

  const [searchQuery, setSearchQuery] = useState('');
  const [organicOnly, setOrganicOnly] = useState(false);

  const [listingForm, setListingForm] = useState(INITIAL_LISTING);
  const [showListingForm, setShowListingForm] = useState(false);

  const [checkoutTarget, setCheckoutTarget] = useState(null);
  const [orderQty, setOrderQty] = useState('25');
  const [deliveryAddress, setDeliveryAddress] = useState('');

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadListings = useCallback(async (page) => {
    try {
      const res = await apiClient.get('/marketplace/listings', {
        params: {
          page,
          per_page: 12,
          search: searchQuery || undefined,
          organic_only: organicOnly ? 'true' : undefined,
        },
      });
      setListingsData(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load marketplace catalog.'));
    }
  }, [searchQuery, organicOnly]);

  const loadOrdersAndPayments = useCallback(async (page) => {
    try {
      const [ordRes, payRes, farmsRes] = await Promise.all([
        apiClient.get('/marketplace/orders', { params: { page, per_page: 10 } }),
        apiClient.get('/marketplace/payments', { params: { page: 1, per_page: 20 } }),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
      ]);
      setOrdersData(ordRes.data.data);
      setPaymentsData(payRes.data.data);
      const farmItems = farmsRes.data.data.items || [];
      setFarms(farmItems);
      if (farmItems.length > 0) {
        setListingForm((prev) => ({ ...prev, farm_id: prev.farm_id || String(farmItems[0].id) }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load marketplace orders & payments.'));
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      Promise.all([loadListings(listingsPage), loadOrdersAndPayments(ordersPage)]).finally(() =>
        setLoading(false)
      );
    }
  }, [authLoading, listingsPage, ordersPage, loadListings, loadOrdersAndPayments]);

  const handleCreateListing = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/marketplace/listings', {
        ...listingForm,
        farm_id: listingForm.farm_id ? Number(listingForm.farm_id) : null,
        available_quantity: Number(listingForm.available_quantity),
        min_order_quantity: Number(listingForm.min_order_quantity),
        price_per_unit: Number(listingForm.price_per_unit),
      });
      setSuccess('Harvest produce published to marketplace.');
      setShowListingForm(false);
      setListingForm((prev) => ({ ...INITIAL_LISTING, farm_id: prev.farm_id }));
      await loadListings(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to publish listing.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handlePlaceOrder = async (e) => {
    e.preventDefault();
    if (!checkoutTarget) return;
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/marketplace/orders', {
        items: [{ listing_id: checkoutTarget.id, quantity: Number(orderQty) }],
        delivery_address: deliveryAddress || null,
      });
      setSuccess(`Order placed for ${orderQty} ${checkoutTarget.unit} of ${checkoutTarget.crop_name}.`);
      setCheckoutTarget(null);
      setActiveTab('orders');
      await Promise.all([loadListings(listingsPage), loadOrdersAndPayments(1)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Order checkout failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleOrderTransition = async (orderId, status) => {
    setError('');
    try {
      await apiClient.post(`/marketplace/orders/${orderId}/transition`, { status });
      setSuccess(`Order updated to ${status}.`);
      await Promise.all([loadListings(listingsPage), loadOrdersAndPayments(ordersPage)]);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update order status.'));
    }
  };

  const handlePayOrder = async (orderId) => {
    setError('');
    try {
      await apiClient.post(`/marketplace/orders/${orderId}/pay`, { payment_method: 'upi' });
      setSuccess('Order payment confirmed.');
      setActiveTab('payments');
      await loadOrdersAndPayments(ordersPage);
    } catch (err) {
      setError(extractErrorMessage(err, 'Payment failed.'));
    }
  };

  const handleSettlePayout = async (paymentId) => {
    setError('');
    try {
      await apiClient.post(`/marketplace/payments/${paymentId}/settle`, {});
      setSuccess('Farmer settlement completed.');
      await loadOrdersAndPayments(ordersPage);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to settle farmer payout.'));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading farmer-to-buyer marketplace..." />;
  }

  const listings = listingsData.items || [];
  const orders = ordersData.items || [];
  const payments = paymentsData.items || [];

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Farmer-to-Buyer Marketplace</h1>
          <p className="muted">
            Publish graded harvest lots directly to buyers, manage fulfillment, and track farmer payouts.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`btn ${activeTab === 'catalog' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('catalog')}
          >
            Produce Catalog
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'orders' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('orders')}
          >
            Orders ({orders.length})
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'payments' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('payments')}
          >
            Payments & Payouts
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <section className="stats-grid">
        <StatCard title="Active Listings" value={listingsData.pagination?.total ?? listings.length} subtitle="Verified farm produce" icon={Store} />
        <StatCard title="Orders Tracked" value={ordersData.pagination?.total ?? orders.length} subtitle="Buyer & seller trades" icon={ShoppingBag} />
        <StatCard
          title="Transactions Paid"
          value={payments.length}
          subtitle={`₹${payments.reduce((a, p) => a + Number(p.gross_amount || 0), 0).toLocaleString()} gross`}
          icon={CreditCard}
        />
        <StatCard
          title="Farmer Net Payouts"
          value={`₹${payments.reduce((a, p) => a + Number(p.net_seller_payout || 0), 0).toLocaleString()}`}
          subtitle="After 2% marketplace fee"
          icon={PackageCheck}
        />
      </section>

      {activeTab === 'catalog' && (
        <section className="card">
          <div className="card-header">
            <h2>Produce Catalog</h2>
            <div className="action-row">
              <input
                type="search"
                placeholder="Search crop or variety..."
                value={searchQuery}
                onChange={(e) => { setSearchQuery(e.target.value); setListingsPage(1); }}
              />
              <label className="filter-toggle">
                <input type="checkbox" checked={organicOnly} onChange={(e) => { setOrganicOnly(e.target.checked); setListingsPage(1); }} />
                Organic Only
              </label>
              {canSell && (
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowListingForm((v) => !v)}>
                  <Plus size={16} /> Publish Produce
                </button>
              )}
            </div>
          </div>

          {showListingForm && canSell && (
            <form className="form-stack card-inset" onSubmit={handleCreateListing}>
              <div className="form-grid-3">
                <label className="field">
                  <span>Listing Title *</span>
                  <input type="text" required value={listingForm.title} onChange={(e) => setListingForm({ ...listingForm, title: e.target.value })} placeholder="e.g. Grade-A Lokwan Wheat" />
                </label>
                <label className="field">
                  <span>Crop Name *</span>
                  <input type="text" required value={listingForm.crop_name} onChange={(e) => setListingForm({ ...listingForm, crop_name: e.target.value })} />
                </label>
                <label className="field">
                  <span>Source Farm</span>
                  <select value={listingForm.farm_id} onChange={(e) => setListingForm({ ...listingForm, farm_id: e.target.value })}>
                    <option value="">Independent Lot</option>
                    {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </label>
                <label className="field">
                  <span>Available Qty ({listingForm.unit}) *</span>
                  <input type="number" required value={listingForm.available_quantity} onChange={(e) => setListingForm({ ...listingForm, available_quantity: e.target.value })} />
                </label>
                <label className="field">
                  <span>Price per {listingForm.unit} (₹) *</span>
                  <input type="number" step="0.5" required value={listingForm.price_per_unit} onChange={(e) => setListingForm({ ...listingForm, price_per_unit: e.target.value })} />
                </label>
                <label className="field">
                  <span>Category</span>
                  <select value={listingForm.category} onChange={(e) => setListingForm({ ...listingForm, category: e.target.value })}>
                    <option value="grains">Grains</option>
                    <option value="pulses">Pulses</option>
                    <option value="vegetables">Vegetables</option>
                    <option value="fruits">Fruits</option>
                    <option value="spices">Spices</option>
                    <option value="oilseeds">Oilseeds</option>
                  </select>
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>Publish Listing</button>
            </form>
          )}

          {checkoutTarget && (
            <form className="form-stack card-inset" onSubmit={handlePlaceOrder}>
              <div className="card-header">
                <strong>Order Produce: {checkoutTarget.title} (₹{checkoutTarget.price_per_unit}/{checkoutTarget.unit})</strong>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => setCheckoutTarget(null)}>Cancel</button>
              </div>
              <div className="form-grid-2">
                <label className="field">
                  <span>Order Quantity ({checkoutTarget.unit}, min {checkoutTarget.min_order_quantity})</span>
                  <input type="number" required min={checkoutTarget.min_order_quantity} max={checkoutTarget.available_quantity} value={orderQty} onChange={(e) => setOrderQty(e.target.value)} />
                </label>
                <label className="field">
                  <span>Delivery Address</span>
                  <input type="text" value={deliveryAddress} onChange={(e) => setDeliveryAddress(e.target.value)} placeholder="APMC Yard / Warehouse" />
                </label>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                Confirm Order (₹{(Number(orderQty || 0) * Number(checkoutTarget.price_per_unit || 0)).toLocaleString()})
              </button>
            </form>
          )}

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Produce</th>
                  <th>Seller / Location</th>
                  <th>Available</th>
                  <th>Price</th>
                  <th>Status</th>
                  {canBuy && <th>Order</th>}
                </tr>
              </thead>
              <tbody>
                {listings.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <strong>{item.title}</strong>
                      <div className="muted-sm">{item.crop_name} • {item.quality_grade} {item.is_organic_certified ? '• Organic' : ''}</div>
                    </td>
                    <td>{item.seller_name}<div className="muted-sm">{item.pickup_district || 'Farm Gate'}</div></td>
                    <td>{item.available_quantity} {item.unit}</td>
                    <td>₹{item.price_per_unit}/{item.unit}</td>
                    <td><StatusBadge status={item.status} /></td>
                    {canBuy && (
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={item.status !== 'active' || user?.id === item.seller_id}
                          onClick={() => { setCheckoutTarget(item); setOrderQty(String(item.min_order_quantity || 10)); }}
                        >
                          Buy Lot
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={listingsData.pagination} onPageChange={setListingsPage} />
        </section>
      )}

      {activeTab === 'orders' && (
        <section className="card">
          <h2>Marketplace Orders</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Buyer / Seller</th>
                  <th>Total</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((ord) => {
                  const isBuyer = user?.id === ord.buyer_id;
                  const isSeller = user?.id === ord.seller_id || user?.role === 'admin';
                  return (
                    <tr key={ord.id}>
                      <td><strong>{ord.order_number}</strong><div className="muted-sm">{ord.order_date}</div></td>
                      <td>Buyer: {ord.buyer_name}<div className="muted-sm">Seller: {ord.seller_name}</div></td>
                      <td>₹{Number(ord.total_amount).toLocaleString()}</td>
                      <td><StatusBadge status={ord.status} /></td>
                      <td className="action-row">
                        {isBuyer && ord.status !== 'cancelled' && (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handlePayOrder(ord.id)}>
                            Pay Now
                          </button>
                        )}
                        {isBuyer && ord.status === 'placed' && (
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleOrderTransition(ord.id, 'cancelled')}>
                            Cancel
                          </button>
                        )}
                        {isSeller && ord.status === 'placed' && (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleOrderTransition(ord.id, 'confirmed')}>
                            Confirm
                          </button>
                        )}
                        {isSeller && ord.status === 'confirmed' && (
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleOrderTransition(ord.id, 'packed')}>
                            Pack
                          </button>
                        )}
                        {isSeller && ord.status === 'packed' && (
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleOrderTransition(ord.id, 'dispatched')}>
                            Dispatch
                          </button>
                        )}
                        {isSeller && ord.status === 'dispatched' && (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleOrderTransition(ord.id, 'delivered')}>
                            Deliver
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={ordersData.pagination} onPageChange={setOrdersPage} />
        </section>
      )}

      {activeTab === 'payments' && (
        <section className="card">
          <h2>Payments & Farmer Settlements</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Invoice / Tx</th>
                  <th>Order</th>
                  <th>Gross / Fee</th>
                  <th>Net Payout</th>
                  <th>Status</th>
                  <th>Settle</th>
                </tr>
              </thead>
              <tbody>
                {payments.map((p) => {
                  const canSettle = (user?.id === p.seller_id || user?.role === 'admin') && p.payment_status === 'paid';
                  return (
                    <tr key={p.id}>
                      <td><strong>{p.invoice_number}</strong><div className="muted-sm">{p.transaction_code}</div></td>
                      <td>{p.order_number}</td>
                      <td>₹{p.gross_amount} (-₹{p.platform_fee})</td>
                      <td>₹{Number(p.net_seller_payout).toLocaleString()}</td>
                      <td><StatusBadge status={p.payment_status} /></td>
                      <td>
                        {canSettle && (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleSettlePayout(p.id)}>
                            Settle Payout
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
