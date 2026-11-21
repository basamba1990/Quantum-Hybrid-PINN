Hi Koray,

Thanks for explaining the general workflow. I built a small, independent OpenFOAM laminar-pipe task prototype to make that workflow concrete, and I have now actually executed it rather than leaving it at the design stage.

The kit contains a self-contained `instruction.md`, a Docker environment pinned to OpenCFD OpenFOAM v2512, a JSON verifier with tests, and a reference case that was run end to end. The case is a 5-degree axisymmetric wedge of a 10 mm pipe with 9,600 cells; `checkMesh` returns `Mesh OK`, and `simpleFoam` completed 5,000 iterations in 217 s with all four raw logs archived unedited. Measured against the analytical Hagen–Poiseuille reference, the pressure drop is 3.2051 Pa versus 3.2 Pa (+0.16 %) and the mass flow is 7.8440e-4 kg/s versus 7.8540e-4 kg/s (−0.13 %).

Two points I want to be explicit about. First, the solver stopped at `endTime` rather than on its internal residual trigger, because the initial residual of the `Uz` component stayed just above 1e-6; convergence is therefore claimed from final residuals below 1e-5, stationary fields and a mass imbalance of 9e-11, and that reasoning is written into the report rather than hidden. Second, the verifier tolerances were recalibrated from this run: 5 % on pressure, 2 % on mass flow, 1 % on Reynolds number, 0.5 % on imbalance and 1e-5 on residuals, each keeping 8 to 30 times the margin over the measured error.

I have deliberately not included a difficulty rating or a mesh-independence study, because neither can be produced from one run and one mesh. The scoring gates remain a proposal, not an official Frontier Evaluations rubric.

If you are allowed to share non-confidential requirements, could you confirm three things: whether a 5 % pressure gate is the right strictness for this kind of task, whether the golden case should ship with the task or only the verifier and the analytical reference, and which models and attempt counts define the difficulty rating? Please do not share proprietary instructions if you are not authorized to do so.

The kit, including the raw logs and the slide deck, is here: `pilot_case/FRONTIER-LAMINAR-PIPE/`.

Best,
Samba
