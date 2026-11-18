'use client'

import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  Award,
  CheckCircle2,
  Clock,
  HelpCircle,
  MessageSquare,
  PhoneCall,
  Play,
  RefreshCw,
  Sparkles,
  TrendingUp,
  UserCheck,
  UserX,
  Zap,
} from 'lucide-react'
import { recoveryApi, leadApi, followupApi } from '@/lib/api'
import {
  CounsellingAwaitingItem,
  GenerateRecoveryTasksResponse,
  Lead,
  LeadScoreExplanation,
  MissedLeadItem,
  OverdueRecoveryItem,
  RecoverySummary,
  StalledLeadItem,
} from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { RoleBadge } from '@/components/ui/role-badge'

export default function RecoveryPage() {
  const [activeTab, setActiveTab] = useState<'missed' | 'overdue' | 'stalled' | 'explainer'>('missed')
  const [summary, setSummary] = useState<RecoverySummary | null>(null)
  const [missedLeads, setMissedLeads] = useState<MissedLeadItem[]>([])
  const [overdueTasks, setOverdueTasks] = useState<OverdueRecoveryItem[]>([])
  const [stalledLeads, setStalledLeads] = useState<StalledLeadItem[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [refreshing, setRefreshing] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)

  // Campaign modal state
  const [campaignModalOpen, setCampaignModalOpen] = useState(false)
  const [campaignCategory, setCampaignCategory] = useState<'all' | 'missed' | 'stalled'>('all')
  const [campaignRunning, setCampaignRunning] = useState(false)
  const [campaignResult, setCampaignResult] = useState<GenerateRecoveryTasksResponse | null>(null)

  // Lead score explainer state
  const [leadsList, setLeadsList] = useState<Lead[]>([])
  const [selectedLeadId, setSelectedLeadId] = useState<string>('')
  const [explanation, setExplanation] = useState<LeadScoreExplanation | null>(null)
  const [explaining, setExplaining] = useState(false)

  const loadAllData = async () => {
    try {
      setError(null)
      const [sumRes, missedRes, overdueRes, stalledRes, leadsRes] = await Promise.all([
        recoveryApi.getSummary().catch(() => null),
        recoveryApi.getMissedLeads(24).catch(() => []),
        recoveryApi.getOverdueTasks().catch(() => []),
        recoveryApi.getStalledLeads(7).catch(() => []),
        leadApi.getLeads({ page_size: 50 }).catch(() => ({ items: [] })),
      ])

      setSummary(sumRes)
      setMissedLeads(missedRes)
      setOverdueTasks(overdueRes)
      setStalledLeads(stalledRes)
      setLeadsList(leadsRes.items || [])

      if (leadsRes.items?.length > 0 && !selectedLeadId) {
        setSelectedLeadId(leadsRes.items[0].id)
        loadExplanation(leadsRes.items[0].id)
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load recovery intelligence data')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const loadExplanation = async (leadId: string) => {
    if (!leadId) return
    setExplaining(true)
    try {
      const expl = await recoveryApi.explainScore(leadId)
      setExplanation(expl)
    } catch (err) {
      console.error('Failed to explain score', err)
    } finally {
      setExplaining(false)
    }
  }

  const handleRecalculateScore = async (leadId: string) => {
    if (!leadId) return
    setExplaining(true)
    try {
      const expl = await recoveryApi.recalculateScore(leadId)
      setExplanation(expl)
      // refresh summary
      const sum = await recoveryApi.getSummary()
      setSummary(sum)
    } catch (err) {
      console.error('Failed to recalculate score', err)
    } finally {
      setExplaining(false)
    }
  }

  const handleRunCampaign = async () => {
    setCampaignRunning(true)
    try {
      const res = await recoveryApi.generateTasks({
        category: campaignCategory,
      })
      setCampaignResult(res)
      await loadAllData()
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to generate recovery tasks')
    } finally {
      setCampaignRunning(false)
    }
  }

  useEffect(() => {
    loadAllData()
  }, [])

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white tracking-tight">Recovery Intelligence Hub</h1>
            <Badge variant="blue" className="text-xs">Flagship Intelligence</Badge>
          </div>
          <p className="text-slate-400 mt-1">
            Real-time dropped enquiry detection, SLA breach alarms, and explainable admission recovery scoring.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              setRefreshing(true)
              loadAllData()
            }}
            disabled={refreshing || loading}
            className="border-slate-700 hover:bg-slate-800 text-slate-300"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh Data
          </Button>

          <Button
            size="sm"
            onClick={() => {
              setCampaignResult(null)
              setCampaignModalOpen(true)
            }}
            className="bg-gradient-to-r from-violet-600 to-blue-600 hover:from-violet-700 hover:to-blue-700 text-white shadow-lg shadow-violet-900/30"
          >
            <Zap className="w-4 h-4 mr-2" />
            Launch Recovery Campaign
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-900/30 border border-red-500/40 text-red-200 text-sm flex items-center justify-between">
          <span>{error}</span>
          <Button variant="ghost" size="sm" onClick={loadAllData} className="text-red-300 hover:text-white">
            Retry
          </Button>
        </div>
      )}

      {/* Metric Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Missed Enquiries
              <UserX className="w-4 h-4 text-rose-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">
              {summary ? summary.missed_leads_count : '—'}
            </div>
            <p className="text-xs text-rose-400 mt-1 flex items-center gap-1 font-medium">
              &gt;24h without counsellor contact
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Overdue Follow-ups
              <Clock className="w-4 h-4 text-amber-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">
              {summary ? summary.overdue_tasks_count : '—'}
            </div>
            <p className="text-xs text-amber-400 mt-1 flex items-center gap-1 font-medium">
              Pending tasks past scheduled time
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Stalled Prospects
              <AlertTriangle className="w-4 h-4 text-orange-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">
              {summary ? summary.stalled_leads_count : '—'}
            </div>
            <p className="text-xs text-orange-400 mt-1 flex items-center gap-1 font-medium">
              &gt;7 days inactivity in pipeline
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Admission Health Score
              <TrendingUp className="w-4 h-4 text-emerald-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white flex items-center gap-2">
              {summary ? `${summary.recovery_health_score}/100` : '—'}
            </div>
            <div className="w-full bg-slate-800 rounded-full h-1.5 mt-2 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  (summary?.recovery_health_score || 0) >= 80
                    ? 'bg-emerald-500'
                    : (summary?.recovery_health_score || 0) >= 50
                    ? 'bg-amber-500'
                    : 'bg-rose-500'
                }`}
                style={{ width: `${summary?.recovery_health_score || 0}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Recoverable Admissions
              <Award className="w-4 h-4 text-violet-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-violet-300">
              {summary ? `~${summary.estimated_recoverable_admissions}` : '—'}
            </div>
            <p className="text-xs text-slate-400 mt-1 font-medium">
              Projected yield if reactivated
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-800 flex gap-2">
        <button
          onClick={() => setActiveTab('missed')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'missed'
              ? 'border-rose-500 text-rose-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <UserX className="w-4 h-4" />
          Missed Enquiries ({missedLeads.length})
        </button>

        <button
          onClick={() => setActiveTab('overdue')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'overdue'
              ? 'border-amber-500 text-amber-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Clock className="w-4 h-4" />
          Overdue Follow-ups ({overdueTasks.length})
        </button>

        <button
          onClick={() => setActiveTab('stalled')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'stalled'
              ? 'border-orange-500 text-orange-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <AlertTriangle className="w-4 h-4" />
          Stalled Pipeline ({stalledLeads.length})
        </button>

        <button
          onClick={() => setActiveTab('explainer')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'explainer'
              ? 'border-blue-500 text-blue-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sparkles className="w-4 h-4" />
          Lead Score Explainer
        </button>
      </div>

      {/* TAB 1: Missed Enquiries */}
      {activeTab === 'missed' && (
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center justify-between">
              <span>New Enquiries Lacking First Contact (&gt;24 Hours SLA Breach)</span>
              <Badge variant="rose">{missedLeads.length} at risk</Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {missedLeads.length === 0 ? (
              <EmptyState
                icon={CheckCircle2}
                title="Zero Missed Enquiries"
                description="All candidates have been contacted within the required 24-hour admission SLA!"
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                    <tr>
                      <th className="py-3 px-4">Candidate</th>
                      <th className="py-3 px-4">Contact</th>
                      <th className="py-3 px-4">Course of Interest</th>
                      <th className="py-3 px-4">Hours Uncontacted</th>
                      <th className="py-3 px-4">Assigned Counsellor</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 text-slate-300">
                    {missedLeads.map((m) => (
                      <tr key={m.lead_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4 font-medium text-white">
                          {m.first_name} {m.last_name || ''}
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2">
                            <span>{m.phone}</span>
                            <a
                              href={`tel:${m.phone}`}
                              className="text-xs text-blue-400 hover:text-blue-300 flex items-center"
                              title="Call Candidate"
                            >
                              <PhoneCall className="w-3.5 h-3.5" />
                            </a>
                          </div>
                          {m.email && <div className="text-xs text-slate-500">{m.email}</div>}
                        </td>
                        <td className="py-3 px-4 text-slate-200">
                          {m.course_of_interest || <span className="text-slate-500">Not specified</span>}
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant="rose" className="font-mono">
                            {m.hours_uncontacted}h uncontacted
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          {m.assigned_to_name ? (
                            <span className="text-slate-300">{m.assigned_to_name}</span>
                          ) : (
                            <span className="text-amber-400 text-xs font-semibold">Unassigned</span>
                          )}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <div className="flex items-center justify-end gap-2">
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-xs border-slate-700 hover:bg-slate-800"
                              onClick={() => {
                                setSelectedLeadId(m.lead_id)
                                setActiveTab('explainer')
                                loadExplanation(m.lead_id)
                              }}
                            >
                              Inspect Score
                            </Button>
                            <Button
                              size="sm"
                              className="text-xs bg-rose-600 hover:bg-rose-700 text-white"
                              onClick={async () => {
                                await recoveryApi.generateTasks({
                                  lead_ids: [m.lead_id],
                                  category: 'missed',
                                })
                                alert(`Recovery task scheduled for ${m.first_name}!`)
                                loadAllData()
                              }}
                            >
                              Recover Now
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* TAB 2: Overdue Follow-ups */}
      {activeTab === 'overdue' && (
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center justify-between">
              <span>Lapsed Counsellor Follow-up Tasks</span>
              <Badge variant="amber">{overdueTasks.length} overdue</Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {overdueTasks.length === 0 ? (
              <EmptyState
                icon={CheckCircle2}
                title="No Overdue Tasks"
                description="Great job! All scheduled admission follow-ups are up to date."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                    <tr>
                      <th className="py-3 px-4">Task</th>
                      <th className="py-3 px-4">Candidate</th>
                      <th className="py-3 px-4">Course</th>
                      <th className="py-3 px-4">Overdue By</th>
                      <th className="py-3 px-4">Severity</th>
                      <th className="py-3 px-4">Assigned Counsellor</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 text-slate-300">
                    {overdueTasks.map((t) => (
                      <tr key={t.task_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4 font-medium text-white">
                          <div>{t.task_title}</div>
                          {t.reschedule_count > 0 && (
                            <span className="text-xs text-amber-400">
                              Rescheduled {t.reschedule_count} time{t.reschedule_count > 1 ? 's' : ''}
                            </span>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <div className="text-white font-medium">{t.lead_name}</div>
                          <div className="text-xs text-slate-400">{t.lead_phone}</div>
                        </td>
                        <td className="py-3 px-4 text-slate-200">
                          {t.course_of_interest || <span className="text-slate-500">—</span>}
                        </td>
                        <td className="py-3 px-4 font-mono text-amber-300">
                          {t.hours_overdue}h lapsed
                        </td>
                        <td className="py-3 px-4">
                          <Badge
                            variant={
                              t.severity === 'critical'
                                ? 'rose'
                                : t.severity === 'urgent'
                                ? 'amber'
                                : 'yellow'
                            }
                          >
                            {t.severity.toUpperCase()}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-slate-300">
                          {t.assigned_to_name || <span className="text-amber-400 text-xs">Unassigned</span>}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <div className="flex items-center justify-end gap-2">
                            <Button
                              size="sm"
                              className="text-xs bg-emerald-600 hover:bg-emerald-700 text-white"
                              onClick={async () => {
                                const notes = prompt('Enter follow-up completion notes:')
                                if (!notes) return
                                await followupApi.completeTask(t.task_id, { outcome_notes: notes })
                                loadAllData()
                              }}
                            >
                              Complete
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* TAB 3: Stalled Pipeline */}
      {activeTab === 'stalled' && (
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center justify-between">
              <span>Stalled Leads (&gt;7 Days Dormant in Pipeline)</span>
              <Badge variant="orange">{stalledLeads.length} dormant</Badge>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {stalledLeads.length === 0 ? (
              <EmptyState
                icon={CheckCircle2}
                title="Pipeline Moving Smoothly"
                description="No active candidates are stalled past the 7-day inactivity threshold."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                    <tr>
                      <th className="py-3 px-4">Candidate</th>
                      <th className="py-3 px-4">Phone</th>
                      <th className="py-3 px-4">Target Course</th>
                      <th className="py-3 px-4">Current Stage</th>
                      <th className="py-3 px-4">Days Dormant</th>
                      <th className="py-3 px-4">Counsellor</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 text-slate-300">
                    {stalledLeads.map((s) => (
                      <tr key={s.lead_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4 font-medium text-white">{s.name}</td>
                        <td className="py-3 px-4 text-slate-300">{s.phone}</td>
                        <td className="py-3 px-4 text-slate-200">
                          {s.course_of_interest || <span className="text-slate-500">—</span>}
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant="blue">{s.status}</Badge>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant="orange" className="font-mono">
                            {s.days_inactive} days inactive
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-slate-300">
                          {s.assigned_to_name || <span className="text-amber-400 text-xs">Unassigned</span>}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <Button
                            size="sm"
                            className="text-xs bg-orange-600 hover:bg-orange-700 text-white"
                            onClick={async () => {
                              await recoveryApi.generateTasks({
                                lead_ids: [s.lead_id],
                                category: 'stalled',
                              })
                              alert(`Reactivation task generated for ${s.name}!`)
                              loadAllData()
                            }}
                          >
                            Reactivate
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
      )}

      {/* TAB 4: Transparent Lead Score Explainer */}
      {activeTab === 'explainer' && (
        <div className="space-y-6">
          <Card className="bg-slate-900 border-slate-800">
            <CardHeader>
              <CardTitle className="text-base text-white flex items-center justify-between">
                <span>Select Candidate to Explain Score Calculation</span>
                <span className="text-xs text-slate-400 font-normal">
                  100% Rule-Based &amp; Auditable — Zero Black-Box Hallucinations
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-col sm:flex-row gap-4 items-center">
                <select
                  value={selectedLeadId}
                  onChange={(e) => {
                    setSelectedLeadId(e.target.value)
                    loadExplanation(e.target.value)
                  }}
                  className="w-full sm:w-80 px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Select a candidate...</option>
                  {leadsList.map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.first_name} {l.last_name || ''} ({l.course_of_interest || l.status}) - Score: {l.score}
                    </option>
                  ))}
                </select>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleRecalculateScore(selectedLeadId)}
                  disabled={!selectedLeadId || explaining}
                  className="border-slate-700 hover:bg-slate-800 text-slate-300"
                >
                  <RefreshCw className={`w-4 h-4 mr-2 ${explaining ? 'animate-spin' : ''}`} />
                  Recalculate &amp; Save
                </Button>
              </div>
            </CardContent>
          </Card>

          {explanation && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Score Summary Card */}
              <Card className="bg-slate-900 border-slate-800 lg:col-span-1">
                <CardHeader>
                  <CardTitle className="text-sm uppercase tracking-wider text-slate-400">
                    Calculated Admission Score
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex items-baseline gap-3">
                    <span className="text-5xl font-black text-white">{explanation.score}</span>
                    <span className="text-slate-400 text-sm">/ 100</span>
                    <Badge
                      variant={
                        explanation.priority === 'Hot'
                          ? 'emerald'
                          : explanation.priority === 'Warm'
                          ? 'amber'
                          : 'rose'
                      }
                      className="ml-auto text-sm px-3 py-0.5"
                    >
                      {explanation.priority.toUpperCase()} PRIORITY
                    </Badge>
                  </div>

                  <div className="p-4 rounded-lg bg-slate-800/60 border border-slate-700/60 space-y-2">
                    <div className="text-xs font-semibold uppercase tracking-wider text-blue-400 flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5" />
                      Conversion Assessment
                    </div>
                    <p className="text-sm text-slate-200 leading-relaxed">
                      {explanation.summary}
                    </p>
                  </div>

                  <div className="p-4 rounded-lg bg-emerald-950/30 border border-emerald-500/30 space-y-2">
                    <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400 flex items-center gap-1.5">
                      <TrendingUp className="w-3.5 h-3.5" />
                      Recommended Counsellor Action
                    </div>
                    <p className="text-sm text-emerald-200 leading-relaxed">
                      {explanation.recommended_action}
                    </p>
                  </div>
                </CardContent>
              </Card>

              {/* Factors Breakdown Table */}
              <Card className="bg-slate-900 border-slate-800 lg:col-span-2">
                <CardHeader>
                  <CardTitle className="text-sm uppercase tracking-wider text-slate-400">
                    Transparent Scoring Rule Audit Trail
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {explanation.factors.map((f, idx) => (
                      <div
                        key={idx}
                        className="flex items-start justify-between p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 hover:bg-slate-800/70 transition-colors"
                      >
                        <div className="space-y-0.5 pr-4">
                          <div className="text-sm font-semibold text-white flex items-center gap-2">
                            {f.name}
                            {f.points > 0 ? (
                              <span className="text-xs px-2 py-0.5 rounded bg-emerald-900/60 text-emerald-300 font-mono">
                                +{f.points} pts
                              </span>
                            ) : (
                              <span className="text-xs px-2 py-0.5 rounded bg-rose-900/60 text-rose-300 font-mono">
                                {f.points} pts
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-slate-400 leading-normal">{f.reason}</p>
                        </div>

                        <div className="flex-shrink-0">
                          {f.impact_type === 'positive' ? (
                            <CheckCircle2 className="w-4 h-4 text-emerald-400 mt-1" />
                          ) : (
                            <AlertTriangle className="w-4 h-4 text-rose-400 mt-1" />
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      )}

      {/* Campaign Launcher Modal */}
      {campaignModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <Card className="bg-slate-900 border-slate-700 w-full max-w-2xl shadow-2xl">
            <CardHeader>
              <CardTitle className="text-lg text-white flex items-center gap-2">
                <Zap className="w-5 h-5 text-violet-400" />
                Launch Automated Admission Recovery Campaign
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {!campaignResult ? (
                <>
                  <p className="text-sm text-slate-300 leading-relaxed">
                    This will automatically generate prioritized recovery tasks for all at-risk leads,
                    assign them to counsellors, and produce personalized bilingual outreach copy in English and Tamil.
                  </p>

                  <div className="space-y-2">
                    <label className="text-xs uppercase tracking-wider font-semibold text-slate-400">
                      Target Audience Category
                    </label>
                    <div className="grid grid-cols-3 gap-3">
                      {(['all', 'missed', 'stalled'] as const).map((cat) => (
                        <button
                          key={cat}
                          type="button"
                          onClick={() => setCampaignCategory(cat)}
                          className={`p-3 rounded-lg border text-sm font-medium transition-all ${
                            campaignCategory === cat
                              ? 'border-violet-500 bg-violet-950/40 text-violet-200'
                              : 'border-slate-700 bg-slate-800/40 text-slate-400 hover:text-slate-200'
                          }`}
                        >
                          {cat === 'all' && 'All At-Risk Leads'}
                          {cat === 'missed' && 'Missed Enquiries (>24h)'}
                          {cat === 'stalled' && 'Stalled Prospects (>7d)'}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Sample message preview */}
                  <div className="p-3.5 rounded-lg bg-slate-950/60 border border-slate-800 space-y-2">
                    <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Bilingual Outreach Copy Preview (Sample)
                    </div>
                    <div className="text-xs text-slate-300 bg-slate-900 p-2.5 rounded border border-slate-800">
                      <span className="font-semibold text-blue-400">English:</span> &ldquo;Hello Priya, this is LeadPilot Admissions regarding your interest in NEET Coaching. We noticed we missed speaking with you earlier. Would you have 5 minutes today for a quick curriculum counseling call? Reply STOP to opt out.&rdquo;
                    </div>
                    <div className="text-xs text-slate-300 bg-slate-900 p-2.5 rounded border border-slate-800 font-sans">
                      <span className="font-semibold text-emerald-400">Tamil:</span> &ldquo;வணக்கம் Priya, NEET Coaching சேர்க்கை குறித்து உங்களை தொடர்பு கொள்கிறோம். உங்களுக்கு தகுந்த நேரத்தை தெரிவித்தால் எங்களது கல்வி ஆலோசகர் தொடர்பு கொள்வார். தொடர்பை நிறுத்த STOP என பதிலளிக்கவும்.&rdquo;
                    </div>
                  </div>

                  <div className="flex justify-end gap-3 pt-3">
                    <Button
                      variant="outline"
                      onClick={() => setCampaignModalOpen(false)}
                      disabled={campaignRunning}
                      className="border-slate-700 text-slate-300"
                    >
                      Cancel
                    </Button>
                    <Button
                      onClick={handleRunCampaign}
                      disabled={campaignRunning}
                      className="bg-violet-600 hover:bg-violet-700 text-white"
                    >
                      {campaignRunning ? 'Executing...' : 'Generate Recovery Tasks'}
                    </Button>
                  </div>
                </>
              ) : (
                <div className="space-y-4">
                  <div className="p-4 rounded-lg bg-emerald-950/40 border border-emerald-500/40 text-emerald-200">
                    <div className="font-semibold text-base flex items-center gap-2">
                      <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                      Campaign Generated Successfully!
                    </div>
                    <p className="text-sm mt-1">
                      Created <span className="font-bold text-white">{campaignResult.tasks_created}</span> recovery tasks
                      and {campaignResult.suggested_messages.length} personalized reactivation drafts.
                    </p>
                  </div>

                  <div className="max-h-60 overflow-y-auto space-y-2">
                    {campaignResult.suggested_messages.slice(0, 6).map((msg, i) => (
                      <div key={i} className="p-3 bg-slate-950/60 rounded border border-slate-800 text-xs">
                        <div className="flex items-center justify-between text-slate-400 mb-1">
                          <span className="font-semibold text-white">{msg.lead_name}</span>
                          <Badge variant="blue">{msg.language.toUpperCase()}</Badge>
                        </div>
                        <p className="text-slate-300">{msg.suggested_text}</p>
                      </div>
                    ))}
                  </div>

                  <div className="flex justify-end pt-2">
                    <Button
                      onClick={() => setCampaignModalOpen(false)}
                      className="bg-slate-700 hover:bg-slate-600 text-white"
                    >
                      Done
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}
