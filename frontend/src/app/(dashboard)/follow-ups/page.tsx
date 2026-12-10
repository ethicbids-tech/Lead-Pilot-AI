'use client'

import { useCallback, useEffect, useState } from 'react'
import {
  Bell,
  Plus,
  Clock,
  AlertTriangle,
  CheckCircle2,
  Calendar,
  Phone,
  RotateCw,
  Loader2,
  X,
  User,
  ShieldAlert,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { EmptyState } from '@/components/ui/empty-state'
import { followupApi, leadApi } from '@/lib/api'
import { formatDate } from '@/lib/utils'
import { FollowupSummary, FollowupTask, Lead } from '@/types'

const TASK_TYPES = [
  'Phone Call',
  'WhatsApp Message',
  'Counselling Session',
  'Campus Visit',
  'Document Collection',
  'Fee Discussion',
]

export default function FollowUpsPage() {
  const [tasks, setTasks] = useState<FollowupTask[]>([])
  const [summary, setSummary] = useState<FollowupSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<'all' | 'overdue' | 'today' | 'completed' | 'escalated'>('all')

  // Leads for task creation selector
  const [leads, setLeads] = useState<Lead[]>([])

  // Modal states
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false)
  const [isCompleteModalOpen, setIsCompleteModalOpen] = useState(false)
  const [isRescheduleModalOpen, setIsRescheduleModalOpen] = useState(false)
  const [selectedTask, setSelectedTask] = useState<FollowupTask | null>(null)

  // Create form state
  const [leadId, setLeadId] = useState('')
  const [title, setTitle] = useState('')
  const [taskType, setTaskType] = useState('Phone Call')
  const [scheduledAt, setScheduledAt] = useState('')
  const [priority, setPriority] = useState('Medium')

  // Complete form state
  const [outcomeNotes, setOutcomeNotes] = useState('')
  const [newStage, setNewStage] = useState('')

  // Reschedule form state
  const [newScheduledAt, setNewScheduledAt] = useState('')
  const [rescheduleReason, setRescheduleReason] = useState('')

  const [submitting, setSubmitting] = useState(false)
  const [runningSweep, setRunningSweep] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const [tasksData, summaryData, leadsData] = await Promise.all([
        followupApi.getTasks({ filter_type: activeTab === 'all' ? undefined : activeTab }),
        followupApi.getSummary(),
        leadApi.getLeads({ page_size: 100 }),
      ])
      setTasks(tasksData)
      setSummary(summaryData)
      setLeads(leadsData.items)
    } catch (err) {
      console.error('Failed to load followups', err)
    } finally {
      setLoading(false)
    }
  }, [activeTab])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    setErrorMessage(null)
    try {
      await followupApi.createTask({
        lead_id: leadId,
        title,
        task_type: taskType,
        scheduled_at: new Date(scheduledAt).toISOString(),
        priority,
      })
      setIsCreateModalOpen(false)
      resetCreateForm()
      fetchData()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'Failed to schedule task')
    } finally {
      setSubmitting(false)
    }
  }

  const handleCompleteTask = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedTask) return
    setSubmitting(true)
    setErrorMessage(null)
    try {
      await followupApi.completeTask(selectedTask.id, {
        outcome_notes: outcomeNotes,
        new_stage: newStage || undefined,
      })
      setIsCompleteModalOpen(false)
      setSelectedTask(null)
      setOutcomeNotes('')
      setNewStage('')
      fetchData()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'Failed to complete task')
    } finally {
      setSubmitting(false)
    }
  }

  const handleRescheduleTask = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedTask) return
    setSubmitting(true)
    setErrorMessage(null)
    try {
      await followupApi.rescheduleTask(selectedTask.id, {
        new_scheduled_at: new Date(newScheduledAt).toISOString(),
        reason: rescheduleReason,
      })
      setIsRescheduleModalOpen(false)
      setSelectedTask(null)
      setNewScheduledAt('')
      setRescheduleReason('')
      fetchData()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'Failed to reschedule task')
    } finally {
      setSubmitting(false)
    }
  }

  const handleRunSweep = async () => {
    setRunningSweep(true)
    try {
      await followupApi.runOverdueCheck()
      fetchData()
    } catch (err) {
      console.error('Sweep failed', err)
    } finally {
      setRunningSweep(false)
    }
  }

  const resetCreateForm = () => {
    setLeadId('')
    setTitle('')
    setTaskType('Phone Call')
    setScheduledAt('')
    setPriority('Medium')
    setErrorMessage(null)
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Follow-up Task Scheduler</h1>
          <p className="text-slate-400 mt-1 text-sm">
            Active admissions reminders, overdue recovery, and escalation workflows
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            onClick={handleRunSweep}
            disabled={runningSweep}
            className="border-[#334155] text-slate-300 hover:bg-[#1e293b] text-xs"
          >
            <RotateCw className={`w-3.5 h-3.5 mr-1.5 ${runningSweep ? 'animate-spin' : ''}`} />
            Check Overdue
          </Button>
          <Button
            onClick={() => {
              resetCreateForm()
              setIsCreateModalOpen(true)
            }}
            className="bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs"
          >
            <Plus className="w-4 h-4 mr-1.5" />
            Schedule Follow-up
          </Button>
        </div>
      </div>

      {/* KPI Summary Cards */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div
            onClick={() => setActiveTab('overdue')}
            className={`p-4 rounded-xl border cursor-pointer transition-all ${
              activeTab === 'overdue'
                ? 'bg-rose-950/50 border-rose-600'
                : 'bg-[#1e293b] border-rose-900/30 hover:border-rose-600/60'
            }`}
          >
            <div className="flex items-center justify-between text-xs text-rose-400 font-medium">
              <span>Overdue Tasks</span>
              <AlertTriangle className="w-4 h-4" />
            </div>
            <div className="text-2xl font-bold text-white mt-2 font-mono">{summary.overdue_count}</div>
            <div className="text-[11px] text-rose-400 mt-0.5">Require urgent call</div>
          </div>

          <div
            onClick={() => setActiveTab('today')}
            className={`p-4 rounded-xl border cursor-pointer transition-all ${
              activeTab === 'today'
                ? 'bg-blue-950/50 border-blue-600'
                : 'bg-[#1e293b] border-[#334155] hover:border-blue-500/50'
            }`}
          >
            <div className="flex items-center justify-between text-xs text-blue-400 font-medium">
              <span>Due Today</span>
              <Clock className="w-4 h-4" />
            </div>
            <div className="text-2xl font-bold text-white mt-2 font-mono">{summary.due_today_count}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Scheduled for today</div>
          </div>

          <div
            onClick={() => setActiveTab('escalated')}
            className={`p-4 rounded-xl border cursor-pointer transition-all ${
              activeTab === 'escalated'
                ? 'bg-amber-950/50 border-amber-600'
                : 'bg-[#1e293b] border-amber-900/30 hover:border-amber-600/60'
            }`}
          >
            <div className="flex items-center justify-between text-xs text-amber-400 font-medium">
              <span>Escalated</span>
              <ShieldAlert className="w-4 h-4" />
            </div>
            <div className="text-2xl font-bold text-white mt-2 font-mono">{summary.escalated_count}</div>
            <div className="text-[11px] text-amber-400 mt-0.5">Repeatedly delayed</div>
          </div>

          <div
            onClick={() => setActiveTab('all')}
            className={`p-4 rounded-xl border cursor-pointer transition-all ${
              activeTab === 'all'
                ? 'bg-slate-800 border-slate-500'
                : 'bg-[#1e293b] border-[#334155] hover:border-slate-500'
            }`}
          >
            <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
              <span>Pending Tasks</span>
              <Bell className="w-4 h-4" />
            </div>
            <div className="text-2xl font-bold text-white mt-2 font-mono">{summary.pending_count}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Total pipeline queue</div>
          </div>

          <div
            onClick={() => setActiveTab('completed')}
            className={`p-4 rounded-xl border cursor-pointer transition-all ${
              activeTab === 'completed'
                ? 'bg-emerald-950/50 border-emerald-600'
                : 'bg-[#1e293b] border-emerald-900/30 hover:border-emerald-600/60'
            }`}
          >
            <div className="flex items-center justify-between text-xs text-emerald-400 font-medium">
              <span>Done Today</span>
              <CheckCircle2 className="w-4 h-4" />
            </div>
            <div className="text-2xl font-bold text-white mt-2 font-mono">{summary.completed_today_count}</div>
            <div className="text-[11px] text-emerald-400 mt-0.5">Calls completed</div>
          </div>
        </div>
      )}

      {/* Tabs Filter */}
      <div className="flex items-center gap-2 border-b border-[#334155] pb-2 text-xs">
        {[
          { key: 'all', label: 'All Tasks' },
          { key: 'overdue', label: '🚨 Overdue Recovery' },
          { key: 'today', label: '📅 Today' },
          { key: 'escalated', label: '⚠️ Escalated' },
          { key: 'completed', label: '✅ Completed' },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setActiveTab(t.key as any)}
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors ${
              activeTab === t.key
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:text-white hover:bg-[#1e293b]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Task List */}
      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 bg-[#1e293b]/60 rounded-xl border border-[#334155]">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin mb-3" />
          <p className="text-sm text-slate-400">Loading follow-up tasks...</p>
        </div>
      ) : tasks.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No follow-up tasks found"
          description={
            activeTab === 'overdue'
              ? 'Great job! You have zero overdue follow-up tasks.'
              : 'Keep admission prospects warm by scheduling your first follow-up reminder.'
          }
          actionLabel="Schedule Follow-up"
          onAction={() => {
            resetCreateForm()
            setIsCreateModalOpen(true)
          }}
        />
      ) : (
        <div className="space-y-3">
          {tasks.map((task) => (
            <div
              key={task.id}
              className={`p-4 rounded-xl border transition-all bg-[#1e293b] flex flex-col md:flex-row md:items-center justify-between gap-4 ${
                task.is_overdue
                  ? 'border-rose-700/60 bg-rose-950/10'
                  : task.is_escalated
                  ? 'border-amber-700/60 bg-amber-950/10'
                  : 'border-[#334155]'
              }`}
            >
              <div className="space-y-1.5 flex-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-semibold text-white text-base">{task.title}</span>
                  <Badge variant="outline" className="text-xs">
                    {task.task_type}
                  </Badge>
                  {task.is_overdue && (
                    <Badge variant="destructive" className="text-[10px] uppercase font-bold animate-pulse">
                      Overdue
                    </Badge>
                  )}
                  {task.is_escalated && (
                    <Badge variant="warning" className="text-[10px] uppercase font-bold">
                      Escalated ({task.reschedule_count}x)
                    </Badge>
                  )}
                </div>

                <div className="flex items-center gap-4 text-xs text-slate-400 flex-wrap">
                  {task.lead && (
                    <div className="flex items-center gap-1.5 text-blue-400 font-medium">
                      <User className="w-3.5 h-3.5" />
                      {task.lead.first_name} {task.lead.last_name || ''} ({task.lead.phone})
                    </div>
                  )}
                  <div className="flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-slate-500" />
                    Due: {formatDate(task.scheduled_at)}
                  </div>
                  {task.assigned_to && (
                    <div className="flex items-center gap-1.5">
                      <User className="w-3.5 h-3.5 text-violet-400" />
                      Counsellor: {task.assigned_to.full_name}
                    </div>
                  )}
                </div>

                {task.outcome_notes && (
                  <div className="text-xs text-emerald-300 mt-1 p-2 rounded bg-emerald-950/30 border border-emerald-900/50">
                    <span className="font-semibold">Outcome: </span>
                    {task.outcome_notes}
                  </div>
                )}

                {task.escalation_reason && (
                  <div className="text-[11px] text-amber-300 mt-1">
                    <span className="font-semibold">Escalation Note: </span>
                    {task.escalation_reason}
                  </div>
                )}
              </div>

              {/* Action Buttons */}
              {task.status === 'Pending' && (
                <div className="flex items-center gap-2 shrink-0">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setSelectedTask(task)
                      setNewScheduledAt('')
                      setRescheduleReason('')
                      setIsRescheduleModalOpen(true)
                    }}
                    className="border-[#334155] text-slate-300 hover:bg-slate-800 text-xs"
                  >
                    Reschedule
                  </Button>
                  <Button
                    size="sm"
                    onClick={() => {
                      setSelectedTask(task)
                      setOutcomeNotes('')
                      setNewStage('')
                      setIsCompleteModalOpen(true)
                    }}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5 mr-1.5" />
                    Complete
                  </Button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Schedule Follow-up Modal */}
      {isCreateModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[#1e293b] border border-[#334155] rounded-2xl w-full max-w-lg p-6 shadow-2xl relative">
            <button
              onClick={() => setIsCreateModalOpen(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-white mb-1">Schedule Follow-up Task</h2>
            <p className="text-xs text-slate-400 mb-5">
              Set reminders and deadlines for admission enquiries
            </p>

            {errorMessage && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {errorMessage}
              </div>
            )}

            <form onSubmit={handleCreateTask} className="space-y-4 text-sm">
              <div className="space-y-1">
                <Label htmlFor="lead">Select Admission Lead *</Label>
                <select
                  id="lead"
                  value={leadId}
                  onChange={(e) => setLeadId(e.target.value)}
                  required
                  className="w-full h-10 px-3 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">Choose a prospect...</option>
                  {leads.map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.first_name} {l.last_name || ''} ({l.phone}) - {l.course_of_interest || 'General'}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1">
                <Label htmlFor="taskTitle">Task Title *</Label>
                <Input
                  id="taskTitle"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Call parent regarding scholarship eligibility"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label htmlFor="taskType">Task Type</Label>
                  <select
                    id="taskType"
                    value={taskType}
                    onChange={(e) => setTaskType(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    {TASK_TYPES.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="priority">Priority</Label>
                  <select
                    id="priority"
                    value={priority}
                    onChange={(e) => setPriority(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1">
                <Label htmlFor="schedAt">Due Date & Time *</Label>
                <Input
                  id="schedAt"
                  type="datetime-local"
                  value={scheduledAt}
                  onChange={(e) => setScheduledAt(e.target.value)}
                  required
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-[#334155]">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => setIsCreateModalOpen(false)}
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
                  Schedule Task
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Complete Task Modal */}
      {isCompleteModalOpen && selectedTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[#1e293b] border border-[#334155] rounded-2xl w-full max-w-md p-6 shadow-2xl relative">
            <button
              onClick={() => setIsCompleteModalOpen(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-white mb-1">Complete Follow-up Task</h2>
            <p className="text-xs text-slate-400 mb-4">
              Log conversation outcome for <span className="text-white font-medium">{selectedTask.title}</span>
            </p>

            {errorMessage && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {errorMessage}
              </div>
            )}

            <form onSubmit={handleCompleteTask} className="space-y-4 text-sm">
              <div className="space-y-1">
                <Label htmlFor="outcome">Conversation Outcome & Notes *</Label>
                <textarea
                  id="outcome"
                  rows={3}
                  value={outcomeNotes}
                  onChange={(e) => setOutcomeNotes(e.target.value)}
                  placeholder="e.g. Spoke with candidate. Very interested in NEET morning batch. Scheduled physical campus visit for Saturday."
                  required
                  className="w-full p-2.5 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white placeholder:text-slate-500 outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-1">
                <Label htmlFor="advanceStage">Advance Pipeline Stage (Optional)</Label>
                <select
                  id="advanceStage"
                  value={newStage}
                  onChange={(e) => setNewStage(e.target.value)}
                  className="w-full h-10 px-3 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="">Keep current stage</option>
                  <option value="Contacted">Contacted</option>
                  <option value="Interested">Interested</option>
                  <option value="Counselling Scheduled">Counselling Scheduled</option>
                  <option value="Counselling Completed">Counselling Completed</option>
                  <option value="Application Started">Application Started</option>
                  <option value="Application Submitted">Application Submitted</option>
                  <option value="Admission Confirmed">Admission Confirmed</option>
                </select>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-[#334155]">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => setIsCompleteModalOpen(false)}
                  className="text-slate-400 hover:text-white"
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  disabled={submitting}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs"
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : null}
                  Mark Completed
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Reschedule Task Modal */}
      {isRescheduleModalOpen && selectedTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[#1e293b] border border-[#334155] rounded-2xl w-full max-w-md p-6 shadow-2xl relative">
            <button
              onClick={() => setIsRescheduleModalOpen(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-white mb-1">Reschedule Follow-up</h2>
            <p className="text-xs text-slate-400 mb-4">
              Current reschedule count: <span className="font-bold text-amber-400">{selectedTask.reschedule_count}</span>{' '}
              {selectedTask.reschedule_count >= 1 && '(Next reschedule triggers management escalation)'}
            </p>

            {errorMessage && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {errorMessage}
              </div>
            )}

            <form onSubmit={handleRescheduleTask} className="space-y-4 text-sm">
              <div className="space-y-1">
                <Label htmlFor="newSched">New Follow-up Date & Time *</Label>
                <Input
                  id="newSched"
                  type="datetime-local"
                  value={newScheduledAt}
                  onChange={(e) => setNewScheduledAt(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1">
                <Label htmlFor="reschedReason">Reason for Rescheduling *</Label>
                <textarea
                  id="reschedReason"
                  rows={2}
                  value={rescheduleReason}
                  onChange={(e) => setRescheduleReason(e.target.value)}
                  placeholder="e.g. Student busy with school exams, requested call on Sunday."
                  required
                  className="w-full p-2.5 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white placeholder:text-slate-500 outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-[#334155]">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => setIsRescheduleModalOpen(false)}
                  className="text-slate-400 hover:text-white"
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  disabled={submitting}
                  className="bg-amber-600 hover:bg-amber-700 text-white font-medium text-xs"
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : null}
                  Confirm Reschedule
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
