'use client';

import { cn } from '@/lib/utils';
import { forwardRef } from 'react';
import { ChevronDown } from 'lucide-react';

interface SelectOption {
  value: string;
  label: string;
}

interface SelectPropsWithOptions extends Omit<React.SelectHTMLAttributes<HTMLSelectElement>, 'children'> {
  label?: string;
  error?: string;
  options: SelectOption[];
  placeholder?: string;
}

interface SelectPropsWithChildren extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  options?: never;
  placeholder?: never;
}

type SelectProps = SelectPropsWithOptions | SelectPropsWithChildren;

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, error, className, id, ...props }, ref) => {
    const selectId = id || label?.toLowerCase().replace(/\s+/g, '-');
    const hasOptions = 'options' in props && props.options;

    return (
      <div className="w-full">
        {label && (
          <label
            htmlFor={selectId}
            className="block text-sm font-medium text-gray-700 mb-1.5"
          >
            {label}
          </label>
        )}
        <div className="relative">
          <select
            ref={ref}
            id={selectId}
            className={cn(
              'block w-full rounded-lg border border-gray-300 bg-white text-gray-900',
              'text-sm appearance-none',
              'focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
              'disabled:bg-gray-50 disabled:text-gray-500',
              'transition-colors cursor-pointer',
              'pl-4 pr-10 py-2.5',
              error && 'border-red-500 focus:ring-red-500',
              className
            )}
            {...(hasOptions ? { children: undefined } : {})}
            {...props}
          >
            {hasOptions ? (
              <>
                {(props as SelectPropsWithOptions).placeholder && (
                  <option value="">{(props as SelectPropsWithOptions).placeholder}</option>
                )}
                {(props as SelectPropsWithOptions).options.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </>
            ) : (
              (props as SelectPropsWithChildren).children
            )}
          </select>
          <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none text-gray-400">
            <ChevronDown className="w-4 h-4" />
          </div>
        </div>
        {error && (
          <p className="mt-1.5 text-sm text-red-600">{error}</p>
        )}
      </div>
    );
  }
);

Select.displayName = 'Select';
