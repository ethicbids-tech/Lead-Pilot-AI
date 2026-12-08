import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2',
  {
    variants: {
      variant: {
        default: 'border-transparent bg-blue-600 text-white hover:bg-blue-700',
        secondary: 'border-transparent bg-slate-700 text-slate-200 hover:bg-slate-600',
        destructive: 'border-transparent bg-red-600 text-white hover:bg-red-700',
        outline: 'text-slate-300 border-[#334155]',
        success: 'border-transparent bg-emerald-600/20 text-emerald-400 border border-emerald-500/30',
        warning: 'border-transparent bg-amber-500/20 text-amber-300 border border-amber-500/30',
        violet: 'border-transparent bg-violet-600/20 text-violet-300 border border-violet-500/30',
        blue: 'border-transparent bg-blue-600/20 text-blue-400 border border-blue-500/30',
        rose: 'border-transparent bg-rose-600/20 text-rose-400 border border-rose-500/30',
        amber: 'border-transparent bg-amber-500/20 text-amber-300 border border-amber-500/30',
        emerald: 'border-transparent bg-emerald-600/20 text-emerald-400 border border-emerald-500/30',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />
}

export { Badge, badgeVariants }
