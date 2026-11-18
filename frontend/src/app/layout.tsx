import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import { Toaster } from 'sonner'
import './globals.css'

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
})

export const metadata: Metadata = {
  title: {
    default: 'LeadPilot AI — Admission Intelligence',
    template: '%s | LeadPilot AI',
  },
  description:
    'AI-powered admission management platform for educational institutions by Ethicbids Technologies.',
  keywords: ['admission management', 'CRM', 'EdTech', 'LeadPilot AI', 'Ethicbids'],
  authors: [{ name: 'Ethicbids Technologies' }],
  creator: 'Ethicbids Technologies',
  robots: { index: false, follow: false }, // internal SaaS — not for search engines
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans min-h-screen bg-[#0f172a] text-[#f1f5f9]`}>
        {children}
        <Toaster
          position="top-right"
          theme="dark"
          toastOptions={{
            style: {
              background: '#1e293b',
              border: '1px solid #334155',
              color: '#f1f5f9',
            },
          }}
        />
      </body>
    </html>
  )
}
