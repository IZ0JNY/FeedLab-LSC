# KB2SA feed + 1.9 m dish at 1296 MHz

Feed and dish in one full-wave model, as suggested by Bill Siino KB2SA. Made with FeedLab LSC 0.2.0.

**Model:** KB2SA one-choke feed for 1296 MHz, two N probes at 90° (50 Ω ports), prime-focus dish Ø 1900 mm, f/D 0.35, focus 65 mm inside the feed aperture, four Ø 20 mm metal struts. Dish and feed are perfect conductors.

| File | Content |
|---|---|
| `KB2SA_feed_dish_CST.zip` | CST Studio Suite VBA macro (.bas) that builds the model (old and new CST versions), with a README |
| `openEMS_KB2SA_1900mm_farfield_CST.txt` | openEMS far field of the whole antenna, probe 1, CST 2008 ASCII layout (θ, φ in 1° steps, Dir.Abs dBi), readable by ANTC |
| `openEMS_KB2SA_1900mm_S11_S21.csv` | S11 and S21 over 1.23–1.36 GHz, probe 1 and probe 2 runs |
| `openEMS_KB2SA_1900mm_GT_vs_elevation.csv` | Antenna temperature and G/T against elevation (ANTC sky, LNA NF 0.3 dB) |
| `ANTC_original_vs_FeedLab_KB2SA_1900mm.csv` | Same far field through the original ANTC Matlab code (run with GNU Octave) and through FeedLab |
| `screen_*.png` | Screenshots of FeedLab |

## openEMS results (1296 MHz)

100 cells per λ in the feed, 16 in the air; one run per probe.

- Gain 25.8 dBi, aperture efficiency 57%
- S11 −14.5 dB, isolation S21 17.8 dB
- HPBW 8.7° (E) and 7.6° (H); first sidelobe −18 dB (E) and −13 dB (H)

## ANTC: original code and FeedLab

| Elevation | T ant original ANTC | T ant FeedLab | G/T original ANTC | G/T FeedLab |
|---|---|---|---|---|
| 90° | 10.56 K | 10.51 K | 10.23 dB/K | 10.24 dB/K |
| 30° | 20.57 K | 20.47 K | 9.17 dB/K | 9.18 dB/K |
| 10° | 54.46 K | 54.17 K | 6.78 dB/K | 6.79 dB/K |
| 0° | 165.91 K | 165.93 K | 2.99 dB/K | 2.99 dB/K |

The largest difference over 0–90° is 0.6 K (0.02 dB of G/T). ANTC rounds the angles to 1°; FeedLab interpolates.

ANTC: Martin Macaš, Rastislav Galuščák, 2009.
