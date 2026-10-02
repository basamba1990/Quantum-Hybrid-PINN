import { NextResponse } from 'next/server'
import { createClient } from '@supabase/supabase-js'

const requestTypes = new Set(['test', 'demo', 'pilot'])

function getSupabase() {
  const url = process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.SUPABASE_ANON_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY
  if (!url || !key) return null
  return createClient(url, key, { auth: { autoRefreshToken: false, persistSession: false } })
}

function clean(value: unknown, maxLength: number) {
  return typeof value === 'string' ? value.trim().slice(0, maxLength) : ''
}

export async function POST(request: Request) {
  try {
    const body = await request.json()

    // Honeypot silencieux pour limiter les soumissions automatisées.
    if (clean(body.website, 120)) return NextResponse.json({ ok: true })

    const firstName = clean(body.firstName, 80)
    const lastName = clean(body.lastName, 80)
    const email = clean(body.email, 160).toLowerCase()
    const phone = clean(body.phone, 60)
    const profession = clean(body.profession, 120)
    const organization = clean(body.organization, 160)
    const requestType = clean(body.requestType, 20)
    const subject = clean(body.subject, 180)
    const details = clean(body.details, 5000)
    const timeline = clean(body.timeline, 160)

    if (!firstName || !lastName || !email || !phone || !profession || !subject || details.length < 20 || !requestTypes.has(requestType) || body.consent !== true) {
      return NextResponse.json({ error: 'Merci de compléter les champs obligatoires et votre consentement.' }, { status: 400 })
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      return NextResponse.json({ error: 'Veuillez saisir une adresse email valide.' }, { status: 400 })
    }

    const supabase = getSupabase()
    if (!supabase) return NextResponse.json({ error: 'Le formulaire est temporairement indisponible.' }, { status: 503 })

    const { error } = await supabase.from('service_requests').insert({
      first_name: firstName,
      last_name: lastName,
      email,
      phone,
      profession,
      organization: organization || null,
      request_type: requestType,
      subject,
      details,
      timeline: timeline || null,
      status: 'new',
      source: 'pricing-page',
    })

    if (error) {
      console.error('service_requests insert failed:', error.message)
      return NextResponse.json({ error: 'La demande n’a pas pu être enregistrée. Réessayez dans quelques instants.' }, { status: 500 })
    }

    return NextResponse.json({ ok: true }, { status: 201 })
  } catch {
    return NextResponse.json({ error: 'Requête invalide.' }, { status: 400 })
  }
}
