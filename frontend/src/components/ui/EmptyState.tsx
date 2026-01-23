'use client';

import { cn } from '@/lib/utils';
import { Inbox, FileText, BarChart3, AlertCircle } from 'lucide-react';
import { Button } from './Button';

interface EmptyStateProps {
  icon?: 'inbox' | 'file' | 'chart' | 'alert' | React.ReactNode;
  title: string;
  description?: string;
  action?: {
    label: string;
    onClick: () => void;
    loading?: boolean;
  };
  className?: string;
}

const iconMap = {
  inbox: Inbox,
  file: FileText,
  chart: BarChart3,
  alert: AlertCircle,
};

export function EmptyState({
  icon = 'inbox',
  title,
  description,
  action,
  className,
}: EmptyStateProps) {
  const renderIcon = () => {
    if (typeof icon === 'string' && icon in iconMap) {
      const Icon = iconMap[icon as keyof typeof iconMap];
      return <Icon className="w-6 h-6 text-gray-400" />;
    }
    return icon;
  };

  return (
    <div className={cn('flex flex-col items-center justify-center py-12 px-4', className)}>
      <div className="w-12 h-12 rounded-full bg-gray-100 flex items-center justify-center mb-4">
        {renderIcon()}
      </div>
      <h3 className="text-lg font-medium text-gray-900 text-center">{title}</h3>
      {description && (
        <p className="mt-1 text-sm text-gray-500 text-center max-w-sm">{description}</p>
      )}
      {action && (
        <Button
          onClick={action.onClick}
          loading={action.loading}
          className="mt-4"
        >
          {action.label}
        </Button>
      )}
    </div>
  );
}

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  retrying?: boolean;
}

export function ErrorState({
  title = 'Something went wrong',
  message,
  onRetry,
  retrying,
}: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4">
      <div className="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center mb-4">
        <AlertCircle className="w-6 h-6 text-red-500" />
      </div>
      <h3 className="text-lg font-medium text-gray-900 text-center">{title}</h3>
      <p className="mt-1 text-sm text-gray-500 text-center max-w-sm">{message}</p>
      {onRetry && (
        <Button onClick={onRetry} loading={retrying} variant="outline" className="mt-4">
          Try again
        </Button>
      )}
    </div>
  );
}
