import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import FormField from '../../components/FormField';
import DataTable from '../../components/DataTable';
import { Sparkles, Plus, AlertCircle, Trash2, ArrowLeft } from 'lucide-react';

const Plans = () => {
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  
  // Views navigation
  const [isCreating, setIsCreating] = useState(false);

  // Form states
  const [planName, setPlanName] = useState('');
  const [planCode, setPlanCode] = useState('');
  const [price, setPrice] = useState('');
  const [durationDays, setDurationDays] = useState('');
  const [discountPercent, setDiscountPercent] = useState('0.00');
  const [description, setDescription] = useState('');
  const [featuresText, setFeaturesText] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [formLoading, setFormLoading] = useState(false);

  // Warning state for deactivation
  const [deactivateWarning, setDeactivateWarning] = useState(null);

  const fetchPlans = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await client.get('/api/v1/business/plans/');
      setPlans(response.data);
    } catch (err) {
      setError('Failed to load subscription plans.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPlans();
  }, []);

  const handleDeactivate = async (planId) => {
    setError('');
    setSuccess('');
    setDeactivateWarning(null);
    try {
      const response = await client.delete(`/api/v1/business/plans/${planId}/deactivate/`);
      
      if (response.data.warning) {
        setDeactivateWarning(response.data.warning);
      } else {
        setSuccess('Plan deactivated successfully.');
      }
      fetchPlans();
    } catch (err) {
      setError(err.normalized?.message || 'Failed to deactivate plan.');
    }
  };

  const handleCreateSubmit = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setError('');
    setSuccess('');
    setFieldErrors({});

    // Transform multi-line features text to JSON metadata object
    const lines = featuresText
      .split('\n')
      .map((line) => line.trim())
      .filter((line) => line.length > 0);
    
    const features_metadata = {};
    lines.forEach((line) => {
      features_metadata[line] = true;
    });

    try {
      await client.post('/api/v1/business/plans/', {
        plan_name: planName,
        plan_code: planCode,
        price: parseFloat(price),
        duration_days: parseInt(durationDays),
        discount_percent: parseFloat(discountPercent),
        features_metadata,
        description,
      });

      setSuccess(`Plan ${planName} created successfully.`);
      setIsCreating(false);
      
      // Reset form fields
      setPlanName('');
      setPlanCode('');
      setPrice('');
      setDurationDays('');
      setDiscountPercent('0.00');
      setDescription('');
      setFeaturesText('');

      fetchPlans();
    } catch (err) {
      if (err.normalized?.fields) {
        setFieldErrors(err.normalized.fields);
      } else {
        setError(err.normalized?.message || 'Failed to create plan.');
      }
    } finally {
      setFormLoading(false);
    }
  };

  const columns = [
    { header: 'Name', accessor: 'plan_name' },
    { header: 'Code', accessor: 'plan_code' },
    { 
      header: 'Price', 
      render: (row) => (
        <span>
          ₹{parseFloat(row.price).toFixed(2)}
          {parseFloat(row.discount_percent) > 0 && (
            <span className="text-xs text-emerald-600 ml-1">(-{row.discount_percent}%)</span>
          )}
        </span>
      )
    },
    { header: 'Duration', render: (row) => <span>{row.duration_days} days</span> },
    { 
      header: 'Status', 
      render: (row) => (
        <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border ${
          row.is_active 
            ? 'bg-emerald-50 text-emerald-700 border-emerald-200' 
            : 'bg-slate-50 text-slate-500 border-slate-200'
        }`}>
          {row.is_active ? 'Active' : 'Inactive'}
        </span>
      ) 
    },
    {
      header: 'Actions',
      render: (row) => (
        row.is_active ? (
          <button
            onClick={() => handleDeactivate(row.id)}
            className="text-red-600 hover:text-red-800 font-medium inline-flex items-center space-x-1 cursor-pointer"
            title="Deactivate Plan"
          >
            <Trash2 className="w-4 h-4" />
            <span className="text-xs">Deactivate</span>
          </button>
        ) : (
          <span className="text-xs text-slate-400">No actions</span>
        )
      )
    }
  ];

  return (
    <div className="space-y-6">
      
      {/* Header section */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-200">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Subscription Plans</h2>
          <p className="text-slate-500 text-sm mt-0.5">Define membership options, pricing packages and access periods</p>
        </div>
        {!isCreating ? (
          <button
            onClick={() => setIsCreating(true)}
            className="inline-flex items-center space-x-2 bg-slate-800 hover:bg-slate-900 text-white text-sm font-semibold px-4 py-2 rounded-md shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Create Plan</span>
          </button>
        ) : (
          <button
            onClick={() => setIsCreating(false)}
            className="inline-flex items-center space-x-2 bg-slate-100 hover:bg-slate-200 text-slate-700 text-sm font-semibold px-4 py-2 rounded-md shadow-sm transition-colors cursor-pointer"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to List</span>
          </button>
        )}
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

      {deactivateWarning && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 rounded-md p-4 text-sm flex items-start space-x-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5 text-amber-600" />
          <div>
            <p className="font-semibold text-amber-900">Warning on Deactivation</p>
            <p className="mt-1">{deactivateWarning.note}</p>
            <button
              onClick={() => setDeactivateWarning(null)}
              className="mt-2 text-xs font-semibold text-slate-700 hover:text-slate-900 bg-white border border-slate-200 rounded px-2.5 py-1"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Conditional layout switch */}
      {!isCreating ? (
        <DataTable
          columns={columns}
          data={plans}
          loading={loading}
          emptyMessage="No subscription plans configured for this business yet."
        />
      ) : (
        <form onSubmit={handleCreateSubmit} className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 space-y-6 max-w-xl">
          
          <div className="grid grid-cols-2 gap-4">
            <FormField label="Plan Name" error={fieldErrors.plan_name} required>
              <input
                type="text"
                required
                value={planName}
                onChange={(e) => setPlanName(e.target.value)}
                className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
                placeholder="Basic Monthly"
              />
            </FormField>

            <FormField label="Unique Code" error={fieldErrors.plan_code} required>
              <input
                type="text"
                required
                value={planCode}
                onChange={(e) => setPlanCode(e.target.value)}
                className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
                placeholder="BASIC_30"
              />
            </FormField>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <FormField label="Price (₹)" error={fieldErrors.price} required>
              <input
                type="number"
                step="0.01"
                required
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
                placeholder="999.00"
              />
            </FormField>

            <FormField label="Duration (days)" error={fieldErrors.duration_days} required>
              <input
                type="number"
                required
                value={durationDays}
                onChange={(e) => setDurationDays(e.target.value)}
                className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
                placeholder="30"
              />
            </FormField>

            <FormField label="Discount (%)" error={fieldErrors.discount_percent}>
              <input
                type="number"
                step="0.01"
                value={discountPercent}
                onChange={(e) => setDiscountPercent(e.target.value)}
                className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
                placeholder="0.00"
              />
            </FormField>
          </div>

          <FormField label="Included Features (one per line)" error={fieldErrors.features_metadata}>
            <textarea
              rows={4}
              value={featuresText}
              onChange={(e) => setFeaturesText(e.target.value)}
              className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600 resize-y"
              placeholder="e.g.&#10;Spa Access&#10;Cardio Area Access&#10;1 Locker Room"
            ></textarea>
          </FormField>

          <FormField label="Plan Description" error={fieldErrors.description}>
            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600 resize-y"
              placeholder="Detailed description of plan pricing, restrictions..."
            ></textarea>
          </FormField>

          <div className="pt-4 border-t border-slate-100 flex justify-end">
            <button
              type="submit"
              disabled={formLoading}
              className="inline-flex items-center space-x-2 bg-slate-800 hover:bg-slate-900 text-white text-sm font-semibold px-4 py-2.5 rounded-md shadow-sm transition-colors cursor-pointer disabled:opacity-50"
            >
              {formLoading ? (
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
              ) : (
                <span>Create Plan</span>
              )}
            </button>
          </div>

        </form>
      )}

    </div>
  );
};

export default Plans;
