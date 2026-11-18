'use client'

import { useEffect, useState } from 'react'
import {
  Building2,
  Check,
  CreditCard,
  LogOut,
  Save,
  Shield,
  Sparkles,
  User,
  Zap,
} from 'lucide-react'
import { authApi, orgApi } from '@/lib/api'
import { Organisation, User as UserType } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function SettingsPage() {
  const [currentUser, setCurrentUser] = useState<UserType | null>(null)
  const [currentOrg, setCurrentOrg] = useState<Organisation | null>(null)
  const [loading, setLoading] = useState(true)
  const [orgName, setOrgName] = useState('')
  const [savedSuccess, setSavedSuccess] = useState(false)

  const loadData = async () => {
    try {
      const [user, orgs] = await Promise.all([
        authApi.getMe().catch(() => null),
        orgApi.getMyOrgs().catch(() => []),
      ])
      if (user) setCurrentUser(user)
      if (orgs.length > 0) {
        setCurrentOrg(orgs[0])
        setOrgName(orgs[0].name)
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

  const handleSaveOrg = (e: React.FormEvent) => {
    e.preventDefault()
    setSavedSuccess(true)
    setTimeout(() => setSavedSuccess(false), 3000)
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Institutional Settings &amp; Preferences</h1>
        <p className="text-slate-400 mt-1">
          Manage your educational institution profile, subscription plan tiers, and user credentials.
        </p>
      </div>

      {/* Organisation Details */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center gap-2">
            <Building2 className="w-5 h-5 text-blue-400" />
            Organisation Profile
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
                  value={currentOrg?.slug || 'loading...'}
                  className="w-full px-3 py-2 bg-slate-800/50 border border-slate-700 rounded-lg text-slate-400 text-sm font-mono cursor-not-allowed"
                />
              </div>
            </div>

            <div className="flex items-center justify-between pt-2">
              <span className="text-xs text-slate-500">
                Institutional ID: <strong className="font-mono text-slate-400">{currentOrg?.id || '—'}</strong>
              </span>

              <Button type="submit" size="sm" className="bg-blue-600 hover:bg-blue-700 text-white">
                {savedSuccess ? (
                  <>
                    <Check className="w-4 h-4 mr-1.5 text-emerald-400" /> Saved!
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4 mr-1.5" /> Save Changes
                  </>
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Commercial Subscription Tier */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center justify-between">
            <span className="flex items-center gap-2">
              <CreditCard className="w-5 h-5 text-violet-400" />
              Subscription &amp; Quota Tier
            </span>
            <Badge variant="blue" className="uppercase font-mono">
              {currentOrg?.plan || 'Growth'} Plan
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className={`p-4 rounded-xl border transition-all ${currentOrg?.plan === 'starter' ? 'bg-blue-950/40 border-blue-500' : 'bg-slate-800/40 border-slate-700/60'}`}>
              <div className="text-xs font-semibold uppercase tracking-wider text-blue-400">Starter Tier</div>
              <div className="text-2xl font-bold text-white mt-1">₹999<span className="text-xs text-slate-400 font-normal"> / month</span></div>
              <ul className="text-xs text-slate-300 mt-3 space-y-1.5">
                <li>• Up to 500 Active Leads</li>
                <li>• 3 Counsellor Seats</li>
                <li>• 100 AI Follow-up Generations</li>
                <li>• Standard Email &amp; SMS</li>
              </ul>
            </div>

            <div className={`p-4 rounded-xl border relative transition-all ${currentOrg?.plan === 'growth' || !currentOrg ? 'bg-violet-950/40 border-violet-500 shadow-lg shadow-violet-900/20' : 'bg-slate-800/40 border-slate-700/60'}`}>
              <div className="absolute -top-2.5 right-3 bg-violet-600 text-white text-[10px] uppercase font-bold px-2 py-0.5 rounded-full">
                Popular
              </div>
              <div className="text-xs font-semibold uppercase tracking-wider text-violet-300">Growth Tier</div>
              <div className="text-2xl font-bold text-white mt-1">₹1,999<span className="text-xs text-slate-400 font-normal"> / month</span></div>
              <ul className="text-xs text-slate-200 mt-3 space-y-1.5">
                <li>• Up to 2,000 Active Leads</li>
                <li>• 10 Counsellor Seats</li>
                <li>• 500 AI Follow-up Generations</li>
                <li>• Bilingual English &amp; Tamil AI</li>
                <li>• Recovery Intelligence SLA Alarms</li>
              </ul>
            </div>

            <div className={`p-4 rounded-xl border transition-all ${currentOrg?.plan === 'business' ? 'bg-emerald-950/40 border-emerald-500' : 'bg-slate-800/40 border-slate-700/60'}`}>
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-400">Business Tier</div>
              <div className="text-2xl font-bold text-white mt-1">₹3,999<span className="text-xs text-slate-400 font-normal"> / month</span></div>
              <ul className="text-xs text-slate-300 mt-3 space-y-1.5">
                <li>• Up to 10,000 Active Leads</li>
                <li>• 50 Counsellor Seats</li>
                <li>• 2,000 AI Follow-up Generations</li>
                <li>• Custom Educational Templates</li>
                <li>• Dedicated Account Manager</li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* User Account Profile */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center gap-2">
            <User className="w-5 h-5 text-emerald-400" />
            Personal Account &amp; Credentials
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                Full Name
              </label>
              <input
                type="text"
                disabled
                value={currentUser?.full_name || '—'}
                className="w-full px-3 py-2 bg-slate-800/50 border border-slate-700 rounded-lg text-slate-300 text-sm cursor-not-allowed"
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

          <div className="flex justify-between items-center pt-3 border-t border-slate-800">
            <span className="text-xs text-slate-500">
              Account Status: <span className="text-emerald-400 font-semibold">Active &amp; Verified</span>
            </span>

            <Button
              variant="outline"
              size="sm"
              onClick={() => authApi.logout().then(() => window.location.href = '/login')}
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
