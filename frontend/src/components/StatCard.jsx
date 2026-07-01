import React from 'react';

const StatCard = ({ title, value, description, icon: Icon, trend }) => {
  return (
    <div className="bg-white border border-slate-200 rounded-lg p-6 shadow-sm flex items-start justify-between">
      <div className="space-y-2">
        <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider block">{title}</span>
        <h3 className="text-3xl font-extrabold text-slate-900 tracking-tight">{value}</h3>
        {description && (
          <p className="text-xs text-slate-500 flex items-center space-x-1">
            {trend && (
              <span className={`font-semibold ${trend.type === 'up' ? 'text-emerald-600' : 'text-rose-600'}`}>
                {trend.value}
              </span>
            )}
            <span>{description}</span>
          </p>
        )}
      </div>
      {Icon && (
        <div className="p-2.5 bg-slate-50 rounded-md border border-slate-100 text-slate-600">
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  );
};

export default StatCard;
