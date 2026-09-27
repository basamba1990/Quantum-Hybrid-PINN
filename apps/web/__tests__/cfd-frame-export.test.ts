import { describe, expect, test } from "vitest";
import { strToU8, unzipSync } from "fflate";
import type { CfdBufferDataset } from "@/lib/cfd/cfd-contract";
import { createCfdFrameExportManifest, createCfdFrameZip } from "@/lib/cfd/frame-export";

function makeDataset(): CfdBufferDataset {
  const field = {
    name: "p",
    association: "point" as const,
    components: 1,
    values: new Float32Array([-2, 0.5, 4]),
    unit: "m^2/s^2",
    quantity: "kinematic pressure",
  };
  const frame = (frameId: string, time: number) => ({
    frameId,
    time,
    points: new Float32Array([0, 0, 0]),
    cells: new Uint32Array([0]),
    offsets: new Uint32Array([0, 1]),
    cellTypes: new Uint8Array([1]),
    pointData: new Map([["p", field]]),
    cellData: new Map(),
  });
  return {
    contractVersion: "cfd-volume.v1",
    meshRevision: "revision/test",
    coordinateSystem: "cartesian",
    lengthUnit: "m",
    pointCount: 1,
    cellCount: 1,
    frames: [frame("f0", 0.01), frame("f1", 0.02)],
    boundarySets: new Map(),
    provenance: {
      solver: "pimpleFoam",
      solverVersion: "OpenFOAM 12",
      sourceHash: "a".repeat(64),
      calculationId: "case-001",
      generatedAt: "2026-09-26T00:00:00Z",
    },
    evidence: {
      meshGeometryAndTopology: true,
      fieldsAndUnits: true,
      namedBoundaries: false,
      solverProvenance: true,
      solverResiduals: false,
      referenceComparison: false,
      immutableHashes: true,
      calculatedTransientStates: false,
    },
    references: [],
  };
}

describe("CFD frame ZIP manifest", () => {
  test("includes every frame, its source time, field unit and actual extrema", () => {
    const manifest = createCfdFrameExportManifest(makeDataset(), {
      projectId: "project-1",
      analysisId: "analysis-2",
      selectedField: "p",
      exportedAt: "2026-09-27T00:00:00Z",
      validation: { canRender: true, canClaimValidated: false, issues: ["unvalidated"] },
    });

    expect(manifest.dataset.frameCount).toBe(2);
    expect(manifest.frameImages.map((frame) => frame.timeSeconds)).toEqual([0.01, 0.02]);
    expect(manifest.frameImages[0].image).toContain("frame-0001");
    expect(manifest.frameImages[0].renderedField).toBe("p");
    expect(manifest.frameImages[0].fields[0]).toMatchObject({ unit: "m^2/s^2", min: -2, max: 4 });
    expect(manifest.rendering).toMatchObject({ selectedField: "p", format: "image/png" });
    expect(manifest.validation.canClaimValidated).toBe(false);
    expect(manifest.exportScope.includesRawVtuOrFullMeshArrays).toBe(false);
  });

  test("creates a readable ZIP containing each frame image and its manifest", () => {
    const manifest = createCfdFrameExportManifest(makeDataset(), {
      selectedField: "p",
      validation: { canRender: true, canClaimValidated: false, issues: [] },
    });
    const entries = {
      [manifest.frameImages[0].image]: strToU8("frame-one"),
      [manifest.frameImages[1].image]: strToU8("frame-two"),
      "manifest.json": strToU8(JSON.stringify(manifest)),
    };
    const unzipped = unzipSync(createCfdFrameZip(entries));

    expect(Object.keys(unzipped).sort()).toEqual([
      "frames/frame-0001_t-0_010000s.png",
      "frames/frame-0002_t-0_020000s.png",
      "manifest.json",
    ]);
    expect(new TextDecoder().decode(unzipped["frames/frame-0002_t-0_020000s.png"])).toBe("frame-two");
    expect(JSON.parse(new TextDecoder().decode(unzipped["manifest.json"])).dataset.frameCount).toBe(2);
  });

  test("records absent project and analysis identifiers as null", () => {
    const manifest = createCfdFrameExportManifest(makeDataset(), {
      validation: { canRender: true, canClaimValidated: false, issues: [] },
    });
    expect(manifest.projectId).toBeNull();
    expect(manifest.analysisId).toBeNull();
  });
});
