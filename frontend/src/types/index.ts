export type Role =
  | 'super_admin'
  | 'owner'
  | 'admission_manager'
  | 'counsellor'
  | 'auditor'
  | 'viewer'

export type Priority = 'Hot' | 'Warm' | 'Cold'

export type PipelineStage =
  | 'New Enquiry'
  | 'Contact Pending'
  | 'Contacted'
  | 'Interested'
  | 'Counselling Scheduled'
  | 'Counselling Completed'
  | 'Application Started'
  | 'Application Submitted'
  | 'Admission Confirmed'
  | 'Not Interested'
  | 'Lost'

export interface User {
  id: string
  email: string
  full_name: string
  is_verified: boolean
  is_active: boolean
  created_at: string
}

export interface Organisation {
  id: string
  name: string
  slug: string
  plan: 'starter' | 'growth' | 'business'
  settings?: Record<string, any> | null
  is_active: boolean
  created_at: string
}

export interface OrganisationUsage {
  organisation_id: string
  plan: 'starter' | 'growth' | 'business'
  monthly_price_inr: number
  is_active: boolean
  leads_used: number
  leads_limit: number
  seats_used: number
  seats_limit: number
  ai_used_this_month: number
  ai_limit: number
}

export interface Membership {
  id: string
  user_id: string
  organisation_id: string
  role: Role
  is_active: boolean
  created_at: string
  user_email?: string
  user_name?: string
}

export interface OrganisationInvite {
  id: string
  organisation_id: string
  email: string
  role: Role
  is_used: boolean
  is_revoked: boolean
  delivery_status?: 'pending' | 'sent' | 'failed'
  delivery_error?: string | null
  expires_at: string
  created_at: string
  invited_by_id?: string | null
  status: 'pending' | 'accepted' | 'revoked' | 'expired'
}

export interface InviteCreateResponse {
  id: string
  email: string
  role: Role
  expires_at: string
  accept_url: string
  email_sent: boolean
  message: string
}

export interface InvitePreview {
  email: string
  role: Role
  organisation_name: string
  expires_at: string
}

export interface AppNotification {
  id: string
  organisation_id: string
  user_id: string
  notification_type: 'followup_reminder' | 'overdue_task' | 'escalation' | 'invitation' | string
  title: string
  message: string
  resource_type?: string | null
  resource_id?: string | null
  is_read: boolean
  read_at?: string | null
  created_at: string
}

export interface AuthTokens {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface Activity {
  id: string
  lead_id: string
  organisation_id: string
  user_id: string | null
  activity_type: string
  title: string
  description: string | null
  metadata_info?: Record<string, any> | null
  created_at: string
  user?: {
    id: string
    full_name: string
    email: string
  } | null
}

export interface Lead {
  id: string
  organisation_id: string
  first_name: string
  last_name: string | null
  email: string | null
  phone: string
  alternate_phone: string | null
  course_of_interest: string | null
  source: string
  status: PipelineStage
  priority: Priority
  score: number
  assigned_to_id: string | null
  created_by_id: string | null
  notes: string | null
  custom_fields?: Record<string, any> | null
  is_active: boolean
  created_at: string
  updated_at: string
  assigned_to?: {
    id: string
    full_name: string
    email: string
  } | null
  created_by?: {
    id: string
    full_name: string
    email: string
  } | null
  activities?: Activity[]
}

export interface LeadListResponse {
  items: Lead[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface DuplicateCheckResponse {
  has_duplicate: boolean
  duplicate_by: string[]
  matched_lead_id?: string | null
  matched_lead_name?: string | null
  matched_lead_status?: string | null
}

export interface CSVImportResult {
  total_rows: number
  imported_count: number
  skipped_duplicates_count: number
  failed_count: number
  results: Array<{
    row_number: number
    status: 'imported' | 'skipped_duplicate' | 'failed'
    lead_id?: string
    lead_name?: string
    phone?: string
    error?: string
  }>
}

export interface FollowupTask {
  id: string
  organisation_id: string
  lead_id: string
  assigned_to_id: string | null
  created_by_id: string | null
  title: string
  task_type: string
  scheduled_at: string
  status: 'Pending' | 'Completed' | 'Cancelled' | 'Rescheduled'
  priority: 'High' | 'Medium' | 'Low'
  completed_at: string | null
  completed_by_id: string | null
  outcome_notes: string | null
  rescheduled_from_id: string | null
  reschedule_count: number
  is_escalated: boolean
  escalated_at: string | null
  escalation_reason: string | null
  created_at: string
  updated_at: string
  is_overdue: boolean
  lead?: Lead | null
  assigned_to?: {
    id: string
    full_name: string
    email: string
  } | null
}

export interface FollowupSummary {
  pending_count: number
  overdue_count: number
  due_today_count: number
  completed_today_count: number
  escalated_count: number
}

export interface StageColumn {
  stage: PipelineStage
  order: number
  leads: Lead[]
  count: number
}

export interface PipelineBoardResponse {
  stages: StageColumn[]
  total_leads: number
}

export interface AIMessage {
  id: string
  organisation_id: string
  lead_id: string
  user_id: string | null
  task_id: string | null
  prompt_template: string
  language: 'en' | 'ta'
  channel: 'whatsapp' | 'sms' | 'email'
  generated_content: string
  edited_content: string | null
  is_approved: boolean
  approved_at: string | null
  approved_by_id: string | null
  provider: string
  model: string
  tokens_used: number
  created_at: string
  updated_at: string
  lead?: Lead | null
  user?: {
    id: string
    full_name: string
    email: string
  } | null
}

export interface AIUsage {
  used_this_month: number
  monthly_limit: number
  percent_used: number
  plan_tier: string
  can_generate: boolean
}

export interface CommunicationTemplate {
  id: string
  organisation_id: string
  name: string
  category: string
  channel: string
  language: string
  template_text: string
  variables?: string[] | null
  is_system: boolean
  is_active: boolean
  created_at: string
}

export interface ScoreFactor {
  name: string
  points: number
  reason: string
  impact_type: 'positive' | 'negative' | 'neutral'
}

export interface LeadScoreExplanation {
  lead_id: string
  lead_name: string
  score: number
  priority: Priority
  factors: ScoreFactor[]
  summary: string
  recommended_action: string
}

export interface MissedLeadItem {
  lead_id: string
  first_name: string
  last_name?: string | null
  phone: string
  email?: string | null
  course_of_interest?: string | null
  created_at: string
  hours_uncontacted: number
  assigned_to_name?: string | null
}

export interface OverdueRecoveryItem {
  task_id: string
  lead_id: string
  lead_name: string
  lead_phone: string
  course_of_interest?: string | null
  task_title: string
  scheduled_at: string
  hours_overdue: number
  severity: 'critical' | 'urgent' | 'high'
  assigned_to_name?: string | null
  reschedule_count: number
}

export interface StalledLeadItem {
  lead_id: string
  name: string
  phone: string
  course_of_interest?: string | null
  status: string
  days_inactive: number
  last_activity_at?: string | null
  assigned_to_name?: string | null
}

export interface CounsellingAwaitingItem {
  lead_id: string
  name: string
  phone: string
  course_of_interest?: string | null
  scheduled_time?: string | null
  days_overdue: number
  assigned_to_name?: string | null
}

export interface RecoverySummary {
  missed_leads_count: number
  overdue_tasks_count: number
  stalled_leads_count: number
  counselling_awaiting_count: number
  total_at_risk: number
  recovery_health_score: number
  estimated_recoverable_admissions: number
}

export type RecoveryCategory =
  | 'ALL'
  | 'URGENT RECOVERY'
  | 'HIGH PRIORITY'
  | 'FOLLOW-UP DUE'
  | 'RE-ENGAGEMENT'
  | 'APPLICATION RECOVERY'
  | 'COUNSELLING RECOVERY'
  | 'HEALTHY PIPELINE'

export interface RecoveryOverview {
  urgent_recovery_count: number
  high_priority_count: number
  followup_due_count: number
  re_engagement_count: number
  application_recovery_count: number
  counselling_recovery_count: number
  healthy_pipeline_count: number
  total_at_risk: number
  recovery_health_score: number
  estimated_recoverable_admissions: number
}

export interface RecoveryQueueItem {
  lead_id: string
  student_name: string
  phone: string
  email?: string | null
  course?: string | null
  source: string
  pipeline_stage: string
  recovery_category: string
  recovery_score: number
  last_contact_date?: string | null
  days_inactive: number
  assigned_counsellor_id?: string | null
  assigned_counsellor_name?: string | null
  recommended_action: string
  is_eligible_for_outreach: boolean
  is_opted_out: boolean
}

export interface RecoveryQueueResponse {
  items: RecoveryQueueItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface RecoveryLeadDetail {
  lead_id: string
  student_name: string
  phone: string
  email?: string | null
  course?: string | null
  pipeline_stage: string
  assigned_counsellor_id?: string | null
  assigned_counsellor_name?: string | null
  is_opted_out: boolean
  score_detail: {
    lead_id: string
    lead_name: string
    recovery_score: number
    recovery_category: string
    is_eligible_for_outreach: boolean
    factors: Array<{ name: string; points: number; reason: string; impact_type: string }>
    explanation: string
    recommended_action: string
    days_inactive: number
    unanswered_followups_count: number
    deadline_proximity_days?: number | null
  }
  activities: Array<{
    id: string
    activity_type: string
    title: string
    description?: string | null
    created_at?: string | null
  }>
  tasks: Array<{
    id: string
    title: string
    task_type: string
    status: string
    priority: string
    scheduled_at?: string | null
    is_escalated: boolean
    reschedule_count: number
  }>
  dynamic_recommendation: string
}

export interface RecoveryActionRequest {
  action_type: 'assign_counsellor' | 'schedule_followup' | 'mark_contacted' | 'change_stage' | 'record_activity' | 'opt_out'
  assigned_to_id?: string
  followup_title?: string
  followup_type?: string
  scheduled_at?: string
  new_stage?: string
  stage_reason?: string
  activity_type?: string
  notes?: string
}

export interface RecoveryActionResponse {
  success: boolean
  message: string
  lead_id: string
  updated_recovery_score: number
  updated_recovery_category: string
  activity_id?: string | null
}

export interface RecoveryAnalyticsResponse {
  category_distribution: Array<{ category: string; count: number; color: string }>
  course_recovery_stats: Array<{ course: string; total_leads: number; at_risk_leads: number }>
  recovery_conversion_rate: number
  total_at_risk: number
  total_recovered: number
  recovery_health_score: number
}

export interface RecoveryGenerateMessageRequest {
  scenario: string
  language: 'en' | 'ta' | 'bilingual'
  channel?: string
  custom_instruction?: string
}

export interface RecoveryGenerateMessageResponse {
  id: string
  lead_id: string
  scenario: string
  language: string
  channel: string
  generated_content: string
  recommendation_reason: string
  is_approved: boolean
  created_at: string
}


export interface SuggestedRecoveryMessage {
  lead_id: string
  lead_name: string
  language: 'en' | 'ta'
  suggested_text: string
  channel: string
}

export interface GenerateRecoveryTasksRequest {
  lead_ids?: string[] | null
  category?: string
  assigned_to_id?: string | null
}

export interface GenerateRecoveryTasksResponse {
  tasks_created: number
  recovery_task_ids: string[]
  suggested_messages: SuggestedRecoveryMessage[]
}

export interface FunnelStageMetric {
  stage: string
  count: number
  percentage_of_total: number
  conversion_from_previous: number
}

export interface AdmissionFunnelReport {
  total_enquiries: number
  total_admissions: number
  overall_conversion_rate: number
  stages: FunnelStageMetric[]
}

export interface SourceMetric {
  source: string
  total_leads: number
  admissions_confirmed: number
  conversion_rate: number
}

export interface CourseMetric {
  course: string
  total_enquiries: number
  admissions_confirmed: number
  conversion_rate: number
}

export interface CounsellorScorecard {
  user_id: string
  counsellor_name: string
  counsellor_email: string
  role: string
  assigned_leads: number
  contacted_within_sla: number
  sla_compliance_rate: number
  overdue_tasks_count: number
  completed_tasks_count: number
  admissions_confirmed: number
  conversion_rate: number
  avg_first_contact_hours: number
  performance_tier: string
}

export interface DropReasonMetric {
  reason: string
  count: number
  percentage: number
}

export interface RecoveryImpactReport {
  total_at_risk_flagged: number
  recovery_tasks_initiated: number
  successfully_reactivated: number
  recovered_admissions: number
  recovery_conversion_rate: number
  estimated_recovered_revenue_inr: number
}

export interface ExecutiveAdmissionReport {
  funnel: AdmissionFunnelReport
  sources: SourceMetric[]
  courses: CourseMetric[]
  counsellors: CounsellorScorecard[]
  drop_reasons: DropReasonMetric[]
  recovery_impact: RecoveryImpactReport
}

export interface ApiError {
  detail: string | { message: string }
}
