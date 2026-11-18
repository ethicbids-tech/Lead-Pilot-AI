import { Metadata } from 'next'
import { LoginForm } from '@/components/auth/login-form'

export const metadata: Metadata = {
  title: 'Sign In',
  description: 'Sign in to your LeadPilot AI account.',
}

export default function LoginPage() {
  return (
    <>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-white">Welcome back</h1>
        <p className="text-sm text-slate-400 mt-1">Sign in to your account to continue</p>
      </div>
      <LoginForm />
    </>
  )
}
