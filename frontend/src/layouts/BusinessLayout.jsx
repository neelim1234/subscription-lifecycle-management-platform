import React from 'react';
import { NavLink, Outlet, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  BarChart3, 
  Building2, 
  Sparkles, 
  Users, 
  CalendarDays, 
  Receipt, 
  LogOut,
  Layers
} from 'lucide-react';

const BusinessLayout = () => {
  const { user, logout } = useAuth();

  const navItems = [
    { name: 'Dashboard', path: '/business', icon: BarChart3, end: true },
    { name: 'Profile', path: '/business/profile', icon: Building2 },
    { name: 'Plans', path: '/business/plans', icon: Sparkles },
    { name: 'Customers', path: '/business/customers', icon: Users },
    { name: 'Subscriptions', path: '/business/subscriptions', icon: CalendarDays },
    { name: 'Invoices', path: '/business/invoices', icon: Receipt },
  ];

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col fixed inset-y-0 left-0 z-40">
        {/* Brand Logo */}
        <div className="h-16 flex items-center px-6 border-b border-slate-200">
          <Link to="/" className="flex items-center space-x-2 text-slate-900 font-semibold text-lg">
            <Layers className="w-5 h-5 text-blue-600" />
            <span>SubLifecycle</span>
          </Link>
        </div>

        {/* User Info Bar */}
        <div className="px-6 py-4 border-b border-slate-100 bg-slate-50/50">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Business Owner</p>
          <p className="text-sm font-medium text-slate-700 truncate mt-0.5" title={user?.email}>
            {user?.email}
          </p>
        </div>

        {/* Navigation Links */}
        <nav className="flex-grow px-3 py-4 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.name}
              to={item.path}
              end={item.end}
              className={({ isActive }) => `
                flex items-center space-x-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors cursor-pointer
                ${isActive 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-950'}
              `}
            >
              <item.icon className="w-4.5 h-4.5" />
              <span>{item.name}</span>
            </NavLink>
          ))}
        </nav>

        {/* Sidebar Footer / Logout */}
        <div className="p-4 border-t border-slate-200 bg-slate-50/50">
          <button
            onClick={logout}
            className="w-full flex items-center space-x-3 px-3 py-2.5 rounded-md text-sm font-medium text-slate-600 hover:bg-red-50 hover:text-red-600 transition-colors cursor-pointer"
          >
            <LogOut className="w-4.5 h-4.5" />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Panel */}
      <div className="flex-grow pl-64 min-h-screen flex flex-col">
        {/* Top Header */}
        <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-8 sticky top-0 z-30">
          <h1 className="text-base font-semibold text-slate-800">Business Control Panel</h1>
          <div className="flex items-center space-x-4">
            <Link to="/businesses" className="text-sm font-medium text-slate-500 hover:text-slate-800">
              Public Catalog
            </Link>
          </div>
        </header>

        {/* Content Box */}
        <main className="flex-grow p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

export default BusinessLayout;
