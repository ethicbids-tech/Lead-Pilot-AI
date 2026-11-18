import { redirect } from 'next/navigation'
import { cookies } from 'next/headers'

export default async function HomePage() {
  const cookieStore = await cookies()
  const accessToken = cookieStore.get('access_token')

  if (accessToken?.value) {
    redirect('/dashboard')
  } else {
    redirect('/login')
  }
}
