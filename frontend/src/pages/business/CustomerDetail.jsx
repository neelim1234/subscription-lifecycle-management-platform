import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import client from '../../api/client';
import DataTable from '../../components/DataTable';
import StatusBadge from '../../components/StatusBadge';
import { ArrowLeft, User, Calendar, CreditCard } from 'lucide-react';

const CustomerDetail = () => {
  const { pk } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchCustomerDetail = async () => {
      try {
        const response = await client.get(`/api/v1/business/customers/${pk}/`);
        setData(response.data);
      } catch (err) {
        setError('Failed to load customer profile details.');
      } finally {
        setLoading(false);
      }
    };
    fetchCustomerDetail();
  }, [pk]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-200 rounded w-1/4 animate-pulse"></div>
        <div className="h-32 bg-white border border-slate-200 rounded-lg animate-pulse"></div>
        <div className="h-64 bg-white border border-slate-200 rounded-lg animate-pulse"></div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 text-sm space-y-4">
        <p>{error || 'Could not find customer profile record.'}</p>
        <Link to="/business/customers" className="text-sm font-semibold hover:underline inline-flex items-center space-x-1">
          <span>&larr; Back to Directory</span>
        </Link>
      </div>
    );
  }

  const { customer, subscriptions } = data;

  const columns = [
    { header: 'Plan Name', accessor: 'plan_name' },
    { 
      header: 'Status', 
      render: (row) => <StatusBadge status={row.status} /> 
    },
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
      header: 'Created On', 
      render: (row) => <span>{new Date(row.created_at).toLocaleDateString()}</span> 
    }
  ];

  return (
    <div className="space-y-8">
      
      {/* Top navigation */}
      <div>
        <Link 
          to="/business/customers" 
          className="text-slate-600 hover:text-slate-900 text-sm font-medium inline-flex items-center space-x-1 mb-4"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Customers List</span>
        </Link>
        <h2 className="text-2xl font-bold text-slate-900">Customer Profile Details</h2>
      </div>

      {/* Profile Details Card */}
      <div className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 flex items-start space-x-4">
        <div className="p-3 bg-slate-50 border border-slate-100 rounded-lg text-slate-600">
          <User className="w-6 h-6" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 flex-grow">
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Full Name</p>
            <p className="text-sm font-bold text-slate-800 mt-1">{customer.full_name}</p>
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Email Address</p>
            <p className="text-sm text-slate-800 mt-1">{customer.email}</p>
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Phone Reference</p>
            <p className="text-sm text-slate-800 mt-1">{customer.phone || '-'}</p>
          </div>
        </div>
      </div>

      {/* Subscriptions History Table */}
      <div className="space-y-4">
        <h3 className="text-base font-bold text-slate-800 flex items-center space-x-2">
          <Calendar className="w-4.5 h-4.5 text-blue-600" />
          <span>Subscription Membership Cycles</span>
        </h3>
        <DataTable
          columns={columns}
          data={subscriptions}
          loading={false}
          emptyMessage="No subscription records registered under your business for this customer."
        />
      </div>

    </div>
  );
};

export default CustomerDetail;
