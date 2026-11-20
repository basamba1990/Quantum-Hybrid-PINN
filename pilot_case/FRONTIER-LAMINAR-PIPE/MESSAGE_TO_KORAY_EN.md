Hi Koray,

Thanks for explaining the general workflow. I put together a small, independent OpenFOAM laminar-pipe task prototype to make the workflow concrete. It includes a self-contained draft instruction, an analytical reference solution, a JSON verifier with basic tests, and a Dockerfile based on an OpenFOAM runtime image.

The analytical reference is complete, but I have not run the Docker image or OpenFOAM case yet, so I have deliberately not included fabricated solver logs, residuals, or CFD measurements. The scoring rubric in the draft is only a proposal based on your summary; it is not presented as the official Frontier Evaluations rubric.

If you are allowed to share any non-confidential requirements, could you confirm the expected task directory layout, verifier interface, scoring format, runtime/resource limits, and whether a task must include a solver-executed reference case before upload? Please do not share proprietary instructions if you are not authorized to do so. If you have official public guidance or a sanitized example, that would help me align the prototype.

You can review the draft here: `pilot_case/FRONTIER-LAMINAR-PIPE/`.

Best,
Samba
