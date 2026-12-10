'use client'

import { use, useEffect, useState } from 'react'

type TraceRecord = {
  trace_id: string
  status: string
  classification: string
  event_chain_valid: boolean
  synthetic: boolean
  measurement?: {
    source_id?: string
    measurement_id?: string
    original_value?: number
    original_unit?: string
    observed_at?: string
    received_at?: string
    source_metadata?: Record<string, unknown>
    transformation?: { normalized_value?: number; normalized_unit?: string }
    quality?: { status?: string; checks?: string[] }
  }
  model_version?: string | null
  model_configuration?: Record<string, unknown> | null
  run_id?: string | null
  input_sha256?: string | null
  consumed_input_sha256?: string | null
  output?: Record<string, unknown> | null
  output_sha256?: string | null
  evidence_events?: Array<{ sequence: number; event_type: string; event_hash: string }>
  missing_evidence?: string[]
}

export default function MeasurementTraceOperatorPage({ params }: { params: Promise<{ traceId: string }> }) {
  const { traceId } = use(params)
  const [record, setRecord] = useState<TraceRecord | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    fetch(`/api/measurement-traces/${encodeURIComponent(traceId)}/operator`, { cache: 'no-store' })
      .then(async (response) => {
        const payload = await response.json()
        if (!response.ok) throw new Error(payload?.detail?.message || payload?.error || 'Lecture de la trace impossible.')
        return payload as TraceRecord
      })
      .then((payload) => { if (active) setRecord(payload) })
      .catch((cause) => { if (active) setError(cause instanceof Error ? cause.message : 'Erreur inconnue.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [traceId])

  const verified = record?.status === 'VERIFIED_SOFTWARE_TRACE'
  return (
    <main className="mx-auto max-w-4xl space-y-6 p-6 text-slate-100">
      <header>
        <p className="text-sm uppercase tracking-widest text-slate-400">Registre de traçabilité</p>
        <h1 className="mt-2 text-2xl font-semibold">Mesure vers exécution modèle</h1>
        <p className="mt-1 break-all font-mono text-xs text-slate-400">Trace ID : {traceId}</p>
      </header>

      {loading && <p role="status">Chargement du reçu opérateur…</p>}
      {error && <p role="alert" className="rounded border border-red-700 p-4">{error} — état : INCONCLUSIVE</p>}
      {record && (
        <>
          <section aria-label="Statut de vérification" className={`rounded-lg border p-4 ${verified ? 'border-emerald-700 bg-emerald-950/40' : 'border-amber-700 bg-amber-950/40'}`}>
            <h2 className="font-semibold">{verified ? 'Trace logicielle vérifiée' : `Résultat : ${record.status}`}</h2>
            <p className="mt-1 text-sm">Classification : {record.classification}. Ce statut décrit la preuve logicielle de cette trace, pas une validation physique ou une connexion industrielle.</p>
            <p className="mt-1 text-sm">Intégrité de la chaîne d’événements : {record.event_chain_valid ? 'valide' : 'invalide'}</p>
            {record.synthetic && <p className="mt-2 text-sm font-semibold text-amber-300">Données synthétiques de test — ne pas interpréter comme mesure industrielle.</p>}
            {!!record.missing_evidence?.length && <p className="mt-2 text-sm">Preuves manquantes : {record.missing_evidence.join(', ')}</p>}
          </section>

          <section className="grid gap-4 rounded-lg border border-slate-700 p-4 sm:grid-cols-2">
            <div><h2 className="font-semibold">Mesure source</h2><dl className="mt-2 space-y-1 text-sm">
              <div>Source : {record.measurement?.source_id || 'N/D'}</div>
              <div>Mesure : {record.measurement?.measurement_id || 'N/D'}</div>
              <div>Valeur reçue : {record.measurement?.original_value ?? 'N/D'} {record.measurement?.original_unit || ''}</div>
      <div>Observée : {record.measurement?.observed_at || 'N/D'}</div>
              <div>Reçue : {record.measurement?.received_at || 'N/D'}</div>
              <div>Qualité : {record.measurement?.quality?.status || 'N/D'}</div>
              <div>Entrée normalisée : {record.measurement?.transformation?.normalized_value ?? 'N/D'} {record.measurement?.transformation?.normalized_unit || ''}</div>
            </dl></div>
            <div><h2 className="font-semibold">Exécution modèle</h2><dl className="mt-2 space-y-1 break-all text-sm">
              <div>Version : {record.model_version || 'N/D'}</div>
              <div>Run ID : {record.run_id || 'N/D'}</div>
              <div>Hash transmis : {record.input_sha256 || 'N/D'}</div>
              <div>Hash consommé : {record.consumed_input_sha256 || 'N/D'}</div>
              <div>Hash sortie : {record.output_sha256 || 'N/D'}</div>
              <div>Configuration : <pre className="mt-1 overflow-auto text-xs">{JSON.stringify(record.model_configuration ?? {}, null, 2)}</pre></div>
            </dl></div>
          </section>

          {record.measurement?.source_metadata && <section className="rounded-lg border border-slate-700 p-4"><h2 className="font-semibold">Métadonnées de la source</h2><pre className="mt-2 overflow-auto text-xs">{JSON.stringify(record.measurement.source_metadata, null, 2)}</pre></section>}

          {record.output && <section className="rounded-lg border border-slate-700 p-4"><h2 className="font-semibold">Sortie affichée</h2><pre className="mt-2 overflow-auto text-xs">{JSON.stringify(record.output, null, 2)}</pre></section>}
          <section className="rounded-lg border border-slate-700 p-4"><h2 className="font-semibold">Événements de preuve</h2><ol className="mt-2 space-y-1 text-sm">{record.evidence_events?.map((event) => <li key={event.sequence} className="break-all">#{event.sequence} {event.event_type} · SHA-256 {event.event_hash}</li>)}</ol></section>
        </>
      )}
    </main>
  )
}
