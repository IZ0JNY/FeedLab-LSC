# FeedLab — Manuale d'uso

**Laboratorio di progettazione di feed / illuminatori a microonde, 10–134 GHz**
Versione {VERSION} · Software progettato da Ivan De Cesaris, IZ0JNY

## 1. Benvenuto in FeedLab

FeedLab progetta i **feed delle parabole** (l'illuminatore che sta nel fuoco del riflettore) per le bande radioamatoriali a microonde da **10 a 134 GHz**, e produce tutto quello che serve all'officina per costruirli. È pensato per chi lavora in EME, in tropo e in satellite: dalla scelta del feed per la *tua* parabola fino al disegno quotato, al file STEP per il CNC e alla verifica con un simulatore full-wave.

Il programma nasce da un'idea semplice: la simulazione numerica dei feed non deve essere un privilegio di chi ha licenze costose. FeedLab mette insieme le regole di progetto pubblicate (W1GHZ, OE2IGL, Skobelev, IZ0JNY…), un risolutore rapido a mode matching che risponde in pochi secondi e, quando serve, openEMS, un simulatore FDTD gratuito, che FeedLab installa e pilota da solo.

### 1.1 Cosa fa FeedLab

- **Sceglie il feed** più adatto alla tua parabola (catalogo commerciale di 36 modelli, oppure parabola misurata da te), al tuo obiettivo (guadagno in TX, G/T in RX, EME) e ai tuoi mezzi (tornio/CNC o solo lamiera).
- **Progetta il feed per l'illuminazione che scegli** (taper al bordo in dB) e calcola tutte le quote interne dalle regole pubblicate; ogni quota resta modificabile.
- **Simula il feed in pochi secondi** con il mode matching: S11 sulla banda, modi all'apertura, lobo nei piani E e H con l'angolo a −10 dB, centro di fase, efficienza sulla parabola, guadagno, temperatura di sistema e G/T.
- Ti fa **provare varianti** e vedere subito se il rapporto segnale/rumore migliora o peggiora (**Laboratorio**), con sensibilità, **ottimizzazione automatica**, **analisi delle tolleranze di lavorazione** (Monte Carlo) e ottimizzazione robusta.
- Progetta la **piastrina λ/4** dalla guida circolare del feed alla guida rettangolare WR e decide **come si fissano feed e piastrina** alla guida esterna: fori, filetti, lamature, viti, pin di allineamento.
- Produce il **disegno PDF quotato** (con le tolleranze), lo **STEP** per CAD/CAM e l'**STL** per la stampa 3D, del feed e della piastrina.
- Esporta **script pronti per openEMS e una macro per CST Studio Suite**, per chi vuole simulare altrove.
- Installa e pilota **openEMS** per una **verifica full-wave** (singola simulazione, convergenza della mesh, sweep di un parametro, space mapping).
- Genera i **documenti di progetto** (report completo, simulazioni, parabola, piastrina, montaggio, tabella di tutti i dati) e un **file di progetto** `.feedlab.json` da scambiare e riaprire.
- **Confronta le tue misure** (S11, diagramma di radiazione, Sun noise e cielo freddo) con la simulazione e dice se l'accordo è buono, discreto o scarso, con le cause probabili.

### 1.2 Cosa FeedLab non fa

- **Non sostituisce le misure**: i risultati sono *stime di progetto*. Sulle parabole reali l'efficienza è di solito 12–15 punti sotto il valore calcolato (W1GHZ, WD5AGO).
- **Non copre i feed sotto i 10 GHz** (per esempio i septum per 1296 MHz).
- Il risolutore rapido non vede tutto: transizioni dalla WR, viti, raccordi e difetti di lavorazione restano fuori. Per un progetto nuovo o molto modificato la conferma è openEMS.

> **Regola pratica.** Usa il risolutore rapido per *scegliere e mettere a punto*, openEMS per *confermare* un progetto nuovo o molto modificato, e una misura di return loss o di rumore solare per *verificare* il pezzo reale. FeedLab ti accompagna in tutti e tre i passi.

### 1.3 Il flusso di lavoro in dieci passi

| # | Dove | Cosa fai |
|---|---|---|
| 1 | Barra laterale | scegli banda, materiale, guida WR e forma della base |
| 2 | 🧭 Procedura guidata | scegli la parabola, l'obiettivo e l'illuminazione; FeedLab ordina i feed adatti |
| 3 | 📐 Progetto feed | controlli e ritocchi le quote; spessori di parete e base; profilo esterno CNC |
| 4 | 🎛️ Laboratorio | provi varianti, ottimizzi, analizzi le tolleranze |
| 5 | 📈 Simulazione & S11 · 🌐 Lobo 3D · 🧊 Modello 3D | guardi S11, lobi, efficienza, G/T e il pezzo in 3D |
| 6 | 🔩 Montaggio feed + piastrina | decidi come si fissa tutto alla guida esterna |
| 7 | 🔲 Piastrina WR | progetti la piastrina λ/4 e ne scarichi disegno e STEP |
| 8 | 📄 Disegno & STEP | scarichi PDF, STEP, STL e gli script per i simulatori |
| 9 | 🖥️ Full-wave openEMS | (facoltativo) confermi il progetto con una simulazione full-wave |
| 10 | 📦 Output di progetto · 🧪 Misure vs simulazione | generi i documenti, salvi il progetto e, a pezzo costruito, confronti le misure |

### 1.4 Novità delle versioni 1.0.3, 1.0.2 e 1.0.1

| Novità | Dove | Paragrafo |
|---|---|---|
| **1.0.3 · Controllo «pronto per la produzione»**: un riquadro verifica fori allineati, viti e filetti, lunghezze delle viti, teste, pareti minime, lamature e interno RF; esito verde, giallo o rosso con la correzione per ogni problema, anche in una pagina del PDF del montaggio | 🔩 Montaggio feed + piastrina | §13.5 |
| **1.0.3 · Viti consigliate e schema consigliato**: per ogni schema FeedLab propone la lunghezza commerciale delle viti (es. «4 × M3×12») e segna lo schema consigliato con il perché; nuovo campo per lo spessore della tua flangia della guida | 🔩 Montaggio feed + piastrina | §13.1, §13.2 |
| **1.0.3 · Piastrina avvitata alla base**: la base del feed può restare senza fori (predefinito) o avere fori passanti di sfogo per la punta delle viti della guida; avviso se la lamatura supera il 40% dello spessore della piastrina; se le teste delle viti finiscono dentro la tromba l'esterno del feed viene ristretto sopra la base (interno invariato); sulle flange rotonde anche filetto M2; a 24 GHz su piastrine sottili viti M2 a testa cilindrica Phillips | 🔩 Montaggio feed + piastrina | §13.2, §13.3 |
| **1.0.3 · Fori nel 3D**: passando il cursore su un foro di piastrina o feed compaiono tipo, diametro, vite, lamatura o filetto con passo; i fori filettati hanno il filetto vero, colorato come nel dettaglio; la rotella del mouse scorre la pagina, lo zoom si fa con Ctrl + rotella | 🔩 Montaggio feed + piastrina | §13.3 |
| **1.0.3 · Dettaglio 3D dell'accoppiamento**: **Pezzi trasparenti** (viti e lamature si vedono dentro flangia, piastrina e base), feed e guida più lunghi, e accanto allo spaccato la vista **Feed + piastrina montati, interi** | 🔩 Montaggio feed + piastrina | §13.4 |
| **1.0.3 · Schema di sezione con legenda numerata** e **cambio banda robusto**: ogni parte dello schema ha un numero spiegato nella legenda; cambiando banda più volte di fila piastrina e montaggio usano sempre la guida della banda scelta, e l'errore di cutoff dice quale guida, il suo cutoff e la misura minima | 🔩 Montaggio · 🔲 Piastrina WR · barra laterale | §13.1, §14 |
| **1.0.3 · Altre correzioni**: le unità restano in mm; solo fori e viti mostrano anche i pollici quando le viti sono UNC; con l'interfaccia in inglese i file generati hanno nomi inglesi (`_plate`, `_data`, `_dish`…); niente più rettangolo grigio intorno alla pagina dopo lo scorrimento da tastiera | varie | §13.1, §17.1 |
| **1.0.2 · Guida con flangia rotonda**: da 47 GHz in su (WR-22, WR-19, WR-15, WR-12, WR-10, WR-8, WR-6, flange rotonde MIL) il campo della barra laterale si chiama **Guida d'onda, flangia rotonda** invece di «Guida d'onda rettangolare»; lo stesso nella scheda Piastrina WR, nei disegni PDF e nel report | barra laterale · 🔲 Piastrina WR | §3.1, §6.1, §14 |
| **1.0.2 · Viti UNC di default**: le flange standard usano viti in pollici (UNC), quindi FeedLab parte con **Pollici (UNC)**; con **Metriche (M)** propone la vite metrica che passa nei fori standard (WR-90 M4, WR-75 … WR-34 M3, WR-28 e flange rotonde da 47 GHz M2.5) | 🔩 Montaggio feed + piastrina | §13.1, §22.3 |
| **1.0.2 · Viste 3D senza deformazioni**: tutte le viste 3D usano una proiezione ortografica e mostrano il pezzo intero al 90% del riquadro; le piastrine rotonde non sembrano più curve e il lobo 3D si vede tutto | 🌐 Lobo 3D · 🧊 Modello 3D · 🔩 Montaggio · 🔲 Piastrina WR | §11, §12, §13.3 |
| **1.0.2 · Sezione assiale**: accanto alla sezione laterale c'è la **Vista dalla bocca**; passando su una quota la parte si evidenzia in arancione, senza scritte sopra il disegno | 📐 Progetto feed | §8.2 |
| **1.0.2 · Apri dai miei feed**: i tre modi di aprire un progetto stanno affiancati; il blocco centrale elenca i progetti salvati nella cartella output, i più recenti in cima | 📦 Output di progetto | §17.3 |
| **1.0.2 · Lista feed senza trombe**: horn conico, tromba rettangolare e tromba diagonale non sono più tra i tipi di feed | 🧭 Procedura guidata · 📐 Progetto feed | §7.7 |
| **1.0.2 · Altre correzioni**: spessore di parete proposto almeno 2 mm; cambiando banda dopo aver aperto un progetto il feed viene riprogettato per la nuova frequenza; openEMS propone sempre almeno 100 celle per λ; campi allineati nelle righe di controlli; l'installer Windows avvisa se FeedLab è già installato e sovrascrive il programma senza toccare la cartella output | varie | §4.1, §8.1, §16.3 |
| **Cartella output predefinita**: con **💾 Salva anche nella cartella output** (attiva di default) i file generati vanno anche in `output\<nome file>\` nella cartella di FeedLab (su Linux accanto al file .AppImage); se non è scrivibile si usa *Documenti\FeedLab\output*. Percorso mostrato e pulsante **📂 Apri la cartella** | 📦 Output di progetto | §17.1 |
| **Sezione assiale interattiva**: passando il mouse su una quota la parte si colora di arancione sul disegno; passando sul disegno compare il nome della quota con il valore | 📐 Progetto feed | §8.2 |
| **3D dell'accoppiamento piastrina – feed**: lamature e apertura λ/4 della piastrina dal lato della guida, come nel disegno; niente più sfarfallio tra viti e filetti; le viste 3D partono più indietro e mostrano tutto il pezzo | 🔩 Montaggio feed + piastrina | §13.3, §13.4 |

### 1.5 Novità della versione 1.0.0

| Novità | Dove | Paragrafo |
|---|---|---|
| **FeedLab 1.0.0**: prima versione stabile, senza più la dicitura BETA TEST (segue la 0.4.35) | barra laterale · ℹ️ Credits | §4.4 |
| **💙 Sostieni FeedLab LSC**: riquadro in evidenza con sei piccoli feed colorati nel metallo di ogni livello (Alluminio 5 €, Ottone 10 €, Rame 20 €, Argento 50 €, Oro 100 €, Platino offerta libera): scegli il livello e premi **Dona con PayPal**. Gli stessi livelli sono anche in fondo alla pagina di download | ℹ️ Credits | §19 |

## 2. Teoria dei feed in breve

Questo capitolo spiega in poche pagine cosa deve fare un feed (illuminatore) e come si leggono i numeri che FeedLab mostra in tutte le schede: f/D, taper al bordo, spillover, efficienza, centro di fase, cross-pol, S11, G/T. Poi descrive i feed più citati nella letteratura radioamatoriale e quelli che FeedLab sa progettare. Le curve sono calcolate con gli stessi modelli dell'app.

### 2.1 Cosa deve fare un feed

Il feed sta nel fuoco della parabola e trasforma l'onda che arriva dalla guida d'onda in un'onda sferica che illumina il riflettore (in ricezione fa il contrario). Un buon feed:

- **illumina tutta la parabola** e manda poca energia oltre il bordo (spillover);
- ha **un solo centro di fase**, cioè l'onda sembra partire da un punto, da mettere nel fuoco;
- ha **lobi uguali nei piani E e H**, così la parabola è illuminata in modo simmetrico e la cross-polarizzazione è bassa;
- è **adattato** alla guida (S11 basso, almeno −20 dB) e ha **poche perdite ohmiche**;
- **ingombra poco** davanti a una parabola prime focus (blocking);
- per l'EME: **guarda poco il terreno caldo** dietro e intorno alla parabola, perché ogni kelvin di rumore conta.

Non esiste il feed migliore in assoluto: esiste il feed giusto per una certa parabola (f/D, offset o prime focus), una banda e un obiettivo (guadagno massimo oppure G/T massimo).

### 2.2 f/D e angolo di apertura

Il rapporto **f/D** (distanza focale diviso diametro) fissa l'angolo sotto cui il feed vede il bordo della parabola. Il semi-angolo è

**θ₀ = 2 · arctan( 1 / (4 · f/D) )**

![A sinistra tre parabole con f/D 0.3, 0.45 e 0.7 e il loro angolo di apertura; a destra il semi-angolo θ₀ e l'attenuazione di spazio al bordo in funzione di f/D]({IMG}/t01_geometry.jpg)

| f/D | θ₀ | Attenuazione di spazio al bordo | Tipo di parabola |
|---|---|---|---|
| 0.25 | 90.0° | 6.0 dB | profonda, fuoco nel piano del bordo |
| 0.30 | 79.6° | 4.6 dB | prime focus profonda |
| 0.35 | 71.1° | 3.6 dB | prime focus |
| 0.40 | 64.0° | 2.9 dB | prime focus classica EME |
| 0.45 | 58.1° | 2.3 dB | prime focus poco profonda |
| 0.50 | 53.1° | 1.9 dB | |
| 0.60 | 45.2° | 1.4 dB | offset (f/D equivalente) |
| 0.70 | 39.3° | 1.0 dB | offset |
| 0.80 | 34.7° | 0.8 dB | offset lunghe |
| 1.00 | 28.1° | 0.5 dB | |

Il bordo della parabola è più lontano dal fuoco del vertice: il segnale ci arriva più debole anche con un feed isotropo. È l'**attenuazione di spazio**, 40·log₁₀(1/cos(θ₀/2)) dB. Il **taper al bordo** che FeedLab mostra è la somma di questa e del livello del lobo del feed a θ₀.

Una parabola **offset** è un pezzo di una parabola più grande: il feed la vede sotto un angolo più piccolo e FeedLab usa l'**f/D equivalente** di quel pezzo (§7.2). Per questo i feed per offset sono più stretti e più lunghi di quelli per prime focus.

Le design guide di **OE2IGL** (W2IMU e corrugato assiale) partono dall'**angolo di apertura completo** 2·θ₀ invece che dall'f/D. Per una prime focus è la stessa informazione: FeedLab fa la conversione da sé e nelle note del feed scrive l'angolo usato (con f/D 0.6 sono 90.5°). Con una offset l'angolo viene dalla geometria della parabola (f/D equivalente), non dall'«F/D» dei datasheet TV, che usa un'altra convenzione: in quel caso le note lo ricordano.

### 2.3 L'efficienza e il compromesso spillover / illuminazione

L'efficienza d'apertura η dice quanta parte della superficie della parabola lavora davvero. FeedLab la scompone in fattori che si moltiplicano:

| Fattore | Cosa misura | Come migliorarlo |
|---|---|---|
| **Spillover** (efficienza di spillover η_spill) | frazione della potenza irradiata dal feed che la parabola intercetta: η_spill = potenza intercettata / potenza totale. Il resto, lo spillover, cade oltre il bordo ed è perso | lobo più stretto o parabola più profonda |
| **Illuminazione** (efficienza di taper) | quanto è uniforme l'illuminazione sull'apertura; da non confondere con il *taper al bordo* (§2.2), che è il livello al bordo rispetto al centro in dB | lobo più largo: bordo illuminato quasi come il centro |
| **Fase** | quanto l'onda riflessa è in fase sull'apertura | centro di fase nel fuoco, fronte d'onda sferico |
| **Polarizzazione (cross-pol)** | parte della potenza nella polarizzazione voluta | lobi E e H uguali |
| **Blocking** | ombra del feed e dei supporti (prime focus) | feed piccolo; zero sulle offset |
| **Perdite ohmiche** | potenza persa nel metallo | buon conduttore, superfici lisce (§22.1) |

Spillover e illuminazione tirano in direzioni opposte: un lobo largo illumina bene il bordo ma ne manda molto fuori, un lobo stretto non spreca niente fuori ma lascia il bordo al buio. Il prodotto ha un massimo piatto intorno a **10–11 dB di taper al bordo**, circa **82 %** per un feed ideale cos^q.

![Spillover, illuminazione e loro prodotto in funzione del taper al bordo per un feed ideale cos^q su f/D 0.40. In giallo la zona 10–12 dB (guadagno massimo), in grigio 12–16 dB (G/T, EME)]({IMG}/t02_efficiency.jpg)

Per **ricevere** (EME, radioastronomia) si sceglie un taper un po' più forte, **12–16 dB**: si perde qualche decimo di dB di guadagno ma il feed vede molto meno terreno caldo oltre il bordo, la temperatura d'antenna scende e il **G/T** sale. È quello che fa l'obiettivo «G/T» della procedura guidata (§7.4).

Sulle parabole reali un buon feed arriva al **70–80 %** dopo tutti i fattori; più del 85 % è un risultato eccezionale. FeedLab mostra η e i suoi fattori in Simulazione & S11 (§10) e li verifica con openEMS (§16).

### 2.4 Centro di fase

Il **centro di fase** è il punto da cui l'onda sferica del feed sembra partire. Va messo nel fuoco: con un errore di qualche decimo di λ lungo l'asse l'efficienza cala (errore di fase), con un errore laterale il fascio si sposta (squint). Nei feed il centro di fase di solito è dentro il feed, dietro l'apertura, e si sposta con la frequenza e un po' tra i piani E e H. FeedLab lo calcola come il punto che massimizza l'efficienza e lo mostra in Simulazione & S11 (§10) e nei risultati di openEMS (§16).

### 2.5 Piani E e H, modi e cross-polarizzazione

In un feed polarizzato lungo x il **piano E** contiene il campo elettrico (φ = 0°) e il **piano H** è perpendicolare (φ = 90°). In una guida circolare aperta il modo fondamentale **TE11** ha un campo quasi uniforme lungo il piano E e che si annulla verso le pareti lungo il piano H: per questo il lobo nel piano E è più stretto e ha lobi laterali più alti.

![Guida circolare aperta di 1.3 λ: piano E (grigio continuo) molto più stretto del piano H. Aggiungendo circa il 20 % di modo TM11 in fase (feed dual-mode) il piano E si allarga e diventa quasi uguale al piano H, che non cambia]({IMG}/t03_patterns.jpg)

Se i due piani sono diversi la parabola è illuminata in modo ellittico e a φ = 45° nasce una componente nella polarizzazione sbagliata: la **cross-polarizzazione** (Ludwig 3), proporzionale alla differenza tra i lobi E e H. Ci sono tre modi classici di rendere uguali i due piani:

1. **Dual-mode (Potter)**: uno scalino o un cono genera il modo **TM11**, e un cilindro di fasatura lo porta in fase con il TE11 all'apertura. È a banda stretta (qualche per cento) perché la fase dipende dalla lunghezza.
2. **Corrugazioni** (scanalature profonde circa λ/4): impongono il modo ibrido **HE11**, con lobi E/H quasi identici, cross-pol bassissima e larga banda.
3. **Anelli choke** (scanalature coassiali intorno all'apertura): fermano le correnti sul bordo esterno, allargano il piano E e riducono la radiazione all'indietro. Sono adatti ai lobi larghi delle parabole profonde.

### 2.6 Adattamento, perdite e rumore

- **S11 / ROS**: la potenza riflessa verso la guida. −20 dB (ROS 1.22) vuol dire 1 % riflesso, 0.04 dB di perdita: va bene per tutti gli usi. Gli scalini e le piastrine λ/4 servono a ottenerlo (§14).
- **Perdite ohmiche**: piccole (centesimi di dB) con rame, ottone argentato o alluminio a 10 GHz; crescono con la frequenza (profondità di penetrazione δ) e con la rugosità.
- **Temperatura d'antenna** e **G/T**: ogni decimo di dB di perdita davanti al LNA aggiunge circa 7 K; lo spillover verso il terreno (circa 290 K) aggiunge rumore in proporzione. Per l'EME il G/T conta più del guadagno.

### 2.7 Blocking

Su una parabola prime focus il feed e i suoi supporti fanno ombra al centro dell'apertura. Con un feed di diametro d su una parabola D la perdita è circa (1 − (d/D)²)² e in più aumentano i lobi laterali. Su parabole grandi (D > 30 λ) è quasi trascurabile, su parabole piccole conviene un feed stretto (guida aperta, VE4MA) invece di uno corrugato largo. Sulle offset il blocking è zero.

### 2.8 I feed più citati

| Feed | Principio | f/D tipico | Banda | Costruzione |
|---|---|---|---|---|
| **Guida circolare aperta (coffee-can)** | solo modo TE11 | 0.25–0.4 | larga | tubo |
| **W2IMU dual-mode** (Turrin, 1967) | TE11 + TM11 generato da uno scalino, cilindro di fasatura | 0.5–0.95, offset | stretta (fasatura) | tornio |
| **Pickett-Potter** (Potter 1963, Pickett 1984) | dual-mode con scalino, cono e cilindro | 0.5–0.95 | stretta (fasatura) | tornio |
| **Dual-mode 'optimum' Skobelev** (Skobelev 2001, tabella W1GHZ 2006) | dual-mode: scalino da 1.016 λ a 1.3 λ e cono, quote ottimizzate | > 0.9 | stretta (fasatura) | tornio |
| **Dual-Flare** | scalino + cono + cilindro di fasatura + secondo cono | 0.6–0.9 | stretta (fasatura) | tornio |
| **Chaparral** | guida circolare + anelli coassiali | < 0.4 | media | tornio |
| **VE4MA / Super-VE4MA** | guida circolare + choke (derivato dal Kumar) | 0.35–0.45 | media | tornio |
| **Corrugato (scalare, assiale)** | modo ibrido HE11 imposto da scanalature profonde circa λ/4 | 0.33–0.9 | larga | tornio |

Il campo d'uso di ogni feed è in §7.7; la classifica in §7.6 calcola l'efficienza di ogni feed sulla tua parabola. Alcune note:

- **Guida aperta e coffee-can**: un tubo del diametro giusto, con o senza tazza (coffee-can). I piani E e H non sono uguali (§2.5). Sopra circa 0.95 λ di diametro possono propagarsi modi superiori che deformano il lobo (squint): FeedLab lo segnala.
- **W2IMU, Pickett-Potter, Skobelev e Dual-Flare**: feed dual-mode lisci. Le quote (diametri, angolo del cono, lunghezza di fasatura) contano al decimo di millimetro alle bande alte: il Laboratorio mostra quali sono critiche (§9).
- **VE4MA e Chaparral**: feed con anelli choke intorno all'apertura, per le parabole prime focus profonde. Il modello rapido di FeedLab non li descrive con precisione (§10.4): per loro fanno fede openEMS (§16) e i progetti del repository (§17.4).
- **Corrugati**: FeedLab progetta la versione a scanalature assiali (CT1DMK, calcolo OE2IGL), che si tornisce dal davanti invece che con scanalature radiali.

Per approfondire: il libro online di Paul Wade W1GHZ «Microwave Antenna Book» (capitolo sui feed), gli articoli di OE2IGL e VE4MA, e P.-S. Kildal, «Foundations of Antenna Engineering». Gli autori di ogni feed sono anche in ℹ️ Credits (§19).

## 3. Tutte le funzioni in un colpo d'occhio

Questo capitolo elenca **ogni funzione** di FeedLab, scheda per scheda. Ogni voce rimanda al capitolo che la spiega in dettaglio.

### 3.1 Barra laterale (§6)

- Scelta della **banda** radioamatoriale (10.368, 24.048, 47.088, 76.032, 122.25, 134.928 GHz) o di **qualsiasi frequenza** tra 10 e 140 GHz; lunghezza d'onda λ mostrata subito.
- **Nome e versione** in testa alla barra (📡 FeedLab 1.0.3): si vede subito quale versione stai usando.
- **Riepilogo** di parabola (tipo, D, f/D, angolo di apertura) e feed scelti.
- **ℹ️ Informazioni sui materiali**: tabella di confronto di 27 materiali (conducibilità, rugosità, perdite rispetto al rame, lavorabilità, prezzo, reperibilità, resistenza agli agenti atmosferici, trattamenti, pro e contro).
- **Materiale del feed** (all'avvio **Alluminio 6082/6061 T6**) con σ, profondità di penetrazione δ alla tua frequenza e nota pratica.
- **Guida d'onda rettangolare** WR della banda (dimensiona piastrina, foratura e base); da 47 GHz in su, dove le flange sono rotonde, il campo si chiama **Guida d'onda, flangia rotonda**.
- **Base del feed** circolare o quadrata come la flangia.
- **Lingua** (Italiano / English), **ℹ️ Credits**, **🔄 Controlla aggiornamenti**, **📖 Manuale**, **🐞 Segnala un problema**, **🩺 Info diagnostica**, stato di openEMS, **⏻ Chiudi FeedLab** (versione nel browser).

### 3.2 🧭 Procedura guidata (§7)

- Parabola dal **catalogo** (11 costruttori, 36 modelli, con la fonte di ogni dato) o **custom** (offset con quattro modi di inserire i dati; prime focus con f/D o profondità).
- **Ho misurato la mia parabola**: assi e profondità misurati al posto del datasheet.
- **Riepilogo della parabola**: f/D equivalente, angolo di apertura, D in λ, HPBW, guadagno al 60 %, perdita di Ruze dalla precisione della superficie.
- Opzioni: **polarizzazione**, **obiettivo** (guadagno, G/T, minimo rumore), **mezzi di costruzione**, **stima con simulazione rapida**.
- **Illuminazione della parabola** automatica o con il **taper al bordo** scelto da te: diagramma lungo il diametro, parabola illuminata in 3D, spillover, efficienza di illuminazione, superfici entro −3 e −10 dB, f/D di progetto.
- **🔎 Trova il feed migliore**: classifica dei feed con η stimata, f/D ottimo, ingombro, motivi e avvertenze; **➡️ Usa questo feed**.

### 3.3 📐 Progetto feed (§8)

- **Tipo di feed** (13 tipi), **quote interne** tutte modificabili con nome e sigla, colori per lunghezze, diametri e angoli.
- **Spessore della parete** e **spessore della base** (automatico o tuo).
- **Sezione assiale quotata**, con la quota sotto il mouse evidenziata in arancione e il suo nome sul disegno; lunghezza totale, ingombro, tolleranza consigliata, note della regola di progetto, "Progettato per f/D …".
- **🛠️ Lavorazione CNC dell'esterno**: profilo esterno semplificato e raccordi, senza toccare l'interno.
- **Applica modifiche / Ripristina progetto**; promemoria openEMS per le modifiche grandi.

### 3.4 🎛️ Laboratorio (§9)

- **Scenario d'uso**: obiettivo TX/RX/EME, elevazione, NF dell'LNA, perdita di linea, RMS della superficie, attenuazione zenitale.
- **Cursori delle quote** e **risultato rispetto al progetto di partenza**: Δ S/N, efficienza, guadagno, G/T, T antenna, S11, taper; perdita ohmica, **Tsys** scomposta.
- Lobo variante/progetto con i punti a −10 dB; efficienza vs f/D.
- **💡 Consigli** in parole semplici, **🔬 Sensibilità**, **🤖 Ottimizzazione automatica**.
- **🎯 Tolleranze di lavorazione e resa** (Monte Carlo), quote critiche, tolleranze nel disegno PDF, **🛡️ Ottimizzazione robusta**.

### 3.5 📈 Simulazione & S11 · 🌐 Lobo 3D · 🧊 Modello 3D (§10–§12)

- **S11** sulla banda (feed lisci), **contenuto modale** all'apertura, **lobo** E/H con −10 dB e bordo della parabola, **efficienza vs f/D** scomposta, centro di fase, HPBW, lobo laterale, guadagno teorico e reale, **G/T**.
- Uso del **lobo full-wave openEMS** al posto di quello rapido.
- **Lobo 3D** con dinamica regolabile; **modello 3D** del solido reale con sezione a quarto.

### 3.6 🔩 Montaggio · 🔲 Piastrina WR · 📄 Disegno & STEP (§13–§15)

- Cinque **schemi di montaggio**, viti metriche o UNC, menu **Avanzate** con ogni foro, filetto, lamatura, vite, pin, misura e spessore della piastrina; **sezione del pacco** e **3D in tempo reale** con gli avvisi; **🔍 Dettaglio 3D dell'accoppiamento piastrina – feed** con le filettature, lamature della piastrina dal lato della guida, vista dall'alto o **da sotto (lato guida)** e controllo dei fori.
- **Piastrina λ/4**: polarizzazione, Ø della guida circolare, raggio della fresa, versione ottimizzata con openEMS, viste, **PDF** e **STEP** della piastrina.
- **Disegno PDF** del feed (sezione quotata, tabella delle quote, cartiglio, foglio della flangia forata, tabella delle tolleranze), **STEP**, **STL**, **parametri JSON**, **script openEMS** e **macro CST** con stima di celle, RAM e durata.

### 3.7 🖥️ Full-wave openEMS (§16)

- **① Installazione** guidata (Windows), controllo binding Python e versione di Python, avviso di nuove versioni.
- **② Nuova analisi**: singola, convergenza della mesh, sweep di un parametro; celle per λ nel feed e in aria, gradazione, simmetria, sfera completa, campo E per ParaView, stima calibrata di celle, RAM e durata, anteprima della geometria; casella **Includi piastrina λ/4 + guida WR (assieme completo)** per simulare guida WR, piastrina e feed insieme.
- **③ Simulazioni**: stato, log, ferma, apri cartella, elimina.
- **④ Risultati**: S11, lobi, efficienza, guadagno, G/T, centro di fase, confronto fra simulazioni, verifica della convergenza, report HTML, caricamento di un `results.json` da un altro PC.
- **⑤ Space mapping**: openEMS corregge il modello rapido finché il risultato full-wave smette di migliorare.

### 3.8 📦 Output di progetto · 🧪 Misure vs simulazione · ℹ️ Credits (§17–§19)

- Undici **documenti** a scelta (PDF, CSV, JSON, STEP/STL, script; la piastrina con PDF + STEP), **ZIP** con tutto, copia automatica nella **cartella output** con **📂 Apri la cartella**, **📂 Apri un file di progetto**, **🌐 Progetti dal repository pubblico**, **📊 Confronta progetti**.
- **① S11 / ROS** misurato (Touchstone o CSV) con correzione del cavo; **② Diagramma di radiazione** misurato; **③ Sole e cielo freddo** (T antenna ed efficienza dalla misura); **④ Lobo da CST / HFSS / GRASP**; guida pratica alle misure; misure salvate nel progetto.
- **Credits**: autore, licenza GPL v3, contributori, fonti tecniche, dati delle parabole, librerie.

## 4. Installazione, avvio e aggiornamenti

### 4.1 Windows (consigliato)

1. Apri la pagina **Releases** del repository GitHub **IZ0JNY/FeedLab** e scarica l'ultima versione.
2. Scegli uno dei due pacchetti:
   - **Installer** `FeedLab-Setup-x.y.z.exe` — non servono diritti di amministratore; FeedLab compare nel menu Start con due voci: **FeedLab** (finestra propria) e **FeedLab (nel browser)**. La **lingua** si sceglie durante l'installazione.
   - **Portable** `FeedLab-x.y.z-portable.zip` — estrai in una cartella qualsiasi e fai doppio clic su `FeedLab.bat`. Non installa nulla; la lingua segue Windows e si cambia nella barra laterale.
3. Facoltativo: controlla il file scaricato con `SHA256SUMS.txt`, pubblicato con la release.

**Avviso SmartScreen.** Finché l'installer non è firmato digitalmente, Windows **SmartScreen** può dire "Windows ha protetto il PC": clicca **Ulteriori informazioni → Esegui comunque**. Dalla 0.4.33 la firma è predisposta: quando arriverà il certificato (SignPath Foundation), `FeedLab-Setup-x.y.z.exe` uscirà firmato con editore verificato e l'avviso sparirà. Lo zip portable e l'AppImage non sono firmati.

FeedLab si apre nella sua finestra (Microsoft Edge WebView2, compreso in Windows 10 e 11). Senza WebView2 si apre nel browser predefinito.

**Aggiornare.** Installare una versione nuova sopra quella vecchia aggiorna l'installazione esistente: stessa cartella, stesse voci nel menu Start. Le impostazioni, i progetti e le simulazioni openEMS restano (§4.6). Dalla 1.0.2, se FeedLab è già installato, l'installer lo dice e chiede se sovrascriverlo: vengono sostituiti solo i file del programma, la cartella **output** con i tuoi progetti resta com'è.

### 4.2 Linux (AppImage)

Ogni release contiene anche `FeedLab-x.y.z-x86_64.AppImage`, con Python e tutte le librerie già dentro:

```
chmod +x FeedLab-x.y.z-x86_64.AppImage
./FeedLab-x.y.z-x86_64.AppImage
```

La finestra nativa usa GTK/WebKit2 (presenti in quasi tutte le distribuzioni desktop); se mancano, FeedLab si apre nel browser.

### 4.3 Dai sorgenti (Linux, macOS, Windows)

```
pip install -e .
feedlab-gui
```

Serve Python 3.10 o più recente. In alternativa `streamlit run feedlab/app.py` apre l'interfaccia nel browser.

### 4.4 Versioni

Dalla **1.0.0** FeedLab è una versione stabile: non scade e non ha limiti d'uso, è software libero con licenza GPL v3. Le versioni precedenti (fino alla 0.4.35) erano indicate come BETA TEST. Il numero di versione è in testa alla barra laterale e nella scheda ℹ️ Credits.

### 4.5 Nuove versioni

A ogni avvio FeedLab chiede a GitHub l'ultima release. Se c'è una versione più nuova si apre la finestra **🆕 Nuova versione disponibile** con le **novità** (nella tua lingua) e il pulsante **⬇️ Scarica la nuova versione**. In qualunque momento puoi premere **🔄 Controlla aggiornamenti** nella barra laterale: risponde con la versione nuova, con "Hai già l'ultima versione", oppure con il motivo preciso per cui GitHub non risponde.

Il certificato di GitHub lo verifica **il sistema operativo**, come fa il browser: il controllo funziona anche con gli antivirus che ispezionano le connessioni HTTPS. Non viene inviato nessun dato personale.

### 4.6 Dove FeedLab tiene i dati

| Cosa | Dove |
|---|---|
| Impostazioni, progetto corrente salvato in automatico, log | cartella di configurazione: `%APPDATA%\FeedLab` su Windows, `~/.config/FeedLab` su Linux |
| Simulazioni openEMS (una cartella per simulazione) | *Documenti\FeedLab\openEMS*; ogni simulazione si apre con **📂 Apri cartella** in ③ Simulazioni |
| openEMS installato dalla procedura guidata | `%LOCALAPPDATA%\Programs\openEMS` (proposta, modificabile) |
| File generati in 📦 Output di progetto (PDF, STEP, STL, ZIP) | cartella `output\<nome file>` dentro la cartella di FeedLab (su Linux accanto al file .AppImage); se non è scrivibile, *Documenti\FeedLab\output* (§17.1). In più li puoi scaricare con i pulsanti ⬇️ |

Il **progetto aperto** viene salvato in automatico, in background, ogni volta che cambia: lo legge anche **EMELab** (il programma gemello per il calcolo dei collegamenti EME) con il pulsante *Prendi da FeedLab*.

## 5. Lo schermo in sintesi

![FeedLab all'avvio: nessuna scelta predefinita]({IMG}/s01_start.jpg)

### 5.1 Barra laterale e schede

La finestra ha due parti:

- la **barra laterale** a sinistra: banda, materiale, guida d'onda, base del feed e i pulsanti di servizio;
- le **schede** in alto, da usare da sinistra a destra. La barra delle schede va a capo su più righe, così sono tutte visibili senza scorrere.

| Scheda | Cosa ci fai | Capitolo |
|---|---|---|
| 🧭 **Procedura guidata** | scegli parabola, obiettivo, mezzi e illuminazione; FeedLab ordina i feed adatti | §7 |
| 📐 **Progetto feed** | vedi e modifichi tutte le quote; spessori di parete e base; profilo esterno CNC | §8 |
| 🎛️ **Laboratorio** | varianti, Δ S/N, bilancio di rumore, sensibilità, ottimizzazione, tolleranze | §9 |
| 📈 **Simulazione & S11** | S11, modi all'apertura, lobo con angolo a −10 dB, efficienza, centro di fase, G/T | §10 |
| 🌐 **Lobo 3D** | lobo di irradiazione del feed in 3D | §11 |
| 🧊 **Modello 3D** | il solido del feed, con la base forata, ruotabile | §12 |
| 🔩 **Montaggio feed + piastrina** | come si fissano feed e piastrina alla guida esterna | §13 |
| 🔲 **Piastrina WR** | piastrina λ/4 verso la guida WR: apertura, spessore, viste, PDF e STEP | §14 |
| 📄 **Disegno & STEP** | disegno PDF, STEP, STL, script openEMS e CST | §15 |
| 🖥️ **Full-wave openEMS** | verifica full-wave facoltativa | §16 |
| 📦 **Output di progetto** | documenti, file di progetto, progetti pubblici, confronto | §17 |
| 🧪 **Misure vs simulazione** | le tue misure sovrapposte alla simulazione | §18 |
| ℹ️ **Credits** | autore, licenza, contributori, fonti | §19 |

### 5.2 Nessuna scelta predefinita (tranne il materiale)

**All'avvio non c'è nessuna scelta predefinita**, tranne il **materiale del feed**, che parte da **Alluminio 6082/6061 T6** (dalla 0.4.34; lo cambi quando vuoi, e un progetto aperto tiene il suo). Finché non scegli **frequenza**, **parabola** e **tipo di feed**, le schede mostrano un breve messaggio, per esempio "Per iniziare seleziona: banda, parabola", con cosa manca e dove sceglierlo. Così nessun risultato nasce da un valore che non hai deciso tu.

### 5.3 L'invito alla validazione

Ogni **5 modifiche** al progetto (quote, materiale, illuminazione, base, montaggio…) compare per qualche secondo un avviso che invita a lanciare una simulazione nella scheda 🖥️ Full-wave openEMS: è più lenta ma più precisa del simulatore veloce, valida i dati e mostra se i due risultati convergono. È solo un promemoria.

### 5.4 Un'interfaccia che risponde subito

I calcoli pesanti (mode matching, modelli 3D con OpenCascade, progetto completo per il salvataggio automatico) vengono **messi in cache** e ricalcolati solo quando cambiano i dati che li riguardano; il salvataggio del progetto gira in background.

Dalla 0.4.33, in molte parti dell'app un clic o un cursore **aggiorna solo quella parte**, non tutte le 13 schede: nel Laboratorio le sezioni 🔬 Sensibilità, 🤖 Ottimizzazione automatica, 🎯 Tolleranze di lavorazione e resa e l'ottimizzazione robusta; il cursore **Dinamica (dB)** del 🌐 Lobo 3D; la casella **Sezione a quarto** del 🧊 Modello 3D; gli script per simulatori in Disegno & STEP; **📊 Confronta progetti** e tutta la scheda **🧪 Misure vs simulazione**. I modelli 3D reali (base forata, base quadrata, piastrina) non si ricalcolano a ogni clic se la geometria non cambia. **Applica l'ottimo al progetto** e **Applica il progetto robusto** aggiornano invece tutta la pagina, così disegno, STEP e openEMS usano subito le quote nuove.

Mentre un calcolo è in corso, in alto a destra compare l'indicatore di Streamlit; i calcoli lunghi (ricerca del feed, tolleranze, ottimizzazione) hanno il loro messaggio di attesa.

## 6. La barra laterale, campo per campo

![Barra laterale dopo aver scelto banda, materiale, parabola e feed]({IMG}/s02_sidebar.jpg)

### 6.1 Progetto

| Campo | Cos'è | Note |
|---|---|---|
| **📡 FeedLab 0.4.34** | nome e **versione** del programma, in testa alla barra | (0.4.34) la versione sta accanto al nome, con la stessa grandezza: citala quando segnali un problema |
| **Banda** | frequenza di lavoro | 10.368, 24.048, 47.088, 76.032, 122.25, 134.928 GHz, oppure **Altra frequenza…** (campo **Frequenza (GHz)**, 10–140 GHz, al MHz) |
| **λ** | lunghezza d'onda nello spazio libero | tutti i valori "in λ" di FeedLab si riferiscono a questa |
| **Parabola / Feed** | riepilogo della parabola (offset o prime focus, D, f/D, angolo di apertura) e del feed scelti | compare dopo la scelta |
| **ℹ️ Informazioni sui materiali** | tabella di confronto dei materiali | vedi §6.2 |
| **Materiale del feed** | il metallo o il rivestimento del feed, in ordine alfabetico; all'avvio **Alluminio 6082/6061 T6** | fissa conducibilità σ e rugosità → perdite ohmiche e rumore; sotto: σ, **profondità di penetrazione δ** alla tua frequenza e una nota pratica (§22.1) |
| **Guida d'onda rettangolare** (da 47 GHz: **Guida d'onda, flangia rotonda**) | la guida WR a cui si fissa il feed tramite la piastrina λ/4 | solo le guide della banda: 10 GHz **WR-90** o **WR-75**, 24 GHz **WR-42**, 47 GHz **WR-22** o **WR-19**, 76 GHz **WR-12** o **WR-10**… Dimensiona piastrina, foratura e base quadrata (da 47 GHz flangia rotonda MIL e base circolare) |
| **Base del feed** | **Circolare** o **Quadrata** | quadrata (predefinita a 10 e 24 GHz) solo per le flange standard quadrate: lato uguale alla flangia (WR-90 41.40 mm, WR-75 38.30 mm, WR-42 22.41 mm); si allarga da sola se fori o lamature lo richiedono. Con le flange rotonde (da 47 GHz) la base è circolare |

### 6.2 Informazioni sui materiali

![Informazioni sui materiali: confronto con voti a pallini]({IMG}/s03_materials.jpg)

La finestra mostra per ogni materiale conducibilità, rugosità, densità e **perdite rispetto al rame**, poi i voti a pallini colorati (rosso = scarso … verde = ottimo) per **lavorabilità**, **prezzo**, **reperibilità**, **resistenza agli agenti atmosferici** e **trattamenti** (argentatura, doratura, protezione), con **pro** e **contro** in parole semplici. Il materiale scelto è evidenziato in giallo. I materiali con il nome di un servizio CNC online (JLCCNC, PCBWay, Weerg) sono quelli che quel servizio lavora, con la sua finitura di serie.

### 6.3 Pulsanti di servizio

| Pulsante | Cosa fa |
|---|---|
| **Lingua / Language** | Italiano o English; si sceglie nell'installer, qui serve soprattutto per la versione portable. Tutta l'interfaccia, i PDF e i messaggi cambiano lingua |
| **ℹ️ Credits** | autore, versione e tutte le fonti (come la scheda Credits) |
| **🔄 Controlla aggiornamenti** | chiede a GitHub se c'è una versione più nuova (§4.5) |
| **📖 Manuale** | scarica questo manuale in PDF nella lingua scelta |
| **🐞 Segnala un problema** | apre la pagina GitHub delle segnalazioni (issue) con versione, feed e banda già compilati |
| **🩺 Info diagnostica** | (0.4.33) apre una finestra con un testo pronto da copiare (vedi sotto) |
| **openEMS (opzionale)** | "✅ pronto" se openEMS e i suoi binding Python funzionano, altrimenti rimanda alla scheda Full-wave openEMS |
| **⏻ Chiudi FeedLab** | solo nella versione nel browser: ferma il programma (le simulazioni openEMS in corso continuano) |

### 6.4 Info diagnostica e log degli errori (0.4.33)

![La finestra «🩺 Info diagnostica»: testo da copiare, salvare come file o incollare nella segnalazione]({IMG}/s40_diagnostics.jpg)

**🩺 Info diagnostica** apre una finestra con un testo pronto da copiare (icona 📋 in alto a destra del riquadro) che contiene:

- versione di FeedLab, sistema operativo, Python e versioni dei pacchetti (numpy, scipy, streamlit, cadquery…);
- openEMS: versione, cartella, ultime 3 simulazioni con stato, eventuale errore e righe finali del log;
- progetto corrente: feed, frequenza, materiale, f/D e diametro della parabola;
- le ultime 60 righe del file di log.

Nella finestra: **💾 Salva come file** (.txt), **📂 Apri la cartella dei log**, **🐞 Segnala un problema** (la pagina GitHub ha una riga "Info diagnostica:" dove incollare il testo). **FeedLab non invia nulla da solo**: sei tu a copiare il testo.

**Il log.** Tutti gli errori, anche quelli che l'interfaccia mostra solo con un messaggio breve o non mostra affatto e quelli dei processi in background, finiscono in `FeedLab/logs/feedlab.log` nella cartella di configurazione: `%APPDATA%\FeedLab\logs` su Windows, `~/.config/FeedLab/logs` su Linux. Il file ruota a 1 MB e tiene 3 copie vecchie.

## 7. 🧭 Procedura guidata

![Procedura guidata con una parabola a catalogo]({IMG}/s04_wizard.jpg)

La scheda ha tre colonne: **parabola** (sinistra), **opzioni** (centro) e **riepilogo della parabola** (destra).

### 7.1 Parabola a catalogo

Scegli **Catalogo commerciale (datasheet)**, poi **Costruttore** e **Modello** (in ordine alfabetico). Il catalogo contiene **36 parabole di 11 costruttori**:

| Costruttore | Modelli |
|---|---|
| Channel Master | 1 m · Type 123 1.2 m · Type 243 2.4 m (Andrew / Skyware) |
| Dish Network | 18" |
| Edmund Optics | paraboloidi 12", 18", 24" (prime focus) |
| Fracarro | RO125AP |
| Fuba | DAA 650 · DAA 780 · DAA 850 · DAA 110 · DAL 800 |
| Gibertini | OP 65 XP · OP 75 XP · OP 85 XP · OP 100 XP · OP 75 LN · OP 85 LN · OP 125 L · OP 150 S · OP 150 L |
| Kathrein | CAS 60 · CAS 90 · CAS 120 · CAS 180 |
| Prodelin | 1.2 m Series 1123/1125 · 1.8 m Series 1183/1184 · 2.4 m Series 1250/1251 |
| RCA | DSS 18" |
| SHF Microwave | 300 mm f/D 0.6 (prime focus) |
| Triax | TDS 80LG · TDS 80A · TDS PRO 65 · TDS PRO 80 · TDA 64 |

Sotto il modello trovi la **fonte** di ogni dato e una tabella: tipo (offset o prime focus), dimensioni esterne, area attiva, f/D del costruttore, **focale** (e da dove viene), angolo di offset, illuminazione richiesta, efficienza dichiarata, guadagni alle frequenze del datasheet, collare LNB e materiale.

**Kathrein CAS (0.4.33).** Le CAS non sono riflettori quadrati: la **CAS 120** misura 1234 × 1335 mm (dati tecnici del manuale Kathrein), con focale ≈ 747 mm (f/D 0.61 sulla larghezza) e offset 22.4° **stimati** dagli assi con la stessa regola usata per la Channel Master 243 (bordo inferiore sull'asse). La **CAS 90** ha diametro 987 mm e i guadagni del datasheet; per CAS 60 e CAS 180 l'asse lungo è stimato con il rapporto della CAS 120 e la focale va misurata. Le stime sono indicate come tali nella tabella.

**Ho misurato la mia parabola.** Spunta la casella per inserire **asse lungo**, **asse corto** e **profondità massima** (fino a 12 m): le tue misure sono più precise di molti datasheet. Se la **focale non è pubblicata**, la tabella lo dice e la casella è già attiva: tendi un filo sul bordo lungo l'asse lungo e misura la profondità massima dal filo alla superficie.

### 7.2 Parabola custom

| Tipo di parabola | Dati disponibili | Campi |
|---|---|---|
| **Offset (TV/sat)** | Diametro + f/D (come nei datasheet) | diametro / larghezza, f/D offset (f / larghezza) |
| | Misure del riflettore (assi + profondità) | asse lungo, asse corto, profondità massima |
| | Diametro + focale | diametro proiettato, focale del paraboloide madre, distanza asse → bordo inferiore |
| | Diametro + angolo di illuminazione | diametro proiettato, angolo di illuminazione richiesto (° totali) |
| **Prime focus** | f/D | diametro, f/D |
| | Profondità al centro | diametro, profondità |

Le offset vengono trattate come una **apertura circolare equivalente** con il loro f/D equivalente visto dal feed.

### 7.3 Riepilogo della parabola

La colonna di destra mostra **f/D** (equivalente per le offset), **angolo di apertura** visto dal fuoco, **diametro in λ**, **HPBW** del fascio, **guadagno al 60 %** di efficienza e la **perdita di Ruze** per la **Precisione superficie RMS (mm)** che inserisci (0.2 mm di serie).

### 7.4 Opzioni

| Campo | Scelte | Cosa cambia |
|---|---|---|
| **Polarizzazione** | Lineare · Circolare | la circolare aggiunge un polarizzatore (septum o dielettrico) ai consigli |
| **Obiettivo** | Massimo guadagno (TX/terrestre) · **Massimo G/T (RX, EME, sole)** — predefinito · Massime prestazioni RX (minimo rumore) | G/T e RX progettano il feed per un f/D un po' più grande (illuminazione più morbida al bordo: meno spillover e meno rumore dal terreno); RX preferisce anche i feed con lobi laterali e posteriori bassi |
| **Mezzi di costruzione** | Tornio / CNC · Solo lamiera e saldatura | con la lamiera vengono preferiti guida aperta e W2IMU |
| **Stima con simulazione rapida** | sì / no | fa girare il mode matching su ogni candidato (~20 s): la classifica usa il lobo calcolato invece di quello tabulato |
| **Illuminazione della parabola** | **Automatica (consigliata)** · Taper al bordo scelto da me | vedi §7.5 |
| **Taper al bordo (dB)** | 6–25 dB, predefinito **10 dB** | attivo con "Taper al bordo scelto da me" |

### 7.5 Illuminazione della parabola

![Illuminazione della parabola: diagramma, parabola illuminata in 3D, spillover e taper]({IMG}/s05_illumination.jpg)

Il **taper al bordo** dice quanto il segnale sul bordo della parabola è più debole che al centro: è la somma del lobo del feed a quell'angolo e della perdita di spazio, perché il bordo è più lontano dal fuoco del vertice.

- **Automatica**: il feed è progettato per l'obiettivo scelto; il riquadro mostra il taper che ne risulta (per esempio circa 12.8 dB su una parabola f/D 0.69 con obiettivo G/T).
- **Taper al bordo scelto da me**: imposti tu il taper; FeedLab progetta il feed per l'f/D che lo dà.

**L'illuminazione cambia davvero il feed.** Tutte le schede costruiscono il feed per l'**f/D di progetto** che ne risulta, aggiornato subito quando muovi il taper. In Progetto feed lo trovi scritto: "Progettato per f/D 0.65: taper al bordo 10.0 dB sulla parabola (f/D 0.69)".

Il riquadro **☀️ Illuminazione della parabola** mostra:

- l'**illuminazione lungo il diametro**, con le linee a −3 e −10 dB;
- la **parabola illuminata** in 3D (chiaro = più segnale, anelli a −3 e −10 dB, feed nel fuoco e cono di illuminazione);
- lo **spillover**, l'**efficienza di illuminazione (taper)** e il loro prodotto;
- la **superficie entro −3 e −10 dB** e l'**f/D di progetto**.

| Taper al bordo | Uso tipico |
|---|---|
| 8–10 dB | massimo guadagno, TX terrestre; più spillover |
| 10–12 dB | ottimo classico: circa 81–82 % (efficienza di spillover × illuminazione) |
| 12–16 dB | più G/T: EME e RX, meno rumore dal terreno, un po' meno guadagno |
| > 16 dB | illuminazione molto morbida: buona parte della superficie è sprecata |

Il modello usa un lobo del feed cos^q (Balanis, Kildal); blocking, errori di fase e perdite sono nella scheda Simulazione.

### 7.6 Trova il feed migliore

Premi **🔎 Trova il feed migliore**: FeedLab prova tutti i feed adatti a parabola, obiettivo, mezzi e illuminazione e li mette in classifica.

![Classifica dei feed candidati]({IMG}/s06_ranking.jpg)

| Colonna | Significato |
|---|---|
| **Feed** | nome del feed (autore dopo la virgola) |
| **η stimata %** | efficienza sulla tua parabola: illuminazione × spillover × fase × cross-pol × blocking |
| **f/D ottimo del feed** | dove questo feed renderebbe al meglio |
| **Ingombro Ø mm** | diametro di blocking (conta sulle prime focus) |
| **Perché / Attenzione** | motivi della scelta e limiti, per esempio "verifica con openEMS" |

Scegli il feed in **Feed da progettare** e premi **➡️ Usa questo feed**: il feed viene impostato e tutte le schede lo usano. Puoi anche scegliere qualsiasi feed direttamente in Progetto feed, senza passare dalla classifica.

### 7.7 I tipi di feed

| Feed | Campo d'uso | Note |
|---|---|---|
| **Axial Corrugated Feedhorn CT1DMK**, parametric calculation OE2IGL | 10–76 GHz, f/D 0.33–0.9 (offset ≤ 0.8) | scanalature assiali (OE2IGL v1.4); lobi E/H quasi identici; verifica con openEMS |
| **Chaparral 3 anelli** | prime focus f/D < 0.33 | anelli coassiali: verifica con openEMS |
| **Dual-Flare** | f/D 0.6–0.9, EME | scalino + cono + cilindro di fasatura + secondo cono; verificato con openEMS a 24 GHz |
| **Dual-mode 'optimum' Skobelev**, W1GHZ | f/D > 0.9 | verificare full-wave prima di costruire |
| **Guida circolare aperta (coffee-can)** | parabole piccole e profonde, f/D 0.25–0.4 | ingombro minimo; oltre 0.95λ squint |
| **Large W2IMU flare 30°**, W1GHZ/W1FKF | offset f/D 0.65–0.85, 47–241 GHz | flare di 30° (W1GHZ/W1FKF) |
| **Pickett-Potter** | f/D 0.5–0.95, anche oltre 76 GHz | TM11/TE11 ≈ 15 % (WA6KBL) |
| **VE4MA / Super-VE4MA (choke)** | prime focus f/D 0.35–0.45 | choke: verifica con openEMS |
| **W2IMU dual-mode** | offset / f/D 0.5–0.95 | regole W1GHZ |
| **W2IMU Dual-Mode Feedhorn**, parametric calculation OE2IGL | offset / f/D 0.5–0.95 | calcolo parametrico OE2IGL dall'angolo di apertura |

**Feed ottimizzati per una f/D precisa.** I feed ottimizzati con openEMS per una f/D particolare non sono tipi di feed separati: sono **file di progetto** nella cartella `projects/` del repository, con disegno PDF e modello STEP (per esempio f/D 0.4 a 10 e 24 GHz, parabole da 3 e 3.7 m: corrugato, Chaparral, VE4MA, W2IMU, con i risultati openEMS salvati nel file). Si aprono da **📦 Output di progetto → 🌐 Progetti dal repository pubblico** (§17.4) o con **📂 Apri progetto**, e danno feed, parabola e quote già impostati. Un progetto della 0.4.28 con «Feed 0.4 f/D» si apre come Axial Corrugated con le sue quote.

## 8. 📐 Progetto feed

![Progetto feed: quote modificabili e sezione quotata]({IMG}/s07_design.jpg)

### 8.1 Le quote

| Campo | Significato |
|---|---|
| **Tipo di feed** | tutti i feed, in ordine alfabetico; cambiarlo qui equivale a "Usa questo feed" |
| **Spessore parete (mm)** | parete metallica del feed (proposta in base alla banda, mai meno di 2 mm) |
| **Spessore base del feed (mm)** | vuoto = **automatico** (quanto serve a fori e filetti); minimo 1 mm. Filetti e lunghezze delle viti si adattano |
| **Quote interne** | dipendono dal feed. Ogni campo ha il nome della quota nella tua lingua e la sigla che compare sulla sezione (es. «lunghezza del cono · flare_length»); **lunghezze in blu, diametri in verde, angoli dei flare in rosso** |
| **input_length** | allunga la guida d'ingresso diritta: feed più lungo, stesse prestazioni (utile per far passare le viti) |
| **Angoli dei flare** | cambiando un angolo si ricalcola la lunghezza del cono; i diametri restano |
| **Applica modifiche** | **ogni** modifica, compresi spessore di parete e base, si applica solo quando premi questo pulsante |
| **Ripristina progetto** | torna alle quote della regola di progetto |

### 8.2 Sezione e note

A destra trovi la **sezione assiale** del feed con tutte le quote, la **lunghezza totale**, l'**ingombro**, la **tolleranza consigliata** per la banda, le note della regola di progetto (apri **Dati della regola di progetto** per i valori di partenza) e la riga **"Progettato per f/D …"** che viene dall'illuminazione (§7.5). I fori della base si scelgono nella scheda **🔩 Montaggio** (§13).

Accanto alla sezione laterale c'è la **Vista dalla bocca** (1.0.2): il feed visto dall'apertura, con i diametri come cerchi.

**Quale quota è quale (1.0.1).** Passa il mouse su un campo delle quote a sinistra (per esempio «lunghezza del 1° cono · L1»): la parte corrispondente si colora di **arancione** sul disegno, in entrambe le metà della sezione, e il campo viene bordato di arancione; sul disegno non ci sono scritte che coprono il pezzo. Al contrario, passando il mouse sul disegno compare un riquadro con il **nome della quota** e il suo **valore**, e si illumina il campo da modificare. Il disegno resta visibile mentre scorri i campi più in basso. Vale per tutti i feed con sezione assiale.

![Mouse sul campo di una quota: la parte si colora di arancione sulla sezione]({IMG}/s50_design_hover.jpg)

![Mouse sul disegno: nome e valore della quota]({IMG}/s51_design_hover_plot.jpg)

> **Promemoria openEMS.** Se cambi una quota di oltre il 5 % o un angolo di oltre 2°, una nota consiglia di verificare il feed con openEMS. È solo un consiglio: il risolutore rapido resta valido, ma lontano dalle regole pubblicate conviene una conferma full-wave.

### 8.3 Lavorazione CNC dell'esterno (facoltativa)

![Opzioni per la lavorazione CNC dell'esterno]({IMG}/s08_cnc.jpg)

| Campo | Scelte | Effetto |
|---|---|---|
| **Profilo esterno** | Parete costante · Proposta 1: pieno fino alla fine del 1° cono · Proposta 2: esterno senza rientranze | più semplice ed economico al tornio o al CNC; si aggiunge solo metallo all'esterno |
| **Raggio dei raccordi esterni (mm)** | 0 = spigoli vivi | arrotonda gli spigoli esterni; si riduce da solo dove la parete diventerebbe troppo sottile |

L'**interno non cambia mai**: le prestazioni elettriche restano le stesse.

## 9. 🎛️ Laboratorio

Il Laboratorio è il posto dove si gioca con il feed: muovi le quote e vedi subito se il collegamento migliora o peggiora.

![Laboratorio: scenario d'uso e quote del feed]({IMG}/s09_lab.jpg)

### 9.1 Scenario d'uso

Apri **Scenario d'uso (parabola, ricevitore, cielo)**:

| Campo | Significato |
|---|---|
| **Obiettivo** | TX — massimo guadagno · RX — massimo G/T (segnali deboli) · EME — guadagno + G/T (eco proprie) |
| **Elevazione** | elevazione dell'antenna: conta per il rumore dal terreno e per l'atmosfera |
| **NF LNA (dB)** | cifra di rumore del preamplificatore |
| **Perdita linea feed→LNA/PA (dB)** | perdita di guida, relè e transizioni prima dell'LNA |
| **RMS superficie (mm)** | precisione della superficie della parabola (Ruze) |
| **Att. zenitale (dB)** | attenuazione atmosferica allo zenit |

Lo scenario vale anche per i documenti di **📦 Output di progetto**.

### 9.2 Risultato rispetto al progetto di partenza

![Risultato della variante e temperatura di sistema]({IMG}/s10_lab_result.jpg)

Muovi i cursori in **Quote del feed**: FeedLab ricalcola **Δ S/N**, efficienza, guadagno, **G/T**, temperatura d'antenna, S11 e taper al bordo, e li confronta con il progetto di partenza.

| Obiettivo | Δ S/N |
|---|---|
| TX | ΔG |
| RX | Δ(G/T) |
| EME | ΔG + Δ(G/T) (l'eco passa due volte dall'antenna) |

Sotto i valori trovi:

- la **perdita ohmica** del feed nel materiale scelto e il rumore che aggiunge;
- la **temperatura di sistema**: **Tsys = temperatura d'antenna attenuata dalle perdite + rumore delle perdite (feed + linea) + preamplificatore**, e G/T = G − 10·log10(Tsys). Esempio a 10 GHz: con NF 1 dB il preamplificatore aggiunge 75 K, con 2 dB 170 K; su una parabola fredda (antenna ~20–40 K) Tsys quasi raddoppia e il G/T scende di circa 2.5–3 dB. Ecco perché un buon LNA conta così tanto;
- **spillover**, **illuminazione**, **fase**, **polarizzazione**, **blocking** e posizione del **centro di fase**.

Il **lobo** (variante a tratto pieno, progetto tratteggiato) mostra i **punti a −10 dB** nei piani E e H e il **bordo della parabola**, con gli angoli nel sottotitolo (per esempio "−10 dB: 66.3° (E) / 71.3° (H) · parabola: 79.6°"). Il grafico **efficienza vs f/D** ha le tacche ogni 0.1 e una linea tratteggiata sulla tua parabola.

### 9.3 Consigli

![Consigli in parole semplici]({IMG}/s11_lab_advice.jpg)

**💡 Consigli** traduce i numeri in frasi: per esempio "il bordo è illuminato poco: un'apertura più piccola alza l'efficienza", oppure "S11 peggiora: torna verso il valore di progetto". **✅ Applica queste quote al progetto** copia la variante in Progetto feed (e quindi in disegno, STEP, openEMS…).

### 9.4 Sensibilità

![Sensibilità: cosa succede variando ogni quota]({IMG}/s12_lab_sens.jpg)

**🔬 Sensibilità** → **Calcola sensibilità (≈ 7 punti per quota)**: per ogni quota modificabile FeedLab calcola come cambia il risultato (Δ S/N, S11) muovendola attorno al valore attuale. Le curve ripide indicano le quote critiche, quelle piatte le quote che puoi lavorare con tolleranze larghe.

### 9.5 Ottimizzazione automatica

![Ottimizzazione automatica]({IMG}/s13_lab_opt.jpg)

In **🤖 Ottimizzazione automatica** scegli le **Quote da ottimizzare**, il numero massimo di **valutazioni** e l'**S11 massimo** ammesso, poi premi **Ottimizza per: …** (l'obiettivo dello scenario). Alla fine vedi le quote ottime, il guadagno in Δ S/N e l'S11; **Applica l'ottimo al progetto** le porta in Progetto feed.

Quote ottimizzabili per tipo di feed:

| Feed | Quote |
|---|---|
| Guida circolare aperta | Ø guida, lunghezza |
| W2IMU dual-mode | Ø apertura B, lunghezza di fase C, semiangolo flare, Ø ingresso A |
| W2IMU, OE2IGL | Ø apertura B, lunghezza C, semiangolo flare, Ø ingresso A |
| Large W2IMU | Ø apertura B, lunghezza C, semiangolo flare |
| Skobelev · Pickett-Potter | Ø apertura, semiangolo flare, Ø dopo il gradino |
| Dual-Flare | Ø apertura, Ø cilindro di fasatura, lunghezza di fasatura, lunghezza cono 2, Ø dopo lo scalino, semiangolo cono 1, semiangolo cono 2 |

### 9.6 Tolleranze di lavorazione e resa

![Tolleranze di lavorazione: resa e quote critiche]({IMG}/s14_lab_tol.jpg)

| Campo | Significato |
|---|---|
| **Tolleranza di lavorazione ± (mm)** | la tolleranza dell'officina (proposta in base alla banda) |
| **Distribuzione delle quote** | Uniforme in ±t (prudente) · Normale, ±t = 3σ (CNC capace) |
| **Perdita ammessa (dB)** | quanto S/N sei disposto a perdere |
| **S11 massimo (dB)** | il peggiore S11 accettabile |
| **🎲 Analizza tolleranze (≈ 20 simulazioni rapide)** | Monte Carlo: FeedLab costruisce tanti feed "come usciranno dall'officina" e li simula |

![Tolleranze: quote critiche e tolleranza che serve a ciascuna]({IMG}/s15_lab_tol2.jpg)

Il risultato dà la **resa** (quanti pezzi restano entro perdita e S11 ammessi), la perdita media, la dispersione, l'S11 peggiore e le **quote critiche**, con la tolleranza che serve a ciascuna. Poi:

- **📄 Usa queste tolleranze nel disegno PDF** aggiunge la tabella delle tolleranze critiche al disegno del feed (§15);
- **🛡️ Ottimizzazione robusta** cerca quote che restano buone *entro le tolleranze* (massimizza media − k·σ invece del solo valore nominale); **Applica il progetto robusto** le porta in Progetto feed.

## 10. 📈 Simulazione & S11

![Simulazione rapida: S11 e contenuto modale]({IMG}/s16_sim.jpg)

### 10.1 Comandi

| Comando | Significato |
|---|---|
| **Banda di analisi ± %** | ampiezza della scansione attorno alla frequenza di lavoro (1–20 %, predefinita 6 %) |
| **Punti in frequenza** | 5–41 (predefiniti 15) |
| **Modi (precisione)** | 8, 12, 16 o 24 modi nel mode matching: più modi = più precisione, più tempo |

### 10.2 S11 e modi

- **S11 ingresso TE11 (stima mode-matching)** sulla banda, con la linea alla frequenza di lavoro; sotto, S11 e return loss alla frequenza di lavoro e il tempo di calcolo. La transizione dalla WR non è inclusa: è la piastrina λ/4 (§14).
- **Contenuto modale all'apertura** rispetto al TE11: TE11, TM11, TE12… Per Pickett-Potter e Skobelev FeedLab confronta il rapporto TM11/TE11 in potenza con il 15 % indicato da WA6KBL.

### 10.3 Lobo ed efficienza

![Lobo del feed con i punti a −10 dB e il bordo della parabola]({IMG}/s17_sim_pattern.jpg)

Il **lobo del feed** mostra i piani E e H, i **punti a −10 dB** (rombi) e il **bordo della parabola** (linea verde tratteggiata), con "−10 dB: …° (E) / …° (H) · parabola: …°" sotto il titolo. Se l'angolo a −10 dB è vicino all'apertura della parabola, il taper al bordo è circa 10 dB più la perdita di spazio.

Se hai caricato un risultato openEMS (§16.5), la casella **Usa il pattern full-wave openEMS caricato** sostituisce il lobo rapido con quello full-wave in tutti i calcoli della scheda.

![Efficienza della parabola vs f/D, centro di fase, G/T]({IMG}/s18_sim_eff.jpg)

| Risultato | Significato |
|---|---|
| **Efficienza della parabola vs f/D** | totale, spillover, illuminazione, fase, cross-pol; tacche ogni 0.1; linea tratteggiata = la tua parabola |
| **η sulla tua parabola** | efficienza alla f/D reale |
| **Taper al bordo** | dal lobo calcolato |
| **f/D ottimo del feed** | con l'efficienza che darebbe |
| **Centro di fase** | posizione rispetto all'apertura: è il punto da mettere nel fuoco |
| **HPBW della parabola, HPBW E/H, primo lobo laterale** | dall'illuminazione di questo feed |
| **Guadagno teorico** | e "reale ≈", 13 punti di efficienza sotto, come nelle parabole vere |

Il riquadro **G/T (prime focus, modello W1GHZ 2014)** chiede **Elevazione**, **NF ricevitore** e **Attenuazione zenitale** e dà temperatura di cielo, d'antenna e del ricevitore, **Tsys** e **G/T**, con l'effetto di 1 dB di NF in più.

### 10.4 Feed con choke, anelli e scanalature

Per i feed con anelli o choke coassiali (**VE4MA / Super-VE4MA**, **Chaparral**) e con scanalature (**Axial Corrugated**) la simulazione rapida non è disponibile: la scheda lo dice e mostra i dati della regola di progetto. La classifica della Procedura guidata usa l'efficienza pubblicata dall'autore. Per questi feed fa fede **openEMS** (§16): la pagina di validazione (§23) mostra che i modelli rapidi provati li sottostimano di 13–14 punti.

## 11. 🌐 Lobo 3D

![Lobo di irradiazione 3D del feed]({IMG}/s19_lobe3d.jpg)

Il **lobo di irradiazione 3D** del feed, normalizzato, colorato in dB. Il cursore **Dinamica (dB)** (da −60 a −15, predefinito −35) sceglie il livello più basso mostrato: con −20 vedi la forma del lobo principale, con −50 anche i lobi laterali e posteriori. Assi: x = piano E, y = piano H, z = verso il riflettore. Puoi ruotare, ingrandire e salvare l'immagine con il mouse (icona della fotocamera in alto a destra del grafico). Serve aver aperto prima la scheda Simulazione & S11.

**Viste 3D (1.0.2).** Tutte le viste 3D di FeedLab usano una **proiezione ortografica**: niente effetto prospettico, le parti rotonde restano rotonde e le proporzioni sono quelle vere. All'apertura il pezzo intero occupa il 90% del riquadro.

## 12. 🧊 Modello 3D

![Modello 3D del feed con sezione a quarto]({IMG}/s20_model3d.jpg)

Il **solido reale** del feed, lo stesso dello STEP e dell'STL: profilo interno ed esterno, base circolare o quadrata con fori, filetti (al diametro di preforo) e lamature. Il colore segue il materiale. **Sezione a quarto (vedi l'interno)** toglie un quarto del pezzo per mostrare scalini, coni e scanalature. Asse z = 0 sulla flangia d'ingresso.

## 13. 🔩 Montaggio feed + piastrina

Questa scheda decide **come si fissano il feed e la piastrina λ/4 al tronchetto di guida d'onda esterno**: la flangia WR-90, WR-75 o WR-42 del tuo relè o LNA, oppure una flangia rotonda MIL da 47 GHz in su. La piastrina e la base del feed hanno sempre **lo stesso pattern di fori della flangia standard**, nella stessa posizione.

![Montaggio: schema, sezione del pacco e fori]({IMG}/s21_mount.jpg)

### 13.1 Viti e schema

**Viti**: **Pollici (UNC)**, predefinito dalla 1.0.2 perché le flange standard sono in pollici, oppure **Metriche (M)**. Con le metriche FeedLab propone la vite che passa nei fori standard della flangia: WR-90 M4, WR-75 … WR-34 M3, WR-28 e tutte le flange rotonde da 47 GHz M2.5 (una M3 non passa nei fori da 3.05 mm). I diametri dei fori restano quelli della flangia standard. Sotto il campo Ø compare la vite di riferimento, per esempio «Ø3.10 mm · foro passante per viti M2.5»; solo con le viti UNC anche i pollici: «Ø3.10 mm (0.122") · foro passante per viti 4-40 UNC». Tutte le altre misure dell'app restano in mm. Poi scegli lo **Schema di montaggio**: dalla **1.0.3** lo schema migliore per la tua flangia è segnato **— consigliato** e un riquadro verde spiega perché (flange quadrate: piastrina avvitata alla base; flange rotonde: viti della guida filettate nella base + pin).

| Schema | Come si monta | Cosa imposta FeedLab |
|---|---|---|
| **Viti dal lato del feed** | le viti entrano dal lato del feed, testa nella lamatura della base, attraversano base e piastrina e si avvitano nella flangia della guida | fori passanti in base e piastrina (Ø della flangia arrotondato al decimo: WR-42 3.07 → 3.1), lamatura nella base |
| **Viti dal lato della guida** | le viti della guida attraversano flangia e piastrina e si avvitano nella base | fori filettati passanti nella base (24 GHz M3, 10 GHz M4…), passanti nella piastrina |
| **Piastrina avvitata alla base del feed con viti in lamatura (guida avvitata alla piastrina)** | la guida si avvita alla piastrina; 4 viti a brugola (WR-42: M2.5) nelle lamature della piastrina la fissano alla base | fori della flangia filettati M3 6H nella piastrina, 4 viti piastrina → feed sugli assi (WR-42: a 9.00 mm), fori filettati ciechi nel feed; ai punti della flangia la base resta **senza fori** (predefinito) oppure ha **fori passanti** di solo sfogo per la punta delle viti della guida (1.0.3) |
| **Da 47 GHz: viti dal lato del feed + pin / viti della guida filettate nella base + pin** | flangia rotonda MIL; i pin della flangia allineano tutto | fori passanti o filettati (4-40 UNC, M2.5 con le metriche; dalla 1.0.3 anche M2, 3-48 o 2-56, con un avviso), fori per i pin in piastrina e base |
| **Nessun foro** | fissaggio a cura tua | niente |

![Schema con la piastrina avvitata alla base del feed]({IMG}/s22_mount_plate.jpg)

A destra, la **sezione** del pacco (flangia della guida esterna | piastrina | base del feed | feed) mostra dove sono viti, filetti e lamature, con le lunghezze delle viti. Dalla **1.0.3** ogni parte ha un **numero** spiegato nella legenda in alto a destra: 1 vite della flangia della guida (col nome, es. M3 o 4-40 UNC), foro passante (bianco intorno alla vite), foro filettato (righe del filetto), lamatura per la testa, pin di allineamento (argento), vite piastrina → feed (viola). Con «Nessun foro» lo schema dice «nessun foro: il fissaggio è a cura tua».

**Viti consigliate (1.0.3).** Sotto le opzioni, un riquadro blu elenca per ogni gruppo di viti la **lunghezza commerciale** più vicina che non va a fondo (ISO 4762 / ASME B18.3; viti piastrina → feed: regola 2 × spessore), per esempio «4 × M3×12» oppure «4 × 4-40 UNC × 5/16" (7.9 mm)». Se nessuna lunghezza commerciale va bene esatta, FeedLab propone la successiva con una o due **rondelle piane** sotto la testa (ISO 7089 / SAE), la disegna nel 3D e la segnala come avviso nel controllo (§13.5). A 47 GHz con viti metriche, quando per la base del feed serve una M2.5 con due rondelle, il controllo propone anche lo schema con viti dal lato del feed e il filetto M2 senza rondelle (per esempio M2 × 8 mm). Per calcolarle FeedLab usa lo **Spessore della flangia della guida esterna (mm, misura la tua)**: misuralo sulla tua flangia. Il dettaglio 3D (§13.4) disegna le viti a quella lunghezza, e tooltip e colonna «Vite» della tabella dei fori mostrano la stessa misura.

Se cambi banda, piastrina e montaggio usano sempre la guida circolare del feed e la guida WR della banda scelta ora. Se una delle due guide è sotto il cutoff, l'errore dice quale, il suo cutoff e la misura minima, per esempio «24.048 GHz è sotto il cutoff della guida circolare del feed: Ø2.50 mm (0.098") ha il cutoff TE11 a 70.27 GHz. A 24.048 GHz serve un Ø di almeno 7.31 mm (0.288")».

Sotto le viste 3D di piastrina e feed c'è il **🔍 Dettaglio 3D dell'accoppiamento piastrina – feed** (§13.4).

### 13.2 Avanzate: ogni dettaglio

Apri **⚙️ Avanzate: fori, filetti, lamature, viti, piastrina**. Ogni schema conserva le sue impostazioni: puoi passare da uno all'altro senza perderle.

![Menu avanzato: fori e filetti della base]({IMG}/s23_mount_adv.jpg)

| Campo | Predefinito | Limiti / note |
|---|---|---|
| **Filettatura dei fori nella base** | 10 GHz M4 (o M3), 24 GHz M3 (M2.5, M2); equivalenti UNC; MIL 4-40 | filettati per tutto lo spessore della base |
| **Ø fori nella base del feed** | foro della flangia arrotondato (WR-42 3.1) | dalla misura della vite + 0.1 al Ø più grande che lascia **1 mm di metallo** verso il bordo più vicino |
| **Lamatura per la testa della vite (lato tromba della base)** | attiva con "viti dal lato del feed" | diametro e profondità modificabili (M3: 6.5 × 3.1); la base si ispessisce fino a lamatura + 1.5 mm |
| **Fori della flangia filettati nella piastrina** | attivi con lo schema "piastrina avvitata alla base" | filetto 6H: la guida si avvita alla piastrina |
| **Ø fori della flangia nella piastrina** | come la base | regola del millimetro di metallo |
| **4 viti piastrina → feed (nei 4 punti liberi)** | attive con lo schema "piastrina avvitata alla base" | 24 GHz M2.5 o M2, 10 GHz M3 o M4; lunghezza = 2 × spessore della piastrina |
| **Testa delle viti** | **Automatica: a brugola; su piastrine sottili M2 a testa cilindrica Phillips** (1.0.3) | a 24 GHz, se sotto la lamatura a brugola resterebbero meno di 0.8 mm, usa viti M2 (2-56 UNC) a testa cilindrica Phillips ISO 7045, Ø4.0 × 1.6 mm, in una lamatura Ø4.4 × 1.7 mm; a mano: A brugola con lamatura (ISO 4762), Testa cilindrica Phillips con lamatura (ISO 7045; la M2.5 con un avviso), Testa piana Phillips svasata (ISO 7046) |
| **Lamatura delle viti nella piastrina: diametro / profondità** | standard per la testa (M2.5: 5.5 × 2.5) | modificabili |
| **Fori per i pin di allineamento** | attivi con le flange MIL | passanti nella piastrina, 3 mm nella base |
| **Misura esterna della piastrina (mm, vuoto = automatica)** | come la flangia, più grande se le viti della piastrina lo richiedono (WR-42 + M2.5: 25.5 mm) | puoi scrivere la tua (per esempio 27.86) |
| **Raggio angoli esterni (mm)** | 2 mm (piastrine quadrate) | |
| **Spessore della piastrina (mm, vuoto = λ/4 calcolato)** | il λ/4 calcolato | cambia **solo se lo imposti tu**; un corpo più spesso ha una tasca sul lato feed |
| **Fori della base del feed ai punti della flangia** (1.0.3, schema «piastrina avvitata alla base») | Nessun foro (le viti della guida finiscono nella piastrina) | oppure **Fori passanti** (solo sfogo per la punta delle viti della guida); 3D, tabella, PDF e STEP seguono la scelta |
| **Spessore della flangia della guida esterna (mm, misura la tua)** (1.0.3) | spessore della flangia standard | serve per le viti consigliate |

![Menu avanzato: viti della piastrina, misura e spessore]({IMG}/s24_mount_adv2.jpg)

### 13.3 3D in tempo reale e avvisi

![Piastrina e feed con la base forata in 3D]({IMG}/s25_mount_3d.jpg)

Sotto, la **piastrina** e il **feed con la base forata** in 3D **si aggiornano a ogni modifica**, con misura e spessore della piastrina e spessore della base. FeedLab controlla anche il montaggio e avvisa, per esempio:

- "le teste delle viti toccano il corpo del feed" → allunga la guida d'ingresso o usa le viti dal lato della guida; dalla 1.0.3, quando le teste dal lato feed finirebbero dentro la tromba (per esempio un WR-12), FeedLab **restringe l'esterno del feed** sopra la base e lo scrive («esterno del feed ristretto sopra la base per lasciare libere le teste delle viti (interno invariato): Ø… × … mm»); se non resta parete avvisa che lo schema non si può montare;
- "lamatura profonda" (1.0.3): se la lamatura delle viti piastrina → feed supera il 40% dello spessore della piastrina (per esempio M4: Ø8 × 4.4 in 9.3 mm) FeedLab suggerisce la testa piana svasata;
- "la svasatura del feed sovrasta le viti: serve una chiave a brugola a L";
- "base quadrata allargata per tenere fori e lamature all'interno".

**Fori al passaggio del cursore (1.0.3).** Passando il cursore su un foro della piastrina o del feed compare un riquadro con il tipo di foro (**Foro della flangia della guida**, **Foro di fissaggio piastrina → feed**, **Foro del pin di allineamento**), il diametro, la vite e la lamatura o svasatura, per esempio «Ø 3.2 mm passante · vite M3 · lamatura Ø 6.5 mm, profondità 3.1 mm». I **fori filettati** sono disegnati col filetto vero, colorati come nel dettaglio (arancione = flangia della guida, magenta = piastrina → feed), e il riquadro dice filetto, passo, preforo e profondità: «Filettato M3, passo 0.5 mm» oppure «Filettato 4-40 UNC, passo 40 filetti per pollice (0.635 mm)». Le misure sono in mm; con le viti UNC anche in pollici tra parentesi. La vista del feed mostra il feed intero, girato con la base forata verso l'alto. Sopra questi 3D la **rotella del mouse scorre la pagina** e non zooma: per ingrandire usa **Ctrl + rotella** (⌘ + rotella su Mac); 🏠 nella barra del grafico torna al pezzo intero.

### 13.4 🔍 Dettaglio 3D dell'accoppiamento piastrina – feed (0.4.34, aggiornato nella 1.0.3)

![Dettaglio 3D: flangia, piastrina e base del feed tagliate attraverso i fori]({IMG}/s45_mount_detail.jpg)

Sotto le viste 3D, FeedLab monta **flangia della guida esterna, piastrina e base del feed** e li **taglia attraverso i fori**, così si vede dentro il pacco come in una sezione d'officina. Le **filettature** dei fori e delle viti sono disegnate **col passo vero**:

- in **arancione** (viti **grigie**) i filetti delle viti che fissano feed e piastrina alla **guida d'onda esterna**;
- in **magenta** (viti **viola**) quelli delle viti che tengono la **piastrina sul feed**;
- gli **assi tratteggiati** dei fori attraversano tutti i pezzi: se un foro non coincide si vede subito.

| Comando | Cosa fa |
|---|---|
| **Sezione** | **Spaccato: fori della flangia + viti piastrina → feed o pin** (due tagli insieme), **Sezione attraverso i fori della flangia**, **Sezione attraverso le viti piastrina → feed o i pin**, oppure **Nessuna sezione (pezzi interi)** |
| **Viti e pin** | mostra o nasconde viti e pin; spenti si vedono le filettature interne dei fori |
| **Flangia della guida** | mostra o nasconde la flangia della guida esterna |
| **Pezzi separati (esploso, mm)** | 0–20 mm: allontana i pezzi lungo l'asse |
| **Punto di vista** | **Dall'alto** oppure **Da sotto (lato guida: lamature della piastrina)** |
| **Pezzi trasparenti** (1.0.3) | acceso di default: flangia della guida, piastrina e base del feed diventano semitrasparenti, viti, filetti e pin restano pieni con i colori della legenda (pin argento) |

Dalla **1.0.3** le viste sono due, affiancate: a sinistra lo **Spaccato**, a destra **Feed + piastrina montati, interi**, il feed completo montato su piastrina e flangia della guida, non sezionato. Hanno la stessa direzione di vista e la stessa altezza, ognuna al 90% del suo riquadro; i comandi valgono per entrambe, la trasparenza solo per lo spaccato. Il tratto di feed sopra la base e quello di guida sotto la flangia sono più lunghi, così il montaggio si legge meglio.

![Vista da sotto, lato guida: le lamature della piastrina]({IMG}/s46_mount_detail_below.jpg)

La vista **Da sotto (lato guida)** guarda il pacco dal lato della guida WR: si vedono le **lamature** della piastrina e le teste delle viti. Dalla **1.0.1** la piastrina è montata come nel disegno, con **lamature e apertura λ/4 dal lato della guida**; viti e filetti non sfarfallano più quando si ruota la vista, e tutte le viste 3D partono con la camera più lontana (nell'esploso ancora di più), così il pezzo si vede intero. In ogni caso la vista si ruota trascinando col mouse; dalla 1.0.3 la rotella scorre la pagina e si ingrandisce con Ctrl + rotella (⌘ + rotella su Mac).

![Controllo dei fori: flangia, piastrina e base del feed confrontate foro per foro]({IMG}/s47_mount_holes.jpg)

Sotto, la **tabella dei fori** confronta flangia, piastrina e base **foro per foro**: posizione, tipo di foro, vite ed esito. Se tutto torna compare "I *n* fori coincidono in flangia della guida, piastrina e base del feed (scarto massimo … mm) e ogni vite passa nei fori passanti"; altrimenti **Fori da controllare** con il motivo (foro mancante in un pezzo, foro passante troppo stretto per la vite). Con uno schema senza fori la tabella non compare.

### 13.5 🏭 Controllo: pronto per la produzione? (1.0.3)

![Controllo «pronto per la produzione» con l'esito di ogni voce]({IMG}/s53_mount_check.jpg)

Sotto le viti consigliate, il riquadro **🏭 Controllo: pronto per la produzione?** riassume in un colpo d'occhio se piastrina e feed si possono mandare in officina così come sono. Lo stesso controllo è in una pagina in più del **PDF del montaggio**.

- **Verde, «Pronto per la produzione»**: tutte le voci sono a posto.
- **Giallo, «Si può produrre, con avvisi»**: si può costruire, ma c'è qualcosa da guardare.
- **Rosso, «Non ancora pronto»**: almeno un problema impedisce il montaggio; per ognuno FeedLab dice come correggerlo.

| Voce | Cosa verifica | Soglia |
|---|---|---|
| Fori allineati | ogni foro coincide in flangia della guida, piastrina e base del feed | scarto ≤ 0.01 mm |
| Fori passanti | ogni passante è più largo della sua vite | gioco ≥ 0.05 mm |
| Filetti e prefori | filetto e preforo coerenti con la vite scelta | — |
| Lunghezza delle viti | esiste una lunghezza commerciale con filetto in presa ≥ 1 × d e la punta non esce | — |
| Fori ciechi | sotto il fondo di un foro cieco resta metallo | ≥ 0.8 mm |
| Teste delle viti | le teste stanno nella lamatura e lontane dal corpo del feed | — |
| Pareti minime | metallo tra foro e bordo e tra due fori | ≥ 0.8 mm dal bordo, ≥ 0.6 mm tra fori |
| Lamature | profondità della lamatura rispetto allo spessore della piastrina | ≤ 40 % |
| Interno RF | i fori non toccano l'apertura WR né la guida circolare | ≥ 0.6 mm dall'apertura WR, ≥ 0.8 mm dalla guida circolare |

Ogni voce dice anche cosa ha misurato: in mm, con i pollici tra parentesi quando le viti sono UNC.

## 14. 🔲 Piastrina WR

![Piastrina λ/4: apertura, spessore e tolleranza]({IMG}/s26_plate.jpg)

La **piastrina λ/4** collega la guida circolare del feed alla guida rettangolare WR (design guide OE2IGL, ottimizzazione HB9PZK). L'orientamento della WR fissa la polarizzazione: il campo E è parallelo al lato corto *b*.

| Campo | Significato |
|---|---|
| **Polarizzazione** | Verticale / Orizzontale: ruota apertura e fori di 90° |
| **Ø guida circolare del feed** | diametro d'ingresso del feed, proposto dal progetto |
| **Raggio angoli apertura** | raggio della fresa negli angoli; FeedLab compensa la larghezza (con R2.00 sulla WR-42 l'apertura è 9.50 × 6.21 mm) |
| **Versione ottimizzata (b e spessore corretti con openEMS)** | consigliata |

**Risultati**: apertura a × b, **spessore λ/4** con la sua tolleranza critica (WR-42: ±0.087 mm) e impedenza intermedia Z0. I fori vengono dalla scheda **Montaggio** (una nota ricorda lo schema scelto).

![Vista frontale con i fori colorati per funzione e vista 3D]({IMG}/s27_plate_views.jpg)

La **vista frontale** colora i fori per funzione: **nero** = fori della flangia della guida, **magenta** = fissaggio della piastrina (lamatura o svasatura), **grigio** = pin di allineamento. Accanto, la piastrina in 3D.

- **📄 Disegno PDF piastrina**: disegno d'officina quotato con misura esterna e metà, posizione dei fori, apertura, raggi, richiami dei fori raggruppati per funzione (**FLANGIA GUIDA**, **FISSAGGIO PIASTRINA**, **PIN ALLINEAMENTO**) e tabella dei fori con coordinate e tolleranze.
- **🧊 STEP piastrina**: il solido per CAD/CAM.

## 15. 📄 Disegno & STEP

![Disegno & STEP: PDF quotato, STEP, STL]({IMG}/s28_drawing.jpg)

### 15.1 Disegno e modelli

| Campo / pulsante | Significato |
|---|---|
| **Materiale** | scritto nel cartiglio (proposto: materiale scelto + "interno lucidato Ra ≤ …") |
| **Titolo** | titolo corto del disegno (es. "Dual-Flare 24 GHz") |
| **Tolleranza generale di lavorazione ±** | predefinita: il valore consigliato per la banda (§22.2); scritta nei PDF di feed e piastrina insieme alle tolleranze dei fori |
| **Nome dei file** | nome dei file scaricati, modificabile |
| **📄 Genera PDF** | disegno A4: sezione quotata, tabella delle quote (mm e λ), cartiglio; **foglio 2** = flangia forata; tabella delle tolleranze critiche se l'hai aggiunta dal Laboratorio (§9.6). Un'anteprima compare sotto i pulsanti |
| **🧊 Genera STEP** | solido per CAD/CAM (filetti al Ø di preforo) |
| **🖨️ Genera STL** | per la stampa 3D |
| **🧾 Parametri JSON** | tutte le quote e le impostazioni del feed |

Una riga verde conferma la **foratura della base** attiva ("Foratura della base attiva per la flangia WR-42 …: 4 fori nel PDF, nello STEP e nell'STL"); se la base è senza fori, un avviso rimanda alla scheda Montaggio.

**Tolleranze dei fori nei disegni:** filetti ISO 6H · fori per spine H7 (pin m6) · fori passanti +0.1/0 · lamature +0.2/0.

### 15.2 Script per simulatori full-wave (openEMS, CST)

Dopo la 0.2.0 questa sezione è nella scheda 🖥️ Full-wave openEMS, sotto-scheda **⑥ Simulazione feed + parabola** (non più in Disegno & STEP), senza piastrina λ/4 né guida WR.

![Script per openEMS e macro per CST]({IMG}/s29_scripts.jpg)

Per chi ha openEMS o CST Studio Suite su un altro PC: il feed progettato, con porta guida d'onda TE11, contorni aperti e monitor del campo lontano, pronto da simulare. Ogni ZIP contiene le istruzioni (LEGGIMI).

| Campo | Significato |
|---|---|
| **Banda ± %** | 2–25 %, predefinita 10 % |
| **Celle per λ** | densità della mesh nel feed; preimpostata per banda (§16.3) |
| **Frequenze del lobo** | 1, 3, 5 o 7 |
| **Stima openEMS** | milioni di celle, RAM e durata su un PC desktop tipico |
| **Includi piastrina λ/4 + guida WR (assieme completo)** | (0.4.34) solo per lo script openEMS: guida WR con porta TE10 + piastrina + base + feed (§16.3); il LEGGIMI dice quale modello contiene. La macro CST resta con il solo feed |
| **⬇️ Script openEMS (.zip)** | script Python autonomo (non serve FeedLab): `python -u sim_<feed>.py`, poi carica `results.json` nella scheda 🖥️ Full-wave openEMS → ④ Risultati |
| **⬇️ Macro CST (.zip)** | macro VBA: in un progetto CST vuoto, *Home → Macros → Run Macro*. Costruisce il modello nella History List; il solutore lo avvii tu |

## 16. 🖥️ Full-wave openEMS (facoltativo)

FeedLab funziona anche senza openEMS: le altre schede usano il simulatore rapido (secondi). **openEMS** (FDTD, gratuito) serve per un'analisi di riferimento: una simulazione richiede da alcuni minuti a ore, per questo la avvii tu, quando serve, e gira in background anche se chiudi FeedLab.

![Full-wave openEMS: installazione]({IMG}/s30_openems.jpg)

### 16.1 Le cinque sottoschede

| Sottoscheda | Cosa fa |
|---|---|
| **① Installazione openEMS** | installazione guidata, binding Python, controllo della versione |
| **② Nuova analisi** | simulazione singola, convergenza della mesh, sweep di un parametro |
| **③ Simulazioni** | simulazioni in corso e terminate |
| **④ Risultati** | analisi e confronto dei risultati |
| **⑤ Space mapping** | openEMS corregge il modello rapido |

### 16.2 ① Installazione openEMS

- **Stato**: "openEMS trovato in …" con versione e provenienza, e "Binding Python funzionanti: openEMS …, CSXCAD … · Python …". Se i binding non si importano, **Installa i binding Python in FeedLab** installa le wheel incluse in openEMS.
- **Controllo della versione di Python (0.4.33).** Le wheel Python di openEMS esistono solo per certe versioni di Python a 64 bit. FeedLab confronta il proprio Python con le wheel incluse e dice chiaramente cosa fare: Python troppo vecchio o troppo nuovo, a 32 bit, versione senza wheel, oppure tutto a posto; elenca anche i Python adatti già presenti sul PC. Così non si fanno installazioni inutili.
- **Procedura guidata di installazione** (Windows): **Cartella di installazione** (nella cartella utente, senza diritti di amministratore), sorgente **Scarica da GitHub** (con **🔎 Mostra l'ultima versione disponibile**), **Zip già scaricato** (percorso dello zip `openEMS_win…zip`) oppure **Cartella esistente** (**Usa questa cartella** con la cartella che contiene `openEMS.exe`). **Esegui la simulazione di prova al termine** verifica che tutto funzioni. **⬇️ Installa openEMS** avvia la procedura: barra di avanzamento, MB scaricati, **Dettagli** con il log, **Riprova** in caso di errore. FeedLab imposta `OPENEMS_INSTALL_PATH` e i binding da solo.
- Su **Linux/macOS** installa openEMS dal gestore di pacchetti o compilalo, poi indica la cartella.
- **Nuove versioni**: una volta al giorno FeedLab controlla se è uscita una versione di openEMS più recente e mostra il link per scaricarla. Se la versione installata è **troppo vecchia** (manca la porta in guida circolare `AddCircWaveGuidePort`) avvio e anteprima sono bloccati e **⬆️ Aggiorna openEMS all'ultima versione** la aggiorna con la procedura guidata.

### 16.3 ② Nuova analisi

![Nuova analisi: tipo, banda, mesh e stima]({IMG}/s31_openems_new.jpg)

In testa la riga con il **feed** che verrà simulato: tipo, frequenza, Ø di apertura e lunghezza, con le quote di Progetto feed e Laboratorio.

| Campo | Significato |
|---|---|
| **Tipo di analisi** | **Singola simulazione** · **Convergenza della mesh** (la stessa geometria a più densità di mesh) · **Sweep di un parametro** (una quota fatta variare: **Parametro**, **Da**, **A**, **Valori** 2–15) |
| **Banda ± %** | 2–25 %, predefinita 10 % |
| **Frequenze del lobo** | 1, 3, 5 o 7 frequenze per il campo lontano |
| **Fine simulazione (energia −dB)** | 30, 40, 50, 60 dB: più alto = più preciso e più lungo |
| **Thread CPU (0 = tutti)** | quanti core usare |
| **Celle per λ** | densità della mesh nel feed. Preimpostata per banda e mai sotto 100: 150 a 10 GHz, 100 da 24 GHz in su. Nella convergenza si scelgono più valori (10 GHz: 60/120/150, 24 GHz: 40/80/120) |
| **Sfera completa a f0** | direttività vera, potenza irradiata, verifica della simmetria |
| **Salva il campo E (ParaView)** | per vedere il campo con ParaView |
| **Aria attorno al feed (λ)** | 0.25–1 λ, predefinita 0.5 |
| **Etichetta (facoltativa)** | per esempio "DRI-FEED_v1": compare nel nome di ogni simulazione, con il tipo di analisi e le celle per λ |
| **Celle per λ in aria** | 10–60 o "come nel feed", predefinita 20: fuori dal feed la mesh si allarga gradualmente; le quote del feed restano a piena risoluzione, RAM e tempo scendono molto |
| **Gradazione mesh** | rapporto massimo tra celle vicine, 1.2–1.5 (predefinito 1.4): più basso = transizione più dolce, più celle |
| **Simmetria** | **modello intero** · **mezzo modello (parete PEC x = 0)** — stesso risultato entro 0.1 punti di efficienza, metà RAM e tempo · **quarto di modello (PEC + PMC, approssimato)** — un quarto di RAM e tempo, circa mezzo punto di differenza |
| **Includi piastrina λ/4 + guida WR (assieme completo)** | (0.4.34) spenta di default: vedi sotto |

**Assieme completo: guida WR + piastrina λ/4 + feed (0.4.34).** Con la casella **Includi piastrina λ/4 + guida WR (assieme completo)** openEMS simula tutto lo stack invece del solo feed: un tratto di **guida rettangolare WR** (per esempio WR-90) con la sua porta **TE10**, la **piastrina λ/4** progettata nella scheda 🔲 Piastrina WR (apertura con gli spigoli raggiati, più la tasca lato feed se la piastrina è più spessa), la **base del feed** e il **feed**. L'**S11** è quello visto dalla guida WR, come lo misureresti sul pezzo montato.

![Casella dell'assieme completo con i dati della piastrina]({IMG}/s48_openems_plate.jpg)

- La casella si attiva solo se la piastrina è progettata: basta aprire **una volta** la scheda 🔲 Piastrina WR. Accesa, sotto compaiono guida, apertura, spessore λ/4 e Ø della guida circolare della piastrina usata.
- Funziona con **modello intero, mezzo e quarto di modello**. Nel modello la guida è girata in modo che il campo E stia lungo x come nel feed; la polarizzazione verticale o orizzontale reale ruota solo tutto l'assieme.
- Il nome di ogni simulazione riporta **«WR-xx + λ/4»**, così in ③ Simulazioni e ④ Risultati si distingue dal feed da solo.
- La stessa opzione c'è negli **script openEMS** esportati (§15.2): il README dello zip dice quale modello contiene.
- Il **simulatore rapido** (mode matching) e la **macro CST** restano con il solo feed.
- La funzione è nata da una richiesta di **Alex HB9DRI**.

![Stima di celle, RAM e durata e avvio]({IMG}/s32_openems_new2.jpg)

La **tabella** sotto mostra per ogni simulazione **celle (M)**, **RAM** e **durata stimata**, e si aggiorna a ogni cambio. La stima dei tempi è **calibrata** sulle simulazioni già completate su quel PC. Le linee di griglia stanno sempre su ogni spigolo del feed: raggi e lunghezze sono esatti; con poche celle per λ si perde la forma delle scanalature e delle pareti inclinate. L'**anteprima della geometria** mostra il modello che openEMS vedrà (e, se qualcosa non va, l'errore e il log completo). Poi avvii la simulazione, oppure scarichi lo **script** per farla girare su un altro PC.

### 16.4 ③ Simulazioni

Elenco delle simulazioni con stato (in coda, in corso, completata, errore, ferma, interrotta), avanzamento e ultime righe del log. Per ognuna: **⏹️ Ferma**, **📂 Apri cartella**, **🗑️ Elimina**, **📊 Vedi i risultati**. **🔄 Aggiorna lo stato** rilegge tutto; una simulazione viene detta "interrotta" solo se il suo log è fermo da almeno 3 minuti.

### 16.5 ④ Risultati

- **Parabola e ricevitore per l'analisi**: tipo, D, f/D, elevazione, NF dell'LNA, attenuazione zenitale, RMS della superficie, perdita di linea (le perdite ohmiche del feed si aggiungono da sole).
- **…oppure carica un results.json** prodotto da un altro PC o dallo script esportato.
- **Simulazioni da analizzare (più di una = confronto)**.
- Metriche: **efficienza sulla parabola**, **direttività del feed**, **guadagno**, **G/T**, **centro di fase** (+ = davanti all'apertura), **HPBW**, **primo lobo laterale**; **S11** con la banda sotto −15 e −20 dB e il minimo; **lobo co-polare** e cross-polare alla **Frequenza del lobo** scelta; **fase riferita al centro di fase**; **efficienza vs f/D** con l'ottimo; spillover, illuminazione, fase, T antenna, spostamento del centro di fase in banda.
- **Scarica il report** (HTML) e **carica il lobo full-wave** nella scheda Simulazione & S11.
- **Convergenza**: tabella con celle/λ, milioni di celle e minuti; "Mesh convergente" quando tra le due mesh più fitte D cambia meno di 0.1 dB, η meno di 0.5 % e S11 meno di 2 dB.
- **Sweep**: il valore con il **G/T migliore**.

### 16.6 ⑤ Space mapping

![Space mapping]({IMG}/s33_spacemap.jpg)

Il **modello rapido** esplora, **openEMS** verifica pochi candidati e le differenze **correggono** il modello rapido, che viene ottimizzato di nuovo. Si ripete finché il risultato full-wave smette di migliorare. Ogni iterazione è una simulazione openEMS in background.

| Campo | Significato |
|---|---|
| **Obiettivo** | TX, RX o EME |
| **Quote da ottimizzare** | come nel Laboratorio |
| **Celle per λ** | mesh delle simulazioni |
| **Simulazioni openEMS massime** | 2–8 |
| **Convergenza: variazione quote < (mm)** | si ferma quando le quote si muovono meno di così |
| **S11 massimo (dB)** | vincolo |
| **Avanza da solo a fine simulazione** | con la scheda aperta FeedLab controlla ogni 10 s e lancia il candidato successivo |

Disponibile per guida aperta, W2IMU, Skobelev, Pickett-Potter. Ogni studio ha il suo riquadro con stato, iterazioni e risultato.

## 17. 📦 Output di progetto

![Output di progetto: documenti da generare]({IMG}/s34_output.jpg)

### 17.1 I documenti

Scegli quali documenti generare (**✅ Seleziona tutto** in cima li spunta tutti per il pacchetto completo), premi **⚙️ Genera** e scarica i file uno per uno oppure tutti insieme con **⬇️ Scarica tutto (ZIP)**. Ogni documento riporta in testa feed, banda, parabola e materiale, e in fondo la versione di FeedLab e la data UTC.

| Documento | Contenuto |
|---|---|
| **📄 Report completo di progetto (PDF)** | copertina con i risultati principali, simulazioni veloci, parabola, disegno del feed, piastrina, montaggio, openEMS e tabella di tutti i dati |
| *Simulazioni* | |
| **📈 Simulazioni veloci del feed (PDF)** | guadagno, G/T, efficienze, taper, S11, centro di fase, Tsys e lo scenario usato; S11 su ±5 % della banda; lobo nei piani E e H con il bordo della parabola |
| **🖥️ Simulazioni openEMS del feed (PDF)** | per ogni simulazione completata di questo feed e banda: guadagno, G/T, efficienza, centro di fase, fascio, S11 e lobo full-wave |
| **📡 Parabola: dati ed efficienza (PDF)** | dati della parabola, angolo di apertura, f/D di progetto del feed, illuminazione e scomposizione dell'efficienza |
| **🧪 Script per simulatori: openEMS + macro CST** | come in Disegno & STEP (§15.2) |
| *Disegni meccanici* | |
| **📐 Disegno del feed (PDF)** | il disegno quotato di Disegno & STEP |
| **🔲 Disegno della piastrina λ/4 (PDF)** | il disegno quotato della piastrina (si include dopo aver aperto una volta la scheda 🔲 Piastrina WR) |
| **🔩 Montaggio feed + piastrina (PDF)** | schema di montaggio, viti, spessori e sezione |
| *File di produzione* | |
| **🧊 Modello 3D del feed (STEP + STL)** | come in Disegno & STEP |
| **🧊 Modello 3D della piastrina (STEP + STL)** | i modelli 3D .stp e .stl della piastrina (come per il disegno, dopo aver aperto la scheda 🔲 Piastrina WR) |
| *Dati* | |
| **📋 Tabella di tutte le quote e i dati (PDF + CSV)** | ogni valore inserito o calcolato: dati di progetto, quote del feed, piastrina, risultati, openEMS; il CSV si apre con Excel o LibreOffice |
| **💾 File di progetto (.json)** | tutto il progetto: dati inseriti e risultati calcolati |

Lo scenario delle simulazioni (elevazione, NF, perdite, superficie, attenuazione) è quello del **Laboratorio**; se non l'hai aperto valgono i suoi valori predefiniti.

**Cartella output (1.0.1).** Con **💾 Salva anche nella cartella output** (attiva di default) **⚙️ Genera** salva i file anche in una sottocartella col **nome file** scelto, dentro la cartella `output` di FeedLab; i file con lo stesso nome vengono sostituiti. Prima di generare la riga **📁 Cartella: …** mostra il percorso; dopo compare **💾 *n* file salvati in: …** con il pulsante **📂 Apri la cartella**. Se cambi il nome file dopo la generazione, **💾 Salva nella cartella output** li salva nella nuova sottocartella.

| Installazione | Cartella output |
|---|---|
| Windows, installer (in `%LOCALAPPDATA%\Programs\FeedLab`) o zip portable | `<cartella di FeedLab>\output` |
| Linux, AppImage | `output` accanto al file `.AppImage` |
| Cartella non scrivibile (installazione per tutti gli utenti in Programmi, /opt…) | *Documenti\FeedLab\output*, con una nota che lo spiega |

La cartella `output` non viene toccata dagli aggiornamenti né dalla disinstallazione.

![Cartella output: percorso e pulsante Apri la cartella]({IMG}/s52_output_folder.jpg)

### 17.2 Il file di progetto

Il file `.feedlab.json` contiene banda, parabola, feed, quote modificate, materiale, illuminazione, spessori, guida, montaggio, piastrina, scenario del Laboratorio e **misure** (§18), più i risultati calcolati. Si scambia con altri radioamatori, si allega a una segnalazione e si riapre in FeedLab.

### 17.3 Apri un file di progetto

![Apri un progetto, progetti pubblici]({IMG}/s35_output2.jpg)

**📂 Apri un file di progetto**: carica un `.feedlab.json` in **File di progetto FeedLab (.json)** e premi **📂 Apri progetto**: ritrovi tutto come quando l'hai salvato.

**📁 Apri dai miei feed (1.0.2)**: accanto, FeedLab elenca i progetti `.feedlab.json` che ha salvato nella cartella output (§17.1), i più recenti in cima, con data e ora. Scegli un progetto e premi **📂 Apri in FeedLab**, senza cercare il file. I tre modi di aprire un progetto (file, miei feed, repository pubblico) stanno affiancati in tre colonne; nelle finestre strette vanno a capo.

Un progetto salvato con un tipo di feed tolto dalla lista (per esempio una tromba) non si apre: FeedLab lo dice con un messaggio.

**La sessione riparte pulita (0.4.34).** Aprire un progetto toglie prima tutto quello del progetto aperto in precedenza: quote, spessori di parete e base, piastrina, montaggio, scenario del Laboratorio, parabola scelta nella procedura guidata e disegni già generati. I campi assenti o vuoti nel file tornano al valore automatico; montaggio, piastrina e scenario del Laboratorio salvati nel file tornano nei rispettivi campi. Così due progetti aperti uno dopo l'altro non si mescolano.

### 17.4 Progetti dal repository pubblico

**🌐 Progetti dal repository pubblico** → **🌐 Mostra i progetti** elenca i progetti pronti della cartella `projects/` su GitHub (serve la rete). Scegli un nome e premi **📂 Apri in FeedLab**, oppure apri il **disegno PDF** e il **🧊 Modello STEP**. I nuovi progetti pubblicati compaiono lì senza aggiornare FeedLab. Senza rete compaiono un messaggio e il link alla cartella.

### 17.5 📊 Confronta progetti (0.4.33)

![📊 Confronta progetti: il progetto aperto e due progetti f/D 0.4 a 24 GHz del repository, migliore in verde e peggiore in rosso]({IMG}/s41_compare.jpg)

![Sotto la tabella: lobi E/H sovrapposti, fattori dell'efficienza e S11 in banda]({IMG}/s42_compare2.jpg)

In fondo alla scheda, la sezione **📊 Confronta progetti** mette fianco a fianco due o più progetti:

- **File di progetto da confrontare**: carica uno o più file `.json` insieme;
- **Includi il progetto aperto** (attiva di serie);
- dai progetti del repository pubblico (§17.4): **📊 Aggiungi al confronto**, e **🗑️ Togli dal confronto** per toglierli.

Servono almeno due progetti. FeedLab mostra:

- una **tabella** con una colonna per progetto: feed, frequenza, parabola, materiale, fonte dei risultati, guadagno, G/T, efficienza d'apertura, spillover, illuminazione, fase, cross-pol, blocking, livello al bordo, T antenna, S11 a f0, centro di fase, perdite ohmiche. **In verde il valore migliore, in rosso il peggiore** (sulle righe dove "più alto" o "più basso" è meglio);
- le **differenze** di ogni progetto rispetto al primo (guadagno, G/T, efficienza, S11);
- i **lobi** E (linea continua) e H (tratteggio) sovrapposti, i **fattori dell'efficienza** a barre e l'**S11 in banda** (se il file contiene lo sweep);
- **⬇️ Tabella del confronto (CSV)**.

Il confronto **non ricalcola nulla**: usa i risultati salvati nei file, quindi puoi confrontare anche progetti fatti con altre versioni, altre f/D o altre parabole. Per i progetti f/D 0.4 del repository i risultati sono quelli openEMS salvati nel file. È il modo più rapido per scegliere tra due feed per la stessa parabola, o per vedere cosa ha guadagnato un'ottimizzazione.

## 18. 🧪 Misure vs simulazione

Carica le misure fatte sul feed e sulla stazione, o un lobo calcolato con un altro simulatore: FeedLab le sovrappone alla simulazione dello stesso progetto (mode matching, oppure openEMS se hai caricato un risultato full-wave) e dà un giudizio di **accordo buono, discreto o scarso**, con le **cause probabili**. Ogni sottoscheda ha la sua guida **📘 Come fare la misura**. Le misure vengono **salvate nel file di progetto** e ripristinate quando lo riapri.

![Misure vs simulazione: S11 / ROS]({IMG}/s36_measure.jpg)

### 18.1 ① S11 / ROS

| Campo | Significato |
|---|---|
| **File della misura S11** | Touchstone `.s1p` / `.s2p` (formati RI, MA, DB; unità Hz…GHz) oppure CSV frequenza, dB (anche con la virgola decimale e il return loss positivo) |
| **Perdita di cavo e adattatore non calibrati, sola andata (dB)** | se la calibrazione non arriva al feed: FeedLab corregge la misura del doppio di questo valore |

Risultato: la misura sovrapposta al mode matching e all'S11 openEMS caricato, con **scarto RMS e medio**, **S11 a f0**, **spostamento della risonanza** (se i minimi cadono nella banda) e **banda sotto −15 dB**.

### 18.2 ② Diagramma di radiazione

![Diagramma di radiazione misurato]({IMG}/s37_measure_pattern.jpg)

Incolla o carica la tabella **angolo; E; H** (in dB o in potenza lineare; la colonna H è facoltativa). FeedLab corregge lo zero del rotore, poi confronta **larghezza a −10 dB**, **asimmetria**, **livello del feed al bordo della parabola** e **scarto RMS** entro il bordo. Con tutti e due i piani calcola **spillover × illuminazione** dai lobi misurati. Mostra anche la **distanza minima sorgente-feed** per il campo lontano (2D²/λ con l'apertura del feed).

### 18.3 ③ Sole e cielo freddo

![Sun noise e cielo freddo]({IMG}/s38_measure_sun.jpg)

**Stazione al momento della misura**: **elevazione** del cielo freddo e del Sole, **NF del preamplificatore**, **perdita tra feed e preamplificatore**, **temperatura del terreno o dell'assorbitore**, **attenuazione zenitale**, **errore rms della superficie**.

**Misure (dB)**: Y **terreno/cielo** (o assorbitore/cielo) e **Sun noise**. Il **flusso solare** si inserisce alla frequenza di lavoro oppure si interpola dai valori RSTN a 8.8 e 15.4 GHz (oltre 15.4 GHz è estrapolato, con incertezza maggiore).

Risultati:

- dalla Y cielo freddo: la **T antenna misurata** confrontata con la simulata, con la sensibilità al NF ("con NF ± 0.2 dB la T antenna va da … a … K": il NF reale conta più di tutto);
- dal Sun noise: l'**efficienza misurata** confrontata con quella attesa (feed nel centro di fase, Ruze compreso), con HPBW e temperature attese.

### 18.4 Come leggere il giudizio

Ogni sottoscheda termina con "**…: accordo buono / discreto / scarso**" e un elenco di cause probabili: per esempio una risonanza spostata indica di solito un diametro fuori tolleranza, un lobo asimmetrico un feed non centrato o un rotore non allineato, una T antenna troppo alta un NF del preamplificatore peggiore di quello inserito.

### 18.5 ④ Lobo da CST / HFSS / GRASP (0.4.33)

![④ Lobo da CST / HFSS / GRASP con un file GRASP .cut: lobo importato (linee piene) contro FeedLab (tratteggio)]({IMG}/s43_measure_cst.jpg)

![La tabella «File importato / FeedLab / Differenza»]({IMG}/s44_measure_cst2.jpg)

Questa sottoscheda importa un **lobo simulato con un altro programma** e lo confronta con quello di FeedLab sulla tua parabola.

**File del lobo (CST .txt, HFSS .csv/.ffd, GRASP .cut)**: il formato è riconosciuto dal contenuto, non dall'estensione.

| Programma | Esportazione accettata |
|---|---|
| **CST Studio Suite** | *Farfield → Export → ASCII* (.txt): colonne Abs/Phase di Theta e Phi, oppure Abs/Phase(Copol) (Ludwig-3), in dB o lineari |
| **HFSS** | report del diagramma esportato in .csv: dB(rETheta), dB(rEPhi), oppure dB(GainTotal)/dB(DirTotal); fase con ang_deg(rETheta)/ang_deg(rEPhi); una colonna per ogni traccia φ, oppure colonne Phi [deg] e Theta [deg] |
| **HFSS** | file di campo lontano .ffd (parte reale e immaginaria di Eθ ed Eφ) |
| **TICRA GRASP** | file .cut con tagli polari (ICUT = 1) a φ = 0° e 90°, componenti Eθ/Eφ o co/cross Ludwig-3 |

**Feed polarizzato lungo y (scambia i piani E e H)**: spuntala se nel tuo modello il campo E è lungo y.

FeedLab mostra la riga "Letto come …; angoli fino a …°; fase: sì/no", il grafico con il **lobo importato** (linee piene) e la **simulazione FeedLab** (tratteggio) nei piani E e H con il bordo della parabola, e la tabella **File importato / FeedLab / Differenza**: larghezza a −10 dB (E e H), livello al bordo (E e H), efficienza d'apertura, spillover, illuminazione, fase, cross-pol e centro di fase (mm, + verso la parabola). L'efficienza è calcolata sulla parabola scelta con le stesse formule di FeedLab.

**Limiti.** Il feed è considerato polarizzato lungo x (piano E = φ 0°, piano H = φ 90°). Senza la fase nel file l'efficienza di fase vale 100 % e il centro di fase non si calcola. Oltre l'angolo massimo esportato il lobo è preso a −60 dB.

## 19. ℹ️ Credits

![Credits]({IMG}/s39_credits.jpg)

La scheda riporta autore e versione, la **licenza** (GNU GPL v3 o successiva: puoi ridistribuire e modificare FeedLab, pubblicando il sorgente con la stessa licenza e citando l'autore), i **contributori e beta tester**, tutte le **fonti tecniche** (W1GHZ, OE2IGL, Balanis, Kildal, Skobelev, Love, HB9PZK, WA6KBL e gli altri), i progetti GitHub di riferimento, le fonti dei **dati delle parabole** commerciali e le **librerie software** con le loro licenze. FeedLab è una reimplementazione indipendente.

Chi prova FeedLab, segnala errori e condivide misure viene citato qui e nel file `CONTRIBUTORS.md` del repository.

### 19.1 💙 Sostieni FeedLab LSC

In cima ai Credits c'è il riquadro azzurro **💙 Sostieni FeedLab LSC**: «FeedLab LSC è il frutto di centinaia di ore di progettazione e sviluppo. Se lo usi e lo apprezzi, considera una piccola donazione per il suo continuo sviluppo. FeedLab LSC te ne sarà grato!» Sotto il pulsante ci sono sei piccoli feed, ognuno colorato nel metallo del suo livello: **Alluminio 5 €**, **Ottone 10 €**, **Rame 20 €**, **Argento 50 €**, **Oro 100 €** e **Platino**, che è l'offerta libera (scelto all'apertura). Premi il pulsante sotto il feed per scegliere il livello: il feed scelto ha la cornice blu. Il pulsante grande **💳 Dona con PayPal** mostra il livello scelto e apre nel browser la pagina di donazione PayPal con quell'importo (con Platino l'importo lo scrivi tu). Gli stessi livelli sono in fondo alla pagina di download su GitHub.

## 20. Esempio completo: feed EME a 24 GHz per una offset da 2.4 m

1. **Barra laterale:** Banda **24.048 GHz**, materiale **Ottone argentato** (al posto dell'Alluminio 6082/6061 T6 proposto all'avvio; va bene anche Ottone CuZn39Pb3), guida **WR-42**, base **Quadrata** o **Circolare**.
2. **Procedura guidata:** catalogo → **Channel Master** → **Type 243 2.4 m**; obiettivo **Massimo G/T**; illuminazione **Automatica** o per esempio 12 dB; **🔎 Trova il feed migliore** → **Dual-Flare** → **➡️ Usa questo feed**.
3. **Progetto feed:** controlla "Progettato per f/D …"; spessore della base automatico; **Applica modifiche** dopo ogni modifica.
4. **Laboratorio:** obiettivo **EME**, NF dell'LNA e perdita di linea; leggi **Tsys** e Δ S/N; **🎲 Analizza tolleranze** a ±0.1 mm; se vuoi, **🤖 Ottimizzazione automatica** con S11 ≤ −20 dB.
5. **Simulazione & S11:** S11 < −20 dB sulla banda; confronta l'**angolo a −10 dB** con l'apertura della parabola; η e centro di fase.
6. **Montaggio:** schema **Piastrina avvitata alla base del feed con viti in lamatura (guida avvitata alla piastrina)**: M3 6H nella piastrina, 4 viti a brugola M2.5 a 9.00 mm; in Avanzate imposta la misura esterna (per esempio 27.86 mm, R2) se vuoi.
7. **Piastrina WR:** raggio angoli apertura **2.00** (la tua fresa); **📄 Disegno PDF piastrina** e **🧊 STEP piastrina**.
8. **Disegno & STEP:** tolleranza generale ±0.1 mm; **📄 Genera PDF** (feed + flangia forata) e **🧊 Genera STEP**.
9. **Full-wave openEMS:** una **Singola simulazione** a 100 celle/λ con **mezzo modello**: conferma S11 ed efficienza prima di tagliare il metallo.
10. **Output di progetto:** **📄 Report completo** + **💾 File di progetto** → **⬇️ Scarica tutto (ZIP)**.
11. **A pezzo costruito:** in **🧪 Misure vs simulazione** carica l'S11 misurato e il Sun noise.

## 21. Consigli pratici

- **Il centro di fase va nel fuoco.** FeedLab lo dà rispetto all'apertura: misura la posizione del feed da lì, non dalla flangia.
- **Le offset** si comportano come una prime focus con f/D equivalente più grande: è quello che FeedLab usa per tutto.
- **Per EME e RX** illumina un po' meno (12–14 dB): perdi qualche decimo di guadagno ma guadagni molto in temperatura d'antenna.
- **Materiale**: ottone e alluminio vanno bene a 10 GHz; sopra i 24 GHz l'argentatura o il rame si sentono, soprattutto in RX. Chiedi l'interno lucidato (Ra ≤ 0.8 µm) ai servizi CNC.
- **Tolleranze**: prima di ordinare il pezzo, lancia l'analisi delle tolleranze e metti nel disegno solo le tolleranze strette che servono davvero.
- **openEMS**: comincia con il mezzo modello e le celle preimpostate; usa la convergenza della mesh quando il risultato deve essere "di riferimento".

## 22. Tabelle di riferimento

### 22.1 Materiali

| Materiale | σ (10⁷ S/m) | δ (µm) a 10 / 24 / 47 / 76 GHz | Rq (µm) | Perdite × rame | Nota pratica |
|---|---|---|---|---|---|
| Rame argentato (Ag ≥ 3 µm) | 6.10 | 0.63 / 0.42 / 0.30 / 0.23 | 0.3 | 1.0× | argentatura ≥ 3-5 δ; migliore per RX a mm-wave |
| Ottone argentato | 6.10 | 0.63 / 0.42 / 0.30 / 0.23 | 0.3 | 1.0× | lavorabilità dell'ottone + perdite dell'argento |
| Rame C101 OFE (Weerg) | 5.85 | 0.65 / 0.42 / 0.30 / 0.24 | 2 | 1.0× | rame senza ossigeno; per l'interno chiedi Ra ≤ 0.8 |
| Rame OFHC (Cu-ETP) | 5.80 | 0.65 / 0.43 / 0.30 / 0.24 | 0.4 | 1.0× | ottimo conduttore, si ossida: proteggere |
| Rame C110 ETP (PCBWay) | 5.80 | 0.65 / 0.43 / 0.30 / 0.24 | 2 | 1.0× | rame elettrolitico; per l'interno chiedi Ra ≤ 0.8 |
| Rame T2 (JLCCNC) | 5.70 | 0.65 / 0.43 / 0.31 / 0.24 | 2 | 1.0× | rame puro 99.9 %; per l'interno chiedi Ra ≤ 0.8 |
| Stampa 3D + elettrodeposizione rame | 5.00 | 0.70 / 0.46 / 0.33 / 0.26 | 3 | 1.1× | la rugosità della stampa domina sopra 24 GHz |
| Rame dorato (Au flash su Ni) | 4.10 | 0.77 / 0.51 / 0.36 / 0.29 | 0.3 | 1.2× | evitare il nichel sotto: è magnetico e dissipa |
| Alluminio 1050 puro | 3.50 | 0.84 / 0.55 / 0.39 / 0.31 | 0.6 | 1.3× | più conduttivo ma tenero |
| Alluminio 6082-T6 Anticorodal (Weerg) | 2.60 | 0.97 / 0.64 / 0.45 / 0.36 | 2 | 1.5× | resistente alla corrosione |
| Alluminio 6082/6061 T6 | 2.50 | 0.99 / 0.65 / 0.46 / 0.37 | 0.6 | 1.5× | leggero; anodizzazione solo esterna |
| Alluminio 6061-T6 (JLCCNC, PCBWay) | 2.50 | 0.99 / 0.65 / 0.46 / 0.37 | 2 | 1.5× | il più comune |
| Alluminio 2011 (Weerg) | 2.30 | 1.03 / 0.68 / 0.48 / 0.38 | 2 | 1.6× | da tornio, ottima lavorabilità |
| Alluminio 5052 (PCBWay) | 2.00 | 1.11 / 0.73 / 0.52 / 0.41 | 2 | 1.7× | anticorrosione |
| Alluminio 7075-T6 Ergal (JLCCNC, PCBWay, Weerg) | 1.90 | 1.13 / 0.74 / 0.53 / 0.42 | 2 | 1.7× | molto resistente, conduce meno del 6061 |
| Alluminio 2A12 / 2024 (PCBWay) | 1.74 | 1.18 / 0.78 / 0.56 / 0.44 | 2 | 1.8× | aeronautico, conduce poco |
| Alluminio 5083 (Weerg) | 1.60 | 1.24 / 0.81 / 0.58 / 0.46 | 2 | 1.9× | anticorrosione marina, conduce poco |
| Ottone H59 (JLCCNC) | 1.60 | 1.24 / 0.81 / 0.58 / 0.46 | 2 | 1.9× | ottone da lavorazione |
| Ottone H62 (JLCCNC) | 1.57 | 1.25 / 0.82 / 0.59 / 0.46 | 2 | 1.9× | ottone |
| Ottone CuZn39Pb3 | 1.50 | 1.28 / 0.84 / 0.60 / 0.47 | 0.4 | 2.0× | ottima lavorabilità al tornio; perdite ~2× rame |
| Ottone C360 (PCBWay) | 1.50 | 1.28 / 0.84 / 0.60 / 0.47 | 2 | 2.0× | ottone da tornio (come CuZn39Pb3) |
| Ottone OT58 CuZn40Pb2 (Weerg) | 1.50 | 1.28 / 0.84 / 0.60 / 0.47 | 2 | 2.0× | ottone da tornio |
| Bronzo CuSn12 (Weerg) | 0.55 | 2.11 / 1.38 / 0.99 / 0.78 | 2 | 3.2× | perdite alte: non consigliato per l'interno |
| Acciaio inox AISI 304 | 0.14 | 4.18 / 2.74 / 1.96 / 1.54 | 0.4 | 6.4× | solo strutture: perdite elevate |
| Acciaio inox 316L (JLCCNC, PCBWay, Weerg) | 0.13 | 4.29 / 2.81 / 2.01 / 1.58 | 2 | 6.6× | solo strutture: perdite elevate |
| Stampa 3D + vernice al rame | 0.10 | 4.94 / 3.25 / 2.32 / 1.83 | 5 | 7.6× | perdite alte, solo prototipi e bande basse |
| Titanio Ti-6Al-4V (PCBWay) | 0.06 | 6.49 / 4.26 / 3.05 / 2.40 | 2 | 10.0× | solo strutture: perdite molto elevate |

I materiali con il nome di un servizio (JLCCNC, PCBWay, Weerg) sono quelli lavorabili da quei servizi CNC online; la rugosità indicata (Rq ≈ 2 µm) è la loro finitura di serie (Ra 1.6–3.2 µm): chiedendo l'interno lucidato (Ra ≤ 0.8 µm) le perdite scendono. La corrente RF scorre in uno strato spesso pochi δ: i rivestimenti devono essere ≥ 3–5 δ, e una rugosità paragonabile a δ aumenta le perdite. FeedLab trasforma la perdita ohmica in temperatura di rumore aggiunta (Laboratorio).

### 22.2 Tolleranza generale di lavorazione

| Banda | Consigliata | Note |
|---|---|---|
| 10, 24 GHz | ±0.1 mm | diametri interni ≈ λ/100 |
| 47 GHz | ±0.05 mm | |
| 76 GHz | ±0.02 mm | |
| 122 / 134 GHz | ±0.01 mm | |

Lo spessore della piastrina λ/4 ha una sua tolleranza più stretta (WR-42: ±0.087 mm). L'analisi di tolleranza (§9.6) dice quali quote hanno bisogno di più precisione.

### 22.3 Flange standard (Flann; MIL-DTL-3922/67C)

| WR | Flangia | Forma | Misura (mm) | Posizione dei fori (mm) | Ø fori (pubblicato → FeedLab) | Vite |
|---|---|---|---|---|---|---|
| WR-90 | UBR 100 | quadrata | 41.40 | x ±15.49, y ±16.26 | 4.255 → 4.3 | M4 / 8-32 UNC |
| WR-75 | UBR 120 | quadrata | 38.30 | x ±13.21, y ±14.25 | 4.085 → 4.1 | M3 / 6-32 UNC |
| WR-42 | UBR 220 (UG-595/U) | quadrata | 22.41 | x ±8.13, y ±8.51 | 3.07 → 3.1 | M3 / 4-40 UNC |
| WR-28 | UG-599/U | quadrata | 19.05 | x ±6.73, y ±6.35 | 2.98 → 3.0 | M2.5 / 4-40 UNC |
| WR-22, WR-19 | UG-383/U | rotonda | Ø28.55 | PCD 23.81 (4 fori + 4 spine) | 3.05 → 3.1 | M2.5 / 4-40 UNC |
| WR-15 … WR-5 | UG-385/387/U | rotonda | Ø19.05 | PCD 14.29 (4 fori + 4 spine) | 3.05 → 3.1 | M2.5 / 4-40 UNC |

Il default è la vite UNC; la metrica (prima nella colonna) si sceglie con **Viti → Metriche (M)** in 🔩 Montaggio.

### 22.4 Viti, fori e teste

| Vite | Preforo | Passaggio (normale / medio) | Lamatura testa cilindrica Ø × prof. | Svasatura testa piana Ø |
|---|---|---|---|---|
| M2 | 1.6 | 2.4 / 2.4 | 4.4 × 2.1 | 4.0 |
| M2.5 | 2.05 | 2.8 / 2.9 | 5.5 × 2.5 | 4.9 |
| M3 | 2.5 | 3.2 / 3.4 | 6.5 × 3.1 | 5.7 |
| M4 | 3.3 | 4.3 / 4.5 | 8.0 × 4.4 | 8.6 |
| 2-56 UNC | 1.78 | 2.6 | 4.2 × 2.3 | 4.6 |
| 4-40 UNC | 2.26 | 3.0 / 3.4 | 5.3 × 3.0 | 5.9 |
| 6-32 UNC | 2.70 | 3.7 / 3.9 | 6.1 × 3.7 | — |
| 8-32 UNC | 3.45 | 4.3 / 4.5 | 7.9 × 4.4 | 8.6 |

Teste cilindriche ISO 4762 / ASME B18.3; teste piane ISO 7046 (90°) / UNC 82°. I fori ciechi filettati si forano a un numero pari di millimetri; il filetto arriva alla fine della vite e si ferma 3 passi (≥ 1 mm) prima del fondo.

## 23. Quanto ci si può fidare: la validazione

Un programma di progetto vale quanto la sua verifica. Dalla 0.4.33 il repository contiene una **pagina di validazione**, `docs/VALIDATION.md` (link dal README, sezione Documentazione; non è una scheda dell'app), che confronta il **simulatore rapido** con **openEMS** usando la stessa definizione di efficienza:

- i **feed pubblicati** a f/D 0.6 e 0.4, a 10.368 GHz (quote in λ, quindi validi per ogni banda);
- i **progetti f/D 0.4** a 10.368 e 24.048 GHz su una parabola da 3 m;
- per ognuno: efficienza, guadagno, livello al bordo e S11.

In breve:

| Feed | Simulatore rapido rispetto a openEMS |
|---|---|
| Feed lisci (guida, coni, scalini: W2IMU, Dual-Flare, Pickett-Potter, Skobelev…) | entro circa ±5 punti di efficienza (scarto medio +1.4) |
| VE4MA e Chaparral | sottostimati di 13–14 punti: fa fede openEMS |
| Axial Corrugated f/D 0.4 | non coperto dal simulatore rapido |

La pagina ha anche una tabella **Misure** da riempire con i risultati dei radioamatori (S11 misurato, larghezza −10 dB E/H, η da Sun noise, chi e quando), dal file `docs/VALIDATION_MISURE.json`; si rigenera con `python tools/build_validation.py`. Se hai misurato un feed costruito con FeedLab, mandaci i dati con **🐞 Segnala un problema**: entreranno nella tabella e nei Credits.

## 24. Problemi frequenti

### 24.1 Tabella dei problemi

| Problema | Cosa fare |
|---|---|
| "Windows ha protetto il PC" | Ulteriori informazioni → Esegui comunque (§4.1) |
| Non compare la finestra di aggiornamento | premi **🔄 Controlla aggiornamenti**: mostra l'errore preciso. 0.4.17/0.4.18: installa a mano una volta la versione attuale |
| Una scheda mostra solo "Per iniziare seleziona…" | scegli banda e materiale (barra laterale), parabola (Procedura guidata), tipo di feed (Progetto feed) |
| Ho cambiato una quota ma non succede niente | premi **Applica modifiche** (Progetto feed) |
| La base è più spessa del previsto | i fori ciechi delle viti della piastrina hanno bisogno di profondità: imposta tu lo spessore della base oppure usa viti più piccole o un altro schema |
| La piastrina è più grande della flangia | le viti della piastrina hanno bisogno di spazio (1 mm fuori dalla lamatura): M2, teste piane, oppure imposta la misura in Montaggio → Avanzate |
| "le teste delle viti toccano il corpo del feed" | allunga la guida d'ingresso o usa lo schema "viti dal lato della guida" |
| VE4MA, Chaparral o Axial Corrugated non mostrano l'S11 | per questi feed la simulazione rapida non c'è: usa openEMS (§10.4) |
| Il confronto progetti non compare | servono almeno due progetti (il progetto aperto conta se la casella è attiva) |
| Il lobo CST/HFSS/GRASP non si legge | controlla il formato d'esportazione (§18.5); per GRASP servono tagli polari a φ = 0° e 90° |
| openEMS non si installa o i binding non si importano | leggi il riquadro del **controllo della versione di Python** in ① Installazione: dice quale Python serve |
| Una simulazione openEMS risulta "interrotta" | premi **🔄 Aggiorna lo stato**; se il log è davvero fermo, guarda il log in ③ Simulazioni o **🩺 Info diagnostica** |
| I risultati sono diversi dalla mia misura | le parabole reali stanno 12–15 punti sotto; controlla focale e posizione del feed (centro di fase nel fuoco); usa **🧪 Misure vs simulazione** |

### 24.2 Segnalare un problema

1. Premi **🩺 Info diagnostica** e copia il testo (o salvalo come `.txt`).
2. Premi **🐞 Segnala un problema**: si apre una issue su GitHub con versione, feed e banda già compilati.
3. Incolla il testo diagnostico, descrivi cosa hai fatto e allega, se puoi, il file di progetto (**📦 Output di progetto → 💾 File di progetto**).

## 25. Glossario

| Termine | Significato |
|---|---|
| **f/D** | focale / diametro; per le offset: f/D equivalente visto dal feed |
| **f/D di progetto** | l'f/D per cui è progettato il feed, dall'illuminazione scelta |
| **Taper al bordo** | livello sul bordo della parabola rispetto al centro (dB) |
| **Spillover** | potenza del feed che non colpisce la parabola: persa, e raccoglie rumore dal terreno |
| **Efficienza di illuminazione (taper)** | quanto uniformemente è usata l'apertura |
| **Tsys** | temperatura di rumore del sistema: antenna + perdite + preamplificatore |
| **G/T** | guadagno su temperatura di sistema, la cifra di merito per RX ed EME |
| **Δ S/N** | variazione del rapporto segnale/rumore del collegamento rispetto al progetto di partenza |
| **S11 / return loss** | disadattamento all'ingresso del feed |
| **Centro di fase** | il punto da cui il feed sembra irradiare: va nel fuoco |
| **Mode matching** | risolutore rapido per feed in guida circolare fatti di scalini e coni |
| **FDTD / openEMS** | simulatore full-wave nel dominio del tempo, gratuito; più lento ma vede tutta la geometria |
| **Space mapping** | ottimizzazione in cui le simulazioni full-wave correggono il modello rapido |
| **Monte Carlo** | analisi statistica: tanti pezzi con errori casuali entro la tolleranza |
| **Piastrina λ/4** | tratto di adattamento a quarto d'onda tra guida circolare e rettangolare |
| **Lamatura / svasatura** | sede a fondo piano per una testa cilindrica / sede conica per una testa piana |
| **6H, H7, m6** | classi di tolleranza ISO per filetti interni, fori e spine |
| **Sun noise / Y** | rapporto tra il rumore puntando il Sole (o il terreno) e il cielo freddo |

*FeedLab è software libero (GNU GPL v3.0 o successiva), © 2026 Ivan De Cesaris, IZ0JNY, senza alcuna garanzia: i risultati sono stime di progetto da verificare con simulazione full-wave e misure. Fonti: W1GHZ Online Microwave Antenna Book, design guide OE2IGL, Balanis, Kildal e i lavori elencati nella scheda Credits.*
