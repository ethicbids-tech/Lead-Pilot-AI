'use client'

import { usePathname, useRouter } from 'next/navigation'
import { Sidebar } from './sidebar'
import { Header } from './header'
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
  const user = getCurrentUser()

  const handleSignOut = () => {
    clearTokens()
    router.push('/login')
  }

  const pageTitle = getPageTitle(pathname)

  return (
    <div className="flex h-screen overflow-hidden bg-[#0f172a]">
      {/* Sidebar */}
      <Sidebar
        orgName={user?.orgName ?? 'Your Organisation'}
        userName={user?.name ?? 'User'}
        userRole={user?.role ?? 'viewer'}
        onSignOut={handleSignOut}
      />

      {/* Main content */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        <Header
          pageTitle={pageTitle}
          orgName={user?.orgName ?? 'Your Organisation'}
          userName={user?.name ?? 'User'}
          userEmail={user?.email ?? ''}
          onSignOut={handleSignOut}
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
