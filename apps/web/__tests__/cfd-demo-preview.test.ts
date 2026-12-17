import { describe, expect, test } from "vitest";
import { PCCV_DEMO_PREVIEW_BASE, resolveCfdDemoPreviewBase } from "@/lib/cfd/demo-preview";

describe("scientific CFD demo asset selection", () => {
  test("uses the archived PCCV solver frames, not the provisional real-named folder", () => {
    expect(resolveCfdDemoPreviewBase("PCCV transient pilot")).toBe(PCCV_DEMO_PREVIEW_BASE);
    expect(PCCV_DEMO_PREVIEW_BASE).toBe("/cfd-demo/pccv-valve-preview");
  });

  test("does not expose a synthetic LH2 preview as calculated output", () => {
    expect(resolveCfdDemoPreviewBase("LH2 tank transient")).toBeNull();
  });

  test("does not assign the PCCV dataset to unrelated projects", () => {
    expect(resolveCfdDemoPreviewBase("generic transient case")).toBeNull();
  });
});
