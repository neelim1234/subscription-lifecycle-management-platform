import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import client from '../../api/client';
import DataTable from '../../components/DataTable';
import { Eye } from 'lucide-react';

const Customers = () => {
  const navigate = useNavigate();
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Status filter state
  const [statusFilter, setStatusFilter] = useState('');

  const fetchCustomers = async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (statusFilter) {
        params.status = statusFilter;
      }
      const response = await client.get('/api/v1/business/customers/', { params });
      setCustomers(response.data);
    } catch (err) {
      setError('Failed to load customers database.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCustomers();
  }, [statusFilter]);

  const columns = [
    { header: 'Full Name', accessor: 'full_name' },
    { header: 'Email Address', accessor: 'email' },
    { header: 'Phone Number', render: (row) => <span>{row.phone || '-'}</span> },
    { 
      header: 'Active Subscriptions', 
      render: (row) => (
        <span className="font-semibold text-slate-800 bg-slate-100 rounded px-2 py-0.5 text-xs">
          {row.active_subscription_count}
        </span>
      ) 
    },
    {
      header: 'Actions',
      render: (row) => (
        <button
          onClick={() => navigate(`/business/customers/${row.id}`)}
          className="text-blue-600 hover:text-blue-800 font-medium inline-flex items-center space-x-1 cursor-pointer"
        >
          <Eye className="w-4 h-4" />
          <span className="text-xs">View History</span>
        </button>
      )
    }
  ];

  return (
    <div className="space-y-6">
      
      {/* Header */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-200">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Customers Directory</h2>
          <p className="text-slate-500 text-sm mt-0.5">Browse customers who hold active or historical memberships under your business</p>
        </div>
        
        {/* Status filtering */}
        <div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="border border-slate-300 rounded-md px-3 py-1.5 text-sm bg-white text-slate-700 focus:outline-none focus:border-blue-600"
          >
            <option value="">All Customers</option>
            <option value="active">Active Members Only</option>
            <option value="expired">Expired Members Only</option>
            <option value="cancelled">Cancelled Members Only</option>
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
        data={customers}
        loading={loading}
        emptyMessage="No customer records found matching the status filter."
      />

    </div>
  );
};

export default Customers;
