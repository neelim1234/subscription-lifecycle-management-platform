import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import StatusBadge from '../../components/StatusBadge';
import DataTable from '../../components/DataTable';
import EmptyState from '../../components/EmptyState';
import { 
  CalendarDays, 
  RotateCw, 
  CalendarOff, 
  RefreshCw, 
  FileText, 
  AlertCircle,
  HelpCircle,
  X
} from 'lucide-react';

const MySubscriptions = () => {
  const [subscriptions, setSubscriptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Status Filter
  const [statusFilter, setStatusFilter] = useState('');

  // Action / UI drawer states
  const [activeHistoryId, setActiveHistoryId] = useState(null);
  const [historyInvoices, setHistoryInvoices] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [activeScheduleId, setActiveScheduleId] = useState(null);
  const [businessPlans, setBusinessPlans] = useState([]);
  const [plansLoading, setPlansLoading] = useState(false);
  const [selectedPlanId, setSelectedPlanId] = useState('');
  const [changeType, setChangeType] = useState('upgrade');

  const fetchSubscriptions = async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (statusFilter) {
        params.status = statusFilter;
      }
      const response = await client.get('/api/v1/subscriptions/', { params });
      setSubscriptions(response.data);
    } catch (err) {
      setError('Failed to fetch your subscriptions.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubscriptions();
  }, [statusFilter]);

  const handleToggleAutoRenew = async (id, currentVal) => {
    setError('');
    setSuccess('');
    try {
      const response = await client.patch(`/api/v1/subscriptions/${id}/auto-renew/`, {
        auto_renew: !currentVal,
      });
      setSuccess(`Auto-renew ${!currentVal ? 'enabled' : 'disabled'} successfully.`);
      fetchSubscriptions();
    } catch (err) {
      setError(err.normalized?.message || 'Failed to toggle auto-renew.');
    }
  };

  const handleCancel = async (id) => {
    if (!window.confirm('Are you sure you want to cancel this subscription? You will retain access until the end of your billing cycle.')) {
      return;
    }
    setError('');
    setSuccess('');
    try {
      await client.post(`/api/v1/subscriptions/${id}/cancel/`);
      setSuccess('Subscription pending cancellation state.');
      fetchSubscriptions();
    } catch (err) {
      setError(err.normalized?.message || 'Failed to cancel subscription.');
    }
  };

  const handleRenew = async (id) => {
    setError('');
    setSuccess('');
    try {
      await client.post(`/api/v1/subscriptions/${id}/renew/`);
      setSuccess('Subscription manually renewed successfully.');
      fetchSubscriptions();
    } catch (err) {
      setError(err.normalized?.message || 'Failed to renew subscription.');
    }
  };

  const handleFetchHistory = async (id) => {
    setActiveHistoryId(id);
    setHistoryLoading(true);
    setHistoryInvoices([]);
    try {
      const response = await client.get(`/api/v1/subscriptions/${id}/invoices/`);
      setHistoryInvoices(response.data);
    } catch (err) {
      setError('Failed to load invoice history.');
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleFetchPlansForSchedule = async (id, slug) => {
    setActiveScheduleId(id);
    setPlansLoading(true);
    setBusinessPlans([]);
    setSelectedPlanId('');
    try {
      const response = await client.get(`/api/v1/businesses/${slug}/plans/`);
      setBusinessPlans(response.data);
    } catch (err) {
      setError('Failed to fetch alternative plans for this business.');
    } finally {
      setPlansLoading(false);
    }
  };

  const handleScheduleSubmit = async (e, id) => {
    e.preventDefault();
    if (!selectedPlanId) return;
    setError('');
    setSuccess('');
    try {
      await client.post(`/api/v1/subscriptions/${id}/schedule-change/`, {
        new_plan_id: selectedPlanId,
        change_type: changeType
      });
      setSuccess('Plan change scheduled successfully.');
      setActiveScheduleId(null);
      fetchSubscriptions();
    } catch (err) {
      setError(err.normalized?.message || 'Failed to schedule plan change.');
    }
  };

  const handleRemoveScheduledChange = async (id) => {
    setError('');
    setSuccess('');
    try {
      await client.delete(`/api/v1/subscriptions/${id}/schedule-change/`);
      setSuccess('Scheduled plan change removed.');
      fetchSubscriptions();
    } catch (err) {
      setError(err.normalized?.message || 'Failed to remove scheduled change.');
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-200 rounded w-1/4 animate-pulse"></div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="h-64 bg-white border border-slate-200 rounded-lg animate-pulse"></div>
          <div className="h-64 bg-white border border-slate-200 rounded-lg animate-pulse"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      
      {/* Header and Filter */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-200">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">My Subscriptions</h2>
          <p className="text-slate-500 text-sm mt-0.5">Manage active billing packages, toggle auto-renew, and review invoices</p>
        </div>
        
        <div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="border border-slate-300 rounded-md px-3 py-1.5 text-sm bg-white text-slate-700 focus:outline-none focus:border-blue-600"
          >
            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="expired">Expired</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
      </div>

      {success && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-md p-4 text-sm">
          {success}
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 text-sm">
          {error}
        </div>
      )}

      {subscriptions.length === 0 ? (
        <EmptyState
          title="No subscriptions found"
          message="You are not currently subscribed to any plans. Explore businesses and purchase a membership to get started."
          icon={CalendarDays}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {subscriptions.map((sub) => {
            const isExpired = sub.status === 'expired';
            const isCancelled = sub.status === 'cancelled';
            const isActive = sub.status === 'active';

            return (
              <div 
                key={sub.id} 
                className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 flex flex-col justify-between"
              >
                {/* Plan Header */}
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">{sub.business_name}</span>
                    <StatusBadge status={sub.status} />
                  </div>
                  
                  <h3 className="text-xl font-bold text-slate-900 mt-2">{sub.plan.plan_name}</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Code: {sub.plan.plan_code} | Price: ₹{parseFloat(sub.plan.price).toFixed(2)}</p>

                  {/* Date details */}
                  <div className="bg-slate-50 border border-slate-100 rounded-md p-3.5 my-4 grid grid-cols-2 gap-4 text-xs">
                    <div>
                      <span className="block font-semibold text-slate-400 uppercase tracking-wider">Start Date</span>
                      <span className="font-semibold text-slate-700 mt-1 block">{new Date(sub.start_date).toLocaleDateString()}</span>
                    </div>
                    <div>
                      <span className="block font-semibold text-slate-400 uppercase tracking-wider">Expiry Date</span>
                      <span className="font-semibold text-slate-700 mt-1 block">{new Date(sub.end_date).toLocaleDateString()}</span>
                    </div>
                  </div>

                  {/* Cancellation Alert */}
                  {sub.is_pending_cancellation && (
                    <div className="bg-rose-50 border border-rose-100 text-rose-700 rounded-md p-3 text-xs mb-4 flex items-start space-x-2">
                      <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                      <div>
                        <p className="font-semibold">Cancellation Pending</p>
                        <p className="mt-0.5">Access remains active until end date. Subscription will not auto-renew.</p>
                      </div>
                    </div>
                  )}

                  {/* Scheduled changes */}
                  {sub.has_scheduled_change && (
                    <div className="bg-indigo-50 border border-indigo-100 text-indigo-700 rounded-md p-3 text-xs mb-4 flex items-start justify-between">
                      <div className="flex items-start space-x-2">
                        <RefreshCw className="w-4 h-4 flex-shrink-0 mt-0.5 text-indigo-600 animate-spin" style={{ animationDuration: '3s' }} />
                        <div>
                          <p className="font-semibold">Scheduled {sub.scheduled_change_type}</p>
                          <p className="mt-0.5">Will switch to plan: <span className="font-semibold">{sub.scheduled_plan.plan_name}</span> at next renewal cycle.</p>
                        </div>
                      </div>
                      <button
                        onClick={() => handleRemoveScheduledChange(sub.id)}
                        className="text-indigo-600 hover:text-indigo-800 font-semibold cursor-pointer underline text-[11px]"
                      >
                        Cancel Change
                      </button>
                    </div>
                  )}

                  {/* Auto-renew checkbox (only visible if active and not pending cancellation) */}
                  {isActive && !sub.is_pending_cancellation && (
                    <div className="flex items-center space-x-2 mb-4">
                      <input
                        type="checkbox"
                        id={`auto-renew-${sub.id}`}
                        checked={sub.auto_renew}
                        onChange={() => handleToggleAutoRenew(sub.id, sub.auto_renew)}
                        className="w-4 h-4 text-blue-600 border-slate-300 rounded focus:ring-blue-500 bg-white"
                      />
                      <label htmlFor={`auto-renew-${sub.id}`} className="text-sm font-medium text-slate-700 cursor-pointer select-none">
                        Auto-renew at billing boundary
                      </label>
                    </div>
                  )}
                </div>

                {/* Card Actions Drawer / Bottom Grid */}
                <div className="mt-4 pt-4 border-t border-slate-100 space-y-4">
                  
                  {/* Action Buttons Row */}
                  <div className="flex flex-wrap items-center gap-3">
                    {/* Invoice history */}
                    <button
                      onClick={() => handleFetchHistory(sub.id)}
                      className="inline-flex items-center space-x-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 px-3 py-1.5 rounded text-xs font-semibold cursor-pointer transition-colors"
                    >
                      <FileText className="w-3.5 h-3.5" />
                      <span>Billing History</span>
                    </button>

                    {/* Schedule plan upgrade */}
                    {isActive && !sub.is_pending_cancellation && !sub.has_scheduled_change && (
                      <button
                        onClick={() => handleFetchPlansForSchedule(sub.id, sub.business_slug)}
                        className="inline-flex items-center space-x-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 px-3 py-1.5 rounded text-xs font-semibold cursor-pointer transition-colors"
                      >
                        <RotateCw className="w-3.5 h-3.5" />
                        <span>Schedule Plan Change</span>
                      </button>
                    )}

                    {/* Manual renew (if expired or cancelled) */}
                    {(isExpired || isCancelled) && (
                      <button
                        onClick={() => handleRenew(sub.id)}
                        className="inline-flex items-center space-x-1.5 bg-blue-600 hover:bg-blue-700 text-white px-3.5 py-1.5 rounded text-xs font-semibold cursor-pointer transition-colors"
                      >
                        <RotateCw className="w-3.5 h-3.5" />
                        <span>Renew Membership</span>
                      </button>
                    )}

                    {/* Cancel button */}
                    {isActive && !sub.is_pending_cancellation && (
                      <button
                        onClick={() => handleCancel(sub.id)}
                        className="inline-flex items-center space-x-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 px-3.5 py-1.5 rounded text-xs font-semibold cursor-pointer transition-colors ml-auto"
                      >
                        <CalendarOff className="w-3.5 h-3.5" />
                        <span>Cancel Sub</span>
                      </button>
                    )}
                  </div>

                  {/* Inline billing drawer section */}
                  {activeHistoryId === sub.id && (
                    <div className="bg-slate-50 border border-slate-100 rounded-md p-4 space-y-3 relative">
                      <button
                        onClick={() => setActiveHistoryId(null)}
                        className="absolute right-3 top-3 text-slate-400 hover:text-slate-600 cursor-pointer"
                      >
                        <X className="w-4 h-4" />
                      </button>
                      <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider flex items-center space-x-1">
                        <FileText className="w-3.5 h-3.5 text-blue-600" />
                        <span>Billing Ledger</span>
                      </h4>
                      {historyLoading ? (
                        <p className="text-xs text-slate-400 animate-pulse">Fetching ledger records...</p>
                      ) : historyInvoices.length === 0 ? (
                        <p className="text-xs text-slate-400">No invoices generated yet.</p>
                      ) : (
                        <div className="space-y-2 max-h-48 overflow-y-auto">
                          {historyInvoices.map((inv) => (
                            <div key={inv.id} className="bg-white border border-slate-200/60 rounded p-2.5 flex items-center justify-between text-xs">
                              <div>
                                <p className="font-semibold text-slate-700">{inv.plan_snapshot_name}</p>
                                <p className="text-slate-400 text-[10px] mt-0.5">{new Date(inv.billing_period_start).toLocaleDateString()} - {new Date(inv.billing_period_end).toLocaleDateString()}</p>
                              </div>
                              <div className="text-right">
                                <p className="font-bold text-slate-900">₹{parseFloat(inv.amount_charged).toFixed(2)}</p>
                                <span className="text-[10px] uppercase text-slate-400 font-semibold">{inv.invoice_type}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Inline plan scheduling drawer section */}
                  {activeScheduleId === sub.id && (
                    <form 
                      onSubmit={(e) => handleScheduleSubmit(e, sub.id)}
                      className="bg-slate-50 border border-slate-100 rounded-md p-4 space-y-3 relative"
                    >
                      <button
                        type="button"
                        onClick={() => setActiveScheduleId(null)}
                        className="absolute right-3 top-3 text-slate-400 hover:text-slate-600 cursor-pointer"
                      >
                        <X className="w-4 h-4" />
                      </button>
                      <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                        Schedule Future Plan Change
                      </h4>
                      
                      {plansLoading ? (
                        <p className="text-xs text-slate-400 animate-pulse">Loading catalog plans...</p>
                      ) : (
                        <div className="space-y-3 text-xs">
                          {/* Plan select */}
                          <div>
                            <label className="block text-slate-500 font-medium mb-1">Select New Plan</label>
                            <select
                              required
                              value={selectedPlanId}
                              onChange={(e) => setSelectedPlanId(e.target.value)}
                              className="w-full border border-slate-300 rounded px-2 py-1.5 bg-white text-slate-700"
                            >
                              <option value="">-- Choose Plan --</option>
                              {businessPlans
                                .filter((p) => p.id !== sub.plan.id)
                                .map((p) => (
                                  <option key={p.id} value={p.id}>
                                    {p.plan_name} (₹{p.price} - {p.duration_days} days)
                                  </option>
                                ))}
                            </select>
                          </div>

                          {/* Upgrade / Downgrade selector */}
                          <div>
                            <label className="block text-slate-500 font-medium mb-1">Change Action</label>
                            <div className="flex items-center space-x-4">
                              <label className="flex items-center space-x-1.5 cursor-pointer">
                                <input
                                  type="radio"
                                  name="change_type"
                                  value="upgrade"
                                  checked={changeType === 'upgrade'}
                                  onChange={() => setChangeType('upgrade')}
                                />
                                <span>Upgrade</span>
                              </label>
                              <label className="flex items-center space-x-1.5 cursor-pointer">
                                <input
                                  type="radio"
                                  name="change_type"
                                  value="downgrade"
                                  checked={changeType === 'downgrade'}
                                  onChange={() => setChangeType('downgrade')}
                                />
                                <span>Downgrade</span>
                              </label>
                            </div>
                          </div>

                          <div className="flex justify-end space-x-2 pt-2">
                            <button
                              type="button"
                              onClick={() => setActiveScheduleId(null)}
                              className="px-3 py-1 bg-white border border-slate-200 rounded text-slate-600 font-semibold"
                            >
                              Cancel
                            </button>
                            <button
                              type="submit"
                              className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded font-semibold cursor-pointer"
                            >
                              Schedule
                            </button>
                          </div>
                        </div>
                      )}
                    </form>
                  )}

                </div>
              </div>
            );
          })}
        </div>
      )}

    </div>
  );
};

export default MySubscriptions;
