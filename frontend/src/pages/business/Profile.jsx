import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import FormField from '../../components/FormField';
import { Save, CheckCircle } from 'lucide-react';

const Profile = () => {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Form states
  const [businessName, setBusinessName] = useState('');
  const [businessType, setBusinessType] = useState('');
  const [description, setDescription] = useState('');
  const [website, setWebsite] = useState('');
  const [logoUrl, setLogoUrl] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await client.get('/api/v1/business/profile/');
        const data = response.data;
        setProfile(data);
        
        setBusinessName(data.business_name || '');
        setBusinessType(data.business_type || '');
        setDescription(data.description || '');
        setWebsite(data.website || '');
        setLogoUrl(data.logo_url || '');
      } catch (err) {
        setError('Failed to load profile. Please refresh.');
      } finally {
        setLoading(false);
      }
    };
    fetchProfile();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setSuccess('');
    setFieldErrors({});

    try {
      const response = await client.patch('/api/v1/business/profile/', {
        business_name: businessName,
        business_type: businessType,
        description,
        website,
        logo_url: logoUrl
      });
      setProfile(response.data);
      setSuccess('Profile updated successfully.');
    } catch (err) {
      if (err.normalized?.fields) {
        setFieldErrors(err.normalized.fields);
      } else {
        setError(err.normalized?.message || 'Failed to update profile.');
      }
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-200 rounded w-1/4 animate-pulse"></div>
        <div className="bg-white border border-slate-200 rounded-lg p-6 h-96 animate-pulse"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Business Profile</h2>
        <p className="text-slate-500 text-sm mt-0.5">Manage your public directory listing and website references</p>
      </div>

      {success && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-md p-4 text-sm flex items-center space-x-2">
          <CheckCircle className="w-5 h-5 flex-shrink-0" />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 text-sm">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 space-y-6">
        
        {/* Verification Status */}
        <div className="flex items-center justify-between bg-slate-50 border border-slate-100 rounded-md px-4 py-3 text-sm">
          <div>
            <p className="font-semibold text-slate-700">Verification Status</p>
            <p className="text-xs text-slate-500 mt-0.5">Verified businesses receive preferential ranking</p>
          </div>
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
            profile?.is_verified 
              ? 'bg-emerald-50 text-emerald-700 border-emerald-200' 
              : 'bg-amber-50 text-amber-700 border-amber-200'
          }`}>
            {profile?.is_verified ? 'Verified Partner' : 'Verification Pending'}
          </span>
        </div>

        {/* Slug (Immutable) */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Directory Link Slug
          </label>
          <input
            type="text"
            disabled
            value={profile?.business_slug || ''}
            className="w-full border border-slate-200 rounded-md px-3 py-2 text-sm text-slate-400 bg-slate-50 select-none cursor-not-allowed"
          />
          <p className="text-xs text-slate-400 mt-1">Immutable reference slug generated from your company name.</p>
        </div>

        {/* Business Name */}
        <FormField label="Business Name" error={fieldErrors.business_name} required>
          <input
            type="text"
            required
            value={businessName}
            onChange={(e) => setBusinessName(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
          />
        </FormField>

        {/* Business Type */}
        <FormField label="Business Category" error={fieldErrors.business_type}>
          <input
            type="text"
            value={businessType}
            onChange={(e) => setBusinessType(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
            placeholder="e.g. gym, OTT, software, boxing"
          />
        </FormField>

        {/* Website */}
        <FormField label="Website URL" error={fieldErrors.website}>
          <input
            type="text"
            value={website}
            onChange={(e) => setWebsite(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
            placeholder="https://example.com"
          />
        </FormField>

        {/* Logo URL */}
        <FormField label="Logo URL (Avatar String)" error={fieldErrors.logo_url}>
          <input
            type="text"
            value={logoUrl}
            onChange={(e) => setLogoUrl(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
            placeholder="https://example.com/logo.png"
          />
        </FormField>

        {/* Description */}
        <FormField label="Business Description" error={fieldErrors.description}>
          <textarea
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600 resize-y"
            placeholder="Provide details about your memberships, rules, locations, etc."
          ></textarea>
        </FormField>

        {/* Save button */}
        <div className="pt-4 border-t border-slate-100 flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center space-x-2 bg-slate-800 hover:bg-slate-900 text-white text-sm font-semibold px-4 py-2.5 rounded-md shadow-sm transition-colors cursor-pointer disabled:opacity-50"
          >
            {saving ? (
              <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
            ) : (
              <>
                <Save className="w-4.5 h-4.5" />
                <span>Save Changes</span>
              </>
            )}
          </button>
        </div>

      </form>
    </div>
  );
};

export default Profile;
