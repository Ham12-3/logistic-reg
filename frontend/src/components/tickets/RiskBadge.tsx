'use client';

import { cn, getRiskLevel, getRiskColors } from '@/lib/utils';
import { AlertTriangle, AlertCircle, Shield, ShieldCheck, HelpCircle } from 'lucide-react';

interface RiskBadgeProps {
  probability: number | null | undefined;
  showIcon?: boolean;
  showPercentage?: boolean;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export function RiskBadge({
  probability,
  showIcon = true,
  showPercentage = true,
  size = 'md',
  className,
}: RiskBadgeProps) {
  const level = getRiskLevel(probability);
  const colors = getRiskColors(level);
  const percent = probability !== null && probability !== undefined
    ? Math.round(probability * 100)
    : null;

  const sizeClasses = {
    sm: 'px-1.5 py-0.5 text-xs gap-1',
    md: 'px-2 py-1 text-sm gap-1.5',
    lg: 'px-3 py-1.5 text-base gap-2',
  };

  const iconSizes = {
    sm: 'w-3 h-3',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
  };

  const Icon = {
    critical: AlertCircle,
    high: AlertTriangle,
    medium: AlertTriangle,
    low: ShieldCheck,
    none: HelpCircle,
  }[level];

  return (
    <span
      className={cn(
        'inline-flex items-center font-medium rounded-full',
        colors.bg,
        colors.text,
        sizeClasses[size],
        className
      )}
    >
      {showIcon && <Icon className={iconSizes[size]} />}
      {showPercentage && percent !== null ? (
        <span>{percent}%</span>
      ) : (
        <span className="capitalize">{level === 'none' ? 'N/A' : level}</span>
      )}
    </span>
  );
}

interface RiskMeterProps {
  probability: number | null | undefined;
  showLabel?: boolean;
  className?: string;
}

export function RiskMeter({ probability, showLabel = true, className }: RiskMeterProps) {
  const percent = probability !== null && probability !== undefined
    ? Math.round(probability * 100)
    : 0;
  const level = getRiskLevel(probability);
  const colors = getRiskColors(level);

  return (
    <div className={cn('w-full', className)}>
      {showLabel && (
        <div className="flex justify-between items-center mb-1">
          <span className="text-sm font-medium text-gray-700">Breach Risk</span>
          <span className={cn('text-sm font-semibold', colors.text)}>
            {probability !== null && probability !== undefined ? `${percent}%` : 'N/A'}
          </span>
        </div>
      )}
      <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
        <div
          className={cn(
            'h-full rounded-full transition-all duration-500',
            level === 'critical' && 'bg-red-500',
            level === 'high' && 'bg-orange-500',
            level === 'medium' && 'bg-yellow-500',
            level === 'low' && 'bg-green-500',
            level === 'none' && 'bg-gray-300'
          )}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
