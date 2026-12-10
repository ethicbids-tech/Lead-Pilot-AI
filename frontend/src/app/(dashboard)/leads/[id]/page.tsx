'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import { useParams } from 'next/navigation'
import {
  ArrowLeft,
  Award,
  Bot,
  Clock,
  Loader2,
  Mail,
  Phone,
  ShieldAlert,
  Sparkles,
  User,
} from 'lucide-react'
import { leadApi, recoveryApi } from '@/lib/api'
import { formatDate } from '@/lib/utils'
import { Lead } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function LeadDetailPage() {
  const params = useParams<{ id: string }>()
  const leadId = params?.id || ''

  const [lead, setLead] = useState<Lead | null>(null)
  const [scoreExplain, setScoreExplain] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [updatingOptOut, setUpdatingOptOut] = useState(false)

  const loadLead = useCallback(async () => {
    if (!leadId) return
    setLoading(true)
    setError(null)
    try {
      const [leadData, explainData] = await Promise.all([
        leadApi.getLead(leadId),
        recoveryApi.explainScore(leadId).catch(() => null),
      ])
      setLead(leadData)
      setScoreExplain(explainData)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load lead details')
    } finally {
      setLoading(false)
    }
  }, [leadId])

  useEffect(() => {
    loadLead()
  }, [loadLead])

  const handleMarkOptOut = async () => {
    if (!lead) return
    if (!window.confirm('Mark this student as opted out? All AI outreach will be blocked.')) return
    setUpdatingOptOut(true)
    try {
      await recoveryApi.executeAction(lead.id, {
        action_type: 'opt_out',
        notes: 'Marked opted out from lead detail page',
      })
      await loadLead()
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update opt-out status')
    } finally {
      setUpdatingOptOut(false)
    }
  }

  if (loading) {
    return (
      <div className="py-16 flex flex-col items-center justify-center text-slate-400 text-sm gap-2">
        <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
        <span>Loading student dossier...</span>
      </div>
    )
  }

  if (error || !lead) {
    return (
      <div className="space-y-4">
        <Link href="/leads">
          <Button variant="outline" size="sm" className="border-slate-700 text-slate-300">
            <ArrowLeft className="w-4 h-4 mr-1.5" /> Back to Leads
          </Button>
        </Link>
        <div className="p-4 rounded-lg bg-rose-950/40 border border-rose-500/40 text-rose-200 text-sm">
          {error || 'Lead not found'}
        </div>
      </div>
    )
  }

  const isOptedOut = Boolean((lead as any).is_opted_out)

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link href="/leads">
            <Button variant="outline" size="sm" className="border-slate-700 text-slate-300">
              <ArrowLeft className="w-4 h-4 mr-1" /> Leads
            </Button>
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-white">
              {lead.first_name} {lead.last_name || ''}
            </h1>
            <p className="text-xs text-slate-400">
              {lead.course_of_interest || 'Course Unspecified'} • Source: {lead.source}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link href="/ai-assistant">
            <Button size="sm" variant="outline" className="border-slate-700 text-slate-200">
              <Bot className="w-4 h-4 mr-1.5" /> Draft AI Message
            </Button>
          </Link>
          {!isOptedOut && (
            <Button
              size="sm"
              variant="outline"
              disabled={updatingOptOut}
              onClick={handleMarkOptOut}
              className="border-rose-900/60 text-rose-300 hover:bg-rose-950/60"
            >
              <ShieldAlert className="w-4 h-4 mr-1.5" /> Mark Opted Out
            </Button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="bg-slate-900 border-slate-800 lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center gap-2">
              <User className="w-4 h-4 text-blue-400" /> Student Profile
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Stage</span>
              <Badge variant="blue">{lead.status}</Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Priority</span>
              <Badge variant={lead.priority === 'Hot' ? 'destructive' : 'secondary'}>
                {lead.priority}
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Lead Score</span>
              <span className="font-mono font-bold text-white">{lead.score}/100</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Opt-Out Status</span>
              <Badge variant={isOptedOut ? 'destructive' : 'emerald'}>
                {isOptedOut ? 'Opted Out (Blocked)' : 'Active Consent'}
              </Badge>
            </div>
            <div className="pt-3 border-t border-slate-800 space-y-2 text-xs">
              <div className="flex items-center gap-2 text-slate-300">
                <Phone className="w-3.5 h-3.5 text-slate-500" />
                <span className="font-mono">{lead.phone}</span>
              </div>
              {lead.email && (
                <div className="flex items-center gap-2 text-slate-300">
                  <Mail className="w-3.5 h-3.5 text-slate-500" />
                  <span>{lead.email}</span>
                </div>
              )}
              <div className="flex items-center gap-2 text-slate-400">
                <Clock className="w-3.5 h-3.5 text-slate-500" />
                <span>Created {formatDate(lead.created_at)}</span>
              </div>
            </div>
            {lead.notes && (
              <div className="pt-3 border-t border-slate-800 text-xs text-slate-300">
                <div className="text-slate-500 uppercase text-[10px] font-semibold mb-1">Notes</div>
                {lead.notes}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="bg-slate-900 border-slate-800 lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-violet-400" /> Explainable Scoring &amp; Activity Timeline
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {scoreExplain && (
              <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/60 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase text-violet-300 flex items-center gap-1.5">
                    <Award className="w-3.5 h-3.5" /> Score Breakdown ({scoreExplain.score}/100)
                  </span>
                </div>
                {Array.isArray(scoreExplain.factors) && (
                  <ul className="text-xs text-slate-300 space-y-1">
                    {scoreExplain.factors.map((f: any, idx: number) => (
                      <li key={idx} className="flex justify-between">
                        <span>{f.factor || f.label || String(f)}</span>
                        {f.points !== undefined && (
                          <span className="font-mono text-slate-200">
                            {f.points >= 0 ? `+${f.points}` : f.points}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}

            <div className="space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Activity History ({lead.activities?.length || 0})
              </div>
              {!lead.activities || lead.activities.length === 0 ? (
                <p className="text-xs text-slate-500">No activities recorded yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {lead.activities.map((act) => (
                    <div
                      key={act.id}
                      className="p-3 rounded-lg bg-slate-800/40 border border-slate-800 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">{act.title}</span>
                        <span className="text-slate-500 font-mono">{formatDate(act.created_at)}</span>
                      </div>
                      {act.description && <p className="text-slate-400">{act.description}</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
