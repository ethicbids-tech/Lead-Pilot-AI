'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { Bell, Search, ChevronDown, CheckCheck, RefreshCw, Menu, User, Building2, LogOut } from 'lucide-react'
import { notificationsApi } from '@/lib/api'
import { AppNotification } from '@/types'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'

interface HeaderProps {
  pageTitle?: string
  orgName?: string
  userName?: string
  userEmail?: string
  onSignOut?: () => void
  onMenuToggle?: () => void
}

function getInitials(name: string): string {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
}

export function Header({
  pageTitle = 'Dashboard',
  orgName = 'Your Organisation',
  userName = 'User',
  userEmail = '',
  onSignOut,
  onMenuToggle,
}: HeaderProps) {
  const router = useRouter()
  const [notifications, setNotifications] = useState<AppNotification[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [syncing, setSyncing] = useState(false)

  const loadNotifications = async () => {
    try {
      const data = await notificationsApi.list()
      setNotifications(data.items || [])
      setUnreadCount(data.unread_count || 0)
    } catch {
      // ignore on unauthenticated/initial load
    }
  }

  useEffect(() => {
    loadNotifications()
  }, [])

  const handleMarkRead = async (id: string) => {
    try {
      await notificationsApi.markRead(id)
      await loadNotifications()
    } catch {
      // ignore
    }
  }

  const handleMarkAllRead = async () => {
    try {
      await notificationsApi.markAllRead()
      await loadNotifications()
    } catch {
      // ignore
    }
  }

  const handleSync = async () => {
    setSyncing(true)
    try {
      await notificationsApi.sync()
      await loadNotifications()
    } catch {
      // ignore
    } finally {
      setSyncing(false)
    }
  }

  return (
    <header className="h-16 flex items-center justify-between px-6 bg-[#0f172a] border-b border-[#1e293b] flex-shrink-0">
      {/* Left: Page title / breadcrumb */}
      <div className="flex items-center gap-3">
        {onMenuToggle && (
          <button
            onClick={onMenuToggle}
            className="md:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1e293b]"
            aria-label="Open navigation menu"
          >
            <Menu className="w-5 h-5" />
          </button>
        )}
        <div>
          <h2 className="text-sm font-semibold text-white">{pageTitle}</h2>
          <p className="text-xs text-slate-500">{orgName}</p>
        </div>
      </div>

      {/* Right: actions */}
      <div className="flex items-center gap-2">
        {/* Quick Search -> Leads */}
        <button
          onClick={() => router.push('/leads')}
          className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1e293b] transition-colors"
          aria-label="Search leads"
          title="Search leads"
        >
          <Search className="w-4 h-4" />
        </button>

        {/* Notifications */}
        <DropdownMenu onOpenChange={(open) => open && loadNotifications()}>
          <DropdownMenuTrigger asChild>
            <button
              className="relative p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1e293b] transition-colors"
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 min-w-[14px] h-[14px] px-0.5 bg-blue-500 text-white text-[9px] font-bold rounded-full flex items-center justify-center">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>
          </DropdownMenuTrigger>

          <DropdownMenuContent align="end" className="w-80 bg-[#1e293b] border-[#334155] p-0">
            <div className="flex items-center justify-between px-3 py-2 border-b border-[#334155]">
              <span className="text-xs font-semibold text-white">
                Notifications ({unreadCount} unread)
              </span>
              <div className="flex items-center gap-2">
                <button
                  onClick={handleSync}
                  disabled={syncing}
                  className="text-[11px] text-slate-400 hover:text-white inline-flex items-center gap-1"
                  title="Check due follow-ups"
                >
                  <RefreshCw className={`w-3 h-3 ${syncing ? 'animate-spin' : ''}`} />
                </button>
                {unreadCount > 0 && (
                  <button
                    onClick={handleMarkAllRead}
                    className="text-[11px] text-blue-400 hover:text-blue-300 inline-flex items-center gap-1"
                  >
                    <CheckCheck className="w-3 h-3" /> Mark all read
                  </button>
                )}
              </div>
            </div>

            <div className="max-h-72 overflow-y-auto divide-y divide-[#334155]">
              {notifications.length === 0 ? (
                <div className="py-6 text-center text-xs text-slate-400">
                  No notifications yet.
                </div>
              ) : (
                notifications.slice(0, 10).map((n) => (
                  <DropdownMenuItem
                    key={n.id}
                    onClick={() => !n.is_read && handleMarkRead(n.id)}
                    className={`flex flex-col items-start gap-1 px-3 py-2.5 cursor-pointer ${
                      n.is_read ? 'opacity-65' : 'bg-blue-950/20'
                    }`}
                  >
                    <div className="flex items-center justify-between w-full">
                      <span className="text-xs font-semibold text-slate-100 truncate">
                        {n.title}
                      </span>
                      {!n.is_read && (
                        <span className="w-2 h-2 rounded-full bg-blue-500 shrink-0 ml-2" />
                      )}
                    </div>
                    <span className="text-[11px] text-slate-400 line-clamp-2">
                      {n.message}
                    </span>
                  </DropdownMenuItem>
                ))
              )}
            </div>
          </DropdownMenuContent>
        </DropdownMenu>

        {/* User avatar dropdown */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button
              className="flex items-center gap-2 pl-2 pr-1 py-1 rounded-lg hover:bg-[#1e293b] transition-colors"
              aria-label="User menu"
            >
              <Avatar className="w-7 h-7">
                <AvatarFallback className="bg-blue-600 text-white text-xs font-semibold">
                  {getInitials(userName)}
                </AvatarFallback>
              </Avatar>
              <span className="text-sm text-slate-200 hidden sm:block max-w-[120px] truncate">
                {userName}
              </span>
              <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
            </button>
          </DropdownMenuTrigger>

          <DropdownMenuContent align="end" className="w-52 bg-[#1e293b] border-[#334155]">
            <DropdownMenuLabel className="text-xs font-normal text-slate-400">
              <div className="font-medium text-slate-200">{userName}</div>
              <div className="truncate text-slate-500">{userEmail}</div>
            </DropdownMenuLabel>

            <DropdownMenuSeparator className="bg-[#334155]" />

            <DropdownMenuItem className="gap-2 text-slate-300 hover:text-white focus:text-white hover:bg-[#334155] focus:bg-[#334155] cursor-pointer">
              <User className="w-4 h-4" />
              Profile
            </DropdownMenuItem>

            <DropdownMenuItem className="gap-2 text-slate-300 hover:text-white focus:text-white hover:bg-[#334155] focus:bg-[#334155] cursor-pointer">
              <Building2 className="w-4 h-4" />
              Organisation Settings
            </DropdownMenuItem>

            <DropdownMenuSeparator className="bg-[#334155]" />

            <DropdownMenuItem
              className="gap-2 text-red-400 hover:text-red-300 focus:text-red-300 hover:bg-red-900/20 focus:bg-red-900/20 cursor-pointer"
              onClick={onSignOut}
            >
              <LogOut className="w-4 h-4" />
              Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  )
}
