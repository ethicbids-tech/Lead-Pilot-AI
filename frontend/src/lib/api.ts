import axios, { AxiosError } from 'axios'
import { getStoredTokens, storeTokens, clearTokens } from './auth'
import { AuthTokens, User, Organisation, OrganisationUsage, Membership, OrganisationInvite, InviteCreateResponse, InvitePreview, AppNotification } from '@/types'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Attach Bearer token to all requests
apiClient.interceptors.request.use((config) => {
  const { accessToken } = getStoredTokens()
  if (accessToken && config.headers) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

// Intercept 401s and attempt token refresh
let isRefreshing = false
let failedQueue: Array<{
  resolve: (value?: any) => void
  reject: (reason?: any) => void
}> = []

const processQueue = (error: any, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest: any = error.config

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (originalRequest.url?.includes('/auth/login') || originalRequest.url?.includes('/auth/refresh')) {
        return Promise.reject(error)
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            return apiClient(originalRequest)
          })
          .catch((err) => Promise.reject(err))
      }

      originalRequest._retry = true
      isRefreshing = true

      const { refreshToken } = getStoredTokens()
      if (!refreshToken) {
        clearTokens()
        if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
          window.location.href = '/login'
        }
        return Promise.reject(error)
      }

      try {
        const resp = await axios.post<AuthTokens>(`${API_BASE_URL}/api/v1/auth/refresh`, {
          refresh_token: refreshToken,
        })
        const data = resp.data
        storeTokens(data.access_token, data.refresh_token)
        processQueue(null, data.access_token)
        originalRequest.headers.Authorization = `Bearer ${data.access_token}`
        return apiClient(originalRequest)
      } catch (refreshErr) {
        processQueue(refreshErr, null)
        clearTokens()
        if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
          window.location.href = '/login'
        }
        return Promise.reject(refreshErr)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)

export const authApi = {
  login: async (email: string, password: string): Promise<AuthTokens> => {
    const res = await apiClient.post<AuthTokens>('/auth/login', { email, password })
    return res.data
  },
  register: async (payload: {
    email: string
    password: string
    full_name: string
    organisation_name: string
  }): Promise<AuthTokens> => {
    const res = await apiClient.post<AuthTokens>('/auth/register', payload)
    return res.data
  },
  getMe: async (): Promise<User> => {
    const res = await apiClient.get<User>('/auth/me')
    return res.data
  },
  logout: async (): Promise<void> => {
    try {
      await apiClient.post('/auth/logout')
    } finally {
      clearTokens()
    }
  },
}

export const userApi = {
  updateMe: async (fullName: string): Promise<User> => {
    const res = await apiClient.patch<User>('/users/me', { full_name: fullName })
    return res.data
  },
  changePassword: async (
    currentPassword: string,
    newPassword: string
  ): Promise<{ message: string }> => {
    const res = await apiClient.post('/users/me/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    })
    return res.data
  },
  deactivateMe: async (): Promise<{ message: string }> => {
    const res = await apiClient.post('/users/me/deactivate')
    return res.data
  },
}

export const orgApi = {
  getMyOrgs: async (): Promise<Organisation[]> => {
    const res = await apiClient.get<Organisation[]>('/organisations/me')
    return res.data
  },
  getOrg: async (orgId: string): Promise<Organisation> => {
    const res = await apiClient.get<Organisation>(`/organisations/${orgId}`)
    return res.data
  },
  createOrg: async (name: string): Promise<Organisation> => {
    const res = await apiClient.post<Organisation>('/organisations', { name })
    return res.data
  },
  updateOrg: async (
    orgId: string,
    payload: { name?: string; settings?: Record<string, any> }
  ): Promise<Organisation> => {
    const res = await apiClient.patch<Organisation>(`/organisations/${orgId}`, payload)
    return res.data
  },
  getUsage: async (orgId: string): Promise<OrganisationUsage> => {
    const res = await apiClient.get<OrganisationUsage>(`/organisations/${orgId}/usage`)
    return res.data
  },
  updatePlan: async (orgId: string, plan: 'starter' | 'growth' | 'business'): Promise<OrganisationUsage> => {
    const res = await apiClient.patch<OrganisationUsage>(`/organisations/${orgId}/plan`, { plan })
    return res.data
  },
  exportData: async (orgId: string, format: 'json' | 'csv'): Promise<Blob> => {
    const res = await apiClient.get(`/organisations/${orgId}/export`, {
      params: { format },
      responseType: 'blob',
    })
    return res.data
  },
  getMembers: async (orgId: string): Promise<Membership[]> => {
    const res = await apiClient.get<Membership[]>(`/organisations/${orgId}/members`)
    return res.data
  },
  updateMember: async (
    orgId: string,
    memberId: string,
    payload: { role?: string; is_active?: boolean }
  ): Promise<Membership> => {
    const res = await apiClient.patch<Membership>(
      `/organisations/${orgId}/members/${memberId}`,
      payload
    )
    return res.data
  },
  removeMember: async (orgId: string, memberId: string): Promise<{ message: string }> => {
    const res = await apiClient.delete(`/organisations/${orgId}/members/${memberId}`)
    return res.data
  },
  inviteMember: async (orgId: string, email: string, role: string): Promise<InviteCreateResponse> => {
    const res = await apiClient.post<InviteCreateResponse>(`/organisations/${orgId}/invites`, { email, role })
    return res.data
  },
  listInvites: async (
    orgId: string,
    params?: { include_used?: boolean; include_revoked?: boolean }
  ): Promise<OrganisationInvite[]> => {
    const res = await apiClient.get<OrganisationInvite[]>(`/organisations/${orgId}/invites`, { params })
    return res.data
  },
  revokeInvite: async (orgId: string, inviteId: string): Promise<{ message: string; invite_id: string }> => {
    const res = await apiClient.delete(`/organisations/${orgId}/invites/${inviteId}`)
    return res.data
  },
  resendInvite: async (orgId: string, inviteId: string): Promise<InviteCreateResponse> => {
    const res = await apiClient.post<InviteCreateResponse>(`/organisations/${orgId}/invites/${inviteId}/resend`)
    return res.data
  },
  previewInvite: async (token: string): Promise<InvitePreview> => {
    const res = await apiClient.get<InvitePreview>('/organisations/invites/preview', { params: { token } })
    return res.data
  },
  acceptInvite: async (token: string): Promise<{ message: string; role: string; organisation_id: string }> => {
    const res = await apiClient.post('/organisations/invites/accept', { token })
    return res.data
  },
}

export const leadApi = {
  getLeads: async (params?: {
    search?: string
    status?: string
    priority?: string
    assigned_to_id?: string
    course?: string
    page?: number
    page_size?: number
  }) => {
    const res = await apiClient.get('/leads', { params })
    return res.data
  },
  getLead: async (id: string) => {
    const res = await apiClient.get(`/leads/${id}`)
    return res.data
  },
  createLead: async (data: Record<string, any>, allowDuplicate: boolean = false) => {
    const res = await apiClient.post('/leads', data, {
      params: { allow_duplicate: allowDuplicate },
    })
    return res.data
  },
  updateLead: async (id: string, data: Record<string, any>) => {
    const res = await apiClient.patch(`/leads/${id}`, data)
    return res.data
  },
  deleteLead: async (id: string) => {
    await apiClient.delete(`/leads/${id}`)
  },
  assignLead: async (id: string, assignedToId: string | null) => {
    const res = await apiClient.post(`/leads/${id}/assign`, { assigned_to_id: assignedToId })
    return res.data
  },
  checkDuplicates: async (phone: string, email?: string) => {
    const res = await apiClient.post('/leads/check-duplicates', { phone, email })
    return res.data
  },
  importCsv: async (file: File, skipDuplicates: boolean = true, defaultCourse?: string) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('skip_duplicates', String(skipDuplicates))
    if (defaultCourse) formData.append('default_course', defaultCourse)

    const res = await apiClient.post('/leads/import-csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return res.data
  },
  getActivities: async (leadId: string) => {
    const res = await apiClient.get(`/leads/${leadId}/activities`)
    return res.data
  },
}

export const pipelineApi = {
  getBoard: async (params?: { search?: string; priority?: string; assigned_to_id?: string }) => {
    const res = await apiClient.get('/pipeline/board', { params })
    return res.data
  },
  transitionStage: async (payload: {
    lead_id: string
    to_stage: string
    reason?: string
    notes?: string
  }) => {
    const res = await apiClient.post('/pipeline/transition', payload)
    return res.data
  },
}

export const followupApi = {
  getTasks: async (params?: {
    lead_id?: string
    filter_type?: string
    assigned_to_id?: string
    page?: number
    page_size?: number
  }) => {
    const res = await apiClient.get('/followups', { params })
    return res.data
  },
  getSummary: async () => {
    const res = await apiClient.get('/followups/summary')
    return res.data
  },
  createTask: async (payload: {
    lead_id: string
    title: string
    task_type?: string
    scheduled_at: string
    priority?: string
    assigned_to_id?: string
  }) => {
    const res = await apiClient.post('/followups', payload)
    return res.data
  },
  completeTask: async (
    taskId: string,
    payload: { outcome_notes: string; new_stage?: string }
  ) => {
    const res = await apiClient.post(`/followups/${taskId}/complete`, payload)
    return res.data
  },
  rescheduleTask: async (
    taskId: string,
    payload: { new_scheduled_at: string; reason: string }
  ) => {
    const res = await apiClient.post(`/followups/${taskId}/reschedule`, payload)
    return res.data
  },
  runOverdueCheck: async () => {
    const res = await apiClient.post('/followups/run-overdue-check')
    return res.data
  },
}

export const aiApi = {
  generateMessage: async (payload: {
    lead_id: string
    objective: string
    language: 'en' | 'ta' | 'bilingual'
    channel?: string
    custom_instruction?: string
  }) => {
    const res = await apiClient.post('/ai/generate', payload)
    return res.data
  },
  getMessages: async (params?: { lead_id?: string; limit?: number }) => {
    const res = await apiClient.get('/ai/messages', { params })
    return res.data
  },
  editMessage: async (messageId: string, editedContent: string) => {
    const res = await apiClient.patch(`/ai/messages/${messageId}`, {
      edited_content: editedContent,
    })
    return res.data
  },
  approveMessage: async (messageId: string) => {
    const res = await apiClient.post(`/ai/messages/${messageId}/approve`)
    return res.data
  },
  getUsage: async () => {
    const res = await apiClient.get('/ai/usage')
    return res.data
  },
  getTemplates: async (language?: string) => {
    const res = await apiClient.get('/ai/templates', { params: { language } })
    return res.data
  },
  createTemplate: async (payload: {
    name: string
    category: string
    channel: string
    language: string
    template_text: string
    variables?: string[]
  }) => {
    const res = await apiClient.post('/ai/templates', payload)
    return res.data
  },
}

export const recoveryApi = {
  getOverview: async () => {
    const res = await apiClient.get('/recovery/overview')
    return res.data
  },
  getQueue: async (params?: {
    category?: string
    course?: string
    counsellor_id?: string
    source?: string
    min_score?: number
    max_score?: number
    search?: string
    page?: number
    page_size?: number
    sort_by?: string
    sort_order?: string
  }) => {
    const res = await apiClient.get('/recovery/queue', { params })
    return res.data
  },
  getLeadDetail: async (leadId: string) => {
    const res = await apiClient.get(`/recovery/leads/${leadId}`)
    return res.data
  },
  getAnalytics: async () => {
    const res = await apiClient.get('/recovery/analytics')
    return res.data
  },
  getRecommendation: async (leadId: string) => {
    const res = await apiClient.post(`/recovery/leads/${leadId}/recommendation`)
    return res.data
  },
  executeAction: async (leadId: string, payload: any) => {
    const res = await apiClient.post(`/recovery/leads/${leadId}/actions`, payload)
    return res.data
  },
  generateMessage: async (leadId: string, payload: any) => {
    const res = await apiClient.post(`/recovery/leads/${leadId}/generate-message`, payload)
    return res.data
  },
  getSummary: async () => {
    const res = await apiClient.get('/recovery/summary')
    return res.data
  },
  getMissedLeads: async (hours: number = 24) => {
    const res = await apiClient.get('/recovery/missed-leads', { params: { hours } })
    return res.data
  },
  getOverdueTasks: async () => {
    const res = await apiClient.get('/recovery/overdue-tasks')
    return res.data
  },
  getStalledLeads: async (days: number = 7) => {
    const res = await apiClient.get('/recovery/stalled-leads', { params: { days } })
    return res.data
  },
  getCounsellingAwaiting: async () => {
    const res = await apiClient.get('/recovery/counselling-awaiting')
    return res.data
  },
  generateTasks: async (payload: {
    lead_ids?: string[]
    category?: string
    assigned_to_id?: string
  }) => {
    const res = await apiClient.post('/recovery/generate-tasks', payload)
    return res.data
  },
  explainScore: async (leadId: string) => {
    const res = await apiClient.get(`/recovery/scores/${leadId}/explain`)
    return res.data
  },
  recalculateScore: async (leadId: string) => {
    const res = await apiClient.post(`/recovery/scores/${leadId}/recalculate`)
    return res.data
  },
}

export const notificationsApi = {
  list: async (unreadOnly = false): Promise<{ items: AppNotification[]; unread_count: number }> => {
    const res = await apiClient.get('/notifications', { params: { unread_only: unreadOnly } })
    return res.data
  },
  sync: async (): Promise<{ processed: number }> => {
    const res = await apiClient.post('/notifications/sync')
    return res.data
  },
  markRead: async (id: string): Promise<AppNotification> => {
    const res = await apiClient.post(`/notifications/${id}/read`)
    return res.data
  },
  markAllRead: async (): Promise<{ updated: number }> => {
    const res = await apiClient.post('/notifications/read-all')
    return res.data
  },
  getPreferences: async (): Promise<Record<string, boolean>> => {
    const res = await apiClient.get('/notifications/preferences')
    return res.data
  },
  updatePreferences: async (prefs: Record<string, boolean>): Promise<Record<string, boolean>> => {
    const res = await apiClient.patch('/notifications/preferences', prefs)
    return res.data
  },
}

export const reportsApi = {
  getExecutive: async () => {
    const res = await apiClient.get('/reports/executive')
    return res.data
  },
  getFunnel: async () => {
    const res = await apiClient.get('/reports/funnel')
    return res.data
  },
  getSources: async () => {
    const res = await apiClient.get('/reports/sources')
    return res.data
  },
  getCourses: async () => {
    const res = await apiClient.get('/reports/courses')
    return res.data
  },
  getCounsellors: async () => {
    const res = await apiClient.get('/reports/counsellors')
    return res.data
  },
  getDropReasons: async () => {
    const res = await apiClient.get('/reports/drop-reasons')
    return res.data
  },
  getRecoveryImpact: async () => {
    const res = await apiClient.get('/reports/recovery-impact')
    return res.data
  },
}



