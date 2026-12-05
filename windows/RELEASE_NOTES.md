## FeedLab LSC 0.3.1 beta per Windows e Linux / for Windows and Linux

**Versione di prova per i beta tester / Test version for beta testers.** Segnalate i problemi con il pulsante «Segnala un problema» / Please report problems with the «Report a problem» button.

**Installazione / Installation:** Windows: `FeedLab-LSC-Setup-0.3.1.exe` (senza diritti di amministratore / no admin rights) oppure / or `FeedLab-LSC-0.3.1-portable.zip`. Linux: `FeedLab-LSC-0.3.1-x86_64.AppImage` (`chmod +x`, poi doppio clic / then double-click). Controllo del file scaricato / check the download: `SHA256SUMS.txt`.

### 🇮🇹 Novità
- **OM6AA migliorato**: sonda ottimizzata con openEMS, adattamento in banda da −11,8 a −18,4 dB (±2,5 %). **OK1DFC**: sonda a 41,8 mm dal fondo, lunga 42,5 mm (−21 dB in banda).
- **Esempio OK1DFC + parabola 1,9 m** (f/D 0,35) per Bill KB2SA in `examples/septum_ok1dfc_1900`: macro CST, campo lontano per ANTC, S11/S21 e G/T vs elevazione. Guadagno 25,7 dBi, isolamento 15,6 dB con la parabola (29,5 dB feed da solo).
- **🌀 Feed septum** (nuova scheda): OK1DFC a guida quadrata, septum con choke tondo W1GHZ e OM6AA a guida tonda, a 23, 13, 9 e 6 cm. Due connettori N o SMA, uno per RHCP e uno per LHCP, senza ibrido.
- **Disegni per costruirlo**: setto quotato (DXF), sviluppo della lamiera della guida con le righe del setto (DXF), piastra di fondo con i fori dei connettori, PDF A3 e modello 3D STEP/STL.
- **Simulazione openEMS a 2 porte pronta**: uno zip con gli script per le due sonde (anche con la parabola davanti), oppure il calcolo nell'app; risultati con S11, isolamento, rapporto assiale, diagrammi RHCP/LHCP ed efficienza della parabola. Macro CST con feed e parabola.
- **Misure verificate con openEMS a 100 celle/λ**: OK1DFC isolamento 29,5 dB, S11 −24 dB, η 73% a f/D 0,35–0,40; W1GHZ η 76%. Sonda OK1DFC e gradini OM6AA ottimizzati con openEMS.
- **Polarizzazione circolare**: corretto il senso RHCP/LHCP nei risultati openEMS (convenzione IEEE).
- **Connettore: carica il datasheet** (scheda Ingresso coassiale, flangia «Altra»): da un PDF o da un'immagine del disegno FeedLab ricava lato flangia, interasse e Ø dei fori, foro del PTFE, Ø del pin e vite, senza internet (testo del PDF, OCR per disegni scansionati e foto). I valori si confermano con un clic e restano modificabili.
- **Disegno quotato N e SMA** con le lettere A–F dei campi: si vede subito quali misure servono, in scala con le quote inserite.
- **3D del connettore montato sul feed**: tubo sezionato, flangia, viti, PTFE, pin e sonda, piastra di fondo; vista esplosa.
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
- **Better OM6AA**: probe optimised with openEMS, in-band match from −11.8 to −18.4 dB (±2.5 %). **OK1DFC**: probe 41.8 mm from the back, 42.5 mm long (−21 dB in band).
- **OK1DFC + 1.9 m dish example** (f/D 0.35) for Bill KB2SA in `examples/septum_ok1dfc_1900`: CST macro, far field for ANTC, S11/S21 and G/T against elevation. Gain 25.7 dBi, isolation 15.6 dB with the dish (29.5 dB for the feed alone).
- **🌀 Septum feed** (new tab): OK1DFC square guide, W1GHZ septum with round choke and OM6AA round guide, for 23, 13, 9 and 6 cm. Two N or SMA connectors, one for RHCP and one for LHCP, no hybrid.
- **Drawings to build it**: dimensioned septum (DXF), flat pattern of the guide sheet with the septum lines (DXF), back plate with the connector holes, A3 PDF and STEP/STL 3D model.
- **Ready 2-port openEMS simulation**: a zip with the scripts for both probes (also with the dish in front), or the run inside the app; results with S11, isolation, axial ratio, RHCP/LHCP patterns and dish efficiency. CST macro with feed and dish.
- **Dimensions checked with openEMS at 100 cells/λ**: OK1DFC isolation 29.5 dB, S11 −24 dB, η 73% at f/D 0.35–0.40; W1GHZ η 76%. OK1DFC probe and OM6AA steps optimised with openEMS.
- **Circular polarisation**: RHCP/LHCP sense fixed in the openEMS results (IEEE convention).
- **Connector: load the datasheet** (Coaxial input tab, «Other» flange): from a PDF or a picture of the drawing FeedLab reads flange side, hole spacing and Ø, PTFE hole, pin Ø and screw, without internet (PDF text, OCR for scanned drawings and photos). The values are confirmed with one click and stay editable.
- **Dimensioned sketch for N and SMA** with the letters A–F of the fields: you see at once which measures are needed, to scale with the values entered.
- **3D of the connector mounted on the feed**: tube cut open, flange, screws, PTFE, pin and probe, back plate; exploded view.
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
