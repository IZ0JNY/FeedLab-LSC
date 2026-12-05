# OK1DFC septum feed + 1.9 m dish at 1296 MHz

Feed and dish in one full-wave model, as suggested by Bill KB2SA. Made with FeedLab LSCX 0.3.

**Model:** OK1DFC square septum feed for 1296 MHz (guide 144.8 mm inside, septum from the OK1DFC «23.pdf» sheet,
2 mm septum, 2.5 mm walls), two N probes 42.5 mm long at 41.8 mm from the back wall (50 Ω ports; probe position
optimised with openEMS), prime-focus dish Ø 1900 mm, f/D 0.35, feed aperture at the focus, four Ø 20 mm metal
struts. Dish and feed are perfect conductors. Port 1 gives RHCP from the dish, port 2 LHCP (no hybrid).

| File | Content |
|---|---|
| `OK1DFC_septum_dish_1900mm_CST.zip` | CST Studio Suite VBA macro (.bas) that builds the same model (old and new CST versions), with a README |
| `openEMS_OK1DFC_1900mm_port1_farfield_CST.txt` | openEMS far field of the whole antenna, port 1, CST ASCII layout (θ, φ in 1° steps; Dir.Abs, Dir.Th, Dir.Ph, Left, Right in dBi), readable by ANTC. Port 2 is its mirror image |
| `openEMS_OK1DFC_1900mm_S11_S21.csv` | S11 and S21 over 1.23–1.36 GHz, port 1 and port 2 runs |
| `openEMS_OK1DFC_1900mm_GT_vs_elevation.csv` | Antenna temperature, Tsys and G/T against elevation (ANTC sky, LNA NF 0.3 dB, noise of the other port's load through the isolation) |
| `make_files.py` | Builds these files from the two runs in `fdtd/results/` |

## openEMS results (1296 MHz)

100 cells per λ in the feed, 16 in the air; one run per port (2 × 1 h 20 min on GitHub, 29 million cells).

- Gain 25.7 dBi (co-polar CP 25.6 dBi), aperture efficiency 55 %
- S11 −22.3 dB (better than −20.8 dB over ±4 %)
- Isolation S21 15.6 dB with the dish (29.5 dB for the feed alone): the dish reflects part of the power back into the
  other port
- Axial ratio on the axis 2.4 dB, cross-polar discrimination 17.3 dB
- HPBW 8.4° (E) and 8.2° (H); first sidelobe −22.7 dB (E) and −23.0 dB (H)
- G/T 7.4 dB/K at zenith, 7.2 dB/K at 30°, 6.1 dB/K at 10° (T antenna 38, 42 and 61 K)

The OK1DFC feed spills more past the rim of an f/D 0.35 dish than the deep-choke KB2SA feed (`../kb2sa_1900`):
similar gain, but about 27 K more antenna temperature at zenith.
