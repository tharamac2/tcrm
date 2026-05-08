export interface Role {
  id: string;
  name: string;
  hierarchy_level: number;
  permissions: Record<string, unknown>;
  is_system_role: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  department: string | null;
  employee_id: string | null;
  avatar_url: string | null;
  role_id: string;
  hierarchy_level: number;
  manager_id: string | null;
  status: string;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
  role: Role | null;
}

export interface Lead {
  id: string;
  contact_name: string;
  company_name: string | null;
  email: string | null;
  phone: string | null;
  whatsapp: string | null;
  source: string;
  campaign_id: string | null;
  status: string;
  priority: string;
  assigned_to: string | null;
  created_by: string | null;
  next_follow_up: string | null;
  last_contacted: string | null;
  notes: string | null;
  address: string | null;
  metadata_: Record<string, unknown> | null;
  is_deleted: number;
  created_at: string;
  updated_at: string;
  assignee_name: string | null;
  campaign_name: string | null;
}

export interface CallLog {
  id: string;
  lead_id: string;
  telecaller_id: string;
  called_at: string;
  duration_minutes: number;
  direction: string;
  outcome: string;
  notes: string | null;
  next_action: string | null;
  follow_up_at: string | null;
  created_at: string;
  telecaller_name: string | null;
  lead_contact_name: string | null;
}

export interface Campaign {
  id: string;
  name: string;
  description: string | null;
  channel: string;
  budget: string | null;
  spent: string;
  start_date: string | null;
  end_date: string | null;
  status: string;
  target_leads: number | null;
  created_by: string;
  is_deleted: number;
  created_at: string;
  updated_at: string;
  lead_count: number | null;
}

export interface Deal {
  id: string;
  lead_id: string | null;
  title: string;
  stage: string;
  value: string;
  currency: string;
  invoice_number: string | null;
  payment_status: string;
  payment_due_date: string | null;
  amount_received: string;
  expected_close: string | null;
  owner_id: string | null;
  probability: number | null;
  description: string | null;
  is_deleted: number;
  created_at: string;
  updated_at: string;
  owner_name: string | null;
}

export interface Task {
  id: string;
  title: string;
  description: string | null;
  category: string;
  assigned_to: string;
  assigned_by: string;
  due_date: string;
  priority: string;
  status: string;
  related_lead_id: string | null;
  related_deal_id: string | null;
  is_deleted: number;
  created_at: string;
  updated_at: string;
  assignee_name: string | null;
  assigner_name: string | null;
}

export interface Message {
  id: string;
  sender_id: string;
  recipient_id: string | null;
  channel_id: string | null;
  content: string;
  tag: string;
  priority: string;
  status: string;
  parent_message_id: string | null;
  requires_approval: number;
  approved_by: string | null;
  approved_at: string | null;
  created_at: string;
  sender_name: string | null;
}

export interface Channel {
  id: string;
  name: string;
  description: string | null;
  type: string;
  created_by: string;
  min_level_to_post: number;
  is_active: number;
  created_at: string;
  unread_count: number | null;
}

export interface Escalation {
  id: string;
  type: string;
  source_entity: string;
  source_id: string;
  current_level: number;
  escalated_to: string | null;
  escalated_from: string | null;
  status: string;
  resolved_at: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  escalated_to_name: string | null;
}

export interface Notification {
  id: string;
  user_id: string;
  title: string;
  body: string;
  type: string;
  is_read: number;
  link_entity_type: string | null;
  link_entity_id: string | null;
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total_count: number;
  has_next: boolean;
}

export interface NotificationListResponse extends PaginatedResponse<Notification> {
  unread_count: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
