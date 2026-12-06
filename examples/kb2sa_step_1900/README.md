# KB2SA 1.9 m dish – exact CST model (STEP) simulated in openEMS

Geometry: Bill KB2SA's own CST model (STEP AP242), imported with
`feedlab/openems_step.py` (septum feed with two N probes, choke, 1.9 m dish
f/D 0.35). The raw STEP is not published; only the converted geometry
`fdtd/step/kb2sa_1p9m.json` is in the repository.

Simulation: openEMS, 1296 MHz, 100 cells/λ in the feed, ports on the N
connector ends (50 Ω). Results produced by `fdtd/verify_step.py`.

## Convergence (port 1 / port 2)

| run | air cells/λ | end energy | cells | G dBi | S11 dB | isolation dB | AR dB |
|---|---|---|---|---|---|---|---|
| base | 16 | −35 dB | 56 M | 26.79 / 26.79 | −20.3 / −23.4 | 21.4 / 21.3 | 1.26 / 1.32 |
| fine (files) | 24 | −40 dB | 79 M | 26.80 / 26.80 | −20.2 / −23.2 | 22.4 / 22.4 | 1.25 / 1.30 |

## Files (fine run)

- `KB2SA_STEP_openEMS.zip`: all files below plus the two far fields (port 1, port 2) in CST ASCII format for ANTC (7.7 MB each, not stored unzipped)
- `sections_STEP_vs_openEMS.png`: sections of the STEP surfaces vs the openEMS metal
- `*_S11_S21.csv`: S parameters for both ports
- `*_GT_vs_elevation.csv`: antenna temperature and G/T vs elevation (ANTC method)
- `summary.json`: all metrics

Regenerate: `PYTHONPATH=. python3 examples/kb2sa_step_1900/make_files.py fdtd/results`
