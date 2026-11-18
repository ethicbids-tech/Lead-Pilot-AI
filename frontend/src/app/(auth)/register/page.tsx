import { Metadata } from 'next'
import { RegisterForm } from '@/components/auth/register-form'

export const metadata: Metadata = {
  title: 'Create Account',
  description: 'Create your LeadPilot AI account.',
}

export default function RegisterPage() {
  return (
    <>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-white">Create your account</h1>
        <p className="text-sm text-slate-400 mt-1">Start your free trial — no credit card required</p>
      </div>
      <RegisterForm />
    </>
  )
}
