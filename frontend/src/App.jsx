import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';

// Layouts
import PublicLayout from './layouts/PublicLayout';
import BusinessLayout from './layouts/BusinessLayout';
import CustomerLayout from './layouts/CustomerLayout';

// Public Pages
import Landing from './pages/Landing';
import Login from './pages/Login';
import Signup from './pages/Signup';
import BrowseBusinesses from './pages/BrowseBusinesses';
import BusinessPublic from './pages/BusinessPublic';

// Business Pages (Stubs/Placeholders - will be fully implemented in Step 4)
import BusinessDashboard from './pages/business/Dashboard';
import BusinessProfile from './pages/business/Profile';
import BusinessPlans from './pages/business/Plans';
import BusinessCustomers from './pages/business/Customers';
import BusinessCustomerDetail from './pages/business/CustomerDetail';
import BusinessSubscriptions from './pages/business/Subscriptions';
import BusinessInvoices from './pages/business/Invoices';

// Customer Pages (Stubs/Placeholders - will be fully implemented in Step 5)
import CustomerProfile from './pages/customer/Profile';
import MySubscriptions from './pages/customer/MySubscriptions';

const App = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          
          {/* Public Routing */}
          <Route element={<PublicLayout />}>
            <Route path="/" element={<Landing />} />
            <Route path="/login" element={<Login />} />
            <Route path="/signup" element={<Signup />} />
            <Route path="/businesses" element={<BrowseBusinesses />} />
            <Route path="/businesses/:slug" element={<BusinessPublic />} />
          </Route>

          {/* Business Owner Workspace */}
          <Route
            path="/business"
            element={
              <ProtectedRoute allowedRoles={['business']}>
                <BusinessLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<BusinessDashboard />} />
            <Route path="profile" element={<BusinessProfile />} />
            <Route path="plans" element={<BusinessPlans />} />
            <Route path="customers" element={<BusinessCustomers />} />
            <Route path="customers/:pk" element={<BusinessCustomerDetail />} />
            <Route path="subscriptions" element={<BusinessSubscriptions />} />
            <Route path="invoices" element={<BusinessInvoices />} />
          </Route>

          {/* Customer Workspace */}
          <Route
            path="/customer"
            element={
              <ProtectedRoute allowedRoles={['customer']}>
                <CustomerLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<MySubscriptions />} />
            <Route path="profile" element={<CustomerProfile />} />
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />

        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
