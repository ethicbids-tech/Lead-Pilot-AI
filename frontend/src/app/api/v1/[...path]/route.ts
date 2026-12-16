import { NextRequest, NextResponse } from 'next/server'

const PROXY_TIMEOUT_MS = 50_000 // Accommodate Render Free cold-start wake-up (30-50s)
const MAX_BODY_BYTES = 6 * 1024 * 1024 // 6 MiB (supports 5 MiB CSV import + multipart overhead)

function jsonError(status: number, detail: string): NextResponse {
  return NextResponse.json({ detail }, { status })
}

function getValidatedBackendOrigin(): URL | null {
  const raw = process.env.BACKEND_INTERNAL_URL?.trim()
  if (!raw) return null
  try {
    const parsed = new URL(raw)
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return null
    }
    return parsed
  } catch {
    return null
  }
}

function validatePathSegments(segments: string[] | undefined): string[] | null {
  if (!segments || segments.length === 0) return null
  for (const seg of segments) {
    if (
      !seg ||
      seg === '.' ||
      seg === '..' ||
      seg.includes('..') ||
      seg.includes('\\') ||
      seg.includes('@') ||
      seg.includes(':')
    ) {
      return null
    }
  }
  return segments
}

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path?: string[] }> }
): Promise<NextResponse> {
  const backendBase = getValidatedBackendOrigin()
  if (!backendBase) {
    return jsonError(503, 'Backend proxy not configured')
  }

  const resolvedParams = await context.params
  const safeSegments = validatePathSegments(resolvedParams.path)
  if (!safeSegments) {
    return jsonError(400, 'Invalid API proxy path')
  }

  const encodedPath = safeSegments.map((s) => encodeURIComponent(s)).join('/')
  const basePath = backendBase.pathname.replace(/\/$/, '')
  const targetUrl = new URL(
    `${basePath}/api/v1/${encodedPath}${req.nextUrl.search}`,
    backendBase.origin
  )

  // Strict origin pin: never act as an open proxy
  if (targetUrl.origin !== backendBase.origin) {
    return jsonError(400, 'Invalid API proxy destination')
  }

  const method = req.method.toUpperCase()
  let bodyBuffer: ArrayBuffer | undefined
  if (method !== 'GET' && method !== 'HEAD') {
    bodyBuffer = await req.arrayBuffer()
    if (bodyBuffer.byteLength > MAX_BODY_BYTES) {
      return jsonError(413, 'Request body too large')
    }
  }

  const forwardHeaders = new Headers()
  for (const name of ['content-type', 'accept', 'authorization', 'cookie', 'x-csrf-token', 'x-request-id']) {
    const val = req.headers.get(name)
    if (val) forwardHeaders.set(name, val)
  }

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), PROXY_TIMEOUT_MS)
  const onAbort = () => controller.abort()
  req.signal?.addEventListener('abort', onAbort, { once: true })

  try {
    const upstream = await fetch(targetUrl.toString(), {
      method,
      headers: forwardHeaders,
      body: bodyBuffer && bodyBuffer.byteLength > 0 ? bodyBuffer : undefined,
      redirect: 'manual',
      signal: controller.signal,
    })

    const resHeaders = new Headers()
    const contentType = upstream.headers.get('content-type')
    if (contentType) resHeaders.set('content-type', contentType)

    const requestId = upstream.headers.get('x-request-id')
    if (requestId) resHeaders.set('x-request-id', requestId)

    const location = upstream.headers.get('location')
    if (location) {
      resHeaders.set(
        'location',
        location.startsWith(backendBase.origin)
          ? location.slice(backendBase.origin.length) || '/'
          : location
      )
    }

    const setCookies =
      typeof upstream.headers.getSetCookie === 'function'
        ? upstream.headers.getSetCookie()
        : []
    for (const sc of setCookies) {
      resHeaders.append('set-cookie', sc)
    }
    if (setCookies.length === 0) {
      const fallbackCookie = upstream.headers.get('set-cookie')
      if (fallbackCookie) resHeaders.append('set-cookie', fallbackCookie)
    }

    if (upstream.status === 204 || upstream.status === 205 || upstream.status === 304) {
      return new NextResponse(null, {
        status: upstream.status,
        headers: resHeaders,
      })
    }

    const payload = await upstream.arrayBuffer()
    return new NextResponse(payload, {
      status: upstream.status,
      headers: resHeaders,
    })
  } catch (err: unknown) {
    if (err instanceof Error && err.name === 'AbortError') {
      return jsonError(504, 'Upstream request timed out')
    }
    return jsonError(502, 'Upstream backend unavailable')
  } finally {
    clearTimeout(timer)
    req.signal?.removeEventListener('abort', onAbort)
  }
}

export const GET = proxyRequest
export const POST = proxyRequest
export const PUT = proxyRequest
export const PATCH = proxyRequest
export const DELETE = proxyRequest
export const OPTIONS = proxyRequest
