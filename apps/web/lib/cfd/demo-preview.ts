export const PCCV_DEMO_PREVIEW_BASE = "/cfd-demo/pccv-valve-preview";

/**
 * Select only the archived PCCV run whose VTU frames and solver evidence are
 * present in the repository. Synthetic LH2 preview assets are not simulation
 * results and must not be displayed as calculated output.
 */
export function resolveCfdDemoPreviewBase(projectText: string): string | null {
  return /PCCV/i.test(projectText) ? PCCV_DEMO_PREVIEW_BASE : null;
}
