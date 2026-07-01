import React from 'react';

const FormField = ({ label, error, required, children }) => {
  return (
    <div className="space-y-1.5">
      {label && (
        <label className="block text-sm font-medium text-slate-700">
          {label} {required && <span className="text-red-500">*</span>}
        </label>
      )}
      <div>{children}</div>
      {error && (
        <p className="text-xs text-red-600 mt-1">
          {Array.isArray(error) ? error[0] : error}
        </p>
      )}
    </div>
  );
};

export default FormField;
