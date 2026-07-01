import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import StatCard from '../../components/StatCard';
import { CreditCard, Calendar, Users, Award, TrendingUp } from 'lucide-react';

const Dashboard = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await client.get('/api/v1/business/dashboard/');
        setData(response.data);
      } catch (err) {
        setError('Failed to fetch dashboard metrics.');
      } finally {
        setLoading(false);
      }
    };
    fetchDashboard();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-200 rounded w-1/4 animate-pulse"></div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-32 bg-white border border-slate-200 rounded-lg animate-pulse"></div>
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 text-sm">
        {error || 'Could not load business analytics dashboard.'}
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Welcome Header */}
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Dashboard</h2>
        <p className="text-slate-500 text-sm mt-0.5">Real-time revenue, customers, and active subscription statistics</p>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <StatCard
          title="Total Revenue"
          value={`₹${parseFloat(data.total_revenue).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`}
          description="lifetime gross revenue"
          icon={CreditCard}
        />
        <StatCard
          title="Active Subscriptions"
          value={data.subscriptions.active}
          description="currently active users"
          icon={Calendar}
        />
        <StatCard
          title="Unique Customers"
          value={data.unique_customers}
          description="lifetime active database"
          icon={Users}
        />
        <StatCard
          title="Total Billing Items"
          value={data.subscriptions.total}
          description="total historical cycles"
          icon={Award}
        />
      </div>

      {/* Analytics Lists */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Top Active Plans */}
        <div className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 lg:col-span-2">
          <h3 className="text-sm font-semibold text-slate-800 uppercase tracking-wider mb-4 flex items-center space-x-2">
            <TrendingUp className="w-4 h-4 text-blue-600" />
            <span>Top Performing Plans</span>
          </h3>
          {data.top_active_plans.length === 0 ? (
            <p className="text-sm text-slate-400 py-6 text-center">No subscriptions active on any plan yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.top_active_plans.map((item, idx) => (
                <div key={idx} className="flex items-center justify-between py-3.5 first:pt-0 last:pb-0">
                  <div className="flex items-center space-x-3">
                    <span className="w-6 h-6 rounded-full bg-slate-100 flex items-center justify-center text-xs font-bold text-slate-500">
                      {idx + 1}
                    </span>
                    <span className="text-sm font-semibold text-slate-800">{item.plan__plan_name}</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className="text-sm font-bold text-slate-900">{item.count}</span>
                    <span className="text-xs text-slate-400">active subscribers</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Subscription Distribution Summary */}
        <div className="bg-white border border-slate-200 rounded-lg shadow-sm p-6">
          <h3 className="text-sm font-semibold text-slate-800 uppercase tracking-wider mb-4">
            Cycle States Distribution
          </h3>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-500 mb-1">
                <span>Active</span>
                <span>{data.subscriptions.active}</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-1.5">
                <div 
                  className="bg-emerald-500 h-1.5 rounded-full" 
                  style={{ width: `${(data.subscriptions.active / (data.subscriptions.total || 1)) * 100}%` }}
                ></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-500 mb-1">
                <span>Expired</span>
                <span>{data.subscriptions.expired}</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-1.5">
                <div 
                  className="bg-amber-500 h-1.5 rounded-full" 
                  style={{ width: `${(data.subscriptions.expired / (data.subscriptions.total || 1)) * 100}%` }}
                ></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-500 mb-1">
                <span>Cancelled</span>
                <span>{data.subscriptions.cancelled}</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-1.5">
                <div 
                  className="bg-rose-500 h-1.5 rounded-full" 
                  style={{ width: `${(data.subscriptions.cancelled / (data.subscriptions.total || 1)) * 100}%` }}
                ></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
