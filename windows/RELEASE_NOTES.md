## FeedLab LSC 0.2.1 beta per Windows e Linux / for Windows and Linux

**Versione di prova per i beta tester / Test version for beta testers.** Segnalate i problemi con il pulsante «Segnala un problema» / Please report problems with the «Report a problem» button.

**Installazione / Installation:** Windows: `FeedLab-LSC-Setup-0.2.1.exe` (senza diritti di amministratore / no admin rights) oppure / or `FeedLab-LSC-0.2.1-portable.zip`. Linux: `FeedLab-LSC-0.2.1-x86_64.AppImage` (`chmod +x`, poi doppio clic / then double-click). Controllo del file scaricato / check the download: `SHA256SUMS.txt`.

### 🇮🇹 Novità
- **Connettore: carica il datasheet** (scheda Ingresso coassiale, flangia «Altra»): da un PDF o da un'immagine del disegno FeedLab ricava lato flangia, interasse e Ø dei fori, foro del PTFE, Ø del pin e vite, senza internet (testo del PDF, OCR per disegni scansionati e foto). I valori si confermano con un clic e restano modificabili.
- **Disegno quotato N e SMA** con le lettere A–F dei campi: si vede subito quali misure servono, in scala con le quote inserite.
- **3D del connettore montato sul feed**: tubo sezionato, flangia, viti, PTFE, pin e sonda, piastra di fondo; vista esplosa.
- **Elevazione di lavoro nel 3D**: parabola inclinata sul palo con terreno, orizzonte, fascio principale e spillover; accanto T antenna, Tsys e G/T a quell'elevazione. Gli script openEMS e CST con la parabola calcolano il G/T con ANTC all'elevazione scelta.
- **Viti giuste e appoggio sul tubo**: la vite deve passare nei fori della flangia, preforo della vite, fori filettati o passanti con dado; la flangia piana sul tubo tondo con **adattatore a sella** (STEP/STL) o **zona spianata** (controllo della parete restante).
- **Feed + parabola nello stesso modello openEMS** (scheda Full-wave openEMS): parabola a primo fuoco con i supporti, posizione del feed regolabile e vista 3D del modello. Con due sonde si fanno due simulazioni e si ottiene la polarizzazione circolare. Metodo di Bill KB2SA, che ringraziamo.
- **G/T in funzione dell'elevazione** dal diagramma completo di feed e parabola, col metodo ANTC (codice Matlab di Martin Macaš e Rastislav Galuščák, 2009), anche da un campo lontano CST (formato vecchio e nuovo).
- **Export CST con feed e parabola**: macro .bas per CST vecchi e nuovi, sonde coassiali con porte discrete da 50 Ω.
- **Frequenza libera da 1200 a 9500 MHz**, in MHz (es. 8400 MHz); λ mostrata in cm.
- **Feed per parabole a 23, 13, 9 e 6 cm** (1,2–9,5 GHz, anche una frequenza libera): W2IMU dual-mode, VE4MA / Super-VE4MA, Chaparral 3 anelli e KB2SA a un choke profondo.
- **Parabola descritta da te**: primo fuoco o offset, piena o a rete (perdita della rete con la formula di Otoshi), precisione della superficie, ostacolo centrale; f/D anche da punti di profondità misurati sulla parabola. Valori tipici della banda quando manca un dato.
- **Feed in lamiera**, chiuso sul fondo da una piastra: spessori standard e niente lavorazioni al tornio obbligatorie.
- **🔌 Ingresso coassiale N o SMA**: posizione e lunghezza della sonda (una, o due a 90° per doppia lineare o circolare), fori del connettore nel modello 3D, nello STEP/STL e nel disegno PDF; flange N da 25,4 mm e da 17,5 mm, oppure le quote del tuo connettore.
- **G/T completo**: supporti del feed, isolamento tra le due sonde e perdita tra sonda e preamplificatore; la scheda dice quanto G/T costa ogni 0,1 dB di cavo.
- **openEMS** (opzionale) alimentato dalla sonda coassiale con porta da 50 Ω; verificato a 100 celle/λ (W2IMU a 5,76 GHz: stessa efficienza della porta in guida, 76,6% contro 76,4%). Posizione del feed migliore in ricezione e in trasmissione; sweep di arretramento, profondità e larghezza del choke.
- **Misure vs simulazione**: S11, diagramma di radiazione, Sole e cielo freddo (flusso RSTN 1415, 2695 e 4995 MHz) e guida alla taratura di feed e choke.

### 🇬🇧 What's new
- **Connector: load the datasheet** (Coaxial input tab, «Other» flange): from a PDF or a picture of the drawing FeedLab reads flange side, hole spacing and Ø, PTFE hole, pin Ø and screw, without internet (PDF text, OCR for scanned drawings and photos). The values are confirmed with one click and stay editable.
- **Dimensioned sketch for N and SMA** with the letters A–F of the fields: you see at once which measures are needed, to scale with the values entered.
- **3D of the connector mounted on the feed**: tube cut open, flange, screws, PTFE, pin and probe, back plate; exploded view.
- **Working elevation in the 3D**: dish tilted on its mast with ground, horizon, main beam and spillover; next to it antenna temperature, Tsys and G/T at that elevation. The openEMS and CST scripts with the dish compute the G/T with ANTC at the chosen elevation.
- **Right screws and seat on the tube**: the screw must pass the flange holes, tap drill of the screw, threaded or through holes with nuts; the flat flange on the round tube with a **saddle adapter** (STEP/STL) or a **flattened area** (wall left checked).
- **Feed + dish in one openEMS model** (Full-wave openEMS tab): prime-focus dish with struts, adjustable feed position and a 3D view of the model. With two probes, two runs give circular polarisation. Method by Bill KB2SA, with our thanks.
- **G/T against elevation** from the whole feed + dish pattern, with the ANTC method (Matlab code by Martin Macaš and Rastislav Galuščák, 2009), also from a CST far field (old and new layout).
- **CST export with feed and dish**: .bas macro for old and new CST, coaxial probes with 50 Ω discrete ports.
- **Free frequency from 1200 to 9500 MHz**, in MHz (e.g. 8400 MHz); λ shown in cm.
- **Feeds for 23, 13, 9 and 6 cm dishes** (1.2–9.5 GHz, also a free frequency): W2IMU dual-mode, VE4MA / Super-VE4MA, 3-ring Chaparral and KB2SA with one deep choke.
- **Your own dish**: prime focus or offset, solid or mesh (mesh loss from Otoshi's formula), surface accuracy, central obstruction; f/D also from depths measured on the dish. Typical values of the band where a figure is missing.
- **Sheet-metal feeds**, closed at the back by a plate: standard thicknesses and no lathe work required.
- **🔌 N or SMA coaxial input**: probe position and length (one probe, or two at 90° for dual linear or circular), connector holes in the 3D model, in the STEP/STL and in the PDF drawing; 25.4 mm and 17.5 mm N flanges, or the dimensions of your own connector.
- **Complete G/T**: feed struts, isolation between the two probes and loss between probe and preamplifier; the tab shows how much G/T every 0.1 dB of cable costs.
- **openEMS** (optional) fed by the coaxial probe with a 50 Ω port; checked at 100 cells/λ (W2IMU at 5.76 GHz: same efficiency as the waveguide port, 76.6% against 76.4%). Best feed position for receive and for transmit; sweep of choke setback, depth and width.
- **Measurements vs simulation**: S11, radiation pattern, sun and cold sky (RSTN flux at 1415, 2695 and 4995 MHz) and a guide to tuning feed and choke.

Il manuale sarà aggiornato nelle prossime versioni / The manual will be updated in the next versions.

Requisiti / Requirements: Windows 10/11 64-bit; Linux x86_64 (glibc 2.31+).
