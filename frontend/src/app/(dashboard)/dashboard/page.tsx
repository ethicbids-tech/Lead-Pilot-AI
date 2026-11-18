'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import {
  AlertTriangle,
  ArrowRight,
  Award,
  Bell,
  Clock,
  Flame,
  PhoneCall,
  Plus,
  RefreshCw,
  Sparkles,
  TrendingUp,
  UserCheck,
  UserCog,
  Users,
  UserX,
  Zap,
} from 'lucide-react'
import { followupApi, leadApi, recoveryApi } from '@/lib/api'
import { FollowupSummary, Lead, RecoverySummary } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function DashboardPage() {
  const [loading, setLoading] = useState(true)
  const [totalLeads, setTotalLeads] = useState<number>(0)
  const [recentLeads, setRecentLeads] = useState<Lead[]>([])
  const [followupSummary, setFollowupSummary] = useState<FollowupSummary | null>(null)
  const [recoverySummary, setRecoverySummary] = useState<RecoverySummary | null>(null)

  const loadData = async () => {
    try {
      const [leadsRes, followupRes, recRes] = await Promise.all([
        leadApi.getLeads({ page_size: 5 }).catch(() => ({ total: 0, items: [] })),
        followupApi.getSummary().catch(() => null),
        recoveryApi.getSummary().catch(() => null),
      ])

      setTotalLeads(leadsRes.total || 0)
      setRecentLeads(leadsRes.items || [])
      setFollowupSummary(followupRes)
      setRecoverySummary(recRes)
    } catch (err) {
      console.error('Failed to load dashboard metrics', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  return (
    <div className="space-y-8">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Executive Admissions Overview</h1>
          <p className="text-slate-400 mt-1">
            Real-time pipeline velocity, SLA adherence, and conversion recovery metrics.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link href="/leads">
            <Button size="sm" variant="outline" className="border-slate-700 text-slate-300 hover:bg-slate-800">
              <Plus className="w-4 h-4 mr-1.5" />
              Add Lead
            </Button>
          </Link>
          <Link href="/recovery">
            <Button size="sm" className="bg-gradient-to-r from-violet-600 to-blue-600 hover:from-violet-700 hover:to-blue-700 text-white shadow-lg shadow-violet-900/30">
              <Zap className="w-4 h-4 mr-1.5" />
              Recovery Hub
            </Button>
          </Link>
        </div>
      </div>

      {/* Main KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Total Enquiries
              <Users className="w-4 h-4 text-blue-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-white">
              {loading ? '—' : totalLeads}
            </div>
            <p className="text-xs text-slate-400 mt-1">Active student records tracked</p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Overdue Tasks
              <Clock className="w-4 h-4 text-amber-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-amber-400">
              {loading ? '—' : followupSummary?.overdue_count ?? 0}
            </div>
            <p className="text-xs text-amber-400/80 mt-1 flex items-center gap-1 font-medium">
              Past scheduled counselling SLA
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Missed Enquiries (&gt;24h)
              <UserX className="w-4 h-4 text-rose-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-rose-400">
              {loading ? '—' : recoverySummary?.missed_leads_count ?? 0}
            </div>
            <p className="text-xs text-rose-400/80 mt-1 flex items-center gap-1 font-medium">
              Immediate re-engagement required
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-900/80 border-slate-800 backdrop-blur-sm">
          <CardHeader className="pb-2">
            <CardTitle className="text-xs uppercase tracking-wider text-slate-400 flex items-center justify-between">
              Admission Health Score
              <Award className="w-4 h-4 text-emerald-400" />
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-emerald-400">
              {loading ? '—' : `${recoverySummary?.recovery_health_score ?? 100}%`}
            </div>
            <div className="w-full bg-slate-800 rounded-full h-1.5 mt-2 overflow-hidden">
              <div
                className="h-full rounded-full bg-emerald-500 transition-all duration-500"
                style={{ width: `${recoverySummary?.recovery_health_score ?? 100}%` }}
              />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recovery Alert Banner if at-risk leads exist */}
      {(recoverySummary?.total_at_risk || 0) > 0 && (
        <div className="p-4 rounded-xl bg-gradient-to-r from-rose-950/40 to-slate-900 border border-rose-500/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-rose-600/20 flex items-center justify-center flex-shrink-0">
              <AlertTriangle className="w-5 h-5 text-rose-400" />
            </div>
            <div>
              <p className="text-sm font-semibold text-rose-200">
                {recoverySummary?.total_at_risk} Student Enquiries at Risk of Dropping Out
              </p>
              <p className="text-xs text-slate-400 mt-0.5">
                Recovery Intelligence estimates up to ~{recoverySummary?.estimated_recoverable_admissions} admissions can be recovered with timely outreach.
              </p>
            </div>
          </div>
          <Link href="/recovery">
            <Button size="sm" className="bg-rose-600 hover:bg-rose-700 text-white text-xs">
              Open Recovery Hub <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
            </Button>
          </Link>
        </div>
      )}

      {/* Two Column Grid: Recent Leads & Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Enquiries */}
        <Card className="bg-slate-900 border-slate-800 lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-base text-white">Recent Student Enquiries</CardTitle>
            <Link href="/leads" className="text-xs text-blue-400 hover:text-blue-300 flex items-center">
              View all <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Link>
          </CardHeader>
          <CardContent>
            {recentLeads.length === 0 ? (
              <div className="py-8 text-center text-slate-400 text-sm">
                No leads recorded yet. Import CSV or create your first enquiry.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                    <tr>
                      <th className="py-2.5 px-3">Student</th>
                      <th className="py-2.5 px-3">Course</th>
                      <th className="py-2.5 px-3">Stage</th>
                      <th className="py-2.5 px-3">Score</th>
                      <th className="py-2.5 px-3 text-right">Priority</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 text-slate-300">
                    {recentLeads.map((l) => (
                      <tr key={l.id} className="hover:bg-slate-800/40">
                        <td className="py-2.5 px-3 font-medium text-white">
                          {l.first_name} {l.last_name || ''}
                          <div className="text-xs text-slate-500 font-mono">{l.phone}</div>
                        </td>
                        <td className="py-2.5 px-3 text-slate-200">
                          {l.course_of_interest || <span className="text-slate-500">—</span>}
                        </td>
                        <td className="py-2.5 px-3">
                          <Badge variant="blue" className="text-xs">{l.status}</Badge>
                        </td>
                        <td className="py-2.5 px-3 font-mono font-bold text-white">
                          {l.score}/100
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          <Badge
                            variant={
                              l.priority === 'Hot'
                                ? 'emerald'
                                : l.priority === 'Warm'
                                ? 'amber'
                                : 'rose'
                            }
                            className="text-xs"
                          >
                            {l.priority}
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

        {/* Intelligence Actions & Highlights */}
        <Card className="bg-slate-900 border-slate-800 lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-violet-400" />
              Quick Intelligence
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Link
              href="/recovery"
              className="block p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 hover:bg-slate-800/80 transition-all group"
            >
              <div className="flex items-center justify-between text-white font-medium text-sm">
                <span className="flex items-center gap-2">
                  <UserX className="w-4 h-4 text-rose-400" />
                  Missed Enquiries
                </span>
                <Badge variant="rose">{recoverySummary?.missed_leads_count ?? 0}</Badge>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Leads waiting &gt;24h without first contact call.
              </p>
            </Link>

            <Link
              href="/pipeline"
              className="block p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 hover:bg-slate-800/80 transition-all group"
            >
              <div className="flex items-center justify-between text-white font-medium text-sm">
                <span className="flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-blue-400" />
                  Admission Pipeline
                </span>
                <span className="text-xs text-blue-400 flex items-center">
                  Board <ArrowRight className="w-3 h-3 ml-1" />
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Kanban view across 11 admission lifecycle stages.
              </p>
            </Link>

            <Link
              href="/ai-assistant"
              className="block p-3.5 rounded-lg bg-slate-800/40 border border-slate-700/50 hover:bg-slate-800/80 transition-all group"
            >
              <div className="flex items-center justify-between text-white font-medium text-sm">
                <span className="flex items-center gap-2">
                  <Zap className="w-4 h-4 text-amber-400" />
                  AI Follow-up Generator
                </span>
                <Badge variant="amber">Tamil &amp; English</Badge>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Draft compliant outreach copy with human approval.
              </p>
            </Link>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
