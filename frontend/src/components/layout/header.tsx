'use client'

import { Bell, Search, ChevronDown, User, Building2, LogOut } from 'lucide-react'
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
}: HeaderProps) {
  return (
    <header className="h-16 flex items-center justify-between px-6 bg-[#0f172a] border-b border-[#1e293b] flex-shrink-0">
      {/* Left: Page title / breadcrumb */}
      <div>
        <h2 className="text-sm font-semibold text-white">{pageTitle}</h2>
        <p className="text-xs text-slate-500">{orgName}</p>
      </div>

      {/* Right: actions */}
      <div className="flex items-center gap-2">
        {/* Search */}
        <button
          className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1e293b] transition-colors"
          aria-label="Search"
        >
          <Search className="w-4 h-4" />
        </button>

        {/* Notifications */}
        <button
          className="relative p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1e293b] transition-colors"
          aria-label="Notifications"
        >
          <Bell className="w-4 h-4" />
          {/* Notification dot — hidden when no notifications */}
          {/* <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-blue-500 rounded-full" /> */}
        </button>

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
