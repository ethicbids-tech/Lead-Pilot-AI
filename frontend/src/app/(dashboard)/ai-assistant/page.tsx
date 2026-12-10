'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Bot,
  Sparkles,
  Send,
  Copy,
  Check,
  CheckCircle2,
  AlertCircle,
  Languages,
  MessageSquare,
  Mail,
  Smartphone,
  Loader2,
  Edit3,
  ShieldCheck,
  Clock,
  User,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { aiApi, leadApi } from '@/lib/api'
import { formatDate } from '@/lib/utils'
import { AIMessage, AIUsage, Lead } from '@/types'

const OBJECTIVES = [
  { id: 'followup', label: 'Initial Enquiry Follow-up', desc: 'Warm greeting, course highlights, schedule a quick call' },
  { id: 'counselling_invite', label: '1-on-1 Counselling Invite', desc: 'Invite student/parent for expert guidance session' },
  { id: 'fee_inquiry', label: 'Fee Structure & Scholarship', desc: 'Share fee options, early-bird scholarship offer' },
  { id: 'demo_class', label: 'Free Demo Class Invitation', desc: 'Invite candidate to attend upcoming weekend demo' },
  { id: 'reengagement', label: 'Inactive Lead Reactivation', desc: 'Re-ignite interest for students who stopped responding' },
]

export default function AIAssistantPage() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [usage, setUsage] = useState<AIUsage | null>(null)
  const [messagesHistory, setMessagesHistory] = useState<AIMessage[]>([])
  const [loading, setLoading] = useState(true)

  // Generator form
  const [selectedLeadId, setSelectedLeadId] = useState('')
  const [language, setLanguage] = useState<'en' | 'ta' | 'bilingual'>('en')
  const [channel, setChannel] = useState<'whatsapp' | 'sms' | 'email'>('whatsapp')
  const [objective, setObjective] = useState('counselling_invite')
  const [customInstruction, setCustomInstruction] = useState('')

  // Active Draft Workspace
  const [activeMessage, setActiveMessage] = useState<AIMessage | null>(null)
  const [editedText, setEditedText] = useState('')
  const [generating, setGenerating] = useState(false)
  const [approving, setApproving] = useState(false)
  const [savingEdit, setSavingEdit] = useState(false)
  const [copied, setCopied] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const initializedRef = useRef(false)

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const [leadsData, usageData, historyData] = await Promise.all([
        leadApi.getLeads({ page_size: 100 }),
        aiApi.getUsage(),
        aiApi.getMessages({ limit: 20 }),
      ])
      setLeads(leadsData.items)
      setUsage(usageData)
      setMessagesHistory(historyData)
      if (historyData.length > 0 && !initializedRef.current) {
        initializedRef.current = true
        setActiveMessage(historyData[0])
        setEditedText(historyData[0].edited_content || historyData[0].generated_content)
      }
    } catch (err) {
      console.error('Failed to load AI data', err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedLeadId) {
      setErrorMessage('Please select an admission lead')
      return
    }

    setGenerating(true)
    setErrorMessage(null)
    try {
      const newMsg = await aiApi.generateMessage({
        lead_id: selectedLeadId,
        objective,
        language,
        channel,
        custom_instruction: customInstruction || undefined,
      })
      setActiveMessage(newMsg)
      setEditedText(newMsg.generated_content)
      fetchData()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'Failed to generate AI message')
    } finally {
      setGenerating(false)
    }
  }

  const handleSaveEdit = async () => {
    if (!activeMessage) return
    setSavingEdit(true)
    try {
      const updated = await aiApi.editMessage(activeMessage.id, editedText)
      setActiveMessage(updated)
    } catch (err) {
      console.error('Failed to save edit', err)
    } finally {
      setSavingEdit(false)
    }
  }

  const handleApprove = async () => {
    if (!activeMessage) return
    setApproving(true)
    try {
      if (editedText !== activeMessage.generated_content && editedText !== activeMessage.edited_content) {
        await aiApi.editMessage(activeMessage.id, editedText)
      }
      const approved = await aiApi.approveMessage(activeMessage.id)
      setActiveMessage(approved)
      fetchData()
    } catch (err) {
      console.error('Failed to approve message', err)
    } finally {
      setApproving(false)
    }
  }

  const handleCopy = () => {
    navigator.clipboard.writeText(editedText)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const selectedLead = leads.find((l) => l.id === selectedLeadId)

  return (
    <div className="space-y-6">
      {/* Top Header & Quota Meter */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-blue-400" />
            AI Follow-up Intelligence
          </h1>
          <p className="text-slate-400 mt-1 text-sm">
            Generate contextual, culturally nuanced counseling messages in English & தமிழ் (Tamil)
          </p>
        </div>

        {/* Quota Tracker Banner */}
        {usage && (
          <div className="p-3 px-4 rounded-xl border border-[#334155] bg-[#1e293b] flex items-center gap-4">
            <div>
              <div className="flex items-center justify-between text-xs text-slate-400 gap-6">
                <span>{usage.plan_tier} Plan Quota</span>
                <span className="font-mono font-semibold text-white">
                  {usage.used_this_month} / {usage.monthly_limit} messages
                </span>
              </div>
              <div className="w-48 h-2 bg-slate-800 rounded-full mt-1.5 overflow-hidden">
                <div
                  className={`h-full transition-all rounded-full ${
                    usage.percent_used > 85 ? 'bg-rose-500' : 'bg-blue-500'
                  }`}
                  style={{ width: `${Math.min(usage.percent_used, 100)}%` }}
                />
              </div>
            </div>
          </div>
        )}
      </div>

      {errorMessage && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Main Grid: Form on Left, Workspace on Right */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Form Settings (5 cols) */}
        <div className="lg:col-span-5 bg-[#1e293b] border border-[#334155] rounded-2xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white uppercase tracking-wider flex items-center gap-2">
            <Bot className="w-4 h-4 text-blue-400" />
            Message Parameters
          </h2>

          <form onSubmit={handleGenerate} className="space-y-4 text-sm">
            {/* Prospect selector */}
            <div className="space-y-1">
              <Label htmlFor="leadSelect">Select Student / Prospect *</Label>
              <select
                id="leadSelect"
                value={selectedLeadId}
                onChange={(e) => setSelectedLeadId(e.target.value)}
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

            {selectedLead && (
              <div className="p-2.5 rounded-lg bg-[#0f172a] border border-[#334155] text-xs text-slate-300 space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-400">Target Course:</span>
                  <span className="font-semibold text-white">{selectedLead.course_of_interest || 'General'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Current Stage:</span>
                  <span className="text-blue-400 font-medium">{selectedLead.status}</span>
                </div>
              </div>
            )}

            {/* Language Selector: English vs Tamil */}
            <div className="space-y-1.5">
              <Label className="flex items-center gap-1.5">
                <Languages className="w-3.5 h-3.5 text-blue-400" />
                Target Language
              </Label>
              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => setLanguage('en')}
                  className={`py-2 px-2.5 rounded-lg text-xs font-semibold border transition-all ${
                    language === 'en'
                      ? 'bg-blue-600 border-blue-500 text-white'
                      : 'border-[#334155] bg-[#0f172a] text-slate-400 hover:text-white'
                  }`}
                >
                  English
                </button>
                <button
                  type="button"
                  onClick={() => setLanguage('ta')}
                  className={`py-2 px-2.5 rounded-lg text-xs font-semibold border transition-all ${
                    language === 'ta'
                      ? 'bg-blue-600 border-blue-500 text-white'
                      : 'border-[#334155] bg-[#0f172a] text-slate-400 hover:text-white'
                  }`}
                >
                  தமிழ்
                </button>
                <button
                  type="button"
                  onClick={() => setLanguage('bilingual')}
                  className={`py-2 px-2.5 rounded-lg text-xs font-semibold border transition-all ${
                    language === 'bilingual'
                      ? 'bg-blue-600 border-blue-500 text-white'
                      : 'border-[#334155] bg-[#0f172a] text-slate-400 hover:text-white'
                  }`}
                >
                  Bilingual
                </button>
              </div>
            </div>

            {/* Channel Selection */}
            <div className="space-y-1.5">
              <Label>Delivery Channel</Label>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { id: 'whatsapp', label: 'WhatsApp', icon: MessageSquare },
                  { id: 'sms', label: 'SMS', icon: Smartphone },
                  { id: 'email', label: 'Email', icon: Mail },
                ].map((c) => {
                  const Icon = c.icon
                  return (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() => setChannel(c.id as any)}
                      className={`py-2 px-2 rounded-lg text-xs font-semibold border flex items-center justify-center gap-1.5 transition-all ${
                        channel === c.id
                          ? 'bg-blue-600 border-blue-500 text-white'
                          : 'border-[#334155] bg-[#0f172a] text-slate-400 hover:text-white'
                      }`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      {c.label}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Counseling Objective */}
            <div className="space-y-1">
              <Label htmlFor="objective">Counseling Objective</Label>
              <select
                id="objective"
                value={objective}
                onChange={(e) => setObjective(e.target.value)}
                className="w-full h-10 px-3 rounded-lg border border-[#334155] bg-[#0f172a] text-xs text-white outline-none focus:ring-1 focus:ring-blue-500"
              >
                {OBJECTIVES.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Special Instructions */}
            <div className="space-y-1">
              <Label htmlFor="instructions">Custom Counselor Direction (Optional)</Label>
              <textarea
                id="instructions"
                rows={2}
                value={customInstruction}
                onChange={(e) => setCustomInstruction(e.target.value)}
                placeholder="e.g. Mention our new air-conditioned chemistry lab and 100% placement rate..."
                className="w-full p-2.5 rounded-lg border border-[#334155] bg-[#0f172a] text-xs text-white placeholder:text-slate-500 outline-none focus:ring-1 focus:ring-blue-500"
              />
            </div>

            <Button
              type="submit"
              disabled={generating || !selectedLeadId}
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-2.5 text-xs rounded-xl"
            >
              {generating ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Generating Contextual Message...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4 mr-2" />
                  Generate Follow-up Message
                </>
              )}
            </Button>
          </form>
        </div>

        {/* Right Column: Live Message Preview & Human Approval Workspace (7 cols) */}
        <div className="lg:col-span-7 bg-[#1e293b] border border-[#334155] rounded-2xl p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-[#334155]">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-white text-sm">Message Workspace</span>
                {activeMessage && (
                  <Badge variant="outline" className="text-xs">
                    {activeMessage.language === 'ta' ? 'தமிழ் (Tamil)' : 'English'} · {activeMessage.channel.toUpperCase()}
                  </Badge>
                )}
              </div>

              {activeMessage && (
                <div>
                  {activeMessage.is_approved ? (
                    <Badge variant="success" className="text-xs flex items-center gap-1">
                      <ShieldCheck className="w-3.5 h-3.5" />
                      Human Approved
                    </Badge>
                  ) : (
                    <Badge variant="warning" className="text-xs flex items-center gap-1">
                      <AlertCircle className="w-3.5 h-3.5" />
                      Pending Approval
                    </Badge>
                  )}
                </div>
              )}
            </div>

            {/* Compliance Banner */}
            <div className="mt-3 p-2.5 rounded-lg bg-blue-950/40 border border-blue-800/40 text-[11px] text-blue-300 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-blue-400 shrink-0" />
              <span>
                <strong>Human-in-the-Loop:</strong> Review and edit the draft below before sending. Official channel opt-out text is automatically embedded.
              </span>
            </div>

            {/* Editable Content Area */}
            <div className="mt-4 space-y-2">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span className="flex items-center gap-1">
                  <Edit3 className="w-3 h-3" />
                  Editable Content:
                </span>
                <span className="font-mono text-[11px]">
                  {editedText.length} characters · {editedText.split(/\s+/).filter(Boolean).length} words
                </span>
              </div>

              <textarea
                rows={10}
                value={editedText}
                onChange={(e) => setEditedText(e.target.value)}
                placeholder="Click 'Generate Follow-up Message' on the left to create an AI-powered draft..."
                className="w-full p-4 rounded-xl border border-[#334155] bg-[#0f172a] text-slate-100 text-sm leading-relaxed placeholder:text-slate-600 outline-none focus:ring-1 focus:ring-blue-500 font-sans"
              />
            </div>
          </div>

          {/* Action Bar */}
          {activeMessage && (
            <div className="pt-4 border-t border-[#334155] flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={handleCopy}
                  className="border-[#334155] text-slate-300 hover:bg-slate-800 text-xs"
                >
                  {copied ? (
                    <>
                      <Check className="w-3.5 h-3.5 mr-1 text-emerald-400" />
                      Copied!
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5 mr-1" />
                      Copy Text
                    </>
                  )}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={handleSaveEdit}
                  disabled={savingEdit}
                  className="text-slate-400 hover:text-white text-xs"
                >
                  {savingEdit ? 'Saving...' : 'Save Changes'}
                </Button>
              </div>

              <div className="flex items-center gap-2">
                {!activeMessage.is_approved ? (
                  <Button
                    size="sm"
                    onClick={handleApprove}
                    disabled={approving}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs"
                  >
                    {approving ? (
                      <Loader2 className="w-3.5 h-3.5 mr-1 animate-spin" />
                    ) : (
                      <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                    )}
                    Approve Message
                  </Button>
                ) : (
                  <span className="text-xs text-emerald-400 font-medium flex items-center gap-1">
                    <CheckCircle2 className="w-4 h-4" />
                    Approved for Outbound
                  </span>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Message History Section */}
      <div className="rounded-2xl border border-[#334155] bg-[#1e293b] p-5 space-y-4">
        <h2 className="text-sm font-semibold text-white uppercase tracking-wider flex items-center gap-2">
          <Clock className="w-4 h-4 text-blue-400" />
          Recent Generated Messages
        </h2>

        {messagesHistory.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-500 italic">
            No messages generated yet. Use the workspace above to draft your first message.
          </div>
        ) : (
          <div className="divide-y divide-[#334155]">
            {messagesHistory.map((msg) => (
              <div
                key={msg.id}
                onClick={() => {
                  setActiveMessage(msg)
                  setEditedText(msg.edited_content || msg.generated_content)
                }}
                className="py-3 flex flex-col md:flex-row md:items-center justify-between gap-3 cursor-pointer hover:bg-[#334155]/20 p-2 rounded-lg transition-colors"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-white text-xs">
                      {msg.lead ? `${msg.lead.first_name} ${msg.lead.last_name || ''}` : 'Student Lead'}
                    </span>
                    <Badge variant="outline" className="text-[10px]">
                      {msg.language === 'ta' ? 'தமிழ்' : 'English'}
                    </Badge>
                    <Badge variant="outline" className="text-[10px]">
                      {msg.channel}
                    </Badge>
                    {msg.is_approved ? (
                      <Badge variant="success" className="text-[10px]">
                        Approved
                      </Badge>
                    ) : (
                      <Badge variant="warning" className="text-[10px]">
                        Draft
                      </Badge>
                    )}
                  </div>
                  <p className="text-xs text-slate-400 line-clamp-1 max-w-xl">
                    {msg.edited_content || msg.generated_content}
                  </p>
                </div>

                <div className="text-xs text-slate-500 shrink-0">
                  {formatDate(msg.created_at)}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
