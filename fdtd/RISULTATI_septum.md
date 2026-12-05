# Risultati openEMS, feed septum (5 dicembre 2026) → scheda «🌀 Feed septum»

Modello 3D intero (niente simmetrie), due sonde coassiali da 50 Ω sui due lati del setto: porta 1 e porta 2
danno le due polarizzazioni circolari, senza ibrido. Frequenza di progetto 1296 MHz; le misure sono in λ e
valgono per 23, 13, 9 e 6 cm (cambiano solo parete, lamiera e connettore). Convenzione IEEE: openEMS usa
e^{jωt}, quindi RHCP = (Eθ + jEφ)/√2.

## Fonti delle misure

- **OK1DFC** (guida quadrata 0,626 λ): foglio di calcolo «23.pdf» a 1296 MHz. Denti F..J 18,5 / 41,2 / 69,7 /
  113,7 / 144,9 mm, distanze A..E 78,2 / 138,2 / 200,9 / 222,5 / 370,4 mm misurate dalla punta del setto,
  guida davanti K = 231 mm. Sonda del foglio 44 mm a 43 mm dal fondo.
- **W1GHZ**: setto OK1DFC con choke tondo Ø 1,81 λ, profondo 0,523 λ, a filo della bocca.
- **OM6AA** (guida tonda Ø 0,8 λ, 5 gradini): le misure dei gradini non sono pubblicate. Partenza dalle
  proporzioni OK1DFC, poi ottimizzazione openEMS.

## Ottimizzazioni (30 celle/λ, banda ±2,5 %, valori peggiori in banda)

| Feed | Run | S11 | Isolamento | AR | A 1296 MHz |
|---|---|---|---|---|---|
| OK1DFC, sonda del foglio (43 / 44 mm) | – | −15,8 dB | 18,4 dB | 2,4 dB | S11 −18,7 dB |
| **OK1DFC, sonda ottimizzata (41,8 / 42,5 mm)** | 40 | **−21,4 dB** | 18,5 dB | 2,4 dB | S11 −26,6 dB, iso 22,8 dB, AR 1,3 dB |
| OM6AA, partenza | – | −9,8 dB | 15,9 dB | 1,7 dB | S11 −14,8 dB |
| **OM6AA, gradini e sonda ottimizzati** | 123 | **−11,8 dB** | **17,4 dB** | **1,45 dB** | S11 −21,4 dB, iso 20,2 dB, AR 1,3 dB |

File: `results/septum_ok1dfc_probe_best.json`, `results/septum_om6aa_best.json` (+ `_history.json`).
Misure in FeedLab: `feedlab/septum.py` (`OK1DFC_PROBE`, `OM6AA_STEPS`, `OM6AA_PROBE`).

## Verifica a 100 celle/λ, 1296 MHz, porta 1

| Feed | S11 | Isolamento | AR in asse | Senso | η a f/D 0,35 | η a f/D 0,40 |
|---|---|---|---|---|---|---|
| OK1DFC | −24,1 dB | 29,5 dB | 2,1 dB | LHCP | 72,5 % | 73,0 % |
| W1GHZ (choke) | −22,0 dB | 23,7 dB | 2,2 dB | LHCP | 76,3 % | 76,2 % |

Porta 1 = LHCP, porta 2 = RHCP (con la sonda 1 dal lato +y). Confronto: W1GHZ dà per il septum OK1DFC
isolamento circa 24 dB e cross-polarizzazione 21 dB.

File: `results/septum_verify_ok1dfc_1296_100cpl_p1.json`, `results/septum_verify_w1ghz_1296_100cpl_p1.json`.

## Feed + parabola 1,9 m (per Bill KB2SA)

OK1DFC al primo fuoco di una parabola piena da 1,9 m, f/D 0,35, 4 supporti metallici da 20 mm; 100 celle/λ nel
feed, 16 in aria. Porta 1 e porta 2 in due run separati: `results/septum_dish_ok1dfc_*`.
