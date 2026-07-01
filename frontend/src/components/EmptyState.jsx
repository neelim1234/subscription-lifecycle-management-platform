import React from 'react';

const EmptyState = ({ title, message, icon: Icon, action }) => {
  return (
    <div className="bg-white border border-slate-200 rounded-lg p-12 text-center shadow-sm max-w-xl mx-auto">
      {Icon && (
        <div className="mx-auto w-12 h-12 rounded-full bg-slate-50 border border-slate-100 flex items-center justify-center text-slate-400 mb-4">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <h3 className="text-base font-semibold text-slate-800">{title}</h3>
      <p className="text-sm text-slate-500 mt-1 max-w-md mx-auto">{message}</p>
      {action && (
        <div className="mt-6">
          {action}
        </div>
      )}
    </div>
  );
};

export default EmptyState;
