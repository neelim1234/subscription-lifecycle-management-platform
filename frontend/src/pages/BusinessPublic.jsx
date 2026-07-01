import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import client from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Sparkles, Check, ChevronRight, AlertCircle } from 'lucide-react';

const BusinessPublic = () => {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [business, setBusiness] = useState(null);
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [purchaseLoading, setPurchaseLoading] = useState(null); // stores plan.id being purchased
  const [purchaseMessage, setPurchaseMessage] = useState('');
  const [purchaseError, setPurchaseError] = useState('');

  const fetchBusinessAndPlans = async () => {
    setLoading(true);
    setError('');
    try {
      const bizRes = await client.get(`/api/v1/businesses/${slug}/`);
      setBusiness(bizRes.data);

      const plansRes = await client.get(`/api/v1/businesses/${slug}/plans/`);
      setPlans(plansRes.data);
    } catch (err) {
      setError('Business profile not found or failed to load active plans.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBusinessAndPlans();
  }, [slug]);

  const handlePurchase = async (plan) => {
    if (!user) {
      // Redirect unauthenticated users to login with role=customer
      navigate(`/login?role=customer&redirect=/businesses/${slug}`);
      return;
    }

    if (user.role !== 'customer') {
      setPurchaseError('Only customer accounts can purchase subscription plans.');
      return;
    }

    setPurchaseLoading(plan.id);
    setPurchaseError('');
    setPurchaseMessage('');

    try {
      const response = await client.post('/api/v1/subscriptions/purchase/', {
        plan_id: plan.id,
      });
      setPurchaseMessage(`Successfully subscribed to ${plan.plan_name}! Redirecting...`);
      
      // Redirect to customer portal after short delay
      setTimeout(() => {
        navigate('/customer');
      }, 2000);
    } catch (err) {
      setPurchaseError(err.normalized?.message || 'Purchase transaction failed.');
    } finally {
      setPurchaseLoading(null);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[400px] flex items-center justify-center">
        <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (error || !business) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
        <h2 className="text-xl font-bold text-slate-800">Profile Error</h2>
        <p className="text-slate-500 text-sm mt-1">{error || 'Business details not found.'}</p>
        <Link to="/businesses" className="text-blue-600 font-semibold text-sm hover:underline mt-4 inline-block">
          &larr; Back to Directory
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      
      {/* Profile Header Card */}
      <div className="bg-white border border-slate-200 rounded-lg shadow-sm p-8 mb-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2">
              <span className="inline-block bg-blue-50 text-blue-700 text-xs font-semibold px-2 py-0.5 rounded-full uppercase">
                {business.business_type || 'Services'}
              </span>
              {business.is_verified && (
                <span className="text-xs font-medium text-emerald-600">✓ Verified Partner</span>
              )}
            </div>
            <h1 className="text-3xl font-extrabold text-slate-900 mt-3">{business.business_name}</h1>
            <p className="text-slate-600 text-sm mt-3 max-w-3xl leading-relaxed">
              {business.description || 'No description provided by the business administrator.'}
            </p>
          </div>
          
          {business.website && (
            <a
              href={business.website.startsWith('http') ? business.website : `https://${business.website}`}
              target="_blank"
              rel="noopener noreferrer"
              className="bg-slate-100 hover:bg-slate-200 text-slate-700 text-sm font-medium px-4 py-2 rounded-md transition-colors shadow-sm"
            >
              Visit Website &nearr;
            </a>
          )}
        </div>
      </div>

      {/* Subscription Plans Section */}
      <h2 className="text-2xl font-bold text-slate-900 mb-6">Available Plans</h2>

      {purchaseMessage && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-md p-4 mb-6 text-sm">
          {purchaseMessage}
        </div>
      )}

      {purchaseError && (
        <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 mb-6 text-sm flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{purchaseError}</span>
        </div>
      )}

      {plans.length === 0 ? (
        <div className="text-center py-16 bg-white border border-slate-200 rounded-lg shadow-sm">
          <Sparkles className="w-12 h-12 text-slate-300 mx-auto mb-4" />
          <h3 className="text-base font-semibold text-slate-800">No active plans found</h3>
          <p className="text-slate-500 text-sm mt-1">Check back later for subscription listings.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {plans.map((plan) => {
            // Transform JSON metadata or simple key/value objects into features list safely
            let features = [];
            if (plan.features_metadata) {
              if (Array.isArray(plan.features_metadata)) {
                features = plan.features_metadata;
              } else if (typeof plan.features_metadata === 'object') {
                features = Object.entries(plan.features_metadata)
                  .filter(([_, val]) => val === true || typeof val === 'string' || typeof val === 'number')
                  .map(([key, val]) => typeof val === 'boolean' ? key.replace(/_/g, ' ') : `${key.replace(/_/g, ' ')}: ${val}`);
              }
            }

            const discount = parseFloat(plan.discount_percent);
            const originalPrice = parseFloat(plan.price);
            const hasDiscount = discount > 0;

            return (
              <div
                key={plan.id}
                className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 hover:shadow transition-shadow flex flex-col justify-between"
              >
                <div>
                  <h3 className="text-xl font-bold text-slate-900">{plan.plan_name}</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Code: {plan.plan_code}</p>
                  
                  {plan.description && (
                    <p className="text-slate-500 text-sm mt-3 leading-relaxed">{plan.description}</p>
                  )}

                  {/* Price info */}
                  <div className="my-6">
                    {hasDiscount ? (
                      <div className="flex items-baseline space-x-2">
                        <span className="text-3xl font-extrabold text-slate-900">
                          ₹{plan.effective_price}
                        </span>
                        <span className="text-sm text-slate-400 line-through">
                          ₹{originalPrice.toFixed(2)}
                        </span>
                        <span className="text-xs font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full">
                          {discount}% OFF
                        </span>
                      </div>
                    ) : (
                      <span className="text-3xl font-extrabold text-slate-900">
                        ₹{originalPrice.toFixed(2)}
                      </span>
                    )}
                    <span className="text-xs text-slate-400 block mt-1">
                      Valid for {plan.duration_days} days inclusive
                    </span>
                  </div>

                  {/* Features list */}
                  {features.length > 0 && (
                    <div className="border-t border-slate-100 pt-4 mt-4">
                      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
                        Included Features
                      </p>
                      <ul className="space-y-2">
                        {features.map((feature, idx) => (
                          <li key={idx} className="flex items-start text-sm text-slate-600 space-x-2">
                            <Check className="w-4 h-4 text-emerald-600 flex-shrink-0 mt-0.5" />
                            <span className="capitalize">{feature}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {/* Subscribe / Buy button */}
                <div className="mt-8 border-t border-slate-100 pt-4">
                  <button
                    onClick={() => handlePurchase(plan)}
                    disabled={purchaseLoading !== null}
                    className="w-full bg-slate-800 hover:bg-slate-900 text-white rounded-md py-2.5 text-sm font-medium cursor-pointer transition-colors shadow-sm disabled:opacity-50 flex items-center justify-center space-x-1"
                  >
                    {purchaseLoading === plan.id ? (
                      <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
                    ) : (
                      <>
                        <span>{user && user.role === 'business' ? 'Customer Account Required' : 'Subscribe Now'}</span>
                        <ChevronRight className="w-4 h-4" />
                      </>
                    )}
                  </button>
                </div>

              </div>
            );
          })}
        </div>
      )}

    </div>
  );
};

export default BusinessPublic;
