'use client'

import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowDown,
  ArrowRight,
  Award,
  BarChart2,
  CheckCircle2,
  Clock,
  DollarSign,
  Filter,
  GraduationCap,
  Layers,
  Percent,
  RefreshCw,
  TrendingDown,
  TrendingUp,
  UserCheck,
  Users,
  Zap,
} from 'lucide-react'
import { reportsApi } from '@/lib/api'
import {
  AdmissionFunnelReport,
  CounsellorScorecard,
  CourseMetric,
  DropReasonMetric,
  ExecutiveAdmissionReport,
  RecoveryImpactReport,
  SourceMetric,
} from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { RoleBadge } from '@/components/ui/role-badge'

export default function ReportsPage() {
  const [data, setData] = useState<ExecutiveAdmissionReport | null>(null)
  const [loading, setLoading] = useState<boolean>(true)
  const [refreshing, setRefreshing] = useState<boolean>(false)
  const [activeTab, setActiveTab] = useState<'funnel' | 'counsellors' | 'sources' | 'drops' | 'roi'>('funnel')

  const loadReport = async () => {
    try {
      const res = await reportsApi.getExecutive()
      setData(res)
    } catch (err) {
      console.error('Failed to load admission reports', err)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => {
    loadReport()
  }, [])

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white tracking-tight">Admission Intelligence &amp; Analytics</h1>
            <Badge variant="blue" className="text-xs">Executive Overview</Badge>
          </div>
          <p className="text-slate-400 mt-1">
            End-to-end admission funnel velocity, counsellor SLA compliance, and recovery conversion ROI.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              setRefreshing(true)
              loadReport()
            }}
            disabled={refreshing || loading}
            className="border-slate-700 hover:bg-slate-800 text-slate-300"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh Intelligence
          </Button>
        </div>
      </div>

      {/* Top Level Metric Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Total Inquiries Tracked
              <Users className="w-4 h-4 text-blue-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-white">
              {loading ? '—' : data?.funnel.total_enquiries ?? 0}
            </div>
            <p className="text-xs text-slate-400 mt-1">Cumulative student applicants</p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Admissions Confirmed
              <GraduationCap className="w-4 h-4 text-emerald-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-emerald-400">
              {loading ? '—' : data?.funnel.total_admissions ?? 0}
            </div>
            <p className="text-xs text-emerald-400/80 mt-1 flex items-center gap-1 font-medium">
              Verified enrolled students
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Overall Conversion Rate
              <TrendingUp className="w-4 h-4 text-violet-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-violet-300">
              {loading ? '—' : `${data?.funnel.overall_conversion_rate ?? 0}%`}
            </div>
            <p className="text-xs text-slate-400 mt-1">Inquiry to enrolled conversion</p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Recovered Admissions
              <Zap className="w-4 h-4 text-amber-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-amber-300">
              {loading ? '—' : data?.recovery_impact.recovered_admissions ?? 0}
            </div>
            <p className="text-xs text-amber-400/80 mt-1 flex items-center gap-1 font-medium">
              ≈ ₹{(data?.recovery_impact.estimated_recovered_revenue_inr ?? 0).toLocaleString('en-IN')} recovered
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Analytics Tabs */}
      <div className="border-b border-slate-800 flex gap-2">
        <button
          onClick={() => setActiveTab('funnel')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'funnel'
              ? 'border-blue-500 text-blue-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4" />
          Admission Funnel
        </button>

        <button
          onClick={() => setActiveTab('counsellors')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'counsellors'
              ? 'border-violet-500 text-violet-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <UserCheck className="w-4 h-4" />
          Counsellor Scorecards ({data?.counsellors.length ?? 0})
        </button>

        <button
          onClick={() => setActiveTab('sources')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'sources'
              ? 'border-emerald-500 text-emerald-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <BarChart2 className="w-4 h-4" />
          Sources &amp; Programs
        </button>

        <button
          onClick={() => setActiveTab('drops')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'drops'
              ? 'border-rose-500 text-rose-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <AlertTriangle className="w-4 h-4" />
          Drop-off Analysis
        </button>

        <button
          onClick={() => setActiveTab('roi')}
          className={`pb-3 px-4 text-sm font-medium border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'roi'
              ? 'border-amber-500 text-amber-400'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Zap className="w-4 h-4" />
          Recovery ROI
        </button>
      </div>

      {/* TAB 1: Admission Funnel */}
      {activeTab === 'funnel' && (
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center justify-between">
              <span>Progressive Admission Pipeline Funnel</span>
              <span className="text-xs text-slate-400 font-normal">
                Cumulative conversion across sequential educational stages
              </span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {!data || data.funnel.stages.length === 0 ? (
              <EmptyState
                icon={Layers}
                title="Funnel data is calculating"
                description="Once candidates advance through pipeline stages, step conversion rates will appear here."
              />
            ) : (
              <div className="space-y-4">
                {data.funnel.stages.map((st, idx) => (
                  <div key={st.stage} className="space-y-1.5">
                    <div className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <span className="w-5 h-5 rounded-full bg-slate-800 text-slate-300 text-xs flex items-center justify-center font-mono">
                          {idx + 1}
                        </span>
                        <span className="font-medium text-white">{st.stage}</span>
                      </div>
                      <div className="flex items-center gap-4 text-xs font-mono">
                        <span className="text-white font-bold">{st.count} students</span>
                        <span className="text-slate-400">({st.percentage_of_total}% of total)</span>
                        {idx > 0 && (
                          <span
                            className={`px-2 py-0.5 rounded ${
                              st.conversion_from_previous >= 70
                                ? 'bg-emerald-950/60 text-emerald-400 border border-emerald-500/30'
                                : st.conversion_from_previous >= 40
                                ? 'bg-amber-950/60 text-amber-400 border border-amber-500/30'
                                : 'bg-rose-950/60 text-rose-400 border border-rose-500/30'
                            }`}
                          >
                            {st.conversion_from_previous}% step conv.
                          </span>
                        )}
                      </div>
                    </div>
                    {/* Progress Bar */}
                    <div className="w-full bg-slate-800 rounded-full h-3 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-700 ${
                          idx === 0
                            ? 'bg-blue-500'
                            : idx === data.funnel.stages.length - 1
                            ? 'bg-emerald-500'
                            : 'bg-gradient-to-r from-blue-500 to-violet-500'
                        }`}
                        style={{ width: `${Math.max(4, st.percentage_of_total)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* TAB 2: Counsellor League Table */}
      {activeTab === 'counsellors' && (
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center justify-between">
              <span>Counsellor Performance League Table</span>
              <span className="text-xs text-slate-400 font-normal">
                Audited against &lt;24h contact SLA and confirmed admission outcomes
              </span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {!data || data.counsellors.length === 0 ? (
              <EmptyState
                icon={UserCheck}
                title="No counsellors found"
                description="Invite counsellors in the Team tab to track admission performance."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                    <tr>
                      <th className="py-3 px-4">Counsellor</th>
                      <th className="py-3 px-4">Assigned Leads</th>
                      <th className="py-3 px-4">24h SLA Compliance</th>
                      <th className="py-3 px-4">Tasks (Done / Overdue)</th>
                      <th className="py-3 px-4">Admissions</th>
                      <th className="py-3 px-4">Conv. Rate</th>
                      <th className="py-3 px-4 text-right">Performance Tier</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 text-slate-300">
                    {data.counsellors.map((c) => (
                      <tr key={c.user_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4">
                          <div className="font-semibold text-white">{c.counsellor_name}</div>
                          <div className="text-xs text-slate-500">{c.counsellor_email}</div>
                        </td>
                        <td className="py-3 px-4 font-mono font-medium text-white">
                          {c.assigned_leads}
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs">{c.sla_compliance_rate}%</span>
                            <div className="w-16 bg-slate-800 rounded-full h-1.5 overflow-hidden">
                              <div
                                className={`h-full rounded-full ${
                                  c.sla_compliance_rate >= 80
                                    ? 'bg-emerald-500'
                                    : c.sla_compliance_rate >= 60
                                    ? 'bg-amber-500'
                                    : 'bg-rose-500'
                                }`}
                                style={{ width: `${c.sla_compliance_rate}%` }}
                              />
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <span className="text-emerald-400 font-mono font-semibold">{c.completed_tasks_count}</span>
                          <span className="text-slate-500"> / </span>
                          <span className={`font-mono ${c.overdue_tasks_count > 0 ? 'text-rose-400 font-semibold' : 'text-slate-400'}`}>
                            {c.overdue_tasks_count}
                          </span>
                        </td>
                        <td className="py-3 px-4 font-mono font-bold text-emerald-400">
                          {c.admissions_confirmed}
                        </td>
                        <td className="py-3 px-4 font-mono font-bold text-violet-300">
                          {c.conversion_rate}%
                        </td>
                        <td className="py-3 px-4 text-right">
                          <Badge
                            variant={
                              c.performance_tier === 'Top Performer'
                                ? 'emerald'
                                : c.performance_tier === 'Strong'
                                ? 'blue'
                                : 'amber'
                            }
                          >
                            {c.performance_tier}
                          </Badge>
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

      {/* TAB 3: Sources & Programs */}
      {activeTab === 'sources' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Acquisition Sources */}
          <Card className="bg-slate-900 border-slate-800">
            <CardHeader>
              <CardTitle className="text-base text-white">Lead Acquisition Source Performance</CardTitle>
            </CardHeader>
            <CardContent>
              {!data || data.sources.length === 0 ? (
                <div className="py-8 text-center text-slate-400 text-sm">
                  No source data recorded yet.
                </div>
              ) : (
                <div className="space-y-3">
                  {data.sources.map((s) => (
                    <div
                      key={s.source}
                      className="p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 flex items-center justify-between"
                    >
                      <div>
                        <div className="font-medium text-white">{s.source}</div>
                        <div className="text-xs text-slate-400 mt-0.5">
                          {s.total_leads} leads generated
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-mono font-bold text-emerald-400 text-sm">
                          {s.admissions_confirmed} admitted
                        </div>
                        <div className="text-xs text-violet-300 font-mono">
                          {s.conversion_rate}% conversion
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Course Demand */}
          <Card className="bg-slate-900 border-slate-800">
            <CardHeader>
              <CardTitle className="text-base text-white">Program &amp; Course Enrollment Demand</CardTitle>
            </CardHeader>
            <CardContent>
              {!data || data.courses.length === 0 ? (
                <div className="py-8 text-center text-slate-400 text-sm">
                  No course data recorded yet.
                </div>
              ) : (
                <div className="space-y-3">
                  {data.courses.map((c) => (
                    <div
                      key={c.course}
                      className="p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 flex items-center justify-between"
                    >
                      <div>
                        <div className="font-medium text-white">{c.course}</div>
                        <div className="text-xs text-slate-400 mt-0.5">
                          {c.total_enquiries} inquiries
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-mono font-bold text-emerald-400 text-sm">
                          {c.admissions_confirmed} enrolled
                        </div>
                        <div className="text-xs text-violet-300 font-mono">
                          {c.conversion_rate}% conversion
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 4: Drop-off Analysis */}
      {activeTab === 'drops' && (
        <Card className="bg-slate-900 border-slate-800">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center justify-between">
              <span>Candidate Drop &amp; Lost Reason Breakdown</span>
              <span className="text-xs text-slate-400 font-normal">
                Mandatory drop reason capture from pipeline transitions
              </span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {!data || data.drop_reasons.length === 0 ? (
              <EmptyState
                icon={CheckCircle2}
                title="Zero Dropped Leads Recorded"
                description="No leads have been marked Lost or Not Interested with drop reasons."
              />
            ) : (
              <div className="space-y-4">
                {data.drop_reasons.map((dr) => (
                  <div key={dr.reason} className="p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 space-y-1.5">
                    <div className="flex items-center justify-between text-sm">
                      <span className="font-semibold text-rose-300">{dr.reason}</span>
                      <span className="font-mono text-xs text-slate-300">
                        {dr.count} candidate{dr.count > 1 ? 's' : ''} ({dr.percentage}%)
                      </span>
                    </div>
                    <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-rose-500"
                        style={{ width: `${dr.percentage}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* TAB 5: Recovery ROI */}
      {activeTab === 'roi' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="bg-slate-900 border-slate-800 lg:col-span-1">
            <CardHeader>
              <CardTitle className="text-base text-white">Recovery Impact Scorecard</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-4 rounded-xl bg-gradient-to-br from-violet-900/40 to-blue-900/40 border border-violet-500/30">
                <div className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                  Total Recovered Admissions
                </div>
                <div className="text-4xl font-extrabold text-white mt-2">
                  {data?.recovery_impact.recovered_admissions ?? 0}
                </div>
                <p className="text-xs text-slate-300 mt-1">
                  Students who converted following automated recovery interventions
                </p>
              </div>

              <div className="p-4 rounded-xl bg-gradient-to-br from-emerald-950/40 to-slate-900 border border-emerald-500/30">
                <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                  Estimated Recovered Revenue
                </div>
                <div className="text-3xl font-extrabold text-emerald-300 mt-2">
                  ₹{(data?.recovery_impact.estimated_recovered_revenue_inr ?? 0).toLocaleString('en-IN')}
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Based on ₹60,000 average course fee benchmark
                </p>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-900 border-slate-800 lg:col-span-2">
            <CardHeader>
              <CardTitle className="text-base text-white">Recovery Funnel Performance</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60">
                  <div className="text-xs text-slate-400">At-Risk Enquiries Flagged</div>
                  <div className="text-2xl font-bold text-white mt-1">
                    {data?.recovery_impact.total_at_risk_flagged ?? 0}
                  </div>
                </div>

                <div className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Recovery Tasks Generated</div>
                  <div className="text-2xl font-bold text-white mt-1">
                    {data?.recovery_impact.recovery_tasks_initiated ?? 0}
                  </div>
                </div>

                <div className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Successfully Reactivated</div>
                  <div className="text-2xl font-bold text-emerald-400 mt-1">
                    {data?.recovery_impact.successfully_reactivated ?? 0}
                  </div>
                </div>

                <div className="p-4 rounded-lg bg-slate-800/40 border border-slate-700/60">
                  <div className="text-xs text-slate-400">Recovery Conversion Rate</div>
                  <div className="text-2xl font-bold text-violet-300 mt-1">
                    {data?.recovery_impact.recovery_conversion_rate ?? 0}%
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 text-xs text-slate-300 leading-relaxed">
                <span className="font-semibold text-blue-400">Why this matters:</span> Generic CRMs treat lost enquiries as dead records. LeadPilot AI proactively audits SLAs, detects inactivity patterns, and triggers human-reviewed recovery copy — transforming missed inquiries into admitted students.
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}
