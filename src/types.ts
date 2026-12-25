export type Summary = {
  total_examinations: number;
  active_examinations: number;
  registered_students: number;
  connected_agents: number;
  completed_sessions: number;
  events_requiring_review: number;
  agent_disconnections: number;
  activity_trend: { label: string; value: number }[];
  data_source: string;
};

export type ActivityEvent = {
  id: string;
  event_type: string;
  severity: string;
  source: string;
  occurred_at: string | null;
  review_status: string;
  evidence: Record<string, unknown>;
};

export type Examination = {
  id: string;
  name: string;
  subject: string;
  type: string;
  status: string;
  duration_minutes: number;
  total_marks: number;
  created_at: string | null;
};

export type Student = {
  id: string;
  full_name: string;
  roll_number: string;
  class_name: string;
  is_active: boolean;
};

export type MonitoringSession = {
  id: string;
  examination_id: string;
  student_id: string;
  status: string;
  started_at: string | null;
  monitoring_gap_seconds: number;
};

export type ModelVersion = {
  id: string;
  model_type: string;
  version: string;
  status: string;
  precision: number | null;
  recall: number | null;
  f1_score: number | null;
  trained_at: string | null;
};
