import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import DataTable from '../../components/DataTable';
import StatusBadge from '../../components/StatusBadge';

const Subscriptions = () => {
  const [subscriptions, setSubscriptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Status filter state
  const [statusFilter, setStatusFilter] = useState('');

  const fetchSubscriptions = async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (statusFilter) {
        params.status = statusFilter;
      }
      const response = await client.get('/api/v1/business/subscriptions/', { params });
      setSubscriptions(response.data);
    } catch (err) {
      setError('Failed to fetch subscriptions directory.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubscriptions();
  }, [statusFilter]);

  const columns = [
    { header: 'Customer', accessor: 'customer_name' },
    { header: 'Email', accessor: 'customer_email' },
    { header: 'Plan Name', accessor: 'plan_name' },
    { 
      header: 'Start Date', 
      render: (row) => <span>{new Date(row.start_date).toLocaleDateString()}</span> 
    },
    { 
      header: 'End Date', 
      render: (row) => <span>{new Date(row.end_date).toLocaleDateString()}</span> 
    },
    { 
      header: 'Auto Renew', 
      render: (row) => (
        <span className={`text-xs font-semibold ${row.auto_renew ? 'text-emerald-600' : 'text-slate-400'}`}>
          {row.auto_renew ? 'Enabled' : 'Disabled'}
        </span>
      ) 
    },
    { 
      header: 'Status', 
      render: (row) => <StatusBadge status={row.status} /> 
    }
  ];

  return (
    <div className="space-y-6">
      
      {/* Header */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-200">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Subscriptions Control</h2>
          <p className="text-slate-500 text-sm mt-0.5">Monitor active memberships, track auto-renew states, and review cancellations</p>
        </div>
        
        {/* Status filtering */}
        <div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="border border-slate-300 rounded-md px-3 py-1.5 text-sm bg-white text-slate-700 focus:outline-none focus:border-blue-600"
          >
            <option value="">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="expired">Expired Only</option>
            <option value="cancelled">Cancelled Only</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 text-sm">
          {error}
        </div>
      )}

      <DataTable
        columns={columns}
        data={subscriptions}
        loading={loading}
        emptyMessage="No subscription records match your status query filter."
      />

    </div>
  );
};

export default Subscriptions;
