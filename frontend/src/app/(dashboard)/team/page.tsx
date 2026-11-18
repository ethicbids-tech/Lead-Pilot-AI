'use client'

import { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Mail,
  Plus,
  RefreshCw,
  Shield,
  UserCheck,
  UserCog,
  UserPlus,
  Users,
} from 'lucide-react'
import { orgApi } from '@/lib/api'
import { Membership, Organisation, Role } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { RoleBadge } from '@/components/ui/role-badge'

export default function TeamPage() {
  const [currentOrg, setCurrentOrg] = useState<Organisation | null>(null)
  const [members, setMembers] = useState<Membership[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [inviteModalOpen, setInviteModalOpen] = useState(false)
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState<Role>('counsellor')
  const [inviting, setInviting] = useState(false)
  const [inviteSuccess, setInviteSuccess] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadTeam = async () => {
    try {
      setError(null)
      const orgs = await orgApi.getMyOrgs()
      if (orgs.length > 0) {
        const org = orgs[0]
        setCurrentOrg(org)
        const mems = await orgApi.getMembers(org.id)
        setMembers(mems)
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load team members')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!currentOrg || !inviteEmail) return

    setInviting(true)
    setError(null)
    setInviteSuccess(null)
    try {
      const res = await orgApi.inviteMember(currentOrg.id, inviteEmail, inviteRole)
      setInviteSuccess(`Invitation token generated for ${inviteEmail}: ${res.token || 'Sent'}`)
      setInviteEmail('')
      // Reload members list
      const mems = await orgApi.getMembers(currentOrg.id)
      setMembers(mems)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to invite team member')
    } finally {
      setInviting(false)
    }
  }

  useEffect(() => {
    loadTeam()
  }, [])

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white tracking-tight">Team Management &amp; Access Control</h1>
            <Badge variant="blue" className="text-xs">
              {currentOrg ? currentOrg.name : 'Organisation'}
            </Badge>
          </div>
          <p className="text-slate-400 mt-1">
            Manage counsellor seats, role hierarchies, and admission team privileges.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              setRefreshing(true)
              loadTeam()
            }}
            disabled={refreshing || loading}
            className="border-slate-700 hover:bg-slate-800 text-slate-300"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </Button>

          <Button
            size="sm"
            onClick={() => {
              setError(null)
              setInviteSuccess(null)
              setInviteModalOpen(true)
            }}
            className="bg-blue-600 hover:bg-blue-700 text-white"
          >
            <UserPlus className="w-4 h-4 mr-1.5" />
            Invite Member
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-900/30 border border-red-500/40 text-red-200 text-sm">
          {error}
        </div>
      )}

      {/* Role Hierarchy Reference */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-rose-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Owner
          </div>
          <p className="text-xs text-slate-400 mt-1">Full institutional control, billing, invitations, &amp; data export.</p>
        </div>

        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-violet-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Admission Manager
          </div>
          <p className="text-xs text-slate-400 mt-1">Assigns leads, monitors counsellor SLAs, &amp; oversees pipeline velocity.</p>
        </div>

        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-blue-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Counsellor
          </div>
          <p className="text-xs text-slate-400 mt-1">Manages assigned candidates, logs calls, &amp; executes recovery outreach.</p>
        </div>

        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-slate-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Viewer
          </div>
          <p className="text-xs text-slate-400 mt-1">Read-only oversight of admission reports &amp; aggregate analytics.</p>
        </div>
      </div>

      {/* Members Table */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center justify-between">
            <span>Active Team Roster ({members.length})</span>
            <span className="text-xs text-slate-400 font-normal">
              Subscription Plan: <strong className="text-white uppercase">{currentOrg?.plan || 'Starter'}</strong>
            </span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="py-12 text-center text-slate-400 text-sm">
              Loading team roster...
            </div>
          ) : members.length === 0 ? (
            <EmptyState
              icon={Users}
              title="No Team Members Found"
              description="Invite admissions counsellors to collaborate on student enquiries."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                  <tr>
                    <th className="py-3 px-4">Member Name</th>
                    <th className="py-3 px-4">Email</th>
                    <th className="py-3 px-4">Assigned Role</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4 text-right">Joined On</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 text-slate-300">
                  {members.map((m) => (
                    <tr key={m.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 font-medium text-white flex items-center gap-2">
                        <div className="w-7 h-7 rounded-full bg-blue-900/60 text-blue-300 flex items-center justify-center font-bold text-xs uppercase">
                          {(m.user_name || m.user_email || 'U')[0]}
                        </div>
                        {m.user_name || 'Team Member'}
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-slate-400">
                        {m.user_email || '—'}
                      </td>
                      <td className="py-3 px-4">
                        <RoleBadge role={m.role} />
                      </td>
                      <td className="py-3 px-4">
                        <Badge variant={m.is_active ? 'emerald' : 'rose'}>
                          {m.is_active ? 'Active' : 'Inactive'}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 text-right text-xs text-slate-500 font-mono">
                        {new Date(m.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Invite Member Modal */}
      {inviteModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <Card className="bg-slate-900 border-slate-700 w-full max-w-md shadow-2xl">
            <CardHeader>
              <CardTitle className="text-lg text-white flex items-center gap-2">
                <UserPlus className="w-5 h-5 text-blue-400" />
                Invite Team Member
              </CardTitle>
            </CardHeader>
            <CardContent>
              {inviteSuccess ? (
                <div className="space-y-4">
                  <div className="p-4 rounded-lg bg-emerald-950/40 border border-emerald-500/40 text-emerald-200">
                    <div className="font-semibold text-sm flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      Invitation Created!
                    </div>
                    <p className="text-xs mt-1 break-all font-mono bg-slate-950 p-2 rounded border border-slate-800 mt-2">
                      {inviteSuccess}
                    </p>
                  </div>
                  <div className="flex justify-end">
                    <Button onClick={() => setInviteModalOpen(false)}>Done</Button>
                  </div>
                </div>
              ) : (
                <form onSubmit={handleInvite} className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-xs uppercase tracking-wider font-semibold text-slate-400">
                      Work Email
                    </label>
                    <input
                      type="email"
                      required
                      placeholder="counsellor@institute.edu.in"
                      value={inviteEmail}
                      onChange={(e) => setInviteEmail(e.target.value)}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="text-xs uppercase tracking-wider font-semibold text-slate-400">
                      Assign Role
                    </label>
                    <select
                      value={inviteRole}
                      onChange={(e) => setInviteRole(e.target.value as Role)}
                      className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="counsellor">Counsellor (Handles assigned leads)</option>
                      <option value="admission_manager">Admission Manager (Assigns leads &amp; views team reports)</option>
                      <option value="viewer">Viewer (Read-only analytics)</option>
                      <option value="owner">Owner (Full administrative rights)</option>
                    </select>
                  </div>

                  <div className="flex justify-end gap-3 pt-3">
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => setInviteModalOpen(false)}
                      disabled={inviting}
                      className="border-slate-700 text-slate-300"
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      disabled={inviting}
                      className="bg-blue-600 hover:bg-blue-700 text-white"
                    >
                      {inviting ? 'Sending Invite...' : 'Send Invitation'}
                    </Button>
                  </div>
                </form>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  )
}
