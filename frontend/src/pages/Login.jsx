import React, { useState } from 'react';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Layers } from 'lucide-react';

const Login = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState(searchParams.get('role') || 'customer');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    const result = await login(email, password, role);
    setLoading(false);

    if (result.success) {
      // Redirect based on role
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
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <div className="max-w-md w-full bg-white border border-slate-200 rounded-lg shadow-sm p-8">
        
        {/* Brand Icon */}
        <div className="flex flex-col items-center mb-6">
          <Link to="/" className="flex items-center space-x-2 text-slate-900 font-bold text-xl">
            <Layers className="w-8 h-8 text-blue-600" />
            <span>SubLifecycle</span>
          </Link>
          <h2 className="text-xl font-semibold text-slate-800 mt-4">Sign in to your account</h2>
          <p className="text-slate-500 text-sm mt-1">Access your platform control workspace</p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-3 text-sm mb-4">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          
          {/* Role selector */}
          <div>
            <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
              Select Your Role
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
                Business Admin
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
              placeholder="••••••••"
            />
          </div>

          {/* Submit button */}
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-slate-800 hover:bg-slate-900 text-white rounded-md py-2.5 text-sm font-medium cursor-pointer transition-colors disabled:opacity-50"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-6 pt-6 border-t border-slate-100 text-center">
          <p className="text-sm text-slate-500">
            Don't have an account?{' '}
            <Link to="/signup" className="text-blue-600 hover:underline font-medium">
              Create an account
            </Link>
          </p>
        </div>

      </div>
    </div>
  );
};

export default Login;
