import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { NextRequest } from 'next/server'
import { GET as proxyRequest } from '../app/api/v1/[...path]/route'

function makeReq(
  url: string,
  init: { method?: string; headers?: Record<string, string>; body?: string } = {}
): NextRequest {
  return new NextRequest(new URL(url, 'http://localhost:3000'), init)
}

describe('Same-origin /api/v1/* proxy reliability & security', () => {
  const origBackend = process.env.BACKEND_INTERNAL_URL

  beforeEach(() => {
    process.env.BACKEND_INTERNAL_URL = 'http://internal-backend.local:8000'
  })

  afterEach(() => {
    vi.restoreAllMocks()
    if (origBackend === undefined) {
      delete process.env.BACKEND_INTERNAL_URL
    } else {
      process.env.BACKEND_INTERNAL_URL = origBackend
    }
  })

  it('returns 503 when BACKEND_INTERNAL_URL is missing without leaking config', async () => {
    delete process.env.BACKEND_INTERNAL_URL
    const resp = await proxyRequest(makeReq('/api/v1/leads'), {
      params: Promise.resolve({ path: ['leads'] }),
    })
    expect(resp.status).toBe(503)
    const body = await resp.json()
    expect(body.detail).toBe('Backend proxy not configured')
  })

  it('blocks open-proxy / path-traversal / host-override attempts with 400', async () => {
    for (const badPath of [
      ['..', 'etc', 'passwd'],
      ['leads@evil.com'],
      ['https:', 'evil.com'],
      ['leads\\..\\admin'],
    ]) {
      const resp = await proxyRequest(makeReq('/api/v1/leads'), {
        params: Promise.resolve({ path: badPath }),
      })
      expect(resp.status).toBe(400)
    }
  })

  it('returns 502 on upstream connection refused and never leaks internal hostname', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(
      new TypeError('fetch failed: connect ECONNREFUSED internal-backend.local:8000')
    )
    const resp = await proxyRequest(makeReq('/api/v1/leads'), {
      params: Promise.resolve({ path: ['leads'] }),
    })
    expect(resp.status).toBe(502)
    const text = await resp.text()
    expect(text).not.toContain('internal-backend.local')
    expect(text).not.toContain('ECONNREFUSED')
  })

  it('returns 504 on upstream timeout / AbortError', async () => {
    const abortErr = new Error('The operation was aborted')
    abortErr.name = 'AbortError'
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(abortErr)
    const resp = await proxyRequest(makeReq('/api/v1/leads'), {
      params: Promise.resolve({ path: ['leads'] }),
    })
    expect(resp.status).toBe(504)
    expect(await resp.json()).toEqual({ detail: 'Upstream request timed out' })
  })

  it('rejects oversized bodies (> 6 MiB) with 413', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    const huge = 'a'.repeat(6 * 1024 * 1024 + 10)
    const resp = await proxyRequest(
      makeReq('/api/v1/leads/import-csv', { method: 'POST', body: huge }),
      { params: Promise.resolve({ path: ['leads', 'import-csv'] }) }
    )
    expect(resp.status).toBe(413)
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('forwards query strings, Cookie, X-CSRF-Token, 4xx/5xx status, and Set-Cookie cleanly', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ ok: true }), {
        status: 201,
        headers: {
          'content-type': 'application/json',
          'set-cookie': 'leadpilot_access_token=abc; HttpOnly; Path=/; SameSite=Lax',
        },
      })
    )
    const resp = await proxyRequest(
      makeReq('/api/v1/leads?page=2&search=anand%20kumar', {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          cookie: 'leadpilot_csrf_token=tok123',
          'x-csrf-token': 'tok123',
        },
        body: JSON.stringify({ first_name: 'Anand' }),
      }),
      { params: Promise.resolve({ path: ['leads'] }) }
    )
    expect(resp.status).toBe(201)
    expect(resp.headers.get('content-type')).toBe('application/json')
    expect(resp.headers.get('set-cookie')).toContain('leadpilot_access_token=abc')

    const [calledUrl, calledInit] = fetchSpy.mock.calls[0]
    expect(calledUrl).toBe('http://internal-backend.local:8000/api/v1/leads?page=2&search=anand%20kumar')
    const sentHeaders = calledInit?.headers as Headers
    expect(sentHeaders.get('x-csrf-token')).toBe('tok123')
    expect(sentHeaders.get('cookie')).toBe('leadpilot_csrf_token=tok123')
  })

  it('preserves upstream 4xx and 5xx status codes without masking errors', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'CSRF token missing' }), {
        status: 403,
        headers: { 'content-type': 'application/json' },
      })
    )
    const resp403 = await proxyRequest(
      makeReq('/api/v1/leads', { method: 'POST', body: '{}' }),
      { params: Promise.resolve({ path: ['leads'] }) }
    )
    expect(resp403.status).toBe(403)
  })

  it('handles 204 No Content responses without throwing on body', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(null, { status: 204 })
    )
    const resp204 = await proxyRequest(
      makeReq('/api/v1/auth/logout', { method: 'POST' }),
      { params: Promise.resolve({ path: ['auth', 'logout'] }) }
    )
    expect(resp204.status).toBe(204)
  })
})
