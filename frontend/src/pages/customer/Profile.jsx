import React, { useState, useEffect } from 'react';
import client from '../../api/client';
import FormField from '../../components/FormField';
import { Save, CheckCircle, User } from 'lucide-react';

const Profile = () => {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Form states
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [avatarUrl, setAvatarUrl] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await client.get('/api/v1/customer/profile/');
        const data = response.data;
        setProfile(data);
        
        setFullName(data.full_name || '');
        setPhone(data.phone || '');
        setAvatarUrl(data.avatar_url || '');
      } catch (err) {
        setError('Failed to load profile details.');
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
      const response = await client.patch('/api/v1/customer/profile/', {
        full_name: fullName,
        phone,
        avatar_url: avatarUrl
      });
      setProfile(response.data);
      setSuccess('Profile details updated successfully.');
    } catch (err) {
      if (err.normalized?.fields) {
        setFieldErrors(err.normalized.fields);
      } else {
        setError(err.normalized?.message || 'Failed to update profile details.');
      }
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-200 rounded w-1/4 animate-pulse"></div>
        <div className="bg-white border border-slate-200 rounded-lg p-6 h-80 animate-pulse"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">My Profile</h2>
        <p className="text-slate-500 text-sm mt-0.5">Manage your user registration credentials and contact details</p>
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
        
        {/* Avatar Profile Box */}
        <div className="flex items-center space-x-4 pb-4 border-b border-slate-100">
          <div className="w-12 h-12 bg-slate-50 border border-slate-100 rounded-full flex items-center justify-center text-slate-400 overflow-hidden">
            {avatarUrl ? (
              <img src={avatarUrl} alt="Avatar" className="w-full h-full object-cover" />
            ) : (
              <User className="w-6 h-6" />
            )}
          </div>
          <div>
            <p className="text-sm font-bold text-slate-800">Your Avatar Preview</p>
            <p className="text-xs text-slate-400 mt-0.5">Provided as reference string URL below</p>
          </div>
        </div>

        {/* Email Address (Read-only) */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Registered Email Address
          </label>
          <input
            type="email"
            disabled
            value={profile?.email || ''}
            className="w-full border border-slate-200 rounded-md px-3 py-2 text-sm text-slate-400 bg-slate-50 select-none cursor-not-allowed"
          />
          <p className="text-xs text-slate-400 mt-1">Credentials email is used for verification and login.</p>
        </div>

        {/* Full Name */}
        <FormField label="Full Name" error={fieldErrors.full_name} required>
          <input
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
          />
        </FormField>

        {/* Phone */}
        <FormField label="Phone Reference" error={fieldErrors.phone}>
          <input
            type="text"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
            placeholder="e.g. +91 9999999999"
          />
        </FormField>

        {/* Avatar URL */}
        <FormField label="Avatar String URL" error={fieldErrors.avatar_url}>
          <input
            type="text"
            value={avatarUrl}
            onChange={(e) => setAvatarUrl(e.target.value)}
            className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 bg-white focus:outline-none focus:border-blue-600"
            placeholder="https://example.com/photo.jpg"
          />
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
                <span>Save Profile</span>
              </>
            )}
          </button>
        </div>

      </form>
    </div>
  );
};

export default Profile;
