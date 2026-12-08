'use client'

import { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Clock,
  Copy,
  Mail,
  RefreshCw,
  RotateCw,
  Shield,
  Trash2,
  UserPlus,
  Users,
  XCircle,
} from 'lucide-react'
import { orgApi } from '@/lib/api'
import { InviteCreateResponse, Membership, Organisation, OrganisationInvite, Role } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { RoleBadge } from '@/components/ui/role-badge'

const INVITE_STATUS_BADGE: Record<
  OrganisationInvite['status'],
  { label: string; variant: 'warning' | 'emerald' | 'destructive' | 'secondary' }
> = {
  pending: { label: 'Pending', variant: 'warning' },
  accepted: { label: 'Accepted', variant: 'emerald' },
  revoked: { label: 'Revoked', variant: 'destructive' },
  expired: { label: 'Expired', variant: 'secondary' },
}

export default function TeamPage() {
  const [currentOrg, setCurrentOrg] = useState<Organisation | null>(null)
  const [members, setMembers] = useState<Membership[]>([])
  const [invites, setInvites] = useState<OrganisationInvite[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  // Invite modal state
  const [inviteModalOpen, setInviteModalOpen] = useState(false)
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState<Role>('counsellor')
  const [inviting, setInviting] = useState(false)
  const [inviteResult, setInviteResult] = useState<InviteCreateResponse | null>(null)
  const [copiedUrl, setCopiedUrl] = useState(false)

  // Row action state
  const [actionInviteId, setActionInviteId] = useState<string | null>(null)
  const [actionMemberId, setActionMemberId] = useState<string | null>(null)
  const [statusMessage, setStatusMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadTeam = async () => {
    try {
      setError(null)
      const orgs = await orgApi.getMyOrgs()
      if (orgs.length > 0) {
        const org = orgs[0]
        setCurrentOrg(org)
        const [mems, invs] = await Promise.all([
          orgApi.getMembers(org.id),
          orgApi.listInvites(org.id, { include_used: true, include_revoked: true }).catch(() => []),
        ])
        setMembers(mems)
        setInvites(invs)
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
    setInviteResult(null)
    try {
      const res = await orgApi.inviteMember(currentOrg.id, inviteEmail, inviteRole)
      setInviteResult(res)
      setInviteEmail('')
      const invs = await orgApi.listInvites(currentOrg.id, {
        include_used: true,
        include_revoked: true,
      })
      setInvites(invs)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to invite team member')
    } finally {
      setInviting(false)
    }
  }

  const handleResend = async (inviteId: string) => {
    if (!currentOrg) return
    setActionInviteId(inviteId)
    setError(null)
    setStatusMessage(null)
    try {
      const res = await orgApi.resendInvite(currentOrg.id, inviteId)
      setStatusMessage(
        `${res.message} for ${res.email}. Previous invitation link has been rotated.`
      )
      const invs = await orgApi.listInvites(currentOrg.id, {
        include_used: true,
        include_revoked: true,
      })
      setInvites(invs)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to resend invitation')
    } finally {
      setActionInviteId(null)
    }
  }

  const handleRevoke = async (inviteId: string) => {
    if (!currentOrg) return
    setActionInviteId(inviteId)
    setError(null)
    setStatusMessage(null)
    try {
      await orgApi.revokeInvite(currentOrg.id, inviteId)
      setStatusMessage('Invitation revoked successfully.')
      const invs = await orgApi.listInvites(currentOrg.id, {
        include_used: true,
        include_revoked: true,
      })
      setInvites(invs)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to revoke invitation')
    } finally {
      setActionInviteId(null)
    }
  }

  const handleUpdateMember = async (
    memberId: string,
    payload: { role?: string; is_active?: boolean }
  ) => {
    if (!currentOrg) return
    setActionMemberId(memberId)
    setError(null)
    setStatusMessage(null)
    try {
      await orgApi.updateMember(currentOrg.id, memberId, payload)
      setStatusMessage('Member updated successfully.')
      const mems = await orgApi.getMembers(currentOrg.id)
      setMembers(mems)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update member')
    } finally {
      setActionMemberId(null)
    }
  }

  const handleRemoveMember = async (memberId: string, label: string) => {
    if (!currentOrg) return
    if (!window.confirm(`Remove ${label} from ${currentOrg.name}?`)) return
    setActionMemberId(memberId)
    setError(null)
    setStatusMessage(null)
    try {
      await orgApi.removeMember(currentOrg.id, memberId)
      setStatusMessage('Member removed from organisation.')
      const mems = await orgApi.getMembers(currentOrg.id)
      setMembers(mems)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to remove member')
    } finally {
      setActionMemberId(null)
    }
  }

  const handleCopyUrl = async (url: string) => {
    try {
      await navigator.clipboard.writeText(url)
      setCopiedUrl(true)
      setTimeout(() => setCopiedUrl(false), 2000)
    } catch {
      // Clipboard fallback ignored
    }
  }

  useEffect(() => {
    loadTeam()
  }, [])

  const pendingCount = invites.filter((i) => i.status === 'pending').length

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white tracking-tight">
              Team Management &amp; Access Control
            </h1>
            <Badge variant="blue" className="text-xs">
              {currentOrg ? currentOrg.name : 'Organisation'}
            </Badge>
          </div>
          <p className="text-slate-400 mt-1">
            Manage counsellor seats, role hierarchies, and email invitations.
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
              setInviteResult(null)
              setCopiedUrl(false)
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

      {statusMessage && (
        <div className="p-4 rounded-lg bg-emerald-950/40 border border-emerald-500/40 text-emerald-200 text-sm flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {/* Role Hierarchy Reference */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-rose-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Owner
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Full institutional control, billing, invitations, &amp; data export.
          </p>
        </div>

        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-violet-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Admission Manager
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Invites staff, assigns leads, &amp; oversees pipeline velocity.
          </p>
        </div>

        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-blue-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Counsellor
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Manages assigned candidates, logs calls, &amp; executes recovery outreach.
          </p>
        </div>

        <div className="p-3.5 rounded-lg bg-slate-900 border border-slate-800">
          <div className="flex items-center gap-2 text-slate-400 font-semibold text-xs uppercase">
            <Shield className="w-3.5 h-3.5" /> Auditor / Viewer
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Read-only oversight of admission reports &amp; aggregate analytics.
          </p>
        </div>
      </div>

      {/* Members Table */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center justify-between">
            <span>Active Team Roster ({members.length})</span>
            <span className="text-xs text-slate-400 font-normal">
              Subscription Plan:{' '}
              <strong className="text-white uppercase">{currentOrg?.plan || 'Starter'}</strong>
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
                    <th className="py-3 px-4">Joined On</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 text-slate-300">
                  {members.map((m) => {
                    const isBusy = actionMemberId === m.id
                    return (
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
                          <select
                            aria-label={`Role for ${m.user_email || m.id}`}
                            disabled={isBusy}
                            value={m.role}
                            onChange={(e) => handleUpdateMember(m.id, { role: e.target.value })}
                            className="px-2 py-1 bg-slate-800 border border-slate-700 rounded text-xs text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                          >
                            <option value="owner">Owner</option>
                            <option value="admission_manager">Admission Manager</option>
                            <option value="counsellor">Counsellor</option>
                            <option value="auditor">Auditor</option>
                            <option value="viewer">Viewer</option>
                          </select>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={m.is_active ? 'emerald' : 'rose'}>
                            {m.is_active ? 'Active' : 'Inactive'}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-xs text-slate-500 font-mono">
                          {new Date(m.created_at).toLocaleDateString()}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <div className="inline-flex items-center gap-2">
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={isBusy}
                              onClick={() =>
                                handleUpdateMember(m.id, { is_active: !m.is_active })
                              }
                              className="h-7 px-2.5 text-xs border-slate-700 text-slate-300 hover:bg-slate-800"
                            >
                              {m.is_active ? 'Deactivate' : 'Activate'}
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              disabled={isBusy}
                              onClick={() =>
                                handleRemoveMember(m.id, m.user_name || m.user_email || 'member')
                              }
                              className="h-7 px-2.5 text-xs border-rose-900/60 text-rose-300 hover:bg-rose-950/60"
                            >
                              <Trash2 className="w-3 h-3" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Invitations List */}
      <Card className="bg-slate-900 border-slate-800">
        <CardHeader>
          <CardTitle className="text-base text-white flex items-center justify-between">
            <span className="flex items-center gap-2">
              <Mail className="w-4 h-4 text-blue-400" />
              Invitations ({pendingCount} Pending)
            </span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="py-8 text-center text-slate-400 text-sm">
              Loading invitations...
            </div>
          ) : invites.length === 0 ? (
            <EmptyState
              icon={Mail}
              title="No Invitations Sent"
              description="Click Invite Member above to send an email invitation to your team."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase bg-slate-800/60 text-slate-400 border-b border-slate-700">
                  <tr>
                    <th className="py-3 px-4">Email</th>
                    <th className="py-3 px-4">Role</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Expires</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 text-slate-300">
                  {invites.map((inv) => {
                    const badgeCfg = INVITE_STATUS_BADGE[inv.status] || INVITE_STATUS_BADGE.pending
                    const isBusy = actionInviteId === inv.id
                    const isPending = inv.status === 'pending' || inv.status === 'expired'
                    return (
                      <tr key={inv.id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4 font-mono text-xs text-white">
                          {inv.email}
                        </td>
                        <td className="py-3 px-4">
                          <RoleBadge role={inv.role} />
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-1.5">
                            <Badge variant={badgeCfg.variant}>{badgeCfg.label}</Badge>
                            {inv.delivery_status === 'failed' && inv.status === 'pending' && (
                              <Badge variant="destructive" className="text-[10px]">
                                Email Failed
                              </Badge>
                            )}
                          </div>
                        </td>
                        <td className="py-3 px-4 text-xs text-slate-400 font-mono">
                          <span className="inline-flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {new Date(inv.expires_at).toLocaleDateString()}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-right">
                          {isPending ? (
                            <div className="inline-flex items-center gap-2">
                              <Button
                                size="sm"
                                variant="outline"
                                disabled={isBusy}
                                onClick={() => handleResend(inv.id)}
                                className="h-7 px-2.5 text-xs border-slate-700 text-slate-300 hover:bg-slate-800"
                              >
                                <RotateCw
                                  className={`w-3 h-3 mr-1 ${isBusy ? 'animate-spin' : ''}`}
                                />
                                Resend
                              </Button>
                              {inv.status === 'pending' && (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  disabled={isBusy}
                                  onClick={() => handleRevoke(inv.id)}
                                  className="h-7 px-2.5 text-xs border-rose-900/60 text-rose-300 hover:bg-rose-950/60"
                                >
                                  <Trash2 className="w-3 h-3 mr-1" />
                                  Revoke
                                </Button>
                              )}
                            </div>
                          ) : (
                            <span className="text-xs text-slate-500 inline-flex items-center gap-1">
                              {inv.status === 'revoked' ? (
                                <>
                                  <XCircle className="w-3 h-3 text-rose-400" /> Revoked
                                </>
                              ) : (
                                <>
                                  <CheckCircle2 className="w-3 h-3 text-emerald-400" /> Joined
                                </>
                              )}
                            </span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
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
              {inviteResult ? (
                <div className="space-y-4">
                  <div className="p-4 rounded-lg bg-emerald-950/40 border border-emerald-500/40 text-emerald-200 space-y-2">
                    <div className="font-semibold text-sm flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      {inviteResult.message}
                    </div>
                    <p className="text-xs text-slate-300">
                      Invited <strong>{inviteResult.email}</strong> as{' '}
                      <span className="uppercase font-mono">{inviteResult.role}</span>.
                    </p>
                    <div className="space-y-1">
                      <div className="text-[11px] uppercase tracking-wider text-slate-400">
                        Accept Link
                      </div>
                      <div className="flex items-center gap-2">
                        <p className="text-xs break-all font-mono bg-slate-950 p-2 rounded border border-slate-800 flex-1">
                          {inviteResult.accept_url}
                        </p>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => handleCopyUrl(inviteResult.accept_url)}
                          className="border-slate-700 text-slate-300 shrink-0"
                        >
                          <Copy className="w-3.5 h-3.5 mr-1" />
                          {copiedUrl ? 'Copied' : 'Copy'}
                        </Button>
                      </div>
                    </div>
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
                      <option value="admission_manager">
                        Admission Manager (Invites &amp; oversees team)
                      </option>
                      <option value="auditor">Auditor (Compliance &amp; reporting oversight)</option>
                      <option value="viewer">Viewer (Read-only analytics)</option>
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
