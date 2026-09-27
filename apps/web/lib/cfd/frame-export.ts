import type { CfdBufferDataset, CfdBufferField } from "./cfd-contract";
import { zipSync } from "fflate";

export type CfdFrameExportValidation = {
  canRender: boolean;
  canClaimValidated: boolean;
  issues: Array<string | { code: string; message: string; path?: string }>;
};

export type CfdFrameExportContext = {
  projectId?: string;
  analysisId?: string;
  selectedField?: string;
  isoValue?: number;
  imageWidth?: number;
  imageHeight?: number;
  validation: CfdFrameExportValidation;
  exportedAt?: string;
};

function summarizeField(field: CfdBufferField) {
  let min = Number.POSITIVE_INFINITY;
  let max = Number.NEGATIVE_INFINITY;
  for (const value of field.values) {
    if (value < min) min = value;
    if (value > max) max = value;
  }
  return {
    name: field.name,
    association: field.association,
    components: field.components,
    quantity: field.quantity,
    unit: field.unit,
    valueCount: field.values.length,
    min: Number.isFinite(min) ? min : null,
    max: Number.isFinite(max) ? max : null,
  };
}

export function createCfdFrameExportManifest(
  dataset: CfdBufferDataset,
  context: CfdFrameExportContext,
) {
  const frames = dataset.frames.map((frame, index) => {
    const availableFields = [...frame.pointData.keys(), ...frame.cellData.keys()];
    const renderedField = context.selectedField && availableFields.includes(context.selectedField)
      ? context.selectedField
      : availableFields[0] ?? null;
    return {
      index: index + 1,
      frameId: frame.frameId,
      timeSeconds: frame.time,
      image: cfdFrameImageName(index, frame.time),
      renderedField,
      fields: [
        ...Array.from(frame.pointData.values(), summarizeField),
        ...Array.from(frame.cellData.values(), summarizeField),
      ],
    };
  });

  return {
    schemaVersion: "cfd-frame-export.v1",
    packageType: "visualization-frames",
    exportedAt: context.exportedAt ?? new Date().toISOString(),
    projectId: context.projectId ?? null,
    analysisId: context.analysisId ?? null,
    dataset: {
      contractVersion: dataset.contractVersion,
      meshRevision: dataset.meshRevision,
      coordinateSystem: dataset.coordinateSystem,
      lengthUnit: dataset.lengthUnit,
      pointCount: dataset.pointCount,
      cellCount: dataset.cellCount,
      frameCount: frames.length,
      selectedField: context.selectedField ?? null,
      provenance: {
        solver: dataset.provenance.solver,
        solverVersion: dataset.provenance.solverVersion,
        calculationId: dataset.provenance.calculationId,
        sourceHash: dataset.provenance.sourceHash,
        generatedAt: dataset.provenance.generatedAt,
      },
      residuals: dataset.residuals ?? null,
      evidence: dataset.evidence,
    },
    validation: context.validation,
    rendering: {
      selectedField: context.selectedField ?? null,
      isoValue: context.isoValue ?? null,
      imageWidth: context.imageWidth ?? null,
      imageHeight: context.imageHeight ?? null,
      format: "image/png",
    },
    frameImages: frames,
    exportScope: {
      includesRenderedPngForEveryFrame: true,
      includesRawVtuOrFullMeshArrays: false,
      note: "PNG files are browser-rendered snapshots of the selected scalar field at each source frame time. The manifest records all available field names, units, associations, component counts and extrema. Raw VTU files are not included.",
    },
  };
}

export function cfdFrameImageName(index: number, time: number): string {
  const safeTime = time.toFixed(6).replace(/\./g, "_").replace(/-/g, "m");
  return `frames/frame-${String(index + 1).padStart(4, "0")}_t-${safeTime}s.png`;
}

export function createCfdFrameZip(files: Record<string, Uint8Array>): Uint8Array {
  return zipSync(files, { level: 1 });
}
