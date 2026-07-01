import React from 'react';
import { Link, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Layers, User, LayoutDashboard, LogOut } from 'lucide-react';

const PublicLayout = () => {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center space-x-2 text-slate-900 font-semibold text-lg">
            <Layers className="w-6 h-6 text-blue-600" />
            <span>SubLifecycle</span>
          </Link>

          <nav className="flex items-center space-x-6">
            <Link to="/businesses" className="text-slate-600 hover:text-slate-900 text-sm font-medium">
              Browse Businesses
            </Link>

            {user ? (
              <div className="flex items-center space-x-4">
                <Link
                  to={user.role === 'business' ? '/business' : '/customer'}
                  className="inline-flex items-center space-x-1.5 text-blue-600 hover:text-blue-700 text-sm font-medium"
                >
                  <LayoutDashboard className="w-4 h-4" />
                  <span>Go to Dashboard</span>
                </Link>
                <button
                  onClick={logout}
                  className="inline-flex items-center space-x-1 text-slate-600 hover:text-slate-900 text-sm font-medium cursor-pointer"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Logout</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center space-x-3">
                <Link
                  to="/login"
                  className="text-slate-600 hover:text-slate-900 text-sm font-medium px-3 py-1.5 rounded-md"
                >
                  Sign in
                </Link>
                <Link
                  to="/signup"
                  className="bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-3.5 py-1.5 rounded-md shadow-sm"
                >
                  Create account
                </Link>
              </div>
            )}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-grow">
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-slate-200 py-6">
        <div className="max-w-7xl mx-auto px-4 text-center text-slate-500 text-sm">
          &copy; {new Date().getFullYear()} SubLifecycle Platform. All rights reserved.
        </div>
      </footer>
    </div>
  );
};

export default PublicLayout;
