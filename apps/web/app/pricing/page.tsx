'use client'

import { FormEvent, useState } from 'react'
import Link from 'next/link'
import { ArrowRight, CheckCircle2, FlaskConical, Lightbulb, Rocket, ShieldCheck } from 'lucide-react'

const requestTypes = [
  {
    value: 'test',
    title: 'Test technique',
    description: 'Évaluer rapidement une fonctionnalité ou un cas de calcul.',
    icon: FlaskConical,
  },
  {
    value: 'demo',
    title: 'Démonstration',
    description: 'Voir QuantumPinn sur un besoin concret de votre équipe.',
    icon: Lightbulb,
  },
  {
    value: 'pilot',
    title: 'Cas pilote',
    description: 'Cadrer une expérimentation avec vos données et objectifs.',
    icon: Rocket,
  },
] as const

type FormState = {
  firstName: string
  lastName: string
  email: string
  phone: string
  profession: string
  organization: string
  requestType: string
  subject: string
  details: string
  timeline: string
  website: string
  consent: boolean
}

const initialForm: FormState = {
  firstName: '',
  lastName: '',
  email: '',
  phone: '',
  profession: '',
  organization: '',
  requestType: 'demo',
  subject: '',
  details: '',
  timeline: '',
  website: '',
  consent: false,
}

export default function PricingPage() {
  const [form, setForm] = useState<FormState>(initialForm)
  const [showForm, setShowForm] = useState(false)
  const [status, setStatus] = useState<'idle' | 'sending' | 'success' | 'error'>('idle')
  const [message, setMessage] = useState('')

  function updateField(field: keyof FormState, value: string | boolean) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function submitRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setStatus('sending')
    setMessage('')

    try {
      const response = await fetch('/api/service-requests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      const payload = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(payload.error || 'Impossible d’envoyer la demande.')
      setStatus('success')
      setMessage('Votre demande a bien été reçue. QuantumPinn vous recontactera prochainement.')
      setForm(initialForm)
    } catch (error) {
      setStatus('error')
      setMessage(error instanceof Error ? error.message : 'Une erreur est survenue.')
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-950 via-blue-950 to-slate-950 text-white">
      <nav className="sticky top-0 z-20 border-b border-blue-400/20 bg-slate-950/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="text-lg font-bold text-cyan-300">QuantumPinn</Link>
          <Link href="/" className="text-sm text-slate-300 transition hover:text-cyan-300">Retour à l’accueil</Link>
        </div>
      </nav>

      <section className="px-4 pb-16 pt-20 sm:px-6 sm:pt-28">
        <div className="mx-auto max-w-4xl text-center">
          <p className="mb-4 text-sm font-semibold uppercase tracking-[0.28em] text-cyan-300">QuantumPinn · Demande de service</p>
          <h1 className="text-4xl font-bold leading-tight sm:text-6xl">
            Parlons de votre besoin,
            <span className="block bg-gradient-to-r from-blue-300 via-cyan-300 to-blue-400 bg-clip-text text-transparent">pas d’un tarif standard.</span>
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 text-slate-300">
            Décrivez votre objectif de test, de démonstration ou de pilote. Nous adaptons la réponse à votre contexte scientifique, industriel et métier.
          </p>
          <button
            type="button"
            onClick={() => { setShowForm(true); setStatus('idle'); setMessage('') }}
            className="mt-9 inline-flex items-center gap-3 rounded-xl bg-cyan-400 px-7 py-4 font-bold text-slate-950 shadow-lg shadow-cyan-950/40 transition hover:-translate-y-0.5 hover:bg-cyan-300"
          >
            Demander un service <ArrowRight size={19} />
          </button>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-5 px-4 pb-16 sm:px-6 md:grid-cols-3">
        {requestTypes.map(({ value, title, description, icon: Icon }) => (
          <button
            key={value}
            type="button"
            onClick={() => { updateField('requestType', value); setShowForm(true) }}
            className={`rounded-2xl border p-6 text-left transition hover:-translate-y-1 hover:border-cyan-300/60 hover:bg-white/10 ${form.requestType === value ? 'border-cyan-300/60 bg-cyan-400/10' : 'border-white/10 bg-white/[0.04]'}`}
          >
            <Icon className="mb-5 text-cyan-300" size={27} />
            <h2 className="text-xl font-bold">{title}</h2>
            <p className="mt-2 text-sm leading-6 text-slate-400">{description}</p>
            <span className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-cyan-300">Choisir ce besoin <ArrowRight size={15} /></span>
          </button>
        ))}
      </section>

      {showForm && (
        <section id="service-request" className="mx-auto max-w-4xl scroll-mt-24 px-4 pb-20 sm:px-6">
          <div className="rounded-3xl border border-cyan-300/25 bg-slate-900/80 p-6 shadow-2xl shadow-blue-950/30 sm:p-9">
            <div className="mb-8 flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-semibold uppercase tracking-widest text-cyan-300">Votre demande</p>
                <h2 className="mt-2 text-3xl font-bold">Dites-nous comment QuantumPinn peut vous aider</h2>
              </div>
              <button type="button" onClick={() => setShowForm(false)} className="text-sm text-slate-400 hover:text-white">Fermer</button>
            </div>

            {status === 'success' ? (
              <div className="rounded-2xl border border-emerald-400/30 bg-emerald-400/10 p-6 text-emerald-100">
                <CheckCircle2 className="mb-3 text-emerald-300" size={28} />
                <p className="font-semibold">{message}</p>
                <button type="button" onClick={() => { setStatus('idle'); setMessage('') }} className="mt-5 text-sm underline">Envoyer une autre demande</button>
              </div>
            ) : (
              <form onSubmit={submitRequest} className="space-y-6">
                <div className="grid gap-5 sm:grid-cols-2">
                  {([
                    ['firstName', 'Prénom', 'Jean', true],
                    ['lastName', 'Nom', 'Dupont', true],
                    ['email', 'Email professionnel', 'jean@entreprise.com', true],
                    ['phone', 'Téléphone', '+33 6 00 00 00 00', true],
                    ['profession', 'Profession / fonction', 'Ingénieur R&D', true],
                    ['organization', 'Organisation', 'Nom de votre organisation', false],
                  ] as const).map(([field, label, placeholder, required]) => (
                    <label key={field} className="space-y-2 text-sm text-slate-300">
                      <span>{label}{required ? ' *' : ''}</span>
                      <input required={Boolean(required)} type={field === 'email' ? 'email' : 'text'} value={String(form[field as keyof FormState])} onChange={(event) => updateField(field as keyof FormState, event.target.value)} placeholder={String(placeholder)} className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/70" />
                    </label>
                  ))}
                </div>

                <div className="grid gap-5 sm:grid-cols-2">
                  <label className="space-y-2 text-sm text-slate-300"><span>Type de besoin *</span><select required value={form.requestType} onChange={(event) => updateField('requestType', event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800 px-4 py-3 text-white outline-none focus:border-cyan-300/70">{requestTypes.map((item) => <option key={item.value} value={item.value}>{item.title}</option>)}</select></label>
                  <label className="space-y-2 text-sm text-slate-300"><span>Délai ou échéance souhaitée</span><input value={form.timeline} onChange={(event) => updateField('timeline', event.target.value)} placeholder="Ex. ce mois-ci, avant juillet…" className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/70" /></label>
                </div>
                <label className="block space-y-2 text-sm text-slate-300"><span>Objet de la demande *</span><input required value={form.subject} onChange={(event) => updateField('subject', event.target.value)} placeholder="Ex. Pilote de simulation thermique LH₂" className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/70" /></label>
                <label className="block space-y-2 text-sm text-slate-300"><span>Décrivez votre besoin *</span><textarea required minLength={20} rows={5} value={form.details} onChange={(event) => updateField('details', event.target.value)} placeholder="Contexte, données disponibles, résultat attendu, contraintes…" className="w-full resize-y rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/70" /></label>
                <input aria-hidden="true" tabIndex={-1} autoComplete="off" value={form.website} onChange={(event) => updateField('website', event.target.value)} className="hidden" />
                <label className="flex items-start gap-3 text-sm text-slate-400"><input required type="checkbox" checked={form.consent} onChange={(event) => updateField('consent', event.target.checked)} className="mt-1 accent-cyan-400" /> <span>J’accepte que QuantumPinn utilise ces informations pour traiter ma demande et me recontacter au sujet de ce service. *</span></label>
                {status === 'error' && <p className="rounded-xl border border-red-400/30 bg-red-400/10 px-4 py-3 text-sm text-red-200">{message}</p>}
                <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center"><p className="flex items-center gap-2 text-xs text-slate-500"><ShieldCheck size={16} className="text-cyan-300" /> Vos informations restent liées à cette demande.</p><button disabled={status === 'sending'} className="rounded-xl bg-cyan-400 px-6 py-3 font-bold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-wait disabled:opacity-60">{status === 'sending' ? 'Envoi en cours…' : 'Envoyer ma demande'}</button></div>
              </form>
            )}
          </div>
        </section>
      )}

      <footer className="border-t border-blue-400/20 bg-slate-950 px-4 py-10 text-center text-sm text-slate-500"><p>© 2026 QuantumPinn. Une réponse adaptée à chaque besoin.</p></footer>
    </main>
  )
}
