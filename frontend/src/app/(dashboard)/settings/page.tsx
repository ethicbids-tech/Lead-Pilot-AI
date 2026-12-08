'use client'

import { useEffect, useState } from 'react'
import {
  Bell,
  Building2,
  Check,
  CreditCard,
  Download,
  KeyRound,
  LogOut,
  Save,
  ShieldAlert,
  User,
} from 'lucide-react'
import { authApi, notificationsApi, orgApi, userApi } from '@/lib/api'
import { Organisation, OrganisationUsage, User as UserType } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

const PLANS: Array<{
  id: 'starter' | 'growth' | 'business'
  name: string
  price: string
  features: string[]
}> = [
  {
    id: 'starter',
    name: 'Starter Tier',
    price: '₹999',
    features: ['Up to 500 Active Leads', '3 Counsellor Seats', '100 AI Generations / mo'],
  },
  {
    id: 'growth',
    name: 'Growth Tier',
    price: '₹1,999',
    features: ['Up to 2,000 Active Leads', '10 Counsellor Seats', '500 AI Generations / mo', 'Bilingual EN + TA AI'],
  },
  {
    id: 'business',
    name: 'Business Tier',
    price: '₹3,999',
    features: ['Up to 10,000 Active Leads', '50 Counsellor Seats', '2,000 AI Generations / mo'],
  },
]

function UsageMeter({ label, used, limit }: { label: string; used: number; limit: number }) {
  const pct = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 0
  return (
    <div className="p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="text-slate-400">{label}</span>
        <span className="font-mono text-white">
          {used} / {limit}
        </span>
      </div>
      <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
        <div
          className={`h-full rounded-full ${pct >= 90 ? 'bg-rose-500' : 'bg-blue-500'}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}

export default function SettingsPage() {
  const [currentUser, setCurrentUser] = useState<UserType | null>(null)
  const [currentOrg, setCurrentOrg] = useState<Organisation | null>(null)
  const [usage, setUsage] = useState<OrganisationUsage | null>(null)
  const [loading, setLoading] = useState(true)

  // Org settings state
  const [orgName, setOrgName] = useState('')
  const [tagline, setTagline] = useState('')
  const [primaryLang, setPrimaryLang] = useState('bilingual')
  const [coursesInput, setCoursesInput] = useState('')
  const [slaHours, setSlaHours] = useState(24)
  const [retentionDays, setRetentionDays] = useState(365)
  const [savingOrg, setSavingOrg] = useState(false)
  const [savedOrg, setSavedOrg] = useState(false)

  // User profile & password state
  const [fullName, setFullName] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [savedProfile, setSavedProfile] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [changingPw, setChangingPw] = useState(false)

  // Notification preferences
  const [notifPrefs, setNotifPrefs] = useState<Record<string, boolean>>({
    followup_reminder: true,
    overdue_task: true,
    escalation: true,
    invitation: true,
  })

  // Feedback
  const [feedback, setFeedback] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadData = async () => {
    try {
      const [user, orgs, prefs] = await Promise.all([
        authApi.getMe().catch(() => null),
        orgApi.getMyOrgs().catch(() => []),
        notificationsApi.getPreferences().catch(() => null),
      ])
      if (user) {
        setCurrentUser(user)
        setFullName(user.full_name)
      }
      if (prefs) setNotifPrefs(prefs)
      if (orgs.length > 0) {
        const org = orgs[0]
        setCurrentOrg(org)
        setOrgName(org.name)
        const s = org.settings || {}
        setTagline(s.branding_tagline || '')
        setPrimaryLang(s.primary_language || 'bilingual')
        setCoursesInput(Array.isArray(s.courses) ? s.courses.join(', ') : '')
        setSlaHours(Number(s.counsellor_sla_hours || 24))
        setRetentionDays(Number(s.retention_days || 365))
        const u = await orgApi.getUsage(org.id).catch(() => null)
        if (u) setUsage(u)
      }
    } catch (err) {
      console.error('Failed to load settings data', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleSaveOrg = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!currentOrg) return
    setSavingOrg(true)
    setError(null)
    setFeedback(null)
    try {
      const courses = coursesInput
        .split(',')
        .map((c) => c.trim())
        .filter(Boolean)
      const updated = await orgApi.updateOrg(currentOrg.id, {
        name: orgName,
        settings: {
          branding_tagline: tagline,
          primary_language: primaryLang,
          courses,
          counsellor_sla_hours: Number(slaHours) || 24,
          retention_days: Number(retentionDays) || 365,
        },
      })
      setCurrentOrg(updated)
      setSavedOrg(true)
      setFeedback('Organisation settings saved.')
      setTimeout(() => setSavedOrg(false), 3000)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to save organisation settings')
    } finally {
      setSavingOrg(false)
    }
  }

  const handlePlanSwitch = async (planId: 'starter' | 'growth' | 'business') => {
    if (!currentOrg || usage?.plan === planId) return
    setError(null)
    setFeedback(null)
    try {
      const updatedUsage = await orgApi.updatePlan(currentOrg.id, planId)
      setUsage(updatedUsage)
      setCurrentOrg({ ...currentOrg, plan: planId })
      setFeedback(`Subscription tier updated to ${planId.toUpperCase()}.`)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update subscription tier')
    }
  }

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSavingProfile(true)
    setError(null)
    setFeedback(null)
    try {
      const updated = await userApi.updateMe(fullName)
      setCurrentUser(updated)
      setSavedProfile(true)
      setFeedback('Profile updated successfully.')
      setTimeout(() => setSavedProfile(false), 3000)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update profile')
    } finally {
      setSavingProfile(false)
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setChangingPw(true)
    setError(null)
    setFeedback(null)
    try {
      await userApi.changePassword(currentPassword, newPassword)
      setCurrentPassword('')
      setNewPassword('')
      setFeedback('Password updated successfully.')
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to change password')
    } finally {
      setChangingPw(false)
    }
  }

  const handleTogglePref = async (key: string) => {
    const next = { ...notifPrefs, [key]: !notifPrefs[key] }
    setNotifPrefs(next)
    try {
      await notificationsApi.updatePreferences({ [key]: next[key] })
    } catch {
      // revert silently on failure
    }
  }

  const handleExport = async (format: 'csv' | 'json') => {
    if (!currentOrg) return
    setError(null)
    try {
      const blob = await orgApi.exportData(currentOrg.id, format)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `leadpilot-export-${currentOrg.slug}.${format}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to export organisation data')
    }
  }

  const handleDeactivate = async () => {
    if (!window.confirm('Deactivate your account? You will no longer be able to sign in.')) return
    setError(null)
    try {
      await userApi.deactivateMe()
      await authApi.logout()
      window.location.href = '/login'
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Cannot deactivate account')
    }
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">
          Institutional Settings &amp; Preferences
        </h1>
        <p className="text-slate-400 mt-1">
          Manage institution branding, courses, subscription quotas, compliance exports, and account security.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-950/50 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}
      {feedback && (
        <div className="p-3 rounded-lg bg-emerald-950/50 border border-emerald-500/40 text-emerald-200 text-sm">
          {feedback}
        </div>
      )}

      {/* Organisation Details & Institutional Settings */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center gap-2">
            <Building2 className="w-5 h-5 text-blue-400" />
            Organisation Profile &amp; Institutional Configuration
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSaveOrg} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Institution Name
                </label>
                <input
                  type="text"
                  required
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Tenant Slug
                </label>
                <input
                  type="text"
                  disabled
                  value={currentOrg?.slug || (loading ? 'loading...' : '—')}
                  className="w-full px-3 py-2 bg-slate-800/50 border border-slate-700 rounded-lg text-slate-400 text-sm font-mono cursor-not-allowed"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Branding Tagline
                </label>
                <input
                  type="text"
                  placeholder="Shaping Future Engineers & Leaders"
                  value={tagline}
                  onChange={(e) => setTagline(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Default AI Outreach Language
                </label>
                <select
                  value={primaryLang}
                  onChange={(e) => setPrimaryLang(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="en">English</option>
                  <option value="ta">Tamil</option>
                  <option value="bilingual">Bilingual (English + Tamil)</option>
                </select>
              </div>

              <div className="space-y-1.5 sm:col-span-2">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Courses &amp; Programmes (comma-separated)
                </label>
                <input
                  type="text"
                  placeholder="B.Tech CSE, B.Tech AI & DS, MBA, BCA"
                  value={coursesInput}
                  onChange={(e) => setCoursesInput(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  First-Contact SLA (hours)
                </label>
                <input
                  type="number"
                  min={1}
                  max={168}
                  value={slaHours}
                  onChange={(e) => setSlaHours(Number(e.target.value))}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Data Retention Policy (days)
                </label>
                <input
                  type="number"
                  min={30}
                  max={3650}
                  value={retentionDays}
                  onChange={(e) => setRetentionDays(Number(e.target.value))}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            <div className="flex items-center justify-between pt-2">
              <span className="text-xs text-slate-500">
                Institutional ID:{' '}
                <strong className="font-mono text-slate-400">{currentOrg?.id || '—'}</strong>
              </span>

              <Button
                type="submit"
                size="sm"
                disabled={savingOrg}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                {savedOrg ? (
                  <>
                    <Check className="w-4 h-4 mr-1.5 text-emerald-400" /> Saved!
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4 mr-1.5" /> {savingOrg ? 'Saving...' : 'Save Changes'}
                  </>
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Commercial Subscription & Live Usage */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center justify-between">
            <span className="flex items-center gap-2">
              <CreditCard className="w-5 h-5 text-violet-400" />
              Subscription &amp; Live Usage Quotas
            </span>
            <Badge variant="blue" className="uppercase font-mono">
              {usage?.plan || currentOrg?.plan || 'starter'} Plan
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-5">
          {usage && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <UsageMeter label="Active Leads" used={usage.leads_used} limit={usage.leads_limit} />
              <UsageMeter label="Team Seats" used={usage.seats_used} limit={usage.seats_limit} />
              <UsageMeter
                label="AI Generations (Month)"
                used={usage.ai_used_this_month}
                limit={usage.ai_limit}
              />
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {PLANS.map((p) => {
              const isCurrent = (usage?.plan || currentOrg?.plan) === p.id
              return (
                <div
                  key={p.id}
                  className={`p-4 rounded-xl border flex flex-col justify-between transition-all ${
                    isCurrent
                      ? 'bg-violet-950/40 border-violet-500 shadow-lg shadow-violet-900/20'
                      : 'bg-slate-800/40 border-slate-700/60'
                  }`}
                >
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-violet-300">
                      {p.name}
                    </div>
                    <div className="text-2xl font-bold text-white mt-1">
                      {p.price}
                      <span className="text-xs text-slate-400 font-normal"> / month</span>
                    </div>
                    <ul className="text-xs text-slate-300 mt-3 space-y-1.5">
                      {p.features.map((f) => (
                        <li key={f}>• {f}</li>
                      ))}
                    </ul>
                  </div>

                  <Button
                    size="sm"
                    variant={isCurrent ? 'outline' : 'default'}
                    disabled={isCurrent}
                    onClick={() => handlePlanSwitch(p.id)}
                    className="mt-4 w-full text-xs"
                  >
                    {isCurrent ? 'Current Plan' : `Switch to ${p.name.split(' ')[0]}`}
                  </Button>
                </div>
              )
            })}
          </div>
          <p className="text-[11px] text-slate-500">
            Commercial billing is configured offline by Ethicbids Technologies. Downgrades are blocked if active usage exceeds target tier limits.
          </p>
        </CardContent>
      </Card>

      {/* Notification Preferences */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center gap-2">
            <Bell className="w-5 h-5 text-amber-400" />
            In-App Notification Preferences
          </CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          {[
            { key: 'followup_reminder', label: 'Upcoming Follow-up Reminders (24h)' },
            { key: 'overdue_task', label: 'Overdue Task Alerts' },
            { key: 'escalation', label: 'SLA Escalation Alerts' },
            { key: 'invitation', label: 'Team Invitation Updates' },
          ].map((item) => (
            <label
              key={item.key}
              className="flex items-center justify-between p-3 rounded-lg bg-slate-800/40 border border-slate-700/60 cursor-pointer"
            >
              <span className="text-xs text-slate-200">{item.label}</span>
              <input
                type="checkbox"
                checked={Boolean(notifPrefs[item.key])}
                onChange={() => handleTogglePref(item.key)}
                className="w-4 h-4 accent-blue-600"
              />
            </label>
          ))}
        </CardContent>
      </Card>

      {/* Compliance & Data Export */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center gap-2">
            <Download className="w-5 h-5 text-cyan-400" />
            Compliance &amp; Data Export
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <p className="text-xs text-slate-400">
            Export tenant-scoped student enquiries, opt-out flags, and audit records (CSV formula-sanitized).
          </p>
          <div className="flex items-center gap-2 shrink-0">
            <Button
              size="sm"
              variant="outline"
              onClick={() => handleExport('csv')}
              className="border-slate-700 text-slate-200 hover:bg-slate-800"
            >
              Export CSV
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => handleExport('json')}
              className="border-slate-700 text-slate-200 hover:bg-slate-800"
            >
              Export JSON
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Personal Account & Security */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center gap-2">
            <User className="w-5 h-5 text-emerald-400" />
            Personal Account &amp; Credentials
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          <form onSubmit={handleSaveProfile} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                  Email Address
                </label>
                <input
                  type="email"
                  disabled
                  value={currentUser?.email || '—'}
                  className="w-full px-3 py-2 bg-slate-800/50 border border-slate-700 rounded-lg text-slate-300 text-sm font-mono cursor-not-allowed"
                />
              </div>
            </div>
            <div className="flex justify-end">
              <Button
                type="submit"
                size="sm"
                disabled={savingProfile}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                {savedProfile ? 'Profile Saved!' : savingProfile ? 'Saving...' : 'Update Profile'}
              </Button>
            </div>
          </form>

          <form onSubmit={handleChangePassword} className="space-y-3 pt-4 border-t border-slate-800">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
              <KeyRound className="w-3.5 h-3.5" /> Change Password
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input
                type="password"
                required
                placeholder="Current password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <input
                type="password"
                required
                minLength={8}
                placeholder="New password (min 8 chars)"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="flex justify-end">
              <Button
                type="submit"
                size="sm"
                variant="outline"
                disabled={changingPw}
                className="border-slate-700 text-slate-200 hover:bg-slate-800"
              >
                {changingPw ? 'Updating...' : 'Update Password'}
              </Button>
            </div>
          </form>

          <div className="flex flex-wrap justify-between items-center gap-3 pt-3 border-t border-slate-800">
            <Button
              variant="outline"
              size="sm"
              onClick={handleDeactivate}
              className="border-rose-900/60 text-rose-400 hover:bg-rose-950/60 text-xs"
            >
              <ShieldAlert className="w-3.5 h-3.5 mr-1.5" /> Deactivate Account
            </Button>

            <Button
              variant="outline"
              size="sm"
              onClick={() => authApi.logout().then(() => (window.location.href = '/login'))}
              className="border-rose-900/60 text-rose-300 hover:bg-rose-950/60"
            >
              <LogOut className="w-4 h-4 mr-1.5" /> Log Out
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
