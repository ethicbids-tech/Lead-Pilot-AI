'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useState } from 'react'
import {
  LayoutDashboard,
  Users,
  GitBranch,
  Bell,
  Zap,
  Bot,
  BarChart2,
  UserCog,
  Settings,
  ChevronLeft,
  ChevronRight,
  LogOut,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { RoleBadge } from '@/components/ui/role-badge'
import { type Role } from '@/types'

interface NavItem {
  label: string
  href: string
  icon: React.ComponentType<{ className?: string }>
  highlight?: boolean
}

const navItems: NavItem[] = [
  { label: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { label: 'Leads', href: '/leads', icon: Users },
  { label: 'Pipeline', href: '/pipeline', icon: GitBranch },
  { label: 'Follow-ups', href: '/follow-ups', icon: Bell },
  { label: 'Recovery Intelligence', href: '/recovery', icon: Zap, highlight: true },
  { label: 'AI Assistant', href: '/ai-assistant', icon: Bot },
  { label: 'Reports', href: '/reports', icon: BarChart2 },
  { label: 'Team', href: '/team', icon: UserCog },
  { label: 'Settings', href: '/settings', icon: Settings },
]

interface SidebarProps {
  orgName?: string
  userName?: string
  userRole?: Role
  onSignOut?: () => void
}

export function Sidebar({
  orgName = 'Your Organisation',
  userName = 'User',
  userRole = 'viewer',
  onSignOut,
}: SidebarProps) {
  const pathname = usePathname()
  const [collapsed, setCollapsed] = useState(false)

  return (
    <aside
      className={cn(
        'relative flex flex-col h-full bg-[#0f172a] border-r border-[#1e293b] transition-all duration-300',
        collapsed ? 'w-16' : 'w-64'
      )}
      aria-label="Main navigation"
    >
      {/* Logo area */}
      <div className={cn(
        'flex items-center h-16 px-4 border-b border-[#1e293b] flex-shrink-0',
        collapsed ? 'justify-center' : 'gap-3'
      )}>
        <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-600/30">
          <Zap className="w-4 h-4 text-white" fill="currentColor" />
        </div>
        {!collapsed && (
          <div className="min-w-0">
            <span className="text-sm font-bold text-white leading-none block truncate">
              LeadPilot AI
            </span>
            <span className="text-[10px] text-slate-500 leading-none block mt-0.5 truncate">
              by Ethicbids Technologies
            </span>
          </div>
        )}
      </div>

      {/* Nav items */}
      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-0.5">
        {navItems.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(item.href + '/')
          const Icon = item.icon

          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors group',
                collapsed ? 'justify-center' : '',
                isActive
                  ? item.highlight
                    ? 'bg-violet-600/20 text-violet-300 border border-violet-500/30'
                    : 'bg-blue-600/20 text-blue-300 border border-blue-500/20'
                  : item.highlight
                  ? 'text-violet-400 hover:bg-violet-600/10 hover:text-violet-300'
                  : 'text-slate-400 hover:bg-[#1e293b] hover:text-slate-200'
              )}
              title={collapsed ? item.label : undefined}
              aria-current={isActive ? 'page' : undefined}
            >
              <Icon
                className={cn(
                  'flex-shrink-0 w-5 h-5 transition-colors',
                  isActive
                    ? item.highlight ? 'text-violet-400' : 'text-blue-400'
                    : item.highlight
                    ? 'text-violet-500 group-hover:text-violet-400'
                    : 'text-slate-500 group-hover:text-slate-300'
                )}
              />
              {!collapsed && (
                <span className="truncate">{item.label}</span>
              )}
              {!collapsed && item.highlight && !isActive && (
                <span className="ml-auto text-[9px] font-semibold uppercase tracking-wide bg-violet-600/30 text-violet-300 px-1.5 py-0.5 rounded">
                  AI
                </span>
              )}
            </Link>
          )
        })}
      </nav>

      {/* Bottom section: org info + sign out */}
      <div className="flex-shrink-0 border-t border-[#1e293b] p-3 space-y-2">
        {!collapsed && (
          <div className="px-2 py-1.5">
            <p className="text-xs font-medium text-slate-200 truncate">{orgName}</p>
            <p className="text-xs text-slate-500 truncate mt-0.5">{userName}</p>
            <div className="mt-1.5">
              <RoleBadge role={userRole} />
            </div>
          </div>
        )}

        <button
          onClick={onSignOut}
          className={cn(
            'w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-slate-400 hover:bg-[#1e293b] hover:text-red-400 transition-colors',
            collapsed ? 'justify-center' : ''
          )}
          aria-label="Sign out"
          title={collapsed ? 'Sign out' : undefined}
        >
          <LogOut className="w-4 h-4 flex-shrink-0" />
          {!collapsed && <span>Sign out</span>}
        </button>
      </div>

      {/* Collapse toggle button */}
      <button
        onClick={() => setCollapsed((c) => !c)}
        className="absolute -right-3 top-20 z-10 w-6 h-6 rounded-full bg-[#1e293b] border border-[#334155] flex items-center justify-center text-slate-400 hover:text-white hover:bg-[#334155] transition-colors"
        aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
      >
        {collapsed ? (
          <ChevronRight className="w-3 h-3" />
        ) : (
          <ChevronLeft className="w-3 h-3" />
        )}
      </button>
    </aside>
  )
}
