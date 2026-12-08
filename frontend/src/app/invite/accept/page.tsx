'use client'

import { Suspense, useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Loader2,
  LogIn,
  ShieldCheck,
  UserPlus,
} from 'lucide-react'
import { orgApi } from '@/lib/api'
import { getStoredTokens, ROLE_DISPLAY_NAMES } from '@/lib/auth'
import { InvitePreview, Role } from '@/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

function AcceptInviteContent() {
  const searchParams = useSearchParams()
  const router = useRouter()
  const token = searchParams.get('token') || ''

  const [preview, setPreview] = useState<InvitePreview | null>(null)
  const [loading, setLoading] = useState(true)
  const [accepting, setAccepting] = useState(false)
  const [accepted, setAccepted] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [isAuthenticated, setIsAuthenticated] = useState(false)

  useEffect(() => {
    const { accessToken } = getStoredTokens()
    setIsAuthenticated(Boolean(accessToken))

    if (!token) {
      setError('No invitation token provided. Please use the link from your email.')
      setLoading(false)
      return
    }

    orgApi
      .previewInvite(token)
      .then((data) => {
        setPreview(data)
      })
      .catch((err: any) => {
        setError(
          err?.response?.data?.detail ||
            'This invitation link is invalid, expired, or has already been used.'
        )
      })
      .finally(() => setLoading(false))
  }, [token])

  const handleAccept = async () => {
    if (!token) return
    setAccepting(true)
    setError(null)
    try {
      await orgApi.acceptInvite(token)
      setAccepted(true)
      setTimeout(() => {
        router.push('/dashboard')
      }, 1500)
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to accept invitation')
    } finally {
      setAccepting(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0f172a] flex items-center justify-center p-4">
      <Card className="bg-slate-900 border-slate-800 w-full max-w-md shadow-2xl">
        <CardHeader className="text-center space-y-2 pb-4">
          <div className="w-12 h-12 rounded-xl bg-blue-600/20 border border-blue-500/30 flex items-center justify-center mx-auto">
            <Building2 className="w-6 h-6 text-blue-400" />
          </div>
          <CardTitle className="text-xl font-bold text-white">
            Team Invitation
          </CardTitle>
          <p className="text-xs text-slate-400">
            LeadPilot AI — Admission Recovery &amp; Conversion Intelligence
          </p>
        </CardHeader>

        <CardContent className="space-y-5">
          {loading ? (
            <div className="py-10 text-center text-slate-400 text-sm flex flex-col items-center gap-3">
              <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
              <span>Verifying invitation...</span>
            </div>
          ) : accepted ? (
            <div className="p-5 rounded-xl bg-emerald-950/40 border border-emerald-500/40 text-center space-y-2">
              <CheckCircle2 className="w-8 h-8 text-emerald-400 mx-auto" />
              <div className="font-semibold text-white">Invitation Accepted!</div>
              <p className="text-xs text-slate-300">
                You have joined <strong>{preview?.organisation_name}</strong>. Redirecting to dashboard...
              </p>
            </div>
          ) : error && !preview ? (
            <div className="space-y-4">
              <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-500/40 text-rose-200 text-sm flex items-start gap-3">
                <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold">Invitation Unavailable</div>
                  <p className="text-xs text-rose-300 mt-1">{error}</p>
                </div>
              </div>
              <div className="flex justify-center">
                <Link href="/login">
                  <Button variant="outline" className="border-slate-700 text-slate-300">
                    Go to Sign In
                  </Button>
                </Link>
              </div>
            </div>
          ) : (
            <>
              {error && (
                <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-500/40 text-rose-200 text-xs">
                  {error}
                </div>
              )}

              {preview && (
                <div className="p-4 rounded-xl bg-slate-800/60 border border-slate-700 space-y-3 text-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400 text-xs uppercase">Organisation</span>
                    <span className="font-semibold text-white">
                      {preview.organisation_name}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400 text-xs uppercase">Invited Email</span>
                    <span className="font-mono text-xs text-slate-200">{preview.email}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400 text-xs uppercase">Assigned Role</span>
                    <Badge variant="blue">
                      {ROLE_DISPLAY_NAMES[preview.role as Role] || preview.role}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400 text-xs uppercase">Expires</span>
                    <span className="text-xs text-slate-300 font-mono">
                      {new Date(preview.expires_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              )}

              {isAuthenticated ? (
                <Button
                  onClick={handleAccept}
                  disabled={accepting}
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white"
                >
                  {accepting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                      Joining Organisation...
                    </>
                  ) : (
                    <>
                      <ShieldCheck className="w-4 h-4 mr-2" />
                      Accept Invitation &amp; Join
                    </>
                  )}
                </Button>
              ) : (
                <div className="space-y-3">
                  <p className="text-xs text-slate-400 text-center">
                    Sign in or create an account to accept this invitation.
                  </p>
                  <div className="grid grid-cols-2 gap-3">
                    <Link href="/login" className="w-full">
                      <Button variant="outline" className="w-full border-slate-700 text-slate-200">
                        <LogIn className="w-4 h-4 mr-1.5" />
                        Sign In
                      </Button>
                    </Link>
                    <Link href="/register" className="w-full">
                      <Button className="w-full bg-blue-600 hover:bg-blue-700 text-white">
                        <UserPlus className="w-4 h-4 mr-1.5" />
                        Register
                      </Button>
                    </Link>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default function AcceptInvitePage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#0f172a] flex items-center justify-center text-slate-400 text-sm">
          Loading invitation...
        </div>
      }
    >
      <AcceptInviteContent />
    </Suspense>
  )
}
