import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Layers } from 'lucide-react';

const Signup = () => {
  const { signup } = useAuth();
  const navigate = useNavigate();
  
  const [role, setRole] = useState('customer');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  
  // Business fields
  const [businessName, setBusinessName] = useState('');
  const [businessType, setBusinessType] = useState('');
  
  // Customer fields
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');

  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    const payload = {
      email,
      password,
      role,
    };

    if (role === 'business') {
      payload.business_name = businessName;
      payload.business_type = businessType;
    } else {
      payload.full_name = fullName;
      payload.phone = phone;
    }

    const result = await signup(payload);
    setLoading(false);

    if (result.success) {
      if (role === 'business') {
        navigate('/business');
      } else {
        navigate('/customer');
      }
    } else {
      setError(result.error);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4 py-8">
      <div className="max-w-md w-full bg-white border border-slate-200 rounded-lg shadow-sm p-8">
        
        {/* Brand Icon */}
        <div className="flex flex-col items-center mb-6">
          <Link to="/" className="flex items-center space-x-2 text-slate-900 font-bold text-xl">
            <Layers className="w-8 h-8 text-blue-600" />
            <span>SubLifecycle</span>
          </Link>
          <h2 className="text-xl font-semibold text-slate-800 mt-4">Create your account</h2>
          <p className="text-slate-500 text-sm mt-1">Get started in seconds</p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-3 text-sm mb-4">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          
          {/* Role Selector */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
              Join As A
            </label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setRole('customer')}
                className={`py-2 px-3 border rounded-md text-sm font-medium text-center cursor-pointer transition-colors
                  ${role === 'customer' 
                    ? 'border-blue-600 bg-blue-50 text-blue-600 font-semibold' 
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'}`}
              >
                Customer
              </button>
              <button
                type="button"
                onClick={() => setRole('business')}
                className={`py-2 px-3 border rounded-md text-sm font-medium text-center cursor-pointer transition-colors
                  ${role === 'business' 
                    ? 'border-blue-600 bg-blue-50 text-blue-600 font-semibold' 
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'}`}
              >
                Business Owner
              </button>
            </div>
          </div>

          {/* Email input */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Email Address
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600 bg-white"
              placeholder="you@example.com"
            />
          </div>

          {/* Password input */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600 bg-white"
              placeholder="Min. 8 characters"
            />
          </div>

          {/* Business dynamic fields */}
          {role === 'business' && (
            <>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Business Name
                </label>
                <input
                  type="text"
                  required
                  value={businessName}
                  onChange={(e) => setBusinessName(e.target.value)}
                  className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600 bg-white"
                  placeholder="Acme Fitness LLC"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Business Category
                </label>
                <input
                  type="text"
                  value={businessType}
                  onChange={(e) => setBusinessType(e.target.value)}
                  className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600 bg-white"
                  placeholder="e.g. gym, ott, saas, otc"
                />
              </div>
            </>
          )}

          {/* Customer dynamic fields */}
          {role === 'customer' && (
            <>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600 bg-white"
                  placeholder="John Doe"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Phone Number
                </label>
                <input
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="w-full border border-slate-300 rounded-md px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600 bg-white"
                  placeholder="e.g. +91 9999999999"
                />
              </div>
            </>
          )}

          {/* Submit button */}
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-slate-800 hover:bg-slate-900 text-white rounded-md py-2.5 text-sm font-medium cursor-pointer transition-colors disabled:opacity-50"
          >
            {loading ? 'Creating Account...' : 'Sign Up'}
          </button>
        </form>

        <div className="mt-6 pt-6 border-t border-slate-100 text-center">
          <p className="text-sm text-slate-500">
            Already have an account?{' '}
            <Link to="/login" className="text-blue-600 hover:underline font-medium">
              Sign in instead
            </Link>
          </p>
        </div>

      </div>
    </div>
  );
};

export default Signup;
