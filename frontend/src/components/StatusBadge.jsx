import React from 'react';

const StatusBadge = ({ status }) => {
  const normStatus = (status || '').toLowerCase();

  let styles = 'bg-slate-50 text-slate-700 border-slate-200';

  if (normStatus === 'active') {
    styles = 'bg-emerald-50 text-emerald-700 border-emerald-200';
  } else if (normStatus === 'expired') {
    styles = 'bg-amber-50 text-amber-700 border-amber-200';
  } else if (normStatus === 'cancelled') {
    styles = 'bg-rose-50 text-rose-700 border-rose-200';
  }

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border ${styles}`}>
      {status}
    </span>
  );
};

export default StatusBadge;
