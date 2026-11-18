import React from 'react'
import { Badge } from './badge'
import { Role } from '@/types'
import { ROLE_DISPLAY_NAMES } from '@/lib/auth'

interface RoleBadgeProps {
  role: Role | string
}

export function RoleBadge({ role }: RoleBadgeProps) {
  const display = ROLE_DISPLAY_NAMES[role as Role] || role

  switch (role) {
    case 'super_admin':
      return <Badge variant="destructive">{display}</Badge>
    case 'owner':
      return <Badge variant="violet">{display}</Badge>
    case 'admission_manager':
      return <Badge variant="default">{display}</Badge>
    case 'counsellor':
      return <Badge variant="success">{display}</Badge>
    case 'viewer':
    default:
      return <Badge variant="secondary">{display}</Badge>
  }
}
