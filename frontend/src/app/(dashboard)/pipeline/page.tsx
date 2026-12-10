'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import {
  GitBranch,
  Search,
  Filter,
  ArrowRight,
  AlertTriangle,
  CheckCircle,
  Phone,
  User,
  Loader2,
  X,
  AlertCircle,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { pipelineApi } from '@/lib/api'
import { Lead, PipelineStage, Priority, StageColumn } from '@/types'

const PIPELINE_STAGES: PipelineStage[] = [
  'New Enquiry',
  'Contact Pending',
  'Contacted',
  'Interested',
  'Counselling Scheduled',
  'Counselling Completed',
  'Application Started',
  'Application Submitted',
  'Admission Confirmed',
  'Not Interested',
  'Lost',
]

const STAGE_COLORS: Record<string, string> = {
  'New Enquiry': 'border-sky-500/40 text-sky-400 bg-sky-500/10',
  'Contact Pending': 'border-blue-500/40 text-blue-400 bg-blue-500/10',
  'Contacted': 'border-indigo-500/40 text-indigo-400 bg-indigo-500/10',
  'Interested': 'border-cyan-500/40 text-cyan-400 bg-cyan-500/10',
  'Counselling Scheduled': 'border-purple-500/40 text-purple-400 bg-purple-500/10',
  'Counselling Completed': 'border-violet-500/40 text-violet-400 bg-violet-500/10',
  'Application Started': 'border-amber-500/40 text-amber-400 bg-amber-500/10',
  'Application Submitted': 'border-orange-500/40 text-orange-400 bg-orange-500/10',
  'Admission Confirmed': 'border-emerald-500/40 text-emerald-400 bg-emerald-500/10',
  'Not Interested': 'border-slate-500/40 text-slate-400 bg-slate-500/10',
  'Lost': 'border-rose-500/40 text-rose-400 bg-rose-500/10',
}

export default function PipelinePage() {
  const [stages, setStages] = useState<StageColumn[]>([])
  const [totalLeads, setTotalLeads] = useState(0)
  const [loading, setLoading] = useState(true)

  // Filters
  const [search, setSearch] = useState('')
  const [selectedPriority, setSelectedPriority] = useState('')

  // Transition Modal state
  const [isTransitionModalOpen, setIsTransitionModalOpen] = useState(false)
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null)
  const [targetStage, setTargetStage] = useState<PipelineStage>('Contacted')
  const [dropReason, setDropReason] = useState('')
  const [transitionNotes, setTransitionNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const searchRef = useRef(search)
  searchRef.current = search

  const fetchBoard = useCallback(async () => {
    setLoading(true)
    try {
      const data = await pipelineApi.getBoard({
        search: searchRef.current || undefined,
        priority: selectedPriority || undefined,
      })
      setStages(data.stages)
      setTotalLeads(data.total_leads)
    } catch (err) {
      console.error('Failed to fetch pipeline board', err)
    } finally {
      setLoading(false)
    }
  }, [selectedPriority])

  useEffect(() => {
    fetchBoard()
  }, [fetchBoard])

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    fetchBoard()
  }

  const openTransitionModal = (lead: Lead, toStage: PipelineStage) => {
    setSelectedLead(lead)
    setTargetStage(toStage)
    setDropReason('')
    setTransitionNotes('')
    setErrorMessage(null)
    setIsTransitionModalOpen(true)
  }

  const handleExecuteTransition = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedLead) return

    if ((targetStage === 'Lost' || targetStage === 'Not Interested') && !dropReason.trim()) {
      setErrorMessage(`Please provide a reason why this lead is marked as ${targetStage}`)
      return
    }

    setSubmitting(true)
    setErrorMessage(null)
    try {
      await pipelineApi.transitionStage({
        lead_id: selectedLead.id,
        to_stage: targetStage,
        reason: dropReason.trim() || undefined,
        notes: transitionNotes.trim() || undefined,
      })
      setIsTransitionModalOpen(false)
      fetchBoard()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'Failed to update stage')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Admission Pipeline</h1>
          <p className="text-slate-400 mt-1 text-sm">
            Live multi-stage admission funnel ({totalLeads} active enquiries across 11 stages)
          </p>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="p-4 rounded-xl border border-[#334155] bg-[#1e293b] flex flex-col md:flex-row gap-4 items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="flex-1 flex items-center gap-2 w-full">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-3 text-slate-500" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search candidate name or phone..."
              className="pl-9 bg-[#0f172a] border-[#334155] text-sm"
            />
          </div>
          <Button type="submit" variant="secondary" className="bg-[#334155] text-white hover:bg-slate-600">
            Search
          </Button>
        </form>

        <div className="flex items-center gap-3 w-full md:w-auto">
          <select
            value={selectedPriority}
            onChange={(e) => setSelectedPriority(e.target.value)}
            className="bg-[#0f172a] border border-[#334155] text-slate-300 text-sm rounded-lg px-3 py-2 outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">All Priorities</option>
            <option value="Hot">🔥 Hot</option>
            <option value="Warm">⚡ Warm</option>
            <option value="Cold">❄️ Cold</option>
          </select>

          {(search || selectedPriority) && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setSearch('')
                setSelectedPriority('')
                fetchBoard()
              }}
              className="text-slate-400 hover:text-white"
            >
              Clear
            </Button>
          )}
        </div>
      </div>

      {/* Kanban Columns */}
      {loading ? (
        <div className="flex flex-col items-center justify-center py-24 bg-[#1e293b]/60 rounded-xl border border-[#334155]">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin mb-3" />
          <p className="text-sm text-slate-400">Loading admission pipeline board...</p>
        </div>
      ) : (
        <div className="flex gap-4 overflow-x-auto pb-6 scrollbar-thin scrollbar-thumb-slate-700">
          {stages.map((col) => (
            <div
              key={col.stage}
              className="flex-shrink-0 w-72 bg-[#1e293b]/70 border border-[#334155] rounded-xl flex flex-col max-h-[calc(100vh-250px)]"
            >
              {/* Column Header */}
              <div className="p-3.5 border-b border-[#334155] flex items-center justify-between bg-[#0f172a]/70 rounded-t-xl">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-xs text-white uppercase tracking-wider">
                    {col.stage}
                  </span>
                </div>
                <span className="text-xs px-2 py-0.5 rounded-full bg-[#334155] text-slate-300 font-mono font-bold">
                  {col.count}
                </span>
              </div>

              {/* Cards Container */}
              <div className="p-2.5 flex-1 overflow-y-auto space-y-2.5">
                {col.leads.length === 0 ? (
                  <div className="py-8 text-center text-xs text-slate-500 italic">
                    No leads in this stage
                  </div>
                ) : (
                  col.leads.map((lead) => (
                    <div
                      key={lead.id}
                      className="p-3 rounded-lg bg-[#0f172a] border border-[#334155] hover:border-slate-500 transition-all shadow-sm space-y-2.5 group"
                    >
                      <div className="flex items-start justify-between gap-1">
                        <div>
                          <div className="font-semibold text-sm text-white leading-tight">
                            {lead.first_name} {lead.last_name || ''}
                          </div>
                          <div className="text-xs text-blue-400 mt-0.5">
                            {lead.course_of_interest || 'General Admission'}
                          </div>
                        </div>
                        <Badge
                          variant={
                            lead.priority === 'Hot'
                              ? 'destructive'
                              : lead.priority === 'Warm'
                              ? 'warning'
                              : 'secondary'
                          }
                          className="text-[10px] px-1.5 py-0"
                        >
                          {lead.priority}
                        </Badge>
                      </div>

                      <div className="text-xs text-slate-400 flex items-center gap-1.5 font-mono">
                        <Phone className="w-3 h-3 text-slate-500" />
                        {lead.phone}
                      </div>

                      {lead.assigned_to && (
                        <div className="flex items-center gap-1.5 text-[11px] text-slate-400 pt-1 border-t border-slate-800">
                          <User className="w-3 h-3 text-violet-400" />
                          <span>{lead.assigned_to.full_name}</span>
                        </div>
                      )}

                      {/* Stage Mover Selector */}
                      <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between">
                        <span className="text-[10px] text-slate-500 uppercase tracking-wider">
                          Move to
                        </span>
                        <select
                          value=""
                          onChange={(e) => {
                            if (e.target.value) {
                              openTransitionModal(lead, e.target.value as PipelineStage)
                            }
                          }}
                          className="text-[11px] bg-[#1e293b] border border-[#334155] text-slate-300 rounded px-1.5 py-0.5 outline-none hover:border-blue-500"
                        >
                          <option value="">Select...</option>
                          {PIPELINE_STAGES.filter((s) => s !== lead.status).map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Transition Stage Confirmation Modal */}
      {isTransitionModalOpen && selectedLead && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[#1e293b] border border-[#334155] rounded-2xl w-full max-w-md p-6 shadow-2xl relative">
            <button
              onClick={() => setIsTransitionModalOpen(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-white mb-1">Update Admission Stage</h2>
            <p className="text-xs text-slate-400 mb-4">
              Moving <span className="text-white font-medium">{selectedLead.first_name}</span> from{' '}
              <Badge variant="outline" className="text-[11px] py-0 mx-1">
                {selectedLead.status}
              </Badge>{' '}
              →{' '}
              <Badge variant="outline" className={`text-[11px] py-0 mx-1 ${STAGE_COLORS[targetStage]}`}>
                {targetStage}
              </Badge>
            </p>

            {errorMessage && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {errorMessage}
              </div>
            )}

            <form onSubmit={handleExecuteTransition} className="space-y-4 text-sm">
              {/* Mandatory Reason for Drop Stages */}
              {(targetStage === 'Lost' || targetStage === 'Not Interested') && (
                <div className="space-y-1.5 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30">
                  <Label htmlFor="dropReason" className="text-rose-300 flex items-center gap-1 font-semibold text-xs">
                    <AlertCircle className="w-3.5 h-3.5 text-rose-400" />
                    Drop Reason (Required) *
                  </Label>
                  <select
                    id="dropReason"
                    value={dropReason}
                    onChange={(e) => setDropReason(e.target.value)}
                    required
                    className="w-full h-9 px-3 rounded-lg border border-rose-500/40 bg-[#0f172a] text-xs text-white outline-none focus:ring-1 focus:ring-rose-500"
                  >
                    <option value="">Select reason...</option>
                    <option value="Fees / Budget Constraints">Fees / Budget Constraints</option>
                    <option value="Joined Competitor Institute">Joined Competitor Institute</option>
                    <option value="Location / Distance Too Far">Location / Distance Too Far</option>
                    <option value="Timing / Batch Clashes">Timing / Batch Clashes</option>
                    <option value="Course Not Offered / Changed Stream">Course Not Offered / Changed Stream</option>
                    <option value="Family / Personal Reasons">Family / Personal Reasons</option>
                    <option value="Did Not Meet Eligibility">Did Not Meet Eligibility</option>
                    <option value="Unreachable / Dropped Out">Unreachable / Dropped Out</option>
                  </select>
                </div>
              )}

              <div className="space-y-1">
                <Label htmlFor="notes">Counsellor Transition Note</Label>
                <textarea
                  id="notes"
                  rows={2}
                  value={transitionNotes}
                  onChange={(e) => setTransitionNotes(e.target.value)}
                  placeholder="e.g. Attended campus visit today, positive reaction..."
                  className="w-full p-2.5 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white placeholder:text-slate-500 outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-[#334155]">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => setIsTransitionModalOpen(false)}
                  className="text-slate-400 hover:text-white"
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  disabled={submitting}
                  className="bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs"
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : null}
                  Confirm Transition
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
