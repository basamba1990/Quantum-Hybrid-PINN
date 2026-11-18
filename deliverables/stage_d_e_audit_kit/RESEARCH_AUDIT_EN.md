# In-depth review of `research/` — 19 subdirectories

**Repository examined:** `basamba1990/Quantum-Hybrid-PINN`, branch `main`, observed HEAD `84b2e15`.
**Scope:** 19 first-level directories under `research/`, readable source, READMEs, validators, CSVs, sidecars, images and manifests.
**Method:** structured read-only review by subdirectory. No solver, test, validator, binary archive, or command from these projects was executed by this review. `PASS` labels and balances cited below are declarations present in files unless explicitly stated otherwise. The Stage D/E report separately covers tests actually executed in that one subproject during this task.

## Executive summary

The 19 directories comprise prototypes, property tables, operator tests, declared results, and research components; they do not demonstrate one end-to-end integrated and validated solver. Topics include Euler/HLL, hydrogen properties, real EOS, VOF/PLIC, Schrage, thermal exchange, RANS/AMR, conjugate conduction, and comparison with LH₂ data. Several READMEs explicitly state that components remain unconnected.

The most common checks are smoke tests: file existence/format, finite or positive fields, volume-fraction bounds, sidecar-reported balances, synthetic AMR cases, textual `PASS` statuses, and pre-existing figures. They verify artifact structure or toy identities; by themselves, they do not demonstrate equation integration, numerical convergence, or physical validity. This review did not recompute the 19 projects. The separate Stage D/E report describes the tests actually run in that subproject only.

## Cross-project conclusions

- **EOS:** multiple paths coexist—ideal gas, interpolated CoolProp tables, direct CoolProp calls, real-EOS adapters, and an equilibrium two-phase closure. Sound-speed and transport-property choices are not uniform. Some directories explicitly reject two-phase states; others interpolate mixture properties or prescribe the interface.
- **Interface and phase change:** VOF, PLIC, Schrage, and thermal balances exist in several separate prototypes. They do not establish a universal coupled evolution of mass, momentum, energy, and volume occupation in a compressible solver.
- **AMR/RANS:** inspected cases are primarily toy turbulence source updates, simple prolongation/restriction, and synthetic fluxes; they do not prove compressible RANS with nonuniform refinement and effective reflux of physical fluxes.
- **LH₂ validation:** the public-validation directory contains seven summary/transcribed cases and digitization/comparison tools, but lacks paired raw pressure-time data and simulation series needed for pointwise validation; its status file explicitly marks that comparison blocked by missing data.
- **Conservation:** several zero balances are algebraically constructed through latent-energy bookkeeping, replication/averaging operators, or synthetic fluxes. Conservation in those cases is not independent validation of a complete physical model.
- **Reproducibility:** several scripts delete or overwrite their result directory when run. A `PASS` string in a sidecar or a print statement alone does not prove that the reviewed source version generated the files.

## Subdirectory-by-subdirectory review

### 1. `compressible_mono_phase`
Three 1D variants are documented: ideal-gas Euler/HLL, viscous-conductive Sod tube, and single-phase ParaHydrogen using a tabulated EOS. CSVs, metadata, validators, and VTK/PVD outputs are present. Near-machine-precision balances are recorded but were not reproduced by this review. The hydrogen variant uses an ideal-gas-like HLL wave-speed estimate (`gamma=1.4`) alongside properties from a tabulated EOS; the validity of this approximation is not demonstrated. Its referenced EOS modules are in a neighboring directory.

### 2. `compressible_vof_schrage`
A 24×24 2D VOF–PLIC–Schrage prototype with an ideal-gas main branch and a separate real-EOS candidate. The prototype’s PASS outputs are sidecar declarations. `REAL7_INTEGRATION_STATUS.md` says the real-EOS candidate stops after its first HLL/CSF flux when energy/density evolve without a thermodynamically consistent `alpha` update. No production-ready turbulence closure, hierarchical AMR, or experimental validation is shown; some scripts delete results at startup.

### 3. `coupled_rans_amr`
The script updates only `rho*k` and `rho*epsilon` source terms on a uniform state; mass, momentum, energy, and `alpha` remain fixed. Initial production is zero for the uniform field. Prolongation, restriction, and reflux are tested by replication/averaging and synthetic fluxes, without physical-flux divergence or an applied reflux correction to the state. Its sidecar and validator do not demonstrate a coupled AMR calculation.

### 4. `fortran_fdm_jet`
Fortran scalar advection-diffusion on a rectilinear grid, with four VTR/PVD frames. The README says this is not Navier–Stokes or a multiphase solver. `STATUS=PASS`, 4,498 steps, and metadata are present but were not reproduced. The validator rewrites the PVD; no independent reference comparison or convergence study is provided.

### 5. `hydrogen_eos_general`
CoolProp generator and ParaHydrogen `T,rho` table with Fortran interpolation and `rho,e` inversion. The README classifies this as a tabulated approximation, not an analytic EOS. CSV two-phase points may contain nonphysical properties such as `Cp` or viscosity; the validator explicitly excludes two-phase data from its positivity checks. The interpolated phase code comes from one cell corner and is not interpolated. Tests were not run by this review.

### 6. `interface_energy_balance`
A small local conductive/latent heat balance with `T_i` solved by CoolProp bisection; CSV and sidecar contain the same declared numerical values and a small residual. The README says boundary-layer lengths are benchmark parameters and that there is no compressible energy equation, wall conduction, or accommodation calibration. The figure and validator’s status are supplied artifacts, not independent validation.

### 7. `lh2_public_validation`
Seven summary cases associated with NASA/K-Site Table 1, plus digitization and time-series comparison tools. Raw NASA pressure-time series and paired simulation series are missing; the status file explicitly marks pointwise comparison blocked. References identify the report as 1991 in some places and 1992 elsewhere; the directory does not resolve this inconsistency.

### 8. `multiphase_conservative_prototype`
Separate 1D checks for upwind volume-fraction advection, prescribed mass transfer, mixing-length turbulent viscosity, and scalar AMR splitting. The frames show numerical spreading of the initial step. AMR is limited to split/average operations; there is no LH₂/GH₂ thermodynamic model, multidimensional PLIC, CSF, or compressible coupling. Its PASS balances do not validate a complete physical model.

### 9. `para_properties`
A 73-temperature ParaHydrogen saturation-property table, CoolProp generator, and Fortran interpolator. No README or detailed dependency/version provenance is present. The CSV header is space-separated whereas data rows are comma-separated, potentially confusing CSV readers. The Fortran test prints `PASS` without detailed numerical assertions; no independent test execution result exists.

### 10. `plic_geometric_advection`
2D geometric volume-fraction transport with PLIC reconstruction, periodic directional sweeps, and clipping of `alpha` to `[0,1]`. Seven frames and a contact sheet are present; the sidecar declares mass conservation. The image nevertheless shows visible degradation of the disk shape over time, not quantified by a shape metric. Clipping can in general change conservation; no convergence or advection reference comparison is provided. The script deletes regular files in the results directory before regeneration.

### 11. `rans_amr_verification`
An isolated 1D `k–epsilon` source update with periodic diffusion and a small scalar AMR exercise. Reflux compares chosen values and restriction compares sums; these are not conservative fluxes from a multiphase solver. Explicit updates reuse already updated `k` in the epsilon equation. No integration or experimental validation is shown; the validator checks sidecar numbers.

### 12. `real_eos_hll`
Seven-component HLL adapter with internal-energy inversion, an equilibrium two-phase closure, and a reflux correction. It depends on EOS modules in neighboring directories. Sound speed is estimated by a numerical isothermal pressure derivative, described as a guard rather than a complete thermodynamic closure. CSF acts on momentum; energy power is left to the caller. No results or tests were executed in this review.

### 13. `real_hydrogen_eos`
CoolProp ParaHydrogen/OrthoHydrogen interface and two-phase mixture interpolation by mass quality; mixture transport properties are absent. The README says the interface is not connected to HLL fluxes and that `rho,e` inversion and two-phase behavior still need dedicated integration. Supercritical classification depends mainly on `T>=Tcrit`. A small phase test is present, not run by this review.

### 14. `schrage_phase_change`
A Hertz–Knudsen–Schrage flux and toy mass/enthalpy transfer test, with equilibrium/evaporation/condensation cases. Interface temperature and accommodation coefficients are fixed; README/sidecar exclude dynamic VOF interface, computed interface temperature, source regularization, and a coupled compressible solver. A latent reservoir closes the accounting balance; this is not independent energy validation in a complete solver.

### 15. `two_fluid_non_equilibrium`
Stages A–E cover separate EOS, conservative vectors, local thermal balance, and an isolated 2D/3D kinematic closure. Stage E uses averaged phase velocities for `alpha`; the interface-velocity object is tested independently. Historical sidecars contained an obsolete `next_stage`; it was corrected in the current work. Physical gaps—`Gamma` not applied to phase masses, momentum, or volume—remain explicit; the dedicated D/E report documents the local case actually run.

### 16. `viscous_conduction`
Isolated 1D Fortran Poiseuille and steady conduction tests. Metadata declares small errors and `PASS`, not reproduced by the cross-project review. The programs print PASS after their loops without an explicit condition proving the tolerance was reached before the iteration cap; the validator checks only finiteness, shape, and a very broad error threshold. No coupling to compressible HLL fluxes is shown.

### 17. `vof_plic_2d`
Static circular droplet, PLIC reconstruction, normals, numerical curvature, and an imposed Laplace pressure jump. All three PVD frames are at `t=0`; no dynamics, phase change, or surface-tension force in a momentum solver is demonstrated. The curvature image has a central peak; the validator prints `CURVATURE=PASS` without a dedicated curvature assertion, so that label exceeds the check actually coded.

### 18. `vof_schrage_coupling`
2D prototype with separately upwind-advected phase masses and Schrage transfer in mixed cells, using a prescribed interface temperature. Vapor volume closure and a latent reservoir are updated; zero total-energy change is partly internal reservoir bookkeeping. README excludes exact PLIC after deformation, CSF, compressible momentum, turbulence, AMR, and experimental validation. The cross-project review did not recompute the outputs or balances.

### 19. `wall_coupling`
1D transient conjugate conduction between 80 fluid and 40 solid cells, with shared interface heat flux and 40 declared frames. The code does not solve momentum; `u_wall=0` is prescribed/recorded. The README says coupling to compressible HLL flux, no-slip, and the fluid-wall energy balance remains to be done. The validator trusts the energy error recorded in metadata.

## Global validation gaps

1. The 19-directory review ran none of the listed programs or validators. Pre-existing PASS values, sidecar numbers, and figures remain declared artifacts; some were read or visually inspected but not reproduced.
2. Few directories provide mesh/time-step convergence or uncertainty studies; isolated tests do not validate multiphysics assembly.
3. Public LH₂ validation data do not enable pointwise comparison because raw time series and corresponding simulation results are missing.
4. Several generation scripts erase or overwrite `results/`; running them without backup may destroy versioned outputs.
5. ZIP files in several subdirectories were only listed; the structured audits do not claim to validate every binary archive’s contents.

## Engineering priorities

1. Establish reproducible CI that runs existing tests and records versions, dependencies, logs, exit codes, and result hashes.
2. Unify the EOS interface and its contracts for domains, inversion, sound speed, transport properties, and two-phase states; test thermodynamic references externally.
3. Couple mass, momentum, energy, phase change, and volume fraction in one conservative HLL–VOF/PLIC–Schrage scheme; verify transferred enthalpy and kinetic energy as well.
4. Verify PLIC under advection/deformation with shape metrics; truly integrate viscous, conductive, and wall fluxes into the intended compressible evolution.
5. Replace synthetic RANS/AMR tests with nonuniform refinement, conservative-state prolongation/restriction, actually applied reflux, and before/after budgets.
6. For LH₂, obtain paired original and simulated time series, address uncertainties and bibliography, and publish reproducible residuals.
7. Label each directory clearly as operator test, prototype, interrupted candidate, integrated, executed, or validated. Reserve “validation” for relevant independent comparisons.

## Interpretation

The presence of code, a sidecar, nine frames, or a `PASS` label proves that content was delivered; it does not automatically prove that the reviewed code version ran, converged, or faithfully represents an experiment. This cross-project review establishes neither certification nor industrial performance. The Stage D/E-specific conclusions and exact user-archive outputs are in [`AUDIT_EN.md`](AUDIT_EN.md) and [`input_archive_data/uploaded_archive_audit.json`](input_archive_data/uploaded_archive_audit.json).
