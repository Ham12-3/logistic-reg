/**
 * TypeScript types for SLA Guard frontend
 */

export interface Ticket {
  id: number;
  created_at: string;
  updated_at: string;
  customer_id: string;
  category: string;
  customer_tier: string;
  text: string;
  status: string;
  assigned_team: string | null;
  current_priority: string;
  resolved_at: string | null;
  resolution_time_minutes: number | null;
  sla_target_minutes: number;
  breach_sla: boolean;
  escalated: boolean;
  breach_probability: number | null;
  escalation_probability: number | null;
  recommended_priority: string | null;
  recommended_team: string | null;
  time_open_minutes: number | null;
}

export interface CustomerHistory {
  ticket_count_30d: number;
  last_breach_flag: boolean;
  avg_resolution_time_minutes: number | null;
}

export interface TicketWithHistory extends Ticket {
  customer_history: CustomerHistory;
}

export interface TicketListResponse {
  tickets: Ticket[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface FeatureDriver {
  feature_name: string;
  coefficient: number;
  contribution: string;
  description: string;
}

export interface PredictionResponse {
  ticket_id: number | null;
  breach_probability: number;
  escalation_probability: number;
  recommended_priority: string;
  recommended_team: string;
  top_drivers: FeatureDriver[];
  model_version: string;
  timestamp: string;
}

export interface TeamCapacity {
  id: number;
  team_name: string;
  open_ticket_count: number;
  max_capacity: number;
  updated_at: string;
  is_over_capacity: boolean;
  utilization_percent: number;
}

export interface CategoryStats {
  category: string;
  count: number;
}

export interface BreachRiskBucket {
  bucket: string;
  count: number;
}

export interface TicketStats {
  total_tickets: number;
  open_tickets: number;
  breached_tickets: number;
  high_risk_tickets: number;
  avg_breach_probability: number | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
  database: string;
  models_loaded: boolean;
  breach_model_version: string | null;
  escalation_model_version: string | null;
}

export type TicketCategory =
  | 'technical'
  | 'billing'
  | 'security'
  | 'feature_request'
  | 'bug'
  | 'general'
  | 'account'
  | 'integration';

export type CustomerTier = 'bronze' | 'silver' | 'gold' | 'platinum';

export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed';

export type Priority = 'P1' | 'P2' | 'P3' | 'P4';

export interface TicketFilters {
  category?: string;
  customer_tier?: string;
  priority?: string;
  status?: string;
  search?: string;
  page?: number;
  page_size?: number;
}
