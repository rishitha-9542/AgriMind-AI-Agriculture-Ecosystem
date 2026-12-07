import { useCallback, useEffect, useState } from 'react';
import { CalendarCheck, CheckCircle2, Plus, Receipt, Tractor, Wrench } from 'lucide-react';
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

const INITIAL_ASSET = {
  farm_id: '',
  name: '',
  category: 'tractor',
  brand: '',
  model_number: '',
  hourly_rate: '550',
  daily_rate: '3500',
  security_deposit: '3000',
  location_district: '',
  operator_included: false,
};

const INITIAL_BOOKING = {
  equipment_id: '',
  rate_type: 'daily',
  start_date: new Date().toISOString().slice(0, 10),
  end_date: new Date().toISOString().slice(0, 10),
  purpose_notes: '',
};

export default function EquipmentManagementPage() {
  const { user, loading: authLoading, hasPermission } = useAuth();
  const canManage = hasPermission('equipment:manage');

  const [activeTab, setActiveTab] = useState('catalog');
  const [farms, setFarms] = useState([]);
  const [assetsData, setAssetsData] = useState({ items: [], pagination: null });
  const [assetsPage, setAssetsPage] = useState(1);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [bookingsData, setBookingsData] = useState({ items: [], pagination: null });
  const [bookingsPage, setBookingsPage] = useState(1);
  const [settlementsData, setSettlementsData] = useState({ items: [], pagination: null });

  const [assetForm, setAssetForm] = useState(INITIAL_ASSET);
  const [showAssetForm, setShowAssetForm] = useState(false);
  const [bookForm, setBookForm] = useState(INITIAL_BOOKING);
  const [selectedAsset, setSelectedAsset] = useState(null);
  const [quoteInfo, setQuoteInfo] = useState(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAssets = useCallback(async (page) => {
    try {
      const res = await apiClient.get('/equipment/assets', {
        params: { page, per_page: 10, category: categoryFilter || undefined },
      });
      setAssetsData(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load equipment catalog.'));
    }
  }, [categoryFilter]);

  const loadBookingsAndSettlements = useCallback(async (page) => {
    try {
      const [bkgRes, setRes, farmsRes] = await Promise.all([
        apiClient.get('/equipment/bookings', { params: { page, per_page: 10 } }),
        apiClient.get('/equipment/settlements', { params: { page: 1, per_page: 20 } }),
        apiClient.get('/farms', { params: { page: 1, per_page: 50 } }),
      ]);
      setBookingsData(bkgRes.data.data);
      setSettlementsData(setRes.data.data);
      const farmItems = farmsRes.data.data.items || [];
      setFarms(farmItems);
      if (farmItems.length > 0) {
        setAssetForm((prev) => ({ ...prev, farm_id: prev.farm_id || String(farmItems[0].id) }));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load bookings & settlements.'));
    }
  }, []);

  useEffect(() => {
    if (!authLoading) {
      setLoading(true);
      Promise.all([loadAssets(assetsPage), loadBookingsAndSettlements(bookingsPage)]).finally(() =>
        setLoading(false)
      );
    }
  }, [authLoading, assetsPage, bookingsPage, loadAssets, loadBookingsAndSettlements]);

  const handleCreateAsset = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/equipment/assets', {
        farm_id: assetForm.farm_id ? Number(assetForm.farm_id) : null,
        name: assetForm.name,
        category: assetForm.category,
        brand: assetForm.brand || null,
        model_number: assetForm.model_number || null,
        hourly_rate: Number(assetForm.hourly_rate),
        daily_rate: Number(assetForm.daily_rate),
        security_deposit: Number(assetForm.security_deposit),
        location_district: assetForm.location_district || null,
        operator_included: assetForm.operator_included,
      });
      setSuccess('Equipment listed in rental catalog.');
      setShowAssetForm(false);
      setAssetForm((prev) => ({ ...INITIAL_ASSET, farm_id: prev.farm_id }));
      await loadAssets(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to create equipment listing.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleSelectAssetToBook = async (asset) => {
    setSelectedAsset(asset);
    setBookForm((prev) => ({ ...prev, equipment_id: String(asset.id) }));
    setQuoteInfo(null);
    try {
      const res = await apiClient.get(`/equipment/assets/${asset.id}/availability`, {
        params: { start_date: bookForm.start_date, end_date: bookForm.end_date, rate_type: bookForm.rate_type },
      });
      setQuoteInfo(res.data.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to check equipment availability.'));
    }
  };

  const handleCreateBooking = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess('');
    try {
      await apiClient.post('/equipment/bookings', {
        equipment_id: Number(bookForm.equipment_id),
        rate_type: bookForm.rate_type,
        start_date: bookForm.start_date,
        end_date: bookForm.end_date,
        purpose_notes: bookForm.purpose_notes || null,
      });
      setSuccess('Booking request submitted to equipment owner.');
      setSelectedAsset(null);
      setQuoteInfo(null);
      setActiveTab('bookings');
      await loadBookingsAndSettlements(1);
    } catch (err) {
      setError(extractErrorMessage(err, 'Booking failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleBookingTransition = async (booking, action) => {
    setError('');
    setSuccess('');
    try {
      if (action === 'return') {
        await apiClient.post(`/equipment/bookings/${booking.id}/return`, {
          return_condition: 'good',
          payment_method: 'upi',
        });
        setSuccess(`Booking ${booking.booking_code} returned and settled.`);
      } else {
        await apiClient.post(`/equipment/bookings/${booking.id}/${action}`, {});
        setSuccess(`Booking ${booking.booking_code} updated (${action}).`);
      }
      await Promise.all([loadAssets(assetsPage), loadBookingsAndSettlements(bookingsPage)]);
    } catch (err) {
      setError(extractErrorMessage(err, `Failed to ${action} booking.`));
    }
  };

  if (authLoading || loading) {
    return <LoadingState message="Loading equipment rental marketplace..." />;
  }

  const assets = assetsData.items || [];
  const bookings = bookingsData.items || [];
  const settlements = settlementsData.items || [];

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <h1>Agricultural Equipment Rental</h1>
          <p className="muted">
            Rent tractors, harvesters, drones, and sprayers with real-time availability checks and deposit settlement.
          </p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className={`btn ${activeTab === 'catalog' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('catalog')}
          >
            Rental Catalog
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'bookings' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('bookings')}
          >
            Bookings & Dispatch
          </button>
          <button
            type="button"
            className={`btn ${activeTab === 'settlements' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setActiveTab('settlements')}
          >
            Settlements
          </button>
        </div>
      </header>

      <ErrorAlert message={error} onDismiss={() => setError('')} />
      <SuccessAlert message={success} onDismiss={() => setSuccess('')} />

      <section className="stats-grid">
        <StatCard
          title="Catalog Machines"
          value={assetsData.pagination?.total ?? assets.length}
          subtitle={`${assets.filter((a) => a.availability_status === 'available').length} ready on page`}
          icon={Tractor}
        />
        <StatCard
          title="Active / Requested Bookings"
          value={bookings.filter((b) => ['requested', 'approved', 'active'].includes(b.status)).length}
          subtitle={`${bookingsData.pagination?.total ?? bookings.length} total bookings`}
          icon={CalendarCheck}
        />
        <StatCard
          title="Settled Rentals"
          value={settlements.length}
          subtitle="Completed return inspections"
          icon={Receipt}
        />
        <StatCard
          title="Total Settled Volume"
          value={`₹${settlements.reduce((acc, s) => acc + Number(s.net_payable_amount || 0), 0).toLocaleString()}`}
          subtitle="Net settled charges"
          icon={Wrench}
        />
      </section>

      {activeTab === 'catalog' && (
        <div className="page-stack">
          <section className="card">
            <div className="card-header">
              <h2>Available Machinery</h2>
              <div className="action-row">
                <select value={categoryFilter} onChange={(e) => { setCategoryFilter(e.target.value); setAssetsPage(1); }}>
                  <option value="">All Categories</option>
                  <option value="tractor">Tractor</option>
                  <option value="harvester">Harvester</option>
                  <option value="rotavator">Rotavator</option>
                  <option value="sprayer">Sprayer</option>
                  <option value="drone">Drone</option>
                  <option value="seeder">Seeder</option>
                </select>
                {canManage && (
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowAssetForm((v) => !v)}>
                    <Plus size={16} /> List Equipment
                  </button>
                )}
              </div>
            </div>

            {showAssetForm && canManage && (
              <form className="form-stack card-inset" onSubmit={handleCreateAsset}>
                <div className="form-grid-3">
                  <label className="field">
                    <span>Equipment Name *</span>
                    <input type="text" required value={assetForm.name} onChange={(e) => setAssetForm({ ...assetForm, name: e.target.value })} placeholder="e.g. Mahindra 575 DI" />
                  </label>
                  <label className="field">
                    <span>Category</span>
                    <select value={assetForm.category} onChange={(e) => setAssetForm({ ...assetForm, category: e.target.value })}>
                      <option value="tractor">Tractor</option>
                      <option value="harvester">Harvester</option>
                      <option value="rotavator">Rotavator</option>
                      <option value="sprayer">Sprayer</option>
                      <option value="drone">Drone</option>
                      <option value="seeder">Seeder</option>
                    </select>
                  </label>
                  <label className="field">
                    <span>Farm (Optional)</span>
                    <select value={assetForm.farm_id} onChange={(e) => setAssetForm({ ...assetForm, farm_id: e.target.value })}>
                      <option value="">Independent Asset</option>
                      {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                    </select>
                  </label>
                  <label className="field">
                    <span>Daily Rate (₹) *</span>
                    <input type="number" required value={assetForm.daily_rate} onChange={(e) => setAssetForm({ ...assetForm, daily_rate: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>Hourly Rate (₹) *</span>
                    <input type="number" required value={assetForm.hourly_rate} onChange={(e) => setAssetForm({ ...assetForm, hourly_rate: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>Security Deposit (₹)</span>
                    <input type="number" value={assetForm.security_deposit} onChange={(e) => setAssetForm({ ...assetForm, security_deposit: e.target.value })} />
                  </label>
                </div>
                <button type="submit" className="btn btn-primary" disabled={submitting}>Publish Equipment</button>
              </form>
            )}

            {selectedAsset && (
              <form className="form-stack card-inset" onSubmit={handleCreateBooking}>
                <div className="card-header">
                  <strong>Request Booking: {selectedAsset.name} ({selectedAsset.asset_code})</strong>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSelectedAsset(null)}>Cancel</button>
                </div>
                <div className="form-grid-3">
                  <label className="field">
                    <span>Start Date *</span>
                    <input type="date" required value={bookForm.start_date} onChange={(e) => setBookForm({ ...bookForm, start_date: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>End Date *</span>
                    <input type="date" required value={bookForm.end_date} onChange={(e) => setBookForm({ ...bookForm, end_date: e.target.value })} />
                  </label>
                  <label className="field">
                    <span>Purpose</span>
                    <input type="text" value={bookForm.purpose_notes} onChange={(e) => setBookForm({ ...bookForm, purpose_notes: e.target.value })} placeholder="Field ploughing / harvesting" />
                  </label>
                </div>
                {quoteInfo && (
                  <p className="muted-sm">
                    Availability: <strong>{quoteInfo.is_available ? 'Available' : 'Conflict Detected'}</strong> • Quoted Total: ₹{quoteInfo.estimated_rental_amount} • Deposit: ₹{quoteInfo.security_deposit_required}
                  </p>
                )}
                <button type="submit" className="btn btn-primary" disabled={submitting}>Submit Booking Request</button>
              </form>
            )}

            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Asset</th>
                    <th>Category</th>
                    <th>Owner / Location</th>
                    <th>Rates</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {assets.map((a) => (
                    <tr key={a.id}>
                      <td><strong>{a.name}</strong><div className="muted-sm">{a.asset_code}</div></td>
                      <td>{a.category}</td>
                      <td>{a.owner_name}<div className="muted-sm">{a.location_district || 'Local'}</div></td>
                      <td>₹{a.daily_rate}/day • ₹{a.hourly_rate}/hr</td>
                      <td><StatusBadge status={a.availability_status} /></td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={a.availability_status === 'maintenance' || a.availability_status === 'retired'}
                          onClick={() => handleSelectAssetToBook(a)}
                        >
                          Book
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar pagination={assetsData.pagination} onPageChange={setAssetsPage} />
          </section>
        </div>
      )}

      {activeTab === 'bookings' && (
        <section className="card">
          <h2>Equipment Bookings</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Booking</th>
                  <th>Equipment</th>
                  <th>Dates</th>
                  <th>Quote</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {bookings.map((b) => {
                  const isOwnerOrAdmin = user?.id === b.owner_id || user?.role === 'admin';
                  return (
                    <tr key={b.id}>
                      <td><strong>{b.booking_code}</strong><div className="muted-sm">Renter: {b.renter_name}</div></td>
                      <td>{b.equipment_name}</td>
                      <td>{b.start_date} to {b.end_date}</td>
                      <td>₹{Number(b.estimated_rental_amount).toLocaleString()}</td>
                      <td><StatusBadge status={b.status} /></td>
                      <td className="action-row">
                        {isOwnerOrAdmin && b.status === 'requested' && (
                          <>
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => handleBookingTransition(b, 'approve')}>
                              <CheckCircle2 size={14} /> Approve
                            </button>
                            <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleBookingTransition(b, 'reject')}>
                              Reject
                            </button>
                          </>
                        )}
                        {isOwnerOrAdmin && b.status === 'approved' && (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleBookingTransition(b, 'dispatch')}>
                            Dispatch
                          </button>
                        )}
                        {isOwnerOrAdmin && b.status === 'active' && (
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handleBookingTransition(b, 'return')}>
                            Return & Settle
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <PaginationBar pagination={bookingsData.pagination} onPageChange={setBookingsPage} />
        </section>
      )}

      {activeTab === 'settlements' && (
        <section className="card">
          <h2>Rental Invoices & Deposit Settlements</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Equipment</th>
                  <th>Return Date</th>
                  <th>Gross / Deposit</th>
                  <th>Net Payable</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {settlements.map((s) => (
                  <tr key={s.id}>
                    <td>{s.invoice_number}<div className="muted-sm">{s.booking_code}</div></td>
                    <td>{s.equipment_name}</td>
                    <td>{s.return_date}</td>
                    <td>Base ₹{s.base_rental_charge} / Refund ₹{s.deposit_refunded}</td>
                    <td>₹{Number(s.net_payable_amount).toLocaleString()}</td>
                    <td><StatusBadge status={s.settlement_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
