'use client'

import { useCallback, useEffect, useRef, useState, useTransition } from 'react'
import Link from 'next/link'
import {
  Users,
  Plus,
  Upload,
  Search,
  Filter,
  AlertTriangle,
  CheckCircle2,
  Phone,
  Mail,
  Loader2,
  ChevronLeft,
  ChevronRight,
  MoreVertical,
  X,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { EmptyState } from '@/components/ui/empty-state'
import { leadApi } from '@/lib/api'
import { formatDate } from '@/lib/utils'
import { Lead, PipelineStage, Priority, DuplicateCheckResponse, CSVImportResult } from '@/types'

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

const PRIORITY_VARIANTS: Record<Priority, 'destructive' | 'warning' | 'secondary'> = {
  Hot: 'destructive',
  Warm: 'warning',
  Cold: 'secondary',
}

export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [loading, setLoading] = useState(true)

  // Filters
  const [search, setSearch] = useState('')
  const [selectedStatus, setSelectedStatus] = useState<string>('')
  const [selectedPriority, setSelectedPriority] = useState<string>('')

  // Modals
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [isImportModalOpen, setIsImportModalOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  // New Lead Form State
  const [formFirstName, setFormFirstName] = useState('')
  const [formLastName, setFormLastName] = useState('')
  const [formPhone, setFormPhone] = useState('')
  const [formEmail, setFormEmail] = useState('')
  const [formCourse, setFormCourse] = useState('')
  const [formSource, setFormSource] = useState('Website')
  const [formPriority, setFormPriority] = useState<Priority>('Warm')
  const [formNotes, setFormNotes] = useState('')

  // Duplicate warning state
  const [dupWarning, setDupWarning] = useState<DuplicateCheckResponse | null>(null)
  const [checkingDup, setCheckingDup] = useState(false)

  // CSV Import State
  const [csvFile, setCsvFile] = useState<File | null>(null)
  const [importResult, setImportResult] = useState<CSVImportResult | null>(null)
  const [importing, setImporting] = useState(false)

  const searchRef = useRef(search)
  searchRef.current = search

  const fetchLeads = useCallback(async () => {
    setLoading(true)
    try {
      const data = await leadApi.getLeads({
        search: searchRef.current || undefined,
        status: selectedStatus || undefined,
        priority: selectedPriority || undefined,
        page,
        page_size: 15,
      })
      setLeads(data.items)
      setTotal(data.total)
      setTotalPages(data.total_pages)
    } catch (err) {
      console.error('Failed to fetch leads', err)
    } finally {
      setLoading(false)
    }
  }, [page, selectedStatus, selectedPriority])

  useEffect(() => {
    fetchLeads()
  }, [fetchLeads])

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
    fetchLeads()
  }

  // Pre-check phone duplicates when entering phone
  const handlePhoneBlur = async () => {
    if (formPhone.trim().length >= 7) {
      setCheckingDup(true)
      try {
        const check = await leadApi.checkDuplicates(formPhone, formEmail || undefined)
        setDupWarning(check.has_duplicate ? check : null)
      } catch {
        setDupWarning(null)
      } finally {
        setCheckingDup(false)
      }
    } else {
      setDupWarning(null)
    }
  }

  const handleCreateLead = async (allowDuplicate = false) => {
    setSubmitting(true)
    setErrorMessage(null)
    try {
      await leadApi.createLead(
        {
          first_name: formFirstName,
          last_name: formLastName || undefined,
          phone: formPhone,
          email: formEmail || undefined,
          course_of_interest: formCourse || undefined,
          source: formSource,
          priority: formPriority,
          notes: formNotes || undefined,
        },
        allowDuplicate
      )
      setIsAddModalOpen(false)
      resetForm()
      fetchLeads()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'Failed to create lead')
    } finally {
      setSubmitting(false)
    }
  }

  const resetForm = () => {
    setFormFirstName('')
    setFormLastName('')
    setFormPhone('')
    setFormEmail('')
    setFormCourse('')
    setFormSource('Website')
    setFormPriority('Warm')
    setFormNotes('')
    setDupWarning(null)
    setErrorMessage(null)
  }

  const handleCsvImport = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!csvFile) return
    setImporting(true)
    setErrorMessage(null)
    try {
      const res = await leadApi.importCsv(csvFile)
      setImportResult(res)
      fetchLeads()
    } catch (err: any) {
      const detail = err.response?.data?.detail
      setErrorMessage(typeof detail === 'string' ? detail : 'CSV Import failed')
    } finally {
      setImporting(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Leads Management</h1>
          <p className="text-slate-400 mt-1 text-sm">
            Total {total} enquiries tracked across your admission pipeline
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            onClick={() => {
              setImportResult(null)
              setCsvFile(null)
              setIsImportModalOpen(true)
            }}
            className="border-[#334155] text-slate-200 hover:bg-[#1e293b]"
          >
            <Upload className="w-4 h-4 mr-2" />
            Import CSV
          </Button>
          <Button
            onClick={() => {
              resetForm()
              setIsAddModalOpen(true)
            }}
            className="bg-blue-600 hover:bg-blue-700 text-white font-medium"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add Lead
          </Button>
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="p-4 rounded-xl border border-[#334155] bg-[#1e293b] flex flex-col md:flex-row gap-4 items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="flex-1 flex items-center gap-2 w-full">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-3 text-slate-500" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by student name, phone or email..."
              className="pl-9 bg-[#0f172a] border-[#334155] text-sm"
            />
          </div>
          <Button type="submit" variant="secondary" className="bg-[#334155] text-white hover:bg-slate-600">
            Search
          </Button>
        </form>

        <div className="flex items-center gap-3 w-full md:w-auto">
          {/* Status Filter */}
          <select
            value={selectedStatus}
            onChange={(e) => {
              setSelectedStatus(e.target.value)
              setPage(1)
            }}
            className="bg-[#0f172a] border border-[#334155] text-slate-300 text-sm rounded-lg px-3 py-2 outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">All Pipeline Stages</option>
            {PIPELINE_STAGES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          {/* Priority Filter */}
          <select
            value={selectedPriority}
            onChange={(e) => {
              setSelectedPriority(e.target.value)
              setPage(1)
            }}
            className="bg-[#0f172a] border border-[#334155] text-slate-300 text-sm rounded-lg px-3 py-2 outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">All Priorities</option>
            <option value="Hot">🔥 Hot</option>
            <option value="Warm">⚡ Warm</option>
            <option value="Cold">❄️ Cold</option>
          </select>

          {(search || selectedStatus || selectedPriority) && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setSearch('')
                setSelectedStatus('')
                setSelectedPriority('')
                setPage(1)
                fetchLeads()
              }}
              className="text-slate-400 hover:text-white"
            >
              Clear
            </Button>
          )}
        </div>
      </div>

      {/* Leads Table */}
      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 bg-[#1e293b]/60 rounded-xl border border-[#334155]">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin mb-3" />
          <p className="text-sm text-slate-400">Loading admission enquiries...</p>
        </div>
      ) : leads.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No leads found"
          description={
            search || selectedStatus || selectedPriority
              ? 'No enquiries match your current search or filters. Try resetting the criteria.'
              : 'Start building your admission pipeline by adding your first lead or importing a batch from CSV.'
          }
          actionLabel="Add Lead"
          onAction={() => {
            resetForm()
            setIsAddModalOpen(true)
          }}
        />
      ) : (
        <div className="rounded-xl border border-[#334155] bg-[#1e293b] overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-[#334155] bg-[#0f172a]/60 text-slate-400 text-xs font-semibold uppercase tracking-wider">
                  <th className="py-3.5 px-4">Student Name & Course</th>
                  <th className="py-3.5 px-4">Contact Details</th>
                  <th className="py-3.5 px-4">Pipeline Stage</th>
                  <th className="py-3.5 px-4">Priority & Score</th>
                  <th className="py-3.5 px-4">Assigned Counsellor</th>
                  <th className="py-3.5 px-4">Created Date</th>
                  <th className="py-3.5 px-4 text-right">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#334155]">
                {leads.map((lead) => (
                  <tr key={lead.id} className="hover:bg-[#334155]/30 transition-colors">
                    <td className="py-3.5 px-4">
                      <Link
                        href={`/leads/${lead.id}`}
                        className="font-semibold text-white hover:text-blue-400 transition-colors"
                      >
                        {lead.first_name} {lead.last_name || ''}
                      </Link>
                      <div className="text-xs text-blue-400 mt-0.5">
                        {lead.course_of_interest || 'General Admission'}
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center text-slate-300 gap-1.5 font-mono text-xs">
                        <Phone className="w-3.5 h-3.5 text-slate-400" />
                        {lead.phone}
                      </div>
                      {lead.email && (
                        <div className="flex items-center text-slate-400 gap-1.5 text-xs mt-0.5">
                          <Mail className="w-3.5 h-3.5 text-slate-500" />
                          {lead.email}
                        </div>
                      )}
                    </td>
                    <td className="py-3.5 px-4">
                      <Badge variant="outline" className="border-blue-500/40 text-blue-300 bg-blue-500/10">
                        {lead.status}
                      </Badge>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2">
                        <Badge variant={PRIORITY_VARIANTS[lead.priority]}>
                          {lead.priority}
                        </Badge>
                        <span className="text-xs text-slate-400 font-mono">
                          {lead.score}/100
                        </span>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-slate-300">
                      {lead.assigned_to ? (
                        <div className="flex items-center gap-2">
                          <div className="w-6 h-6 rounded-full bg-violet-600/30 text-violet-300 flex items-center justify-center text-xs font-semibold">
                            {lead.assigned_to.full_name[0]}
                          </div>
                          <span>{lead.assigned_to.full_name}</span>
                        </div>
                      ) : (
                        <span className="text-slate-500 italic text-xs">Unassigned</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-slate-400 text-xs">
                      {formatDate(lead.created_at)}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <span className="text-xs bg-slate-800 text-slate-400 px-2 py-1 rounded border border-slate-700">
                        {lead.source}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between p-4 border-t border-[#334155] bg-[#0f172a]/40 text-xs text-slate-400">
            <div>
              Showing {leads.length} of {total} leads (Page {page} of {totalPages})
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => Math.max(p - 1, 1))}
                disabled={page <= 1}
                className="border-[#334155] text-slate-300 disabled:opacity-40"
              >
                <ChevronLeft className="w-4 h-4 mr-1" />
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage((p) => Math.min(p + 1, totalPages))}
                disabled={page >= totalPages}
                className="border-[#334155] text-slate-300 disabled:opacity-40"
              >
                Next
                <ChevronRight className="w-4 h-4 ml-1" />
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Add Lead Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[#1e293b] border border-[#334155] rounded-2xl w-full max-w-lg p-6 shadow-2xl relative">
            <button
              onClick={() => setIsAddModalOpen(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-white mb-1">Create Admission Lead</h2>
            <p className="text-xs text-slate-400 mb-5">
              Add a single prospect with duplicate detection and explainable priority scoring.
            </p>

            {errorMessage && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {errorMessage}
              </div>
            )}

            {/* Live Duplicate Warning */}
            {dupWarning && (
              <div className="mb-4 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0 text-amber-400 mt-0.5" />
                <div className="flex-1">
                  <span className="font-semibold">Duplicate Alert: </span>
                  Matching {dupWarning.duplicate_by.join(' & ')} found for{' '}
                  <span className="underline font-medium">{dupWarning.matched_lead_name}</span> (Stage:{' '}
                  {dupWarning.matched_lead_status}).
                </div>
              </div>
            )}

            <div className="space-y-4 text-sm">
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label htmlFor="fname">First Name *</Label>
                  <Input
                    id="fname"
                    value={formFirstName}
                    onChange={(e) => setFormFirstName(e.target.value)}
                    placeholder="e.g. Ramesh"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="lname">Last Name</Label>
                  <Input
                    id="lname"
                    value={formLastName}
                    onChange={(e) => setFormLastName(e.target.value)}
                    placeholder="e.g. Kumar"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="phone">Phone Number *</Label>
                    {checkingDup && <span className="text-[10px] text-blue-400">Checking...</span>}
                  </div>
                  <Input
                    id="phone"
                    value={formPhone}
                    onChange={(e) => setFormPhone(e.target.value)}
                    onBlur={handlePhoneBlur}
                    placeholder="e.g. 9840123456"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="email">Email Address</Label>
                  <Input
                    id="email"
                    type="email"
                    value={formEmail}
                    onChange={(e) => setFormEmail(e.target.value)}
                    onBlur={handlePhoneBlur}
                    placeholder="ramesh@gmail.com"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <Label htmlFor="course">Course of Interest</Label>
                  <Input
                    id="course"
                    value={formCourse}
                    onChange={(e) => setFormCourse(e.target.value)}
                    placeholder="e.g. NEET 2026 Batch"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="source">Lead Source</Label>
                  <select
                    id="source"
                    value={formSource}
                    onChange={(e) => setFormSource(e.target.value)}
                    className="w-full h-10 px-3 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white outline-none focus:ring-1 focus:ring-blue-500"
                  >
                    <option value="Website">Website Form</option>
                    <option value="Walk-in">Walk-in Inquiry</option>
                    <option value="Referral">Student Referral</option>
                    <option value="Social Media">Social Media Campaign</option>
                    <option value="Google Ads">Google Search Ads</option>
                    <option value="Education Fair">Education Fair / Seminar</option>
                    <option value="Direct Call">Direct Inbound Call</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1">
                <Label htmlFor="priority">Initial Priority</Label>
                <div className="flex items-center gap-3">
                  {(['Hot', 'Warm', 'Cold'] as Priority[]).map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => setFormPriority(p)}
                      className={`flex-1 py-2 px-3 rounded-lg text-xs font-semibold border transition-all ${
                        formPriority === p
                          ? 'bg-blue-600 border-blue-500 text-white'
                          : 'border-[#334155] bg-[#0f172a] text-slate-400 hover:text-white'
                      }`}
                    >
                      {p === 'Hot' ? '🔥 Hot' : p === 'Warm' ? '⚡ Warm' : '❄️ Cold'}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1">
                <Label htmlFor="notes">Counsellor Notes</Label>
                <textarea
                  id="notes"
                  rows={2}
                  value={formNotes}
                  onChange={(e) => setFormNotes(e.target.value)}
                  placeholder="Parent inquired about hostel facilities and scholarship options..."
                  className="w-full p-2.5 rounded-lg border border-[#334155] bg-[#0f172a] text-sm text-white placeholder:text-slate-500 outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-[#334155]">
              <Button
                variant="ghost"
                onClick={() => setIsAddModalOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                Cancel
              </Button>
              {dupWarning ? (
                <Button
                  onClick={() => handleCreateLead(true)}
                  disabled={submitting}
                  className="bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium"
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : null}
                  Create Anyway (Duplicate Override)
                </Button>
              ) : (
                <Button
                  onClick={() => handleCreateLead(false)}
                  disabled={submitting || !formFirstName.trim() || !formPhone.trim()}
                  className="bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs"
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : null}
                  Save Lead
                </Button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* CSV Import Modal */}
      {isImportModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[#1e293b] border border-[#334155] rounded-2xl w-full max-w-lg p-6 shadow-2xl relative">
            <button
              onClick={() => setIsImportModalOpen(false)}
              className="absolute right-4 top-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-white mb-1">Import Leads from CSV</h2>
            <p className="text-xs text-slate-400 mb-5">
              Upload your spreadsheet with headers: <code className="text-blue-300">name, phone, email, course</code>
            </p>

            {errorMessage && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {errorMessage}
              </div>
            )}

            {importResult ? (
              <div className="space-y-4">
                <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300">
                  <div className="flex items-center gap-2 font-semibold text-sm mb-2">
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    CSV Import Complete
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center text-xs">
                    <div className="p-2 rounded bg-black/30">
                      <div className="text-base font-bold text-white">{importResult.imported_count}</div>
                      <div className="text-emerald-400">Imported</div>
                    </div>
                    <div className="p-2 rounded bg-black/30">
                      <div className="text-base font-bold text-white">{importResult.skipped_duplicates_count}</div>
                      <div className="text-amber-400">Skipped (Dup)</div>
                    </div>
                    <div className="p-2 rounded bg-black/30">
                      <div className="text-base font-bold text-white">{importResult.failed_count}</div>
                      <div className="text-rose-400">Failed</div>
                    </div>
                  </div>
                </div>

                <div className="flex justify-end">
                  <Button
                    onClick={() => {
                      setIsImportModalOpen(false)
                      setImportResult(null)
                    }}
                    className="bg-blue-600 hover:bg-blue-700 text-white"
                  >
                    Done & Refresh
                  </Button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleCsvImport} className="space-y-4">
                <div className="border-2 border-dashed border-[#334155] rounded-xl p-8 text-center hover:border-blue-500/60 transition-colors">
                  <Upload className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                  <p className="text-sm font-medium text-slate-300 mb-1">
                    {csvFile ? csvFile.name : 'Choose a CSV file to upload'}
                  </p>
                  <p className="text-xs text-slate-500 mb-4">UTF-8 .csv files up to 5MB</p>
                  <input
                    type="file"
                    accept=".csv"
                    id="csvUpload"
                    className="hidden"
                    onChange={(e) => {
                      if (e.target.files && e.target.files[0]) {
                        setCsvFile(e.target.files[0])
                      }
                    }}
                  />
                  <label
                    htmlFor="csvUpload"
                    className="cursor-pointer inline-flex items-center justify-center rounded-lg border border-[#334155] bg-[#0f172a] px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    Select File
                  </label>
                </div>

                <div className="p-3 rounded-lg bg-blue-500/10 border border-blue-500/20 text-xs text-blue-300">
                  Duplicates by phone or email within your institution will be automatically detected and safely skipped.
                </div>

                <div className="flex items-center justify-end gap-3 pt-2">
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => setIsImportModalOpen(false)}
                    className="text-slate-400 hover:text-white"
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    disabled={!csvFile || importing}
                    className="bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium"
                  >
                    {importing ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : null}
                    Start Import
                  </Button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
