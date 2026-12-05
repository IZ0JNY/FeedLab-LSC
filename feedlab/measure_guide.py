# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Practical guide to the measurements of the tab "Measurements vs simulation", in Italian and English.

Whole texts per language (not catalogue phrases): the tab shows GUIDE[section][lang]."""

GUIDE = {
    "s11": {
        "it": """
**Cosa serve**
- Uno strumento che copra la banda del feed: da 1,2 a 6 GHz bastano un NanoVNA o un LiteVNA, oppure un VNA da
  laboratorio o del club.
- Il cavo più corto possibile, con un connettore adatto a quello del feed (N o SMA); un adattatore di qualità se
  servono generi diversi.

**Calibrazione**
1. Calibra (Open, Short, Load) **alla fine del cavo**, sul connettore che andrà sul feed (con l'adattatore,
   se lo usi).
2. Se puoi calibrare solo al connettore del cavo, misura a parte la perdita di cavo + adattatore (in sola
   andata) e inseriscila nel campo *Perdita di cavo e adattatore*: FeedLab corregge la misura di 2× quel valore.
3. La sonda si rifinisce qui: accorciala a piccoli passi (mezzo millimetro) finché il minimo di S11 cade
   sulla frequenza di lavoro.

**Misura**
1. Monta il connettore e il fondo (backshort) e stringi tutte le viti: un contatto incerto sposta la risonanza.
2. Punta la bocca del feed verso il cielo o verso un assorbitore, con niente davanti per almeno 1 m (mani, tavolo,
   soffitto metallico): ciò che sta davanti riflette e rientra nel feed.
3. Imposta la banda di FeedLab (f0 ± 5-10 %) con almeno 201 punti e una media di 4-8 letture.
4. Salva il file **Touchstone .s1p** (o un CSV con frequenza e S11 in dB) e caricalo qui sotto.
5. Ripeti dopo aver smontato e rimontato il fondo: se le due curve differiscono di più di 1-2 dB il problema è
   meccanico (contatti, viti), non il progetto.
""",
        "en": """
**What you need**
- An instrument covering the band of the feed: from 1.2 to 6 GHz a NanoVNA or a LiteVNA is enough, or a lab or
  club VNA.
- The shortest possible cable, with a connector that mates with the feed's (N or SMA); a good adapter if the
  genders differ.

**Calibration**
1. Calibrate (Open, Short, Load) **at the end of the cable**, on the connector that goes on the feed (with the
   adapter, if you use one).
2. If you can only calibrate at the cable connector, measure the loss of cable + adapter (one way) separately and
   enter it in *Cable and adapter loss*: FeedLab corrects the measurement by twice that value.
3. The probe is trimmed here: shorten it in small steps (half a millimetre) until the S11 minimum falls on the
   working frequency.

**Measurement**
1. Mount the connector and the back plate (backshort) and tighten every screw: a poor contact moves the resonance.
2. Point the mouth of the feed at the sky or at an absorber, with nothing in front of it for at least 1 m (hands,
   table, metal ceiling): whatever is in front reflects back into the feed.
3. Set FeedLab's band (f0 ± 5-10 %) with at least 201 points and an average of 4-8 readings.
4. Save the **Touchstone .s1p** file (or a CSV with frequency and S11 in dB) and load it below.
5. Repeat after removing and remounting the back plate: if the two curves differ by more than 1-2 dB the problem
   is mechanical (contacts, screws), not the design.
""",
    },
    "pattern": {
        "it": """
**Cosa serve**
- **Sorgente:** un generatore (anche un PLL o il TX del transverter a bassa potenza) con una tromba o un feed come
  antenna, fissa su un treppiede.
- **Feed sotto test** su una base girevole: un rotore, un tavolo girevole o anche un goniometro di carta con un
  perno; passo da 2 a 5°.
- **Ricevitore:** un rivelatore di potenza, un power meter oppure transverter + SDR con l'**AGC spento** e
  guadagno fisso (si legge il livello in dB). Verifica la linearità con un attenuatore a scatti: 10 dB inseriti
  devono dare 10 dB in meno.

**Il campo di misura**
1. Distanza tra le antenne almeno pari a quella indicata qui sotto (2D²/λ, campo lontano), e comunque più di
   10 λ. A distanza minore il lobo misurato risulta più largo.
2. Le due antenne alla stessa altezza, ad almeno 1.5 m dal suolo, all'aperto o in un locale grande. Prova delle
   riflessioni: sposta la sorgente di λ/4 avanti e indietro; se il livello in asse cambia più di 0.5 dB, ci sono
   riflessioni (metti un assorbitore o un pannello inclinato sul terreno a metà strada).
3. L'asse di rotazione deve passare per il **centro di fase** del feed (la quota è nella scheda *Simulazione &
   S11*); un errore di qualche λ deforma il lobo ai grandi angoli.

**Misura dei due piani**
1. Allinea in asse le due antenne sul massimo, con la stessa polarizzazione.
2. **Piano H:** polarizzazione verticale e rotazione orizzontale (azimut). **Piano E:** ruota di 90° sia la
   sorgente sia il feed attorno al loro asse (polarizzazione orizzontale) e ripeti la stessa rotazione.
3. Misura da −90° a +90° (meglio fino a ±180°): il rumore di fondo deve stare almeno 30 dB sotto il massimo.
4. Scrivi una tabella **angolo; livello E; livello H** (in dB, dBm o dBFS: contano solo le differenze), una riga
   per angolo, e incollala qui sotto. FeedLab normalizza al massimo e corregge lo zero del rotore.
""",
        "en": """
**What you need**
- **Source:** a generator (even a PLL or the transverter's TX at low power) with a horn or a feed as antenna, fixed
  on a tripod.
- **Feed under test** on a turntable: a rotator, a rotating table or even a paper protractor with a pivot; step
  from 2 to 5°.
- **Receiver:** a power detector, a power meter or transverter + SDR with **AGC off** and fixed gain (read the
  level in dB). Check the linearity with a step attenuator: 10 dB inserted must give 10 dB less.

**The measurement range**
1. Distance between the antennas at least the one shown below (2D²/λ, far field), and in any case more than
   10 λ. At a shorter distance the measured beam comes out wider.
2. Both antennas at the same height, at least 1.5 m above ground, outdoors or in a large room. Reflection test:
   move the source λ/4 back and forth; if the on-axis level changes by more than 0.5 dB there are reflections (put
   an absorber or a tilted panel on the ground halfway).
3. The rotation axis must go through the **phase centre** of the feed (its position is in the *Simulation & S11*
   tab); an error of a few λ distorts the beam at large angles.

**Measuring the two planes**
1. Align the two antennas on axis at the maximum, with the same polarisation.
2. **H plane:** vertical polarisation and horizontal rotation (azimuth). **E plane:** turn both source and feed by
   90° around their axis (horizontal polarisation) and repeat the same rotation.
3. Measure from −90° to +90° (better up to ±180°): the noise floor must be at least 30 dB below the maximum.
4. Write a table **angle; E level; H level** (in dB, dBm or dBFS: only differences matter), one line per angle,
   and paste it below. FeedLab normalises it to the maximum and corrects the zero of the rotator.
""",
    },
    "noise": {
        "it": """
**Cosa serve**
- La stazione completa (parabola, feed, preamplificatore, ricevitore) con l'**AGC spento** e un modo per leggere
  la potenza di rumore: un SDR con misura di potenza in una banda di qualche centinaio di kHz o più, uno
  strumento di rumore o un rivelatore dopo il ricevitore. Media di 1-2 s per lettura.
- Il NF reale del preamplificatore e la perdita della linea tra feed e preamplificatore.

**Cielo freddo e terreno (Y cold sky / ground)**
1. Punta la parabola sul cielo freddo, lontano dal Sole (almeno 10-15°), a 30-60° di elevazione, senza alberi o
   case nel lobo; leggi il livello P_cielo.
2. Punta la parabola verso il terreno (sotto l'orizzonte, su un prato) oppure copri la bocca del feed con un
   assorbitore a temperatura ambiente; leggi P_terreno.
3. Y = P_terreno − P_cielo (dB). Più è alto, meno rumore raccoglie l'antenna: è la misura più sensibile allo
   spillover verso il terreno.

**Sun noise**
1. Con la stessa elevazione, punta il Sole e cerca il massimo con piccoli spostamenti in azimut ed elevazione.
2. Y = P_Sole − P_cielo (dB), letto subito dopo il cielo freddo.
3. Il flusso solare del giorno a 1415, 2695 e 4995 MHz (FeedLab interpola alla tua frequenza) è pubblicato dalle
   stazioni RSTN (Learmonth, San Vito, Sagamore Hill, Palehua): usa il valore di mezzogiorno più vicino all'ora
   della misura. Il flusso a 10,7 cm (2800 MHz, Penticton) va bene per 13 e 9 cm.
4. Ripeti in giorni diversi: uno scarto stabile indica la stazione, uno che cambia indica il Sole.
""",
        "en": """
**What you need**
- The complete station (dish, feed, preamplifier, receiver) with **AGC off** and a way to read the noise power: an
  SDR measuring power over a few hundred kHz or more, a noise meter or a detector after the receiver. Average
  1-2 s per reading.
- The real NF of the preamplifier and the loss of the line between feed and preamplifier.

**Cold sky and ground (Y cold sky / ground)**
1. Point the dish at the cold sky, away from the Sun (at least 10-15°), at 30-60° elevation, with no trees or
   houses in the beam; read the level P_sky.
2. Point the dish at the ground (below the horizon, on grass) or cover the mouth of the feed with an absorber at
   room temperature; read P_ground.
3. Y = P_ground − P_sky (dB). The higher it is, the less noise the antenna picks up: it is the measurement most
   sensitive to spillover toward the ground.

**Sun noise**
1. At the same elevation, point at the Sun and look for the maximum with small moves in azimuth and elevation.
2. Y = P_sun − P_sky (dB), read right after the cold sky.
3. The solar flux of the day at 1415, 2695 and 4995 MHz (FeedLab interpolates to your frequency) is published by
   the RSTN stations (Learmonth, San Vito, Sagamore Hill, Palehua): use the noon value closest to the time of the
   measurement. The 10.7 cm flux (2800 MHz, Penticton) is fine for 13 and 9 cm.
4. Repeat on different days: a steady difference points to the station, one that changes points to the Sun.
""",
    },
    "tuning": {
        "it": """
Si regola la stazione per il **massimo rapporto Sole / cielo freddo**, non per il massimo del Sole: il massimo del
Sole è il massimo guadagno (TX), il massimo del rapporto è il massimo G/T (RX). I due punti di solito non
coincidono (KB2SA, «High performance 1.9m station for 23cm EME», 2024, §9).

**Prima di cominciare**
- Monta il feed con le quote di FeedLab e con il fuoco della parabola dove lo indica FeedLab (nell'analisi
  openEMS: «Posizione del feed»). Con i feed a choke il fuoco cade spesso dentro il feed (KB2SA: 65 mm a 23 cm).
- Il cielo freddo è il punto di cielo più silenzioso, **sopra 60° di elevazione** e senza ostacoli nel lobo
  (anche alberi lontani fanno rumore). Il Sole va misurato **sopra 40°**, così il terreno conta poco.

**Taratura**
1. Leggi il rumore sul cielo freddo, poi sul Sole: annota la differenza in dB.
2. Sposta il **feed** avanti e indietro a **passi di 10 mm** e ripeti: tieni la posizione con la differenza più
   alta.
3. Con un feed a choke, sposta l'**arretramento del choke** a **passi di 5 mm** e ripeti.
4. Rifai i punti 2 e 3 più volte: le due regolazioni si influenzano.

**Il ricevitore**
- AGC, riduttore di rumore (NR) e noise blanker (NB) **spenti**, con il preamplificatore montato.
- Banda del ricevitore normale (per esempio 3 kHz) e **ricevitore lineare**: abbassa il guadagno RF finché sul
  Sole non c'è saturazione, ma il rumore del cielo freddo deve restare visibile.
- Il rumore del Sole può variare di 1 dB o più tra una misura e l'altra, e il flusso cambia da un giorno all'altro:
  confronta le regolazioni a distanza di pochi minuti, ripetendo il punto di partenza. Rumori vicini (tosaerba,
  soffiatori) alzano il cielo freddo.
""",
        "en": """
Tune the station for the **highest sun / cold sky ratio**, not for the strongest sun: the strongest sun is the
highest gain (TX), the highest ratio is the highest G/T (RX). The two points usually differ (KB2SA, «High
performance 1.9m station for 23cm EME», 2024, §9).

**Before you start**
- Mount the feed with FeedLab's dimensions and with the dish focus where FeedLab puts it (in the openEMS analysis:
  «Feed position»). With choke feeds the focus is often inside the feed (KB2SA: 65 mm on 23 cm).
- The cold sky is the quietest point of the sky, **above 60° elevation** and with no obstacles in the beam (even
  distant trees add noise). Measure the sun **above 40°**, so that the ground counts little.

**Tuning**
1. Read the noise on the cold sky, then on the sun: write down the difference in dB.
2. Move the **feed** in and out in **10 mm steps** and repeat: keep the position with the highest difference.
3. With a choke feed, move the **choke setback** in **5 mm steps** and repeat.
4. Do steps 2 and 3 again a few times: the two settings affect each other.

**The receiver**
- AGC, noise reduction (NR) and noise blanker (NB) **off**, with the preamplifier installed.
- Normal receiver bandwidth (for example 3 kHz) and a **linear receiver**: lower the RF gain until the sun no
  longer saturates, but the cold sky noise must stay visible.
- Sun noise can change by 1 dB or more between readings, and the flux changes from day to day: compare settings a
  few minutes apart, going back to the starting point. Nearby noise (lawn mowers, leaf blowers) raises the cold sky.
""",
    },
}
