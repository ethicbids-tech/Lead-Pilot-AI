'use client'

import { useEffect, useState } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { Sidebar } from './sidebar'
import { Header } from './header'
import { authApi } from '@/lib/api'
import { clearTokens, getCurrentUser } from '@/lib/auth'

const PAGE_TITLES: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/leads': 'Leads',
  '/pipeline': 'Pipeline',
  '/follow-ups': 'Follow-ups',
  '/recovery': 'Recovery Intelligence',
  '/ai-assistant': 'AI Assistant',
  '/reports': 'Reports',
  '/team': 'Team',
  '/settings': 'Settings',
}

function getPageTitle(pathname: string): string {
  for (const [path, title] of Object.entries(PAGE_TITLES)) {
    if (pathname === path || pathname.startsWith(path + '/')) return title
  }
  return 'LeadPilot AI'
}

interface ShellProps {
  children: React.ReactNode
}

export function Shell({ children }: ShellProps) {
  const pathname = usePathname()
  const router = useRouter()
  const [user, setUser] = useState<ReturnType<typeof getCurrentUser>>(null)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  useEffect(() => {
    setUser(getCurrentUser())
  }, [pathname])

  const handleSignOut = async () => {
    try {
      await authApi.logout()
    } catch {
      // Fall back to clearing local session metadata even if logout request fails
    } finally {
      clearTokens()
      router.push('/login')
    }
  }

  const pageTitle = getPageTitle(pathname)

  return (
    <div className="flex h-screen overflow-hidden bg-[#0f172a]">
      {/* Desktop Sidebar */}
      <div className="hidden md:flex">
        <Sidebar
          orgName={user?.orgName ?? 'Your Organisation'}
          userName={user?.name ?? 'User'}
          userRole={user?.role ?? 'viewer'}
          onSignOut={handleSignOut}
        />
      </div>

      {/* Mobile Drawer Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative z-10 flex h-full">
            <Sidebar
              orgName={user?.orgName ?? 'Your Organisation'}
              userName={user?.name ?? 'User'}
              userRole={user?.role ?? 'viewer'}
              onSignOut={handleSignOut}
            />
          </div>
        </div>
      )}

      {/* Main content */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <Header
          pageTitle={pageTitle}
          orgName={user?.orgName ?? 'Your Organisation'}
          userName={user?.name ?? 'User'}
          userEmail={user?.email ?? ''}
          onSignOut={handleSignOut}
          onMenuToggle={() => setMobileMenuOpen((prev) => !prev)}
        />

        {/* Scrollable page area */}
        <main
          className="flex-1 overflow-y-auto p-6"
          id="main-content"
          aria-label="Main content"
        >
          <div className="max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}
