import { NextRequest } from 'next/server'
import { proxyMeasurementTrace } from '@/lib/measurement-trace-proxy'

export const runtime = 'nodejs'
export const dynamic = 'force-dynamic'

type Context = { params: Promise<{ traceId: string }> }

export async function POST(request: NextRequest, context: Context) {
  const { traceId } = await context.params
  return proxyMeasurementTrace(request, `/v2/measurement-traces/${encodeURIComponent(traceId)}/execute`, 'POST')
}
