import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import DataTable from '../../components/DataTable';
import FormField from '../../components/FormField';
import { Search } from 'lucide-react';

const Invoices = () => {
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Date filters
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');

  const fetchInvoices = async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (fromDate) params.from_date = fromDate;
      if (toDate) params.to_date = toDate;

      const response = await client.get('/api/v1/business/invoices/', { params });
      setInvoices(response.data);
    } catch (err) {
      setError('Failed to fetch revenue invoices.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInvoices();
  }, []);

  const handleFilterSubmit = (e) => {
    e.preventDefault();
    fetchInvoices();
  };

  const handleClearFilters = () => {
    setFromDate('');
    setToDate('');
    // Need immediate fetch
    setTimeout(() => {
      fetchInvoices();
    }, 0);
  };

  const columns = [
    { header: 'Customer', accessor: 'customer_name' },
    { header: 'Email', accessor: 'customer_email' },
    { header: 'Plan (Snapshot)', accessor: 'plan_snapshot_name' },
    { 
      header: 'Amount Charged', 
      render: (row) => <span className="font-bold text-slate-900">₹{parseFloat(row.amount_charged).toFixed(2)}</span> 
    },
    { 
      header: 'Billing Start', 
      render: (row) => <span>{new Date(row.billing_period_start).toLocaleDateString()}</span> 
    },
    { 
      header: 'Billing End', 
      render: (row) => <span>{new Date(row.billing_period_end).toLocaleDateString()}</span> 
    },
    { 
      header: 'Type', 
      render: (row) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold uppercase border ${
          row.invoice_type === 'new' 
            ? 'bg-blue-50 text-blue-700 border-blue-200' 
            : 'bg-indigo-50 text-indigo-750 border-indigo-200'
        }`}>
          {row.invoice_type}
        </span>
      ) 
    },
    { 
      header: 'Created At', 
      render: (row) => <span>{new Date(row.created_at).toLocaleDateString()}</span> 
    }
  ];

  return (
    <div className="space-y-6">
      
      {/* Header & filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-slate-200 gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Revenue Invoices</h2>
          <p className="text-slate-500 text-sm mt-0.5">Audit transaction invoices, review discount snapshots, and analyze active billing cycles</p>
        </div>
        
        {/* Date range filters */}
        <form onSubmit={handleFilterSubmit} className="flex flex-wrap items-end gap-3">
          <div className="w-40 text-xs">
            <span className="block font-medium text-slate-500 mb-1">From Date</span>
            <input
              type="date"
              value={fromDate}
              onChange={(e) => setFromDate(e.target.value)}
              className="w-full border border-slate-300 rounded px-2.5 py-1.5 text-sm bg-white text-slate-700 focus:outline-none focus:border-blue-600"
            />
          </div>
          <div className="w-40 text-xs">
            <span className="block font-medium text-slate-500 mb-1">To Date</span>
            <input
              type="date"
              value={toDate}
              onChange={(e) => setToDate(e.target.value)}
              className="w-full border border-slate-300 rounded px-2.5 py-1.5 text-sm bg-white text-slate-700 focus:outline-none focus:border-blue-600"
            />
          </div>
          <div className="flex items-center space-x-2">
            <button
              type="submit"
              className="bg-slate-800 hover:bg-slate-900 text-white text-sm font-semibold px-4 py-2 rounded-md cursor-pointer transition-colors shadow-sm inline-flex items-center space-x-1"
            >
              <Search className="w-4 h-4" />
              <span>Apply</span>
            </button>
            {(fromDate || toDate) && (
              <button
                type="button"
                onClick={handleClearFilters}
                className="text-xs text-slate-500 hover:text-slate-800 cursor-pointer"
              >
                Clear
              </button>
            )}
          </div>
        </form>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 text-sm">
          {error}
        </div>
      )}

      <DataTable
        columns={columns}
        data={invoices}
        loading={loading}
        emptyMessage="No billing invoices recorded within this date range."
      />

    </div>
  );
};

export default Invoices;
