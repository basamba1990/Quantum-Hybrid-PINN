'use client'

import { useState } from 'react'
import type { ChangeEvent } from 'react'
import { UploadCloud, ShieldCheck, AlertTriangle, CheckCircle2 } from 'lucide-react'
import { toast } from 'sonner'
import { createClient } from '@/lib/supabase/client'

export type CfdImportResponse = {
  analysisId?: string
  analysis_id?: string
  datasetId?: string
  dataset_id?: string
  projectId?: string
  project_id?: string
  meshRevision?: string
  pointCount?: number
  cellCount?: number
  frameCount?: number
  status?: string
  artifactHashes?: { sidecar: string; frames: Record<string, string> }
  error?: string
  detail?: string
}

type Props = {
  caseId: string
  projectId?: string
  analysisId?: string
  onBeforeImport?: () => Promise<string>
  onImported?: (result: CfdImportResponse) => void
}

const MAX_FILE_BYTES = 50 * 1024 * 1024
const IMPORT_TIMEOUT_MS = 240_000

type SignedUpload = { role: 'frame' | 'sidecar'; name: string; path: string; signedUrl: string; token: string; size: number }
type UploadSession = { sessionId: string; bucket: string; uploads: SignedUpload[] }

async function responsePayload(response: Response): Promise<CfdImportResponse & { error?: string; detail?: string }> {
  const text = await response.text()
  try {
    return JSON.parse(text) as CfdImportResponse & { error?: string; detail?: string }
  } catch {
    return { error: `The server returned a non-JSON response (HTTP ${response.status}).` }
  }
}

export function CFDImportForm({ caseId, projectId, analysisId, onBeforeImport, onImported }: Props) {
  const [vtuFiles, setVtuFiles] = useState<File[]>([])
  const [sidecar, setSidecar] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<CfdImportResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [sidecarCaseId, setSidecarCaseId] = useState<string | null>(null)

  function selectVtu(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? [])
    if (!files.length) return
    const invalid = files.find(
      file => !file.name.toLowerCase().endsWith('.vtu') || file.size === 0 || file.size > MAX_FILE_BYTES,
    )
    if (invalid) {
      setError(`VTU file rejected: ${invalid.name}. A .vtu extension and a maximum size of 50 MiB are required.`)
      setVtuFiles([])
      return
    }
    setError(null)
    setResult(null)
    setVtuFiles(files)
  }

  function selectSidecar(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.json') || file.size === 0 || file.size > MAX_FILE_BYTES) {
      setError('Sidecar rejected: a non-empty JSON file of 50 MiB maximum is required.')
      setSidecar(null)
      return
    }
    setError(null)
    setResult(null)
    setSidecar(file)
    void file.text().then(text => {
      try {
        const metadata = JSON.parse(text) as { caseId?: unknown }
        setSidecarCaseId(typeof metadata.caseId === 'string' && metadata.caseId.trim() ? metadata.caseId.trim() : null)
      } catch {
        setSidecarCaseId(null)
      }
    })
  }

  async function submit() {
    setError(null)
    setResult(null)
    let importCaseId = caseId.trim()
    if (!caseId.trim()) {
      setError('Enter the project or scenario identifier first.')
      return
    }
    if (!vtuFiles.length || !sidecar) {
      setError('Select at least one VTU frame and its JSON sidecar.')
      return
    }
    try {
      const sidecarMetadata = JSON.parse(await sidecar.text()) as { caseId?: unknown }
      const declaredCaseId = typeof sidecarMetadata.caseId === 'string' ? sidecarMetadata.caseId.trim() : ''
      if (!declaredCaseId) {
        throw new Error('The sidecar must declare a non-empty caseId before upload.')
      }
      // The project identifier and the CFD artifact's caseId are distinct
      // namespaces. Persist the exact identifier declared by the sidecar.
      importCaseId = declaredCaseId
    } catch (caught) {
      const message = caught instanceof SyntaxError
        ? 'Sidecar rejected: invalid JSON.'
        : caught instanceof Error
          ? caught.message
          : 'Sidecar validation failed.'
      setError(message)
      toast.error(message)
      return
    }
    setBusy(true)
    let ensuredProjectId = projectId
    try {
      ensuredProjectId = ensuredProjectId ?? await onBeforeImport?.()
    } catch (caught) {
      const message = caught instanceof Error ? caught.message : 'Unable to create the project before CFD import.'
      setError(message)
      toast.error(message)
      setBusy(false)
      return
    }
    if (!ensuredProjectId) {
      setError('The project must be created before the CFD dataset can be persisted.')
      setBusy(false)
      return
    }

    try {
      let ensuredAnalysisId = analysisId
      if (!ensuredAnalysisId) {
        const supabase = createClient()
        const { data: { user }, error: userError } = await supabase.auth.getUser()
        if (userError || !user) throw new Error('Supabase session is missing or expired.')
        const { data: analysis, error: analysisError } = await supabase
          .from('analyses')
          .insert({ project_id: ensuredProjectId, user_id: user.id, title: `CFD import: ${importCaseId}`, description: 'Analysis created for the verified CFD artifact import.', analysis_type: 'cfd_import', status: 'pending' })
          .select('id')
          .single()
        if (analysisError || !analysis?.id) throw new Error(`CFD analysis creation failed: ${analysisError?.message ?? 'missing identifier'}`)
        ensuredAnalysisId = analysis.id
      }
      const sessionResponse = await fetch('/api/cfd/upload-session', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({
          caseId: importCaseId,
          projectId: ensuredProjectId,
          analysisId: ensuredAnalysisId,
          files: vtuFiles.map(file => ({ name: file.name, size: file.size, contentType: file.type || 'application/xml' })),
          sidecar: { name: sidecar.name, size: sidecar.size, contentType: sidecar.type || 'application/json' },
        }),
      })
      const sessionPayload = await responsePayload(sessionResponse) as UploadSession & { error?: string; detail?: string }
      if (!sessionResponse.ok || !sessionPayload.sessionId || !Array.isArray(sessionPayload.uploads)) {
        throw new Error(sessionPayload.error || sessionPayload.detail || `Upload session rejected (HTTP ${sessionResponse.status}).`)
      }

      const framesByName = new Map(vtuFiles.map(file => [file.name, file]))
      for (const upload of sessionPayload.uploads) {
        const file = upload.role === 'sidecar' ? sidecar : framesByName.get(upload.name)
        if (!file) throw new Error(`Signed upload response references an unknown file: ${upload.name}`)
        const contentType = upload.role === 'sidecar' ? 'application/json' : 'application/xml'
        const uploadBody = await file.arrayBuffer()
        const controller = new AbortController()
        const timeout = window.setTimeout(() => controller.abort(), 120_000)
        let uploadResponse: Response
        try {
          if (!upload.signedUrl) throw new Error(`Signed upload response is missing its canonical URL for ${upload.name}`)
          uploadResponse = await fetch(upload.signedUrl, {
            method: 'PUT',
            headers: { 'content-type': contentType, 'cache-control': '3600', 'x-upsert': 'false' },
            body: uploadBody,
            signal: controller.signal,
          })
        } catch (caught) {
          if (caught instanceof DOMException && caught.name === 'AbortError') throw new Error(`Direct Storage upload timed out for ${upload.name}.`)
          throw caught
        } finally {
          window.clearTimeout(timeout)
        }
        if (!uploadResponse.ok) {
          const detail = (await uploadResponse.text()).slice(0, 300)
          throw new Error(`Direct Storage upload failed for ${upload.name} (HTTP ${uploadResponse.status}): ${detail}`)
        }
      }

      const controller = new AbortController()
      const timeout = window.setTimeout(() => controller.abort(), IMPORT_TIMEOUT_MS)
      let response: Response
      try {
        response = await fetch('/api/cfd/import-storage', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({
            caseId: importCaseId,
            projectId: ensuredProjectId,
            analysisId: ensuredAnalysisId,
            sessionId: sessionPayload.sessionId,
            bucket: sessionPayload.bucket,
            files: sessionPayload.uploads.filter(upload => upload.role === 'frame').map(({ name, path, size }) => ({ name, path, size })),
            sidecar: sessionPayload.uploads.find(upload => upload.role === 'sidecar'),
          }),
          signal: controller.signal,
        })
      } catch (caught) {
        if (caught instanceof DOMException && caught.name === 'AbortError') {
          throw new Error('CFD import timed out after 240 seconds. Check Render logs and CFD_IMPORT_API_TOKEN/SUPABASE_SERVICE_ROLE_KEY configuration.')
        }
        throw caught
      } finally {
        window.clearTimeout(timeout)
      }
      const payload = await responsePayload(response)
      if (!response.ok) {
        throw new Error(payload.error || payload.detail || `Import rejected (HTTP ${response.status}).`)
      }
      const normalizedPayload: CfdImportResponse = {
        ...payload,
        analysisId: payload.analysisId ?? payload.analysis_id,
        datasetId: payload.datasetId ?? payload.dataset_id,
        projectId: payload.projectId ?? payload.project_id,
      }
      setResult(normalizedPayload)
      onImported?.(normalizedPayload)
      toast.success(`Dataset imported: ${normalizedPayload.analysisId ?? 'identifier unavailable'}`)
    } catch (caught) {
      const message = caught instanceof Error ? caught.message : 'CFD import failed.'
      setError(message)
      toast.error(message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div role="form" aria-label="Import a CFD artifact" className="space-y-5 rounded-2xl border border-white/10 bg-white/[0.03] p-6">
      <div className="flex items-start gap-3">
        <UploadCloud className="mt-0.5 h-5 w-5 text-cyan-300" />
        <div>
          <h2 className="font-semibold text-white">Import a CFD artifact</h2>
          <p className="mt-1 text-xs leading-5 text-slate-400">
            The server computes SHA-256 hashes, reads cell connectivity and rejects missing units or evidence.
            Import never creates scientific certification.
          </p>
        </div>
      </div>

      <label className="block text-sm text-slate-300">
        Frames VTU
        <input className="mt-2 block w-full text-sm text-slate-300" type="file" accept=".vtu" multiple onChange={selectVtu} disabled={busy} />
        <span className="mt-1 block text-xs text-slate-500">{vtuFiles.length ? `${vtuFiles.length} frame(s) selected` : 'The same topology is required for every frame'}</span>
      </label>

      <label className="block text-sm text-slate-300">
        Contract sidecar
        <input className="mt-2 block w-full text-sm text-slate-300" type="file" accept="application/json,.json" onChange={selectSidecar} disabled={busy} />
        <span className="mt-1 block text-xs text-slate-500">The sidecar must declare the exact hash of every frame.</span>
      </label>

      {sidecar && <div className="text-xs text-slate-400">CFD case ID from sidecar: <code className="text-cyan-200">{sidecarCaseId ?? 'unavailable — check the JSON'}</code> · independent from the project identifier.</div>}

      <div className="flex items-start gap-2 border border-amber-400/20 bg-amber-400/5 p-3 text-xs leading-5 text-amber-100">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
        <span>A synthetic dataset remains `STRUCTURAL_TEST_UNVALIDATED`, even when its mesh is readable.</span>
      </div>

      <button type="button" onClick={() => void submit()} disabled={busy || !caseId.trim() || !vtuFiles.length || !sidecar} className="inline-flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-40">
        <UploadCloud className="h-4 w-4" />
        {busy ? 'Verifying and persisting…' : 'Import and verify'}
      </button>

      {error && <div role="alert" className="flex items-start gap-2 border border-red-400/30 bg-red-400/10 p-3 text-sm text-red-100"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{error}</div>}
      {result && <div className="space-y-1 border border-emerald-400/30 bg-emerald-400/10 p-3 text-sm text-emerald-100"><div className="flex items-center gap-2 font-semibold"><CheckCircle2 className="h-4 w-4" />Import confirmed — status {result.status}</div><div>Analysis ID : <code>{result.analysisId}</code></div><div>Mesh revision : <code>{result.meshRevision}</code></div><div>{result.pointCount} points · {result.cellCount} cells · {result.frameCount} frame(s)</div></div>}
    </div>
  )
}
