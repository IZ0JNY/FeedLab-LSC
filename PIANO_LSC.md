# FeedLab LSCX: piano di lavoro

FeedLab LSCX è la versione di FeedLab per le bande EME basse: **L, S e C** (23, 13, 9 e 6 cm, 1,2–6 GHz).
Il nome e le decisioni qui sotto sono di Ivan IZ0JNY (4 dicembre 2026).

## FeedLab LSCX e 3 cm (Ivan, 5 dicembre 2026)

- Nome nuovo: **FeedLab LSCX** (file e installer `FeedLab-LSCX-…`). Stesso AppId dell'installer e stesse cartelle dei
  dati (`Documenti\FeedLab-LSC`, `%APPDATA%\FeedLab-LSC`), così chi aveva FeedLab LSC aggiorna senza perdere nulla.
- Banda **3 cm, 10368 MHz** (frequenza libera fino a 10500 MHz). Da 10000 MHz il programma **diventa FeedLab, ma solo
  per i 10 GHz** (FeedLab 1.1.0): i feed di FeedLab compaiono **solo** lì; uscite **WR-75 e WR-90** (niente SMA né N,
  Ivan 5/12/2026); schede di montaggio e piastrina λ/4, opzioni CNC, file di produzione, stima CNC e officine CNC come in FeedLab 1.1.0 (codice
  portato da FeedLab 1.1.0 con `git merge-file` sui moduli comuni). Niente da 24 GHz in su.
- Fonti e bibliografia possono includere i 10 GHz.

## Decisioni

- **Progetto separato** da FeedLab (10–134 GHz): repository, versioni, release, installer e cartella di
  installazione propri. Una modifica a FeedLab non obbliga a rifare FeedLab LSCX, e viceversa.
- Il repository parte da una copia di FeedLab 1.0.3+ (main del 4/12/2026, commit `947e232`) **con tutta la
  storia**. Le correzioni comuni (per esempio un bug nei diagrammi) si portano a mano da un progetto all'altro
  con `git cherry-pick`, solo quando servono. Niente codice condiviso che leghi i due programmi.
- Versione di partenza: **0.1.0**.
- Release: il workflow `windows.yml` **non** pubblica più a ogni push su `main` (in FeedLab sì). Qui una release
  parte solo da un tag `v*`, così il codice in lavorazione non esce per sbaglio.
- Lingue: italiano e inglese, come FeedLab. Unità: mm.
- Simulazioni openEMS: sempre almeno 100 celle/λ, come in FeedLab.

## Bande (segmenti EME)

| Banda | Frequenza di progetto | Segmenti EME |
|---|---|---|
| 23 cm (L) | 1296,0 MHz | 1296,000–1296,100 in tutto il mondo (CW in basso, digitale in alto); quasi sempre polarizzazione circolare |
| 13 cm (S) | 2320,0 / 2304,0 MHz | 2320,0–2320,15 quasi tutta l'Europa; 2304,0–2304,1 USA e alcuni paesi europei; 2301,9–2302 Australia e Regno Unito (permesso speciale); 2400–2405 Giappone (prima 2424). Molto crossband, per esempio 2320 con 2304 |
| 9 cm (S) | 3400,0 MHz | 3400,0–3400,2 (prima 3456) |
| 6 cm (C) | 5760,0 MHz | 5760,0–5760,2 |

Da 13 cm in su è comune anche la polarizzazione lineare: in Europa verticale, in Nord America orizzontale.
I segmenti di 9 e 6 cm vengono dalla pratica comune: verificarli sui band plan IARU prima della release.

## Feed (6, scelti da Ivan)

| # | Feed | Progettista | Struttura | f/D | Simulazione |
|---|---|---|---|---|---|
| 1 | **W2IMU dual-mode** | Dick Turrin, W2IMU | guida tonda, cono, cilindro di fase | 0,55–0,7 | mode matching (rapida) + openEMS |
| 2 | **VE4MA / Super VE4MA** | Barry Malowanchuk, VE4MA (da Kumar); Super VE4MA misurato da WD5AGO | guida tonda con un anello choke | 0,35–0,5 | openEMS |
| 3 | **Chaparral** | Wohlleben; versione TVRO con W6HD | guida tonda con 3 anelli piccoli | 0,25–0,4 | openEMS |
| 4 | **OK1DFC septum quadrato** | Zdeněk Samek, OK1DFC (su Chen & Tsandoulas) | guida quadrata, setto a gradini, 2 porte TX/RX | 0,35–0,4 (con svasatura fino a 0,85) | openEMS 3D |
| 5 | **Septum con choke tondo** | Paul Wade, W1GHZ | septum + choke tondo Ø 1,8λ | circa 0,4 | openEMS 3D |
| 6 | **OM6AA septum circolare** | Rastislav Galuscak OM6AA e Pavel Hazdra (CTU Praga) | guida **tonda** Ø ≈ 0,8λ, septum a 5 gradini, due sonde coniche su connettori N; choke opzionale (0,61λ × 0,47λ, 0,15λ dietro la bocca) per f/D 0,5 | 0,35–0,4 (0,5 con choke) | openEMS 3D |

Esclusi di proposito: coffee-can, diagonale N7ART, doppio dipolo, patch, elica.

Note sul feed OM6AA (fonte: [Prime-focus circular waveguide feed with septum polarization transformer](https://om6aa.eu/Prime_Focus_Circular_Waveguide_Feed_with_Septum_Polarization_Transformer.pdf)):
costruiti a 23 cm (tubo Dural Ø int. 184 mm, setto 8 mm) e a 13 cm (Ø int. 100 mm, 2304–2424 MHz); return loss
misurato a 13 cm migliore di −27 dB; rapporto assiale < 0,5 dB; con sole +1,2…1,4 dB rispetto ai feed
precedenti (OK1CA, ON7UN). Progettato con MMW/CST/FEKO. Simili: septum OK1AHH/OK1CA a 4 gradini, W1GHZ/WD5AGO 0,7λ.

## Come si modella

Ogni feed è fatto di due parti:

- **la tromba** (cilindro, cono, choke): se è simmetrica (W2IMU) va col mode matching di FeedLab, istantaneo.
  Gli anelli choke (VE4MA, Chaparral) oggi non hanno un modello rapido: solo openEMS
  (vedi tentativi in FeedLab 0.4.33).
- **il lanciatore**: sonda coassiale N/SMA con backshort, due sonde ortogonali + ibrido 90°, oppure septum.
  Non è simmetrico: si simula in openEMS 3D (S11, isolamento TX/RX, rapporto assiale).

Costo openEMS: dipende da quante λ è grande il feed, non dalla frequenza. Ma il septum obbliga al modello intero
(oggi FeedLab usa un quarto di modello per simmetria: circa 4 volte le celle) e sonde/setti sottili chiedono una
mesh locale più fine: contare 5–10 volte i tempi di FeedLab.

## Meccanica

Al posto di flange WR, piastrina λ/4, viti e CNC: connettore N o SMA, sonda, piastra di fondo (backshort),
tubi commerciali o lamiera calandrata (sviluppo = π·(Ø + spessore)), anelli choke in lamiera, setto in lamiera
o piastra con viti, rivetti/saldatura. Spessore parete tipico 1–3 mm (non lo 0,06λ di FeedLab, che a 1,3 GHz
darebbe 14 mm).

## Fasi

1. **Base LSC e feed simmetrici** (W2IMU, VE4MA, Chaparral)
   - identità: nome «FeedLab LSCX», versione, AppId/cartella dell'installer **diversi da FeedLab** (devono
     convivere sullo stesso PC), AppImage, README, manuali;
   - bande 23/13/9/6 cm e frequenza libera 1,2–6 GHz (oggi l'app accetta 10–140 GHz);
   - lista feed ridotta ai feed LSC; spessore parete da lamiera;
   - ingresso a sonda coassiale (una sonda lineare o due ortogonali per circolare con ibrido): posizione a
     λg/4 (e 3λg/4) dal fondo, lunghezza di partenza ≈ 0,23 λ0, verifica della lunghezza della guida
     d'ingresso. Primo calcolo già in `feedlab/probe.py` (non ancora collegato all'interfaccia);
   - schede «Montaggio feed + piastrina» e «Piastrina WR» sostituite da «Ingresso coassiale»; via le opzioni CNC;
   - openEMS: per ora porta TE11 nella guida tonda come in FeedLab, poi porta coassiale con la sonda vera.
2. **Feed a septum** (OK1DFC quadrato, septum con choke tondo, **OM6AA circolare**): ✅ fatto in 0.3.0, scheda «🌀 Feed septum», risultati in `fdtd/RISULTATI_septum.md`
   - modello 3D openEMS senza simmetrie, porte coassiali TX/RX;
   - risultati: S11, isolamento, rapporto assiale, diagrammi in circolare (RHCP/LHCP);
   - disegni: setto a gradini quotato, sviluppo della lamiera, foratura dei connettori.
3. **Anteprima veloce**
   - tabelle pre-calcolate con openEMS per i feed senza modello rapido, così cambiando f/D o banda il risultato
     si vede subito;
   - confronto con le misure pubblicate (OK1DFC, VE4MA/WD5AGO, W1GHZ, OM6AA).

## Fonti

- W1GHZ, [Septum Polarizers and Feeds](http://www.w1ghz.org/antbook/conf/SEPTUM.pdf)
- W1GHZ, [VE4MA and Chaparral feeds with Septum Polarizers](http://www.w1ghz.org/antbook/conf/VE4MA_Chaparral_septum_feeds.pdf)
- OM6AA / Hazdra, [Prime-focus circular waveguide feed with septum polarization transformer](https://om6aa.eu/Prime_Focus_Circular_Waveguide_Feed_with_Septum_Polarization_Transformer.pdf)
- UK Microwave Group, [Microwave EME](https://wiki.microwavers.org.uk/Microwave_EME)
