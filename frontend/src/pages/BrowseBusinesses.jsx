import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import client from '../api/client';
import { Search, ChevronLeft, ChevronRight, Building } from 'lucide-react';

const BrowseBusinesses = () => {
  const [businesses, setBusinesses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // Pagination & Filtering
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [category, setCategory] = useState('');
  const [searchCategory, setSearchCategory] = useState('');
  const [count, setCount] = useState(0);

  const fetchBusinesses = async () => {
    setLoading(true);
    setError('');
    try {
      const params = { page, limit: 12 };
      if (searchCategory) {
        params.business_type = searchCategory;
      }
      
      const response = await client.get('/api/v1/businesses/', { params });
      const { results, count: totalCount } = response.data;
      
      setBusinesses(results);
      setCount(totalCount);
      setTotalPages(Math.ceil(totalCount / 12) || 1);
    } catch (err) {
      setError('Failed to fetch businesses. Please try again later.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBusinesses();
  }, [page, searchCategory]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    setSearchCategory(category);
  };

  const handleClearSearch = () => {
    setCategory('');
    setSearchCategory('');
    setPage(1);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      
      {/* Top section */}
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-8 border-b border-slate-200 gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Partner Businesses</h1>
          <p className="text-slate-500 text-sm mt-1">Explore and subscribe to memberships offered by registered companies</p>
        </div>
        
        {/* Search bar */}
        <form onSubmit={handleSearchSubmit} className="flex items-center space-x-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="Search category (e.g. gym)"
              className="pl-9 pr-4 py-2 border border-slate-300 rounded-md text-sm text-slate-900 bg-white w-64 focus:outline-none focus:border-blue-600"
            />
          </div>
          <button
            type="submit"
            className="bg-slate-800 hover:bg-slate-900 text-white text-sm font-medium px-4 py-2 rounded-md cursor-pointer transition-colors"
          >
            Search
          </button>
          {searchCategory && (
            <button
              type="button"
              onClick={handleClearSearch}
              className="text-sm text-slate-500 hover:text-slate-800 cursor-pointer"
            >
              Clear
            </button>
          )}
        </form>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-600 rounded-md p-4 mt-6 text-sm">
          {error}
        </div>
      )}

      {/* Grid container */}
      {loading ? (
        <div className="min-h-[300px] flex items-center justify-center">
          <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
        </div>
      ) : businesses.length === 0 ? (
        <div className="text-center py-16 bg-white border border-slate-200 rounded-lg shadow-sm mt-8">
          <Building className="w-12 h-12 text-slate-300 mx-auto mb-4" />
          <h3 className="text-base font-semibold text-slate-800">No businesses found</h3>
          <p className="text-slate-500 text-sm mt-1">Try resetting the category filter or searching for another term.</p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 mt-8">
            {businesses.map((biz) => (
              <div
                key={biz.id}
                className="bg-white border border-slate-200 rounded-lg shadow-sm p-6 hover:shadow transition-shadow flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="inline-block bg-blue-50 text-blue-700 text-xs font-semibold px-2 py-0.5 rounded-full uppercase">
                      {biz.business_type || 'Uncategorized'}
                    </span>
                    {biz.is_verified && (
                      <span className="text-xs font-medium text-emerald-600">✓ Verified</span>
                    )}
                  </div>
                  <h3 className="text-lg font-bold text-slate-900 mt-2">{biz.business_name}</h3>
                  <p className="text-slate-500 text-sm mt-2 line-clamp-3">
                    {biz.description || 'No description available for this business.'}
                  </p>
                </div>
                
                <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between">
                  <span className="text-xs text-slate-400">
                    Partner since {new Date(biz.created_at).toLocaleDateString()}
                  </span>
                  <Link
                    to={`/businesses/${biz.business_slug}`}
                    className="text-blue-600 hover:text-blue-700 text-sm font-semibold inline-flex items-center space-x-1"
                  >
                    <span>View Plans</span>
                    <span>&rarr;</span>
                  </Link>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination controls */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 sm:px-6 mt-10">
              <div className="flex flex-1 justify-between sm:hidden">
                <button
                  disabled={page === 1}
                  onClick={() => setPage((p) => Math.max(p - 1, 1))}
                  className="relative inline-flex items-center rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  disabled={page === totalPages}
                  onClick={() => setPage((p) => Math.min(p + 1, totalPages))}
                  className="relative ml-3 inline-flex items-center rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Next
                </button>
              </div>
              <div className="hidden sm:flex sm:flex-1 sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm text-slate-700">
                    Showing <span className="font-medium">{(page - 1) * 12 + 1}</span> to{' '}
                    <span className="font-medium">{Math.min(page * 12, count)}</span> of{' '}
                    <span className="font-medium">{count}</span> results
                  </p>
                </div>
                <div>
                  <nav className="isolate inline-flex -space-x-px rounded-md shadow-xs" aria-label="Pagination">
                    <button
                      disabled={page === 1}
                      onClick={() => setPage((p) => Math.max(p - 1, 1))}
                      className="relative inline-flex items-center rounded-l-md px-2 py-2 text-slate-400 ring-1 ring-inset ring-slate-300 hover:bg-slate-50 focus:z-20 focus:outline-offset-0 disabled:opacity-50 cursor-pointer"
                    >
                      <ChevronLeft className="h-5 h-5" />
                    </button>
                    <span className="relative inline-flex items-center px-4 py-2 text-sm font-semibold text-slate-900 ring-1 ring-inset ring-slate-300 focus:outline-offset-0">
                      Page {page} of {totalPages}
                    </span>
                    <button
                      disabled={page === totalPages}
                      onClick={() => setPage((p) => Math.min(p + 1, totalPages))}
                      className="relative inline-flex items-center rounded-r-md px-2 py-2 text-slate-400 ring-1 ring-inset ring-slate-300 hover:bg-slate-50 focus:z-20 focus:outline-offset-0 disabled:opacity-50 cursor-pointer"
                    >
                      <ChevronRight className="h-5 h-5" />
                    </button>
                  </nav>
                </div>
              </div>
            </div>
          )}
        </>
      )}

    </div>
  );
};

export default BrowseBusinesses;
