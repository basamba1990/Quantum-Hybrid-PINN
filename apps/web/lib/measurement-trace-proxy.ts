import { NextRequest, NextResponse } from 'next/server'
import { createClient } from '@/lib/supabase/server'

function backendUrl() {
  return (process.env.MEASUREMENT_TRACE_BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || '').replace(/\/$/, '')
}

export async function proxyMeasurementTrace(
  request: NextRequest,
  endpoint: string,
  method: 'GET' | 'POST',
) {
  const base = backendUrl()
  if (!base) return NextResponse.json({ error: 'Backend de traçabilité non configuré.' }, { status: 503 })

  const supabase = await createClient()
  const { data: { user }, error } = await supabase.auth.getUser()
  if (error || !user) return NextResponse.json({ error: 'Session absente ou expirée.' }, { status: 401 })

  const serviceToken = process.env.MEASUREMENT_TRACE_API_TOKEN
  if (!serviceToken) return NextResponse.json({ error: 'Proxy de traçabilité désactivé côté serveur.' }, { status: 503 })

  let body: Record<string, unknown> = {}
  if (method === 'POST') {
    try {
      const parsed: unknown = await request.json()
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error('Invalid body')
      body = parsed as Record<string, unknown>
    } catch {
      return NextResponse.json({ error: 'Corps JSON invalide.' }, { status: 400 })
    }
  }

  const url = new URL(`${base}${endpoint}`)
  if (method === 'GET') url.searchParams.set('owner_id', user.id)
  else body.owner_id = user.id

  try {
    const response = await fetch(url, {
      method,
      headers: {
        Authorization: `Bearer ${serviceToken}`,
        'X-Measurement-Trace-Token': serviceToken,
        ...(method === 'POST' ? { 'Content-Type': 'application/json' } : {}),
      },
      ...(method === 'POST' ? { body: JSON.stringify(body) } : {}),
      cache: 'no-store',
      signal: AbortSignal.timeout(30_000),
    })
    const payload = await response.json().catch(() => ({ error: 'Réponse backend non JSON.' }))
    return NextResponse.json(payload, { status: response.status })
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Erreur de communication avec le backend.'
    return NextResponse.json({ error: message, status: 'INCONCLUSIVE' }, { status: 502 })
  }
}
