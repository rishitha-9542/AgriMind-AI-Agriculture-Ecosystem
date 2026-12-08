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

  const [offersData, setOffersData] = useState({ items: [], pagination: null });
  const [invoices, setInvoices] = useState([]);
  const [invoiceSupplyType, setInvoiceSupplyType] = useState('intra_state');
  const [reviewListing, setReviewListing] = useState(null);
  const [reviewsState, setReviewsState] = useState({ average_rating: 0, total_reviews: 0, items: [] });
  const [offerForm, setOfferForm] = useState({ listing_id: '', requested_quantity: '25', offered_price_per_unit: '100', buyer_notes: '' });
  const [reviewForm, setReviewForm] = useState({ rating: 5, freshness_score: 5, comment: '' });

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

  const loadInvoices = useCallback(async () => {
    try {
      const res = await Promise.resolve(apiClient.get('/marketplace/invoices')).catch(() => null);
      setInvoices(res?.data?.data?.items || []);
    } catch {
      setInvoices([]);
    }
  }, []);

  const handleGenerateInvoice = async (orderId) => {
    setError('');
    setSuccess('');
    try {
      const res = await apiClient.post(`/marketplace/orders/${orderId}/invoice`, {
        supply_type: invoiceSupplyType,
      });
      const inv = res?.data?.data;
      setSuccess(`GST Tax Invoice ${inv?.invoice_number || ''} generated (Total ₹${inv?.grand_total_amount || 0}).`);
      await loadInvoices();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to generate GST tax invoice.'));
    }
  };

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      Promise.all([loadListings(listingsPage), loadOrdersAndPayments(ordersPage), loadInvoices()]).finally(() =>
        setLoading(false)
      );
    }
  }, [authLoading, listingsPage, ordersPage, loadListings, loadOrdersAndPayments, loadInvoices]);

  const loadOffers = useCallback(async () => {
    try {
      const res = await apiClient.get('/marketplace/offers', { params: { page: 1, per_page: 25 } });
      setOffersData(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load negotiated price offers.'));
    }
  }, []);

  useEffect(() => {
    if (!authLoading && activeTab === 'offers') {
      loadOffers();
    }
  }, [authLoading, activeTab, loadOffers]);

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

  const openListingReviews = async (item) => {
    setReviewListing(item);
    setOfferForm((prev) => ({
      ...prev,
      listing_id: String(item.id),
      requested_quantity: String(item.min_order_quantity || 10),
      offered_price_per_unit: String(Math.max(1, Number(item.price_per_unit) - 5)),
    }));
    try {
      const res = await apiClient.get(`/marketplace/listings/${item.id}/reviews`);
      setReviewsState(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load produce reviews.'));
    }
  };

  const handleSubmitOffer = async (e) => {
    e.preventDefault();
    if (!offerForm.listing_id) return;
    setSubmitting(true);
    try {
      await apiClient.post(`/marketplace/listings/${offerForm.listing_id}/offers`, {
        requested_quantity: Number(offerForm.requested_quantity),
        offered_price_per_unit: Number(offerForm.offered_price_per_unit),
        buyer_notes: offerForm.buyer_notes || null,
      });
      setSuccess('Bulk price quote sent to seller.');
      setActiveTab('offers');
      await loadOffers();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to submit price offer.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitReview = async (e) => {
    e.preventDefault();
    if (!reviewListing) return;
    setSubmitting(true);
    try {
      await apiClient.post(`/marketplace/listings/${reviewListing.id}/reviews`, {
        rating: Number(reviewForm.rating),
        freshness_score: Number(reviewForm.freshness_score),
        comment: reviewForm.comment,
      });
      setReviewForm({ rating: 5, freshness_score: 5, comment: '' });
      setSuccess('Produce quality review published.');
      await openListingReviews(reviewListing);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to submit produce review.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRespondOffer = async (offerId, action) => {
    try {
      await apiClient.post(`/marketplace/offers/${offerId}/respond`, { action });
      setSuccess(`Price offer ${action}.`);
      await Promise.all([loadOffers(), loadOrdersAndPayments(ordersPage), loadListings(listingsPage)]);
    } catch (err) {
      setError(extractErrorMessage(err, `Failed to mark offer ${action}.`));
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
          <button
            type="button"
            className={`btn ${activeTab === 'offers' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('offers')}
          >
            Bulk Quotes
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
                      <td className="action-row">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={item.status !== 'active' || user?.id === item.seller_id}
                          onClick={() => { setCheckoutTarget(item); setOrderQty(String(item.min_order_quantity || 10)); }}
                        >
                          Buy Lot
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openListingReviews(item)}
                        >
                          Reviews &amp; Quote
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {reviewListing && (
            <div className="card-inset" style={{ marginTop: '1rem' }}>
              <div className="card-header">
                <strong>{reviewListing.title} — Reviews ({reviewsState.total_reviews}, Avg {reviewsState.average_rating}/5) &amp; Bulk Quote</strong>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => setReviewListing(null)}>Close</button>
              </div>
              <div className="form-grid-2" style={{ marginTop: '0.75rem' }}>
                <form className="form-stack" onSubmit={handleSubmitOffer}>
                  <h4>Submit Bulk Price Quote</h4>
                  <label className="field">
                    <span>Quantity ({reviewListing.unit})</span>
                    <input type="number" value={offerForm.requested_quantity} onChange={(e) => setOfferForm({ ...offerForm, requested_quantity: e.target.value })} required />
                  </label>
                  <label className="field">
                    <span>Offered Price / {reviewListing.unit}</span>
                    <input type="number" value={offerForm.offered_price_per_unit} onChange={(e) => setOfferForm({ ...offerForm, offered_price_per_unit: e.target.value })} required />
                  </label>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={submitting || user?.id === reviewListing.seller_id}>Send Quote</button>
                </form>
                <form className="form-stack" onSubmit={handleSubmitReview}>
                  <h4>Write Quality Review</h4>
                  <label className="field">
                    <span>Rating (1-5)</span>
                    <input type="number" min="1" max="5" value={reviewForm.rating} onChange={(e) => setReviewForm({ ...reviewForm, rating: e.target.value })} required />
                  </label>
                  <label className="field">
                    <span>Review Comment</span>
                    <input type="text" value={reviewForm.comment} onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })} required placeholder="Quality & grading feedback" />
                  </label>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={submitting || user?.id === reviewListing.seller_id}>Post Review</button>
                </form>
              </div>
              {(reviewsState.items || []).map((rv) => (
                <div key={rv.id} style={{ padding: '0.4rem 0', borderTop: '1px solid #e2e8f0', marginTop: '0.5rem' }}>
                  <strong>{rv.reviewer_name}</strong> ({rv.rating}/5){rv.is_verified_buyer ? ' • Verified Buyer' : ''}: {rv.comment}
                </div>
              ))}
            </div>
          )}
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
                        {ord.status !== 'cancelled' && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleGenerateInvoice(ord.id)}
                          >
                            Generate GST Invoice
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="card-inset" style={{ marginTop: '1rem' }}>
            <div className="card-header">
              <strong>GST / HSN Tax Invoices ({invoices.length})</strong>
              <select
                aria-label="GST supply type"
                value={invoiceSupplyType}
                onChange={(e) => setInvoiceSupplyType(e.target.value)}
              >
                <option value="intra_state">Intra-State (CGST + SGST)</option>
                <option value="inter_state">Inter-State (IGST)</option>
              </select>
            </div>
            {invoices.length === 0 ? (
              <p className="muted-sm">No GST tax invoices issued yet.</p>
            ) : (
              <div className="table-wrap" style={{ marginTop: '0.5rem' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Invoice #</th>
                      <th>HSN</th>
                      <th>Taxable</th>
                      <th>Tax Split</th>
                      <th>Grand Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invoices.map((inv) => (
                      <tr key={inv.id}>
                        <td><strong>{inv.invoice_number}</strong></td>
                        <td>{inv.hsn_code}</td>
                        <td>₹{inv.taxable_amount}</td>
                        <td>
                          {inv.supply_type === 'inter_state'
                            ? `IGST ₹${inv.igst_amount}`
                            : `CGST ₹${inv.cgst_amount} + SGST ₹${inv.sgst_amount}`}
                        </td>
                        <td>₹{inv.grand_total_amount}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
          <PaginationBar pagination={ordersData.pagination} onPageChange={setOrdersPage} />
        </section>
      )}

      {activeTab === 'offers' && (
        <section className="card">
          <h2>Negotiated Bulk Price Quotes</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Quote Code</th>
                  <th>Produce</th>
                  <th>Qty</th>
                  <th>Offered Price</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {(offersData.items || []).map((o) => {
                  const isSeller = user?.id === o.seller_id || user?.role === 'admin';
                  return (
                    <tr key={o.id}>
                      <td>{o.offer_code}</td>
                      <td>{o.listing_title}</td>
                      <td>{o.requested_quantity}</td>
                      <td>₹{o.offered_price_per_unit}</td>
                      <td><StatusBadge status={o.status} /></td>
                      <td className="action-row">
                        {isSeller && ['pending', 'countered'].includes(o.status) && (
                          <>
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => handleRespondOffer(o.id, 'accepted')}>Accept</button>
                            <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleRespondOffer(o.id, 'rejected')}>Reject</button>
                          </>
                        )}
                      </td>
                    </tr>
                  );
                })}
                {(offersData.items || []).length === 0 && (
                  <tr>
                    <td colSpan={6} className="muted">No bulk price quotes recorded yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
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
