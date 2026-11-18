import React from 'react'
import { LucideIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

interface StatCardProps {
  label: string
  value: string | number
  description: string
  icon: LucideIcon
  variant?: 'default' | 'warning' | 'danger' | 'success'
  trend?: 'up' | 'down' | 'neutral'
}

const variantStyles = {
  default: {
    bg: 'bg-blue-950/40 border-blue-800/40',
    iconBg: 'bg-blue-600/20 text-blue-400',
  },
  warning: {
    bg: 'bg-amber-950/30 border-amber-800/40',
    iconBg: 'bg-amber-500/20 text-amber-400',
  },
  danger: {
    bg: 'bg-rose-950/30 border-rose-800/40',
    iconBg: 'bg-rose-500/20 text-rose-400',
  },
  success: {
    bg: 'bg-emerald-950/30 border-emerald-800/40',
    iconBg: 'bg-emerald-500/20 text-emerald-400',
  },
}

export function StatCard({
  label,
  value,
  description,
  icon: Icon,
  variant = 'default',
}: StatCardProps) {
  const styles = variantStyles[variant]

  return (
    <div
      className={cn(
        'rounded-xl border p-5 bg-[#1e293b] border-[#334155] transition-all duration-200 hover:border-slate-600',
        styles.bg
      )}
    >
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-slate-400">{label}</span>
        <div className={cn('p-2.5 rounded-lg', styles.iconBg)}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
      <div className="mt-3">
        <span className="text-3xl font-bold text-white tracking-tight">{value}</span>
      </div>
      <p className="mt-1 text-xs text-slate-400">{description}</p>
    </div>
  )
}
