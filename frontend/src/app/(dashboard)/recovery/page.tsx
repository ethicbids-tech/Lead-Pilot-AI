'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  Award,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Copy,
  Info,
  Loader2,
  PhoneCall,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  X,
} from 'lucide-react'
import { recoveryApi } from '@/lib/api'
import {
  RecoveryActionRequest,
  RecoveryCategory,
  RecoveryLeadDetail,
  RecoveryOverview,
  RecoveryQueueItem,
  RecoveryQueueResponse,
} from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const RECOVERY_CATEGORIES: { label: string; value: RecoveryCategory; color: string; bg: string }[] = [
  { label: 'All Leads', value: 'ALL', color: 'text-slate-700', bg: 'bg-slate-100 hover:bg-slate-200' },
  { label: 'Urgent Recovery', value: 'URGENT RECOVERY', color: 'text-rose-700', bg: 'bg-rose-50 hover:bg-rose-100 border-rose-200' },
  { label: 'High Priority', value: 'HIGH PRIORITY', color: 'text-purple-700', bg: 'bg-purple-50 hover:bg-purple-100 border-purple-200' },
  { label: 'Follow-up Due', value: 'FOLLOW-UP DUE', color: 'text-amber-700', bg: 'bg-amber-50 hover:bg-amber-100 border-amber-200' },
  { label: 'Re-engagement', value: 'RE-ENGAGEMENT', color: 'text-orange-700', bg: 'bg-orange-50 hover:bg-orange-100 border-orange-200' },
  { label: 'Application Recovery', value: 'APPLICATION RECOVERY', color: 'text-cyan-700', bg: 'bg-cyan-50 hover:bg-cyan-100 border-cyan-200' },
  { label: 'Counselling Recovery', value: 'COUNSELLING RECOVERY', color: 'text-pink-700', bg: 'bg-pink-50 hover:bg-pink-100 border-pink-200' },
  { label: 'Healthy Pipeline', value: 'HEALTHY PIPELINE', color: 'text-emerald-700', bg: 'bg-emerald-50 hover:bg-emerald-100 border-emerald-200' },
]

const AI_SCENARIOS = [
  { id: 'initial_enquiry', label: '1. Initial Enquiry Follow-up' },
  { id: 'course_info', label: '2. Course Details & Syllabus' },
  { id: 'fee_structure', label: '3. Fee Breakdown & Payment Plans' },
  { id: 'counselling_invitation', label: '4. 1-on-1 Counselling Invite' },
  { id: 'missed_counselling', label: '5. Missed Counselling Reschedule' },
  { id: 'application_completion', label: '6. Application Completion Reminder' },
  { id: 'inactive_reengagement', label: '7. Inactive Candidate Re-engagement' },
  { id: 'deadline_reminder', label: '8. Admission Cutoff Deadline' },
  { id: 'scholarship_info', label: '9. Merit Scholarship Eligibility' },
]

export default function RecoveryPage() {
  const [overview, setOverview] = useState<RecoveryOverview | null>(null)
  const [queue, setQueue] = useState<RecoveryQueueResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  // Filters
  const [selectedCategory, setSelectedCategory] = useState<RecoveryCategory>('ALL')
  const [searchTerm, setSearchTerm] = useState('')
  const [courseFilter, setCourseFilter] = useState('')
  const [minScore, setMinScore] = useState<number | undefined>(undefined)
  const [page, setPage] = useState(1)

  // Modals state
  const [dossierLeadId, setDossierLeadId] = useState<string | null>(null)
  const [dossierDetail, setDossierDetail] = useState<RecoveryLeadDetail | null>(null)
  const [dossierLoading, setDossierLoading] = useState(false)

  // Action Modal State
  const [actionLead, setActionLead] = useState<RecoveryQueueItem | null>(null)
  const [actionType, setActionType] = useState<string>('schedule_followup')
  const [followupTitle, setFollowupTitle] = useState('')
  const [followupType, setFollowupType] = useState('Admission Recovery Call')
  const [scheduledAt, setScheduledAt] = useState('')
  const [newStage, setNewStage] = useState('Contacted')
  const [stageReason, setStageReason] = useState('')
  const [actionNotes, setActionNotes] = useState('')
  const [actionSubmitting, setActionSubmitting] = useState(false)

  // AI Message Generator Modal State
  const [messageLead, setMessageLead] = useState<RecoveryQueueItem | null>(null)
  const [aiScenario, setAiScenario] = useState('initial_enquiry')
  const [aiLanguage, setAiLanguage] = useState<'en' | 'ta' | 'bilingual'>('en')
  const [aiChannel, setAiChannel] = useState('whatsapp')
  const [aiCustomInstruction, setAiCustomInstruction] = useState('')
  const [aiGeneratedContent, setAiGeneratedContent] = useState('')
  const [aiRecommendationReason, setAiRecommendationReason] = useState('')
  const [aiGenerating, setAiGenerating] = useState(false)
  const [copied, setCopied] = useState(false)

  const filterRef = useRef({ courseFilter, searchTerm, minScore })
  filterRef.current = { courseFilter, searchTerm, minScore }

  const loadData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true)
    else setLoading(true)
    setError(null)

    try {
      const { courseFilter: course, searchTerm: q, minScore: score } = filterRef.current
      const [overviewData, queueData] = await Promise.all([
        recoveryApi.getOverview().catch(() => null),
        recoveryApi.getQueue({
          category: selectedCategory === 'ALL' ? undefined : selectedCategory,
          course: course || undefined,
          search: q || undefined,
          min_score: score,
          page: page,
          page_size: 15,
        }),
      ])

      setOverview(overviewData)
      setQueue(queueData)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load recovery intelligence data')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [selectedCategory, page])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
    loadData()
  }

  const openDossier = async (leadId: string) => {
    setDossierLeadId(leadId)
    setDossierLoading(true)
    try {
      const detail = await recoveryApi.getLeadDetail(leadId)
      setDossierDetail(detail)
    } catch (err: any) {
      setError('Failed to load lead recovery dossier')
    } finally {
      setDossierLoading(false)
    }
  }

  const openActionModal = (lead: RecoveryQueueItem) => {
    setActionLead(lead)
    setActionType('schedule_followup')
    setFollowupTitle(`Recovery Call: ${lead.student_name} (${lead.course || 'Admissions'})`)
    setFollowupType('Admission Recovery Call')
    setScheduledAt('')
    setNewStage(lead.pipeline_stage)
    setStageReason('')
    setActionNotes('')
  }

  const handleActionSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!actionLead) return
    setActionSubmitting(true)
    setError(null)

    try {
      const payload: RecoveryActionRequest = {
        action_type: actionType as any,
        followup_title: followupTitle || undefined,
        followup_type: followupType || undefined,
        scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : undefined,
        new_stage: actionType === 'change_stage' ? newStage : undefined,
        stage_reason: actionType === 'change_stage' ? stageReason : undefined,
        notes: actionNotes || undefined,
      }

      const res = await recoveryApi.executeAction(actionLead.lead_id, payload)
      setSuccessMessage(`Action executed: ${res.message}`)
      setActionLead(null)
      loadData(true)
      setTimeout(() => setSuccessMessage(null), 4000)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to execute recovery action')
    } finally {
      setActionSubmitting(false)
    }
  }

  const openAiMessageModal = (lead: RecoveryQueueItem) => {
    setMessageLead(lead)
    // Suggest scenario based on category
    if (lead.recovery_category === 'COUNSELLING RECOVERY') setAiScenario('missed_counselling')
    else if (lead.recovery_category === 'APPLICATION RECOVERY') setAiScenario('application_completion')
    else if (lead.recovery_category === 'RE-ENGAGEMENT') setAiScenario('inactive_reengagement')
    else if (lead.recovery_category === 'URGENT RECOVERY') setAiScenario('fee_structure')
    else setAiScenario('initial_enquiry')

    setAiLanguage('en')
    setAiChannel('whatsapp')
    setAiCustomInstruction('')
    setAiGeneratedContent('')
    setAiRecommendationReason('')
  }

  const handleGenerateAiMessage = async () => {
    if (!messageLead) return
    setAiGenerating(true)
    setError(null)
    setCopied(false)

    try {
      const res = await recoveryApi.generateMessage(messageLead.lead_id, {
        scenario: aiScenario,
        language: aiLanguage,
        channel: aiChannel,
        custom_instruction: aiCustomInstruction || undefined,
      })
      setAiGeneratedContent(res.generated_content)
      setAiRecommendationReason(res.recommendation_reason)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to generate AI recovery message')
    } finally {
      setAiGenerating(false)
    }
  }

  const copyToClipboard = () => {
    if (!aiGeneratedContent) return
    navigator.clipboard.writeText(aiGeneratedContent)
    setCopied(true)
    setTimeout(() => setCopied(false), 3000)
  }

  const getCategoryBadgeClass = (category: string) => {
    switch (category) {
      case 'URGENT RECOVERY':
        return 'bg-rose-100 text-rose-800 border-rose-300'
      case 'HIGH PRIORITY':
        return 'bg-purple-100 text-purple-800 border-purple-300'
      case 'FOLLOW-UP DUE':
        return 'bg-amber-100 text-amber-800 border-amber-300'
      case 'RE-ENGAGEMENT':
        return 'bg-orange-100 text-orange-800 border-orange-300'
      case 'APPLICATION RECOVERY':
        return 'bg-cyan-100 text-cyan-800 border-cyan-300'
      case 'COUNSELLING RECOVERY':
        return 'bg-pink-100 text-pink-800 border-pink-300'
      case 'HEALTHY PIPELINE':
        return 'bg-emerald-100 text-emerald-800 border-emerald-300'
      default:
        return 'bg-slate-100 text-slate-800 border-slate-300'
    }
  }

  const getScoreBadgeClass = (score: number) => {
    if (score >= 70) return 'text-rose-600 bg-rose-50 border-rose-200'
    if (score >= 50) return 'text-amber-600 bg-amber-50 border-amber-200'
    if (score >= 30) return 'text-blue-600 bg-blue-50 border-blue-200'
    return 'text-slate-600 bg-slate-50 border-slate-200'
  }

  return (
    <div className="space-y-6 pb-12">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Admission Recovery Intelligence
            </h1>
            <Badge variant="outline" className="bg-rose-50 text-rose-700 border-rose-200 font-semibold px-2.5 py-0.5">
              Phase 2 Engine
            </Badge>
          </div>
          <p className="text-sm text-slate-600 mt-1">
            Proactive identification and structured recovery workflows for high-value stalled admission opportunities.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => loadData(true)}
            disabled={refreshing}
            className="flex items-center gap-1.5"
          >
            <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh Queue
          </Button>
        </div>
      </div>

      {/* Notifications */}
      {successMessage && (
        <div className="flex items-center gap-2 p-3.5 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm shadow-sm">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
          <span>{successMessage}</span>
        </div>
      )}
      {error && (
        <div className="flex items-center gap-2 p-3.5 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-sm shadow-sm">
          <AlertCircle className="h-4 w-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5">
        <Card className="border-l-4 border-l-rose-500 shadow-sm">
          <CardHeader className="p-3.5 pb-1">
            <CardTitle className="text-xs font-medium text-slate-600 flex items-center justify-between">
              Urgent Recovery
              <ShieldAlert className="h-4 w-4 text-rose-500" />
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3.5 pt-0">
            <div className="text-2xl font-bold text-rose-600">
              {overview?.urgent_recovery_count ?? 0}
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">Immediate outreach needed</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-amber-500 shadow-sm">
          <CardHeader className="p-3.5 pb-1">
            <CardTitle className="text-xs font-medium text-slate-600 flex items-center justify-between">
              Overdue Tasks
              <Clock className="h-4 w-4 text-amber-500" />
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3.5 pt-0">
            <div className="text-2xl font-bold text-amber-600">
              {overview?.followup_due_count ?? 0}
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">Lapsed scheduled calls</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-orange-500 shadow-sm">
          <CardHeader className="p-3.5 pb-1">
            <CardTitle className="text-xs font-medium text-slate-600 flex items-center justify-between">
              Re-engagement
              <RefreshCw className="h-4 w-4 text-orange-500" />
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3.5 pt-0">
            <div className="text-2xl font-bold text-orange-600">
              {overview?.re_engagement_count ?? 0}
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">Inactive enquiries</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-pink-500 shadow-sm">
          <CardHeader className="p-3.5 pb-1">
            <CardTitle className="text-xs font-medium text-slate-600 flex items-center justify-between">
              Missed Counselling
              <PhoneCall className="h-4 w-4 text-pink-500" />
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3.5 pt-0">
            <div className="text-2xl font-bold text-pink-600">
              {overview?.counselling_recovery_count ?? 0}
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">Sessions unconfirmed</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-cyan-500 shadow-sm">
          <CardHeader className="p-3.5 pb-1">
            <CardTitle className="text-xs font-medium text-slate-600 flex items-center justify-between">
              App Recovery
              <Award className="h-4 w-4 text-cyan-500" />
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3.5 pt-0">
            <div className="text-2xl font-bold text-cyan-600">
              {overview?.application_recovery_count ?? 0}
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">Applications started</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-emerald-500 shadow-sm bg-gradient-to-br from-white to-emerald-50/30">
          <CardHeader className="p-3.5 pb-1">
            <CardTitle className="text-xs font-medium text-slate-600 flex items-center justify-between">
              Pipeline Health
              <TrendingUp className="h-4 w-4 text-emerald-500" />
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3.5 pt-0">
            <div className="text-2xl font-bold text-emerald-600">
              {overview?.recovery_health_score ?? 100}%
            </div>
            <p className="text-[11px] text-slate-600 mt-0.5">
              {overview?.total_at_risk ?? 0} total at-risk leads
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Category Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1 border-b">
        {RECOVERY_CATEGORIES.map((cat) => {
          const isSelected = selectedCategory === cat.value
          return (
            <button
              key={cat.value}
              onClick={() => {
                setSelectedCategory(cat.value)
                setPage(1)
              }}
              className={`px-3 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-all border ${
                isSelected
                  ? 'bg-slate-900 text-white border-slate-900 shadow-sm'
                  : `${cat.bg} ${cat.color}`
              }`}
            >
              {cat.label}
            </button>
          )
        })}
      </div>

      {/* Filter and Search Bar */}
      <form onSubmit={handleSearchSubmit} className="flex flex-col sm:flex-row items-center gap-2.5">
        <div className="relative flex-1 w-full">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <Input
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search student name, phone, or email..."
            className="pl-9 text-xs h-9 bg-white"
          />
        </div>
        <div className="w-full sm:w-48">
          <Input
            value={courseFilter}
            onChange={(e) => setCourseFilter(e.target.value)}
            placeholder="Filter by course..."
            className="text-xs h-9 bg-white"
          />
        </div>
        <Button type="submit" size="sm" className="h-9 px-4 text-xs font-medium shrink-0">
          Apply Filters
        </Button>
      </form>

      {/* Recovery Queue Table */}
      <Card className="shadow-sm border">
        <CardHeader className="p-4 border-b bg-slate-50/70">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-sm font-semibold text-slate-800">
                Recovery Queue ({queue?.total ?? 0} leads)
              </CardTitle>
              <p className="text-xs text-slate-500 mt-0.5">
                Sorted by Recovery Priority Score. Leads requiring urgent admission intervention appear at the top.
              </p>
            </div>
            {queue && queue.total_pages > 1 && (
              <div className="flex items-center gap-1.5">
                <Button
                  variant="outline"
                  size="sm"
                  className="h-8 w-8 p-0"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <span className="text-xs text-slate-600 px-1">
                  Page {queue.page} of {queue.total_pages}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  className="h-8 w-8 p-0"
                  disabled={page >= queue.total_pages}
                  onClick={() => setPage((p) => Math.min(queue.total_pages, p + 1))}
                >
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            )}
          </div>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="py-16 flex flex-col items-center justify-center text-slate-500">
              <Loader2 className="h-8 w-8 animate-spin text-slate-400 mb-2" />
              <p className="text-xs">Evaluating admission recovery priority scores...</p>
            </div>
          ) : !queue?.items || queue.items.length === 0 ? (
            <EmptyState
              title="No leads in this recovery slice"
              description="All prospective students matching these criteria are in healthy status or have been contacted."
              icon={CheckCircle2}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 font-semibold uppercase tracking-wider border-b text-[11px]">
                  <tr>
                    <th className="py-3 px-4">Student & Program</th>
                    <th className="py-3 px-3">Contact</th>
                    <th className="py-3 px-3">Category</th>
                    <th className="py-3 px-3 text-center">Recovery Score</th>
                    <th className="py-3 px-3">Inactivity</th>
                    <th className="py-3 px-4">Recommended Next Action</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {queue.items.map((item) => (
                    <tr key={item.lead_id} className="hover:bg-slate-50/80 transition-colors">
                      {/* Student & Program */}
                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-slate-900">
                            {item.student_name}
                          </span>
                          {item.is_opted_out && (
                            <Badge variant="outline" className="text-[10px] bg-slate-100 text-slate-600 border-slate-300">
                              Opted Out
                            </Badge>
                          )}
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          {item.course || 'No course assigned'} • <span className="text-slate-400">{item.pipeline_stage}</span>
                        </div>
                      </td>

                      {/* Contact */}
                      <td className="py-3.5 px-3">
                        <div className="font-mono text-slate-700">{item.phone}</div>
                        {item.email && <div className="text-[11px] text-slate-400 truncate max-w-[140px]">{item.email}</div>}
                      </td>

                      {/* Recovery Category */}
                      <td className="py-3.5 px-3">
                        <Badge
                          variant="outline"
                          className={`text-[10px] font-semibold px-2 py-0.5 border ${getCategoryBadgeClass(
                            item.recovery_category
                          )}`}
                        >
                          {item.recovery_category}
                        </Badge>
                      </td>

                      {/* Recovery Score */}
                      <td className="py-3.5 px-3 text-center">
                        <span
                          className={`inline-flex items-center justify-center font-bold text-xs px-2.5 py-0.5 rounded-full border ${getScoreBadgeClass(
                            item.recovery_score
                          )}`}
                        >
                          {item.recovery_score} / 100
                        </span>
                      </td>

                      {/* Inactivity */}
                      <td className="py-3.5 px-3">
                        <span className="font-medium text-slate-700">
                          {item.days_inactive} {item.days_inactive === 1 ? 'day' : 'days'}
                        </span>
                        <div className="text-[10px] text-slate-400">
                          {item.assigned_counsellor_name ? `Assigned: ${item.assigned_counsellor_name}` : 'Unassigned'}
                        </div>
                      </td>

                      {/* Recommended Next Action */}
                      <td className="py-3.5 px-4 max-w-xs">
                        <p className="text-slate-700 text-[11px] line-clamp-2 leading-relaxed">
                          {item.recommended_action}
                        </p>
                      </td>

                      {/* Action Buttons */}
                      <td className="py-3.5 px-4 text-right space-x-1.5 whitespace-nowrap">
                        <Button
                          variant="outline"
                          size="sm"
                          className="h-7 text-[11px] px-2.5 font-medium"
                          onClick={() => openDossier(item.lead_id)}
                        >
                          Dossier
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          className="h-7 text-[11px] px-2.5 font-medium text-purple-700 border-purple-200 hover:bg-purple-50"
                          onClick={() => openAiMessageModal(item)}
                          disabled={item.is_opted_out}
                        >
                          <Sparkles className="h-3 w-3 mr-1 text-purple-600" />
                          AI Copy
                        </Button>
                        <Button
                          size="sm"
                          className="h-7 text-[11px] px-2.5 font-medium bg-slate-900 text-white hover:bg-slate-800"
                          onClick={() => openActionModal(item)}
                        >
                          Action
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* ==================================================================== */}
      {/* 1. LEAD RECOVERY DOSSIER MODAL */}
      {/* ==================================================================== */}
      {dossierLeadId && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl border max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between p-4 border-b bg-slate-50/70 sticky top-0 bg-white z-10">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Admission Recovery Dossier
                </h3>
                <p className="text-xs text-slate-500">
                  Deterministic breakdown of scoring factors and historical activity timeline.
                </p>
              </div>
              <button
                onClick={() => {
                  setDossierLeadId(null)
                  setDossierDetail(null)
                }}
                className="p-1 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="p-5 space-y-5">
              {dossierLoading || !dossierDetail ? (
                <div className="py-12 flex flex-col items-center justify-center">
                  <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
                  <p className="text-xs text-slate-500 mt-2">Loading detailed score explanation...</p>
                </div>
              ) : (
                <>
                  {/* Student Header */}
                  <div className="p-4 rounded-lg bg-slate-50 border flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900 text-sm">
                          {dossierDetail.student_name}
                        </span>
                        <Badge
                          variant="outline"
                          className={`text-[10px] font-semibold ${getCategoryBadgeClass(
                            dossierDetail.score_detail.recovery_category
                          )}`}
                        >
                          {dossierDetail.score_detail.recovery_category}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-600 mt-1">
                        Course: <span className="font-medium text-slate-800">{dossierDetail.course || 'None'}</span> • Stage: <span className="font-medium text-slate-800">{dossierDetail.pipeline_stage}</span>
                      </p>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-bold text-slate-900">
                        {dossierDetail.score_detail.recovery_score}{' '}
                        <span className="text-xs text-slate-400 font-normal">/ 100</span>
                      </div>
                      <p className="text-[10px] text-slate-500">Recovery Priority Score</p>
                    </div>
                  </div>

                  {/* Dynamic Factual Recommendation */}
                  <div className="p-4 rounded-lg bg-indigo-50/60 border border-indigo-200">
                    <div className="flex items-center gap-2 text-indigo-900 font-semibold text-xs mb-1">
                      <Sparkles className="h-4 w-4 text-indigo-600" />
                      Dynamic Factual Recommendation
                    </div>
                    <p className="text-xs text-indigo-800 leading-relaxed">
                      {dossierDetail.dynamic_recommendation}
                    </p>
                    <p className="text-[11px] text-indigo-600 mt-1 italic">
                      Why: {dossierDetail.score_detail.explanation}
                    </p>
                  </div>

                  {/* Factor Breakdown */}
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2">
                      Scoring Factors Breakdown
                    </h4>
                    <div className="space-y-1.5">
                      {dossierDetail.score_detail.factors.map((f, i) => (
                        <div
                          key={i}
                          className="flex items-center justify-between p-2.5 rounded-md border text-xs bg-white"
                        >
                          <div>
                            <span className="font-medium text-slate-800">{f.name}</span>
                            <p className="text-[11px] text-slate-500">{f.reason}</p>
                          </div>
                          <span
                            className={`font-bold px-2 py-0.5 rounded text-xs ${
                              f.points > 0
                                ? 'text-emerald-700 bg-emerald-50'
                                : f.points < 0
                                ? 'text-rose-700 bg-rose-50'
                                : 'text-slate-600 bg-slate-50'
                            }`}
                          >
                            {f.points > 0 ? `+${f.points}` : f.points}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Scheduled Tasks */}
                  {dossierDetail.tasks.length > 0 && (
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2">
                        Follow-up Tasks ({dossierDetail.tasks.length})
                      </h4>
                      <div className="space-y-1.5">
                        {dossierDetail.tasks.map((t) => (
                          <div key={t.id} className="p-2.5 rounded-md border bg-slate-50 text-xs flex items-center justify-between">
                            <div>
                              <span className="font-medium text-slate-800">{t.title}</span>
                              <div className="text-[10px] text-slate-500 mt-0.5">
                                Type: {t.task_type} • Status: {t.status} • Scheduled: {t.scheduled_at ? new Date(t.scheduled_at).toLocaleDateString() : 'N/A'}
                              </div>
                            </div>
                            {t.is_escalated && (
                              <Badge variant="outline" className="bg-rose-50 text-rose-700 border-rose-200 text-[10px]">
                                Escalated
                              </Badge>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Recent Activities */}
                  {dossierDetail.activities.length > 0 && (
                    <div>
                      <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2">
                        Activity Timeline
                      </h4>
                      <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                        {dossierDetail.activities.map((a) => (
                          <div key={a.id} className="p-2.5 rounded-md border text-xs bg-white">
                            <div className="flex items-center justify-between">
                              <span className="font-medium text-slate-800">{a.title}</span>
                              <span className="text-[10px] text-slate-400">
                                {a.created_at ? new Date(a.created_at).toLocaleDateString() : ''}
                              </span>
                            </div>
                            {a.description && <p className="text-[11px] text-slate-600 mt-1">{a.description}</p>}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>

            <div className="p-4 border-t bg-slate-50 flex justify-end">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setDossierLeadId(null)
                  setDossierDetail(null)
                }}
              >
                Close Dossier
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* 2. COUNSELOR ACTION MODAL */}
      {/* ==================================================================== */}
      {actionLead && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl border max-w-lg w-full max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between p-4 border-b bg-slate-50/70">
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  Execute Recovery Action: {actionLead.student_name}
                </h3>
                <p className="text-xs text-slate-500">
                  Program: {actionLead.course || 'Admissions'} • Category: {actionLead.recovery_category}
                </p>
              </div>
              <button
                onClick={() => setActionLead(null)}
                className="p-1 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleActionSubmit} className="p-5 space-y-4">
              {/* Action Type Selector */}
              <div>
                <Label className="text-xs font-semibold text-slate-700">Select Action</Label>
                <div className="grid grid-cols-2 gap-2 mt-1.5">
                  {[
                    { id: 'schedule_followup', label: 'Schedule Follow-up' },
                    { id: 'mark_contacted', label: 'Mark Contacted' },
                    { id: 'change_stage', label: 'Change Stage' },
                    { id: 'opt_out', label: 'Record Opt-Out' },
                  ].map((act) => (
                    <button
                      type="button"
                      key={act.id}
                      onClick={() => setActionType(act.id)}
                      className={`p-2.5 rounded-lg border text-xs font-medium text-left transition-all ${
                        actionType === act.id
                          ? 'border-slate-900 bg-slate-900 text-white'
                          : 'border-slate-200 hover:bg-slate-50 text-slate-700'
                      }`}
                    >
                      {act.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Conditional Inputs */}
              {actionType === 'schedule_followup' && (
                <>
                  <div>
                    <Label className="text-xs text-slate-700">Task Title</Label>
                    <Input
                      value={followupTitle}
                      onChange={(e) => setFollowupTitle(e.target.value)}
                      placeholder="e.g. Admission Recovery Consultation"
                      className="text-xs h-9 mt-1"
                      required
                    />
                  </div>
                  <div>
                    <Label className="text-xs text-slate-700">Follow-up Type</Label>
                    <select
                      value={followupType}
                      onChange={(e) => setFollowupType(e.target.value)}
                      className="w-full text-xs h-9 border rounded-md px-2.5 mt-1 bg-white"
                    >
                      <option value="Admission Recovery Call">Admission Recovery Call</option>
                      <option value="Campus Counseling Visit">Campus Counseling Visit</option>
                      <option value="Fee Consultation Call">Fee Consultation Call</option>
                      <option value="Application Document Verification">Application Document Verification</option>
                    </select>
                  </div>
                  <div>
                    <Label className="text-xs text-slate-700">Scheduled Date & Time (Optional)</Label>
                    <Input
                      type="datetime-local"
                      value={scheduledAt}
                      onChange={(e) => setScheduledAt(e.target.value)}
                      className="text-xs h-9 mt-1"
                    />
                  </div>
                </>
              )}

              {actionType === 'change_stage' && (
                <>
                  <div>
                    <Label className="text-xs text-slate-700">New Pipeline Stage</Label>
                    <select
                      value={newStage}
                      onChange={(e) => setNewStage(e.target.value)}
                      className="w-full text-xs h-9 border rounded-md px-2.5 mt-1 bg-white"
                    >
                      <option value="Contacted">Contacted</option>
                      <option value="Interested">Interested</option>
                      <option value="Counselling Scheduled">Counselling Scheduled</option>
                      <option value="Counselling Completed">Counselling Completed</option>
                      <option value="Application Started">Application Started</option>
                      <option value="Admission Confirmed">Admission Confirmed</option>
                      <option value="Not Interested">Not Interested</option>
                      <option value="Lost">Lost</option>
                    </select>
                  </div>
                  {(newStage === 'Lost' || newStage === 'Not Interested') && (
                    <div>
                      <Label className="text-xs text-slate-700 font-semibold text-rose-700">
                        Reason for Dropping Candidate (Mandatory)
                      </Label>
                      <Input
                        value={stageReason}
                        onChange={(e) => setStageReason(e.target.value)}
                        placeholder="e.g. Joined another college, Fee constraints, Not eligible"
                        className="text-xs h-9 mt-1 border-rose-300"
                        required
                      />
                    </div>
                  )}
                </>
              )}

              {actionType === 'opt_out' && (
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
                  <p className="font-semibold flex items-center gap-1.5">
                    <AlertTriangle className="h-4 w-4 text-amber-600" /> Strict Opt-Out Compliance
                  </p>
                  <p className="mt-1">
                    Recording an opt-out will immediately clamp this candidate’s Recovery Score to 0 and permanently halt all recovery outreach.
                  </p>
                </div>
              )}

              <div>
                <Label className="text-xs text-slate-700">Notes / Audit Trail</Label>
                <textarea
                  value={actionNotes}
                  onChange={(e) => setActionNotes(e.target.value)}
                  placeholder="Record summary of student interaction or counselor intent..."
                  className="w-full text-xs border rounded-md p-2 mt-1 min-h-[70px]"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2 border-t">
                <Button type="button" variant="outline" size="sm" onClick={() => setActionLead(null)}>
                  Cancel
                </Button>
                <Button type="submit" size="sm" disabled={actionSubmitting} className="bg-slate-900 text-white">
                  {actionSubmitting && <Loader2 className="h-3.5 w-3.5 animate-spin mr-1.5" />}
                  Confirm Action
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ==================================================================== */}
      {/* 3. AI RECOVERY MESSAGE GENERATOR MODAL */}
      {/* ==================================================================== */}
      {messageLead && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl border max-w-xl w-full max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between p-4 border-b bg-purple-50/50">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-purple-600" />
                <div>
                  <h3 className="text-sm font-bold text-slate-900">
                    AI Recovery Copy Generator: {messageLead.student_name}
                  </h3>
                  <p className="text-xs text-slate-500">
                    Bilingual contextual copy with human-in-the-loop review.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setMessageLead(null)}
                className="p-1 rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="p-5 space-y-4">
              {/* Scenario selector */}
              <div>
                <Label className="text-xs font-semibold text-slate-700">Admission Scenario</Label>
                <select
                  value={aiScenario}
                  onChange={(e) => setAiScenario(e.target.value)}
                  className="w-full text-xs h-9 border rounded-md px-2.5 mt-1 bg-white"
                >
                  {AI_SCENARIOS.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.label}
                    </option>
                  ))}
                </select>
              </div>

              {/* Language and Channel */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs font-semibold text-slate-700">Language</Label>
                  <select
                    value={aiLanguage}
                    onChange={(e) => setAiLanguage(e.target.value as any)}
                    className="w-full text-xs h-9 border rounded-md px-2.5 mt-1 bg-white"
                  >
                    <option value="en">English</option>
                    <option value="ta">Tamil (தமிழ்)</option>
                    <option value="bilingual">Bilingual (English + Tamil)</option>
                  </select>
                </div>
                <div>
                  <Label className="text-xs font-semibold text-slate-700">Channel</Label>
                  <select
                    value={aiChannel}
                    onChange={(e) => setAiChannel(e.target.value)}
                    className="w-full text-xs h-9 border rounded-md px-2.5 mt-1 bg-white"
                  >
                    <option value="whatsapp">WhatsApp</option>
                    <option value="sms">SMS</option>
                    <option value="email">Email</option>
                  </select>
                </div>
              </div>

              {/* Custom Guidance */}
              <div>
                <Label className="text-xs text-slate-700">Counselor Instruction (Optional)</Label>
                <Input
                  value={aiCustomInstruction}
                  onChange={(e) => setAiCustomInstruction(e.target.value)}
                  placeholder="e.g. Mention our Saturday demo session"
                  className="text-xs h-9 mt-1"
                />
              </div>

              <Button
                type="button"
                onClick={handleGenerateAiMessage}
                disabled={aiGenerating}
                className="w-full bg-purple-600 hover:bg-purple-700 text-white text-xs h-9 font-medium"
              >
                {aiGenerating ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin mr-1.5" /> Drafting Contextual Message...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-3.5 w-3.5 mr-1.5" /> Generate Message
                  </>
                )}
              </Button>

              {/* Output preview */}
              {aiGeneratedContent && (
                <div className="space-y-2 pt-2 border-t">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-800">Generated Copy (Editable)</span>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={copyToClipboard}
                      className="h-7 text-xs px-2.5"
                    >
                      {copied ? (
                        <>
                          <CheckCircle2 className="h-3.5 w-3.5 mr-1 text-emerald-600" /> Copied!
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5 mr-1" /> Copy to Clipboard
                        </>
                      )}
                    </Button>
                  </div>

                  <textarea
                    value={aiGeneratedContent}
                    onChange={(e) => setAiGeneratedContent(e.target.value)}
                    className="w-full text-xs font-sans border rounded-md p-3 min-h-[140px] leading-relaxed bg-slate-50 focus:bg-white"
                  />

                  {aiRecommendationReason && (
                    <div className="p-2.5 rounded bg-slate-100 text-[11px] text-slate-600">
                      <span className="font-semibold text-slate-800">Recommendation Context:</span>{' '}
                      {aiRecommendationReason}
                    </div>
                  )}

                  <div className="p-2.5 bg-amber-50/70 border border-amber-200 rounded text-[11px] text-amber-800 flex items-center gap-1.5">
                    <Info className="h-4 w-4 text-amber-600 shrink-0" />
                    <span>
                      Human-in-the-loop: Messages are not dispatched autonomously. Review and copy to send via official WhatsApp or email.
                    </span>
                  </div>
                </div>
              )}
            </div>

            <div className="p-4 border-t bg-slate-50 flex justify-end">
              <Button variant="outline" size="sm" onClick={() => setMessageLead(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
