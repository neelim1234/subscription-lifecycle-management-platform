import React from 'react';
import { Link } from 'react-router-dom';
import { Layers, ArrowRight, ShieldCheck, Zap, Activity } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const Landing = () => {
  const { user } = useAuth();

  return (
    <div className="bg-slate-50 min-h-screen flex flex-col justify-between">
      
      {/* Hero Section */}
      <section className="max-w-4xl mx-auto px-4 text-center py-20">
        <div className="inline-flex items-center space-x-2 bg-blue-50 text-blue-700 px-3 py-1 rounded-full text-xs font-semibold mb-6">
          <Zap className="w-3.5 h-3.5" />
          <span>Complete Multi-Tenant Engine</span>
        </div>

        <h1 className="text-4xl sm:text-5xl font-bold text-slate-900 tracking-tight leading-tight">
          Subscription Lifecycle <br />
          <span className="text-blue-600">Management Platform</span>
        </h1>

        <p className="text-lg text-slate-600 max-w-2xl mx-auto mt-6">
          A secure, high-performance platform where businesses configure custom plans, and customers subscribe and manage cycles in a unified dashboard.
        </p>

        <div className="mt-10 flex flex-wrap justify-center gap-4">
          <Link
            to="/businesses"
            className="bg-slate-900 hover:bg-slate-950 text-white font-medium px-6 py-3 rounded-md shadow-sm transition-colors flex items-center space-x-2 cursor-pointer"
          >
            <span>Browse Businesses</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
          
          {!user && (
            <>
              <Link
                to="/signup?role=business"
                className="bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-medium px-5 py-3 rounded-md transition-colors cursor-pointer"
              >
                Register as Business
              </Link>
              <Link
                to="/signup?role=customer"
                className="bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-medium px-5 py-3 rounded-md transition-colors cursor-pointer"
              >
                Sign up as Customer
              </Link>
            </>
          )}
        </div>
      </section>

      {/* How it Works / Features Section */}
      <section className="bg-white border-t border-slate-200 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-12">
            <h2 className="text-2xl font-bold text-slate-900">Platform Features</h2>
            <p className="text-slate-500 mt-2">Engineered to support core business models out of the box</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Feature 1 */}
            <div className="border border-slate-200 rounded-lg p-6 bg-slate-50/50 hover:bg-slate-50 transition-colors">
              <div className="w-10 h-10 rounded-md bg-blue-100 flex items-center justify-center mb-4">
                <ShieldCheck className="w-5 h-5 text-blue-600" />
              </div>
              <h3 className="text-base font-semibold text-slate-800">Role Isolation</h3>
              <p className="text-slate-500 text-sm mt-2">
                Decoupled workspaces for Business Owners and Customers. Scoped querysets secured at the database layer.
              </p>
            </div>

            {/* Feature 2 */}
            <div className="border border-slate-200 rounded-lg p-6 bg-slate-50/50 hover:bg-slate-50 transition-colors">
              <div className="w-10 h-10 rounded-md bg-blue-100 flex items-center justify-center mb-4">
                <Activity className="w-5 h-5 text-blue-600" />
              </div>
              <h3 className="text-base font-semibold text-slate-800">Automated Billing</h3>
              <p className="text-slate-500 text-sm mt-2">
                Immutable invoices with frozen plan snapshots for absolute bookkeeping security, even when plan parameters change.
              </p>
            </div>

            {/* Feature 3 */}
            <div className="border border-slate-200 rounded-lg p-6 bg-slate-50/50 hover:bg-slate-50 transition-colors">
              <div className="w-10 h-10 rounded-md bg-blue-100 flex items-center justify-center mb-4">
                <Zap className="w-5 h-5 text-blue-600" />
              </div>
              <h3 className="text-base font-semibold text-slate-800">Lifecycle Control</h3>
              <p className="text-slate-500 text-sm mt-2">
                Customers cancel, renew, schedule upgrades/downgrades, and manage auto-renewal toggles on-demand.
              </p>
            </div>
          </div>
        </div>
      </section>

    </div>
  );
};

export default Landing;
