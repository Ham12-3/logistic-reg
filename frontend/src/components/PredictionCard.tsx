'use client';

import { PredictionResponse, FeatureDriver } from '@/types';
import clsx from 'clsx';

interface PredictionCardProps {
  prediction: PredictionResponse | null;
  loading?: boolean;
}

function RiskMeter({ label, value }: { label: string; value: number }) {
  const percent = Math.round(value * 100);
  let colorClass = 'bg-green-500';
  if (percent >= 80) colorClass = 'bg-red-500';
  else if (percent >= 60) colorClass = 'bg-orange-500';
  else if (percent >= 40) colorClass = 'bg-yellow-500';

  return (
    <div className="space-y-2">
      <div className="flex justify-between text-sm">
        <span className="font-medium text-gray-700">{label}</span>
        <span className={clsx(
          'font-bold',
          percent >= 80 ? 'text-red-600' :
          percent >= 60 ? 'text-orange-600' :
          percent >= 40 ? 'text-yellow-600' : 'text-green-600'
        )}>
          {percent}%
        </span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className={clsx('h-2 rounded-full transition-all duration-500', colorClass)}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}

function DriverItem({ driver }: { driver: FeatureDriver }) {
  const isPositive = driver.contribution === 'positive';

  return (
    <div className="flex items-start space-x-2 py-2 border-b border-gray-100 last:border-0">
      <span
        className={clsx(
          'flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold',
          isPositive ? 'bg-red-100 text-red-600' : 'bg-green-100 text-green-600'
        )}
      >
        {isPositive ? '+' : '-'}
      </span>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-gray-900">{driver.description}</p>
        <p className="text-xs text-gray-500">
          Coefficient: {driver.coefficient.toFixed(4)}
        </p>
      </div>
    </div>
  );
}

export default function PredictionCard({ prediction, loading }: PredictionCardProps) {
  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6 animate-pulse">
        <div className="h-6 bg-gray-200 rounded w-1/3 mb-4"></div>
        <div className="space-y-4">
          <div className="h-4 bg-gray-200 rounded"></div>
          <div className="h-4 bg-gray-200 rounded"></div>
          <div className="h-4 bg-gray-200 rounded w-2/3"></div>
        </div>
      </div>
    );
  }

  if (!prediction) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <p className="text-gray-500 text-center">No prediction available</p>
        <p className="text-sm text-gray-400 text-center mt-2">
          Run a prediction to see results
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      {/* Header */}
      <div className="bg-gray-50 px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-semibold text-gray-900">Prediction Results</h3>
        <p className="text-sm text-gray-500">Model version: {prediction.model_version}</p>
      </div>

      {/* Risk Meters */}
      <div className="p-6 space-y-6">
        <RiskMeter label="Breach Probability" value={prediction.breach_probability} />
        <RiskMeter label="Escalation Probability" value={prediction.escalation_probability} />
      </div>

      {/* Recommendations */}
      <div className="px-6 pb-6">
        <div className="grid grid-cols-2 gap-4">
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-xs text-gray-500 uppercase tracking-wide">Recommended Priority</p>
            <p className={clsx(
              'text-2xl font-bold mt-1',
              prediction.recommended_priority === 'P1' ? 'text-red-600' :
              prediction.recommended_priority === 'P2' ? 'text-orange-600' :
              prediction.recommended_priority === 'P3' ? 'text-yellow-600' : 'text-green-600'
            )}>
              {prediction.recommended_priority}
            </p>
          </div>
          <div className="bg-gray-50 rounded-lg p-4">
            <p className="text-xs text-gray-500 uppercase tracking-wide">Recommended Team</p>
            <p className="text-lg font-semibold text-gray-900 mt-1 capitalize">
              {prediction.recommended_team.replace('_', ' ')}
            </p>
          </div>
        </div>
      </div>

      {/* Top Drivers */}
      {prediction.top_drivers.length > 0 && (
        <div className="px-6 pb-6">
          <h4 className="text-sm font-semibold text-gray-900 mb-3">Top Risk Drivers</h4>
          <div className="bg-gray-50 rounded-lg p-4">
            {prediction.top_drivers.map((driver, index) => (
              <DriverItem key={index} driver={driver} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
