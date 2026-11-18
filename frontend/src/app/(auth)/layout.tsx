import { Zap } from 'lucide-react'

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="min-h-screen bg-[#0f172a] flex flex-col items-center justify-center p-4">
      {/* Background gradient */}
      <div
        className="absolute inset-0 overflow-hidden pointer-events-none"
        aria-hidden="true"
      >
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-blue-600/10 rounded-full blur-3xl" />
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-violet-600/10 rounded-full blur-3xl" />
      </div>

      <div className="relative w-full max-w-md">
        {/* Brand header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center gap-2 mb-3">
            <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-blue-600 shadow-lg shadow-blue-600/30">
              <Zap className="w-6 h-6 text-white" fill="currentColor" />
            </div>
            <span className="text-2xl font-bold text-white tracking-tight">LeadPilot AI</span>
          </div>
          <p className="text-sm text-slate-400 font-medium tracking-wide uppercase">
            AI-powered Admission Intelligence
          </p>
          <p className="text-xs text-slate-500 mt-1">by Ethicbids Technologies</p>
        </div>

        {/* Auth card */}
        <div className="bg-[#1e293b] rounded-2xl border border-[#334155] shadow-2xl p-8">
          {children}
        </div>

        <p className="text-center text-xs text-slate-500 mt-6">
          © {new Date().getFullYear()} Ethicbids Technologies. All rights reserved.
        </p>
      </div>
    </div>
  )
}
