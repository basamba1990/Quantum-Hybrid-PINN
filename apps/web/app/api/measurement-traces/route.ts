import { NextRequest } from 'next/server'
import { proxyMeasurementTrace } from '@/lib/measurement-trace-proxy'

export const runtime = 'nodejs'
export const dynamic = 'force-dynamic'

export async function POST(request: NextRequest) {
  return proxyMeasurementTrace(request, '/v2/measurements', 'POST')
}
