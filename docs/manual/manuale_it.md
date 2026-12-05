# FeedLab LSCX — Manuale d'uso

**Progettazione di feed per parabole a 23, 13, 9, 6 e 3 cm (1,2–10,5 GHz)**
Versione {VERSION} · Software progettato da Ivan De Cesaris, IZ0JNY

## 1. Benvenuto in FeedLab LSCX

FeedLab LSCX progetta il **feed** (l'illuminatore che sta nel fuoco della parabola) per le bande radioamatoriali basse delle microonde, dove si fa quasi tutto l'EME: **23 cm, 13 cm, 9 cm e 6 cm**, più una **frequenza libera da 1200 a 10500 MHz**, e dalla versione 0.4.0 anche i **3 cm (10368 MHz)**, dove lavora come FeedLab 1.1.0 (vedi 1.5). Fino alla 0.3.1 si chiamava **FeedLab LSC**. È la versione per le bande L, S, C e X di FeedLab (che copre 10–134 GHz): stesso metodo, ma feed, parabole, costruzione e simulazioni pensati per queste lunghezze d'onda, dove la parabola è grande, spesso a rete, e il feed è fatto di tubo e lamiera con un connettore N o SMA. Il nome **LSCX** viene dalle bande IEEE: **L** (1–2 GHz: 23 cm), **S** (2–4 GHz: 13 e 9 cm), **C** (4–8 GHz: 6 cm), **X** (8–12 GHz: 3 cm).

Il programma mette insieme le regole di progetto pubblicate (W1GHZ, VE4MA, WD5AGO, KB2SA, OE2IGL), un simulatore rapido che risponde in pochi secondi e, quando serve, **openEMS**, un simulatore full-wave gratuito che FeedLab LSCX installa e pilota da solo. Per chi usa **CST Studio Suite** prepara anche la macro con feed e parabola.

### 1.1 Cosa fa FeedLab LSCX

- **Descrivi la tua parabola**, anche autocostruita: primo fuoco oppure offset, diametro in **cm**, f/D, focale, profondità o **punti misurati** sulla superficie, superficie **piena o a rete** (quattro tipi di rete), precisione RMS, ostacolo centrale. Se non conosci un valore, FeedLab parte da un valore medio tipico per la banda.
- **Sceglie il feed** più adatto tra W2IMU dual-mode, VE4MA / Super-VE4MA, Chaparral e KB2SA, secondo la tua parabola, l'obiettivo (guadagno in TX, G/T in RX ed EME) e i mezzi (tornio o solo lamiera).
- **Progetta il feed** per l'illuminazione scelta e calcola tutte le quote; ogni quota resta modificabile.
- **Prepara l'ingresso coassiale**: connettore **N o SMA**, una o due sonde, posizione e lunghezza della sonda, fori del connettore, viti, appoggio della flangia sul tubo, 3D del connettore montato. Il feed esce **sempre su connettore coassiale**, mai in guida d'onda.
- **Simula in pochi secondi** i feed lisci (W2IMU): S11, modi, lobi, efficienza, G/T, con **Laboratorio**, sensibilità, ottimizzazione e tolleranze di lavorazione.
- Produce il **disegno PDF quotato**, lo **STEP** e l'**STL**, con i fori del connettore già fatti.
- **Feed e parabola nello stesso modello full-wave** (metodo di Bill KB2SA) per openEMS e CST, all'**elevazione di lavoro**, con **temperatura d'antenna e G/T da 0° a 90°** calcolati col codice **ANTC** (Martin Macaš, Rastislav Galuščák).
- **Stima il prezzo** del feed (Asia, Europa, USA, fai da te), prepara il pacchetto **STEP + DXF delle lamiere + distinta** e ti dà l'elenco delle **officine online** che lo accettano.
- **Confronta le misure** (S11, diagramma, Sole e cielo freddo, lobo da CST/HFSS/GRASP) con la simulazione e guida la **messa a punto del feed col Sole**.

### 1.2 Cosa FeedLab LSCX non fa

- **Non sostituisce le misure**: i risultati sono stime di progetto. Sulle parabole reali l'efficienza è di solito 12–15 punti sotto il valore calcolato (W1GHZ, WD5AGO); le **differenze** tra due varianti invece sono affidabili.
- **Non fa feed in guida d'onda a 23–6 cm**: lì il feed si alimenta con una sonda coassiale, senza piastrine o flange WR. La guida WR-90 o WR-75 con la piastrina λ/4 c'è **solo a 3 cm** (vedi 1.5).
- **Non ha un catalogo di parabole**: la parabola la descrivi tu. Non tratta le parabole **Cassegrain**.
- Il **simulatore rapido non calcola i choke** (VE4MA, Chaparral, KB2SA): per questi feed fanno fede openEMS o CST.
- **Non va oltre i 3 cm**: per 24 GHz e oltre c'è FeedLab.

> **Regola pratica.** Usa il simulatore rapido per **scegliere e mettere a punto**, openEMS o CST per **confermare** con feed e parabola insieme, e il rumore del Sole e del cielo freddo per **verificare** il feed costruito. FeedLab LSCX ti accompagna in tutti e tre i passi.

### 1.3 Il flusso di lavoro in dieci passi

| # | Dove | Cosa fai |
|---|---|---|
| 1 | Barra laterale | scegli banda (o frequenza libera) e materiale |
| 2 | 🧭 Procedura guidata | descrivi la parabola, scegli obiettivo, mezzi e illuminazione; FeedLab ordina i feed adatti |
| 3 | 📐 Progetto feed | controlli e ritocchi le quote, la parete e la piastra di fondo |
| 4 | 🎛️ Laboratorio · 📈 Simulazione & S11 | provi varianti e guardi S11, lobi, efficienza, G/T (feed lisci) |
| 5 | 🌐 Lobo 3D · 🧊 Modello 3D | guardi il lobo e il pezzo in 3D |
| 6 | Ingresso coassiale | scegli connettore, sonde e fori; supporti del feed e cavo verso l'LNA |
| 7 | 📄 Disegno & STEP | scarichi PDF, STEP e STL |
| 8 | 🖥️ Full-wave openEMS | (facoltativo) simuli feed e parabola insieme, all'elevazione di lavoro |
| 9 | 📦 Output di progetto | generi i documenti, stimi il prezzo, prepari il pacchetto per l'officina, salvi il progetto |
| 10 | 🧪 Misure vs simulazione | a feed costruito confronti le misure e lo regoli col Sole |

### 1.4 Le versioni di FeedLab LSCX

| Versione | Novità principali |
|---|---|
| **0.1.0** (4/12/2026) | prima beta: bande 23, 13, 9, 6 cm; parabole custom (primo fuoco e offset, piena o a rete); feed W2IMU, VE4MA, Chaparral, KB2SA; ingresso coassiale N/SMA al posto della guida WR; openEMS con porta coassiale da 50 Ω verificato a 100 celle/λ; idee dalla stazione 1,9 m di KB2SA (rete con la formula di Otoshi, supporti, isolamento delle sonde, parabola da punti misurati, taratura col Sole) |
| **0.2.0** | **frequenza libera 1200–9500 MHz**; **feed + parabola nello stesso modello** openEMS e CST (metodo di Bill KB2SA); **T antenna e G/T in funzione dell'elevazione** col codice ANTC; esempio completo KB2SA 1,9 m |
| **0.2.1** (5/12/2026) | connettore **«Altra»** con lettura del datasheet (PDF o immagine) e disegno quotato N/SMA, 3D del connettore montato con vista esplosa; appoggio della flangia (a mano, adattatore a sella, zona spianata); **quattro tipi di rete** con un piccolo 3D quotato; **stima del prezzo** e **officine online** con pacchetto STEP + DXF + CSV; misure delle parabole **in cm**; **elevazione di lavoro unica**, 3D di parabola e feed inclinato e script openEMS/CST generati per quell'elevazione; bibliografia per 23–6 cm |
| **0.3.0–0.3.1** | **🌀 Feed septum** OK1DFC, W1GHZ con choke e OM6AA, due connettori RHCP/LHCP, disegni del setto e dello sviluppo della lamiera, simulazioni openEMS a 2 porte |
| **0.4.0** (5/12/2026) | nuovo nome **FeedLab LSCX**; banda dei **3 cm (10368 MHz)** dove il programma lavora come FeedLab 1.1.0: feed di FeedLab, uscita **WR-90 o WR-75**, piastrina λ/4, montaggio, file e stima CNC, officine CNC; frequenza del progetto bloccata (per cambiarla si riparte dalla Procedura guidata); icona SMA per Ingresso coassiale |

### 1.5 I 3 cm (10 GHz): FeedLab LSCX lavora come FeedLab

Scegliendo **10368 MHz (3 cm)** nella barra laterale, o una frequenza libera da 10000 a 10500 MHz, il programma **diventa FeedLab, ma solo per i 10 GHz** (Ivan, 5/12/2026). A 10 GHz i feed si fanno alla **CNC** e si alimentano spesso in guida d'onda, quindi:

- **Feed di FeedLab, solo a 3 cm**: W2IMU dual-mode, W2IMU OE2IGL, Large W2IMU 30°, Skobelev, Pickett-Potter, VE4MA, Chaparral, **Axial Corrugated CT1DMK/OE2IGL**, **Dual-Flare IZ0JNY** e coffee-can. Il KB2SA e i feed in lamiera restano alle bande basse; tornando a 23–6 cm il feed scelto a 3 cm si azzera.
- **Uscita del feed**: nella barra laterale, sotto la banda, scegli **WR-90** o **WR-75**. A 10 GHz non c'è l'uscita coassiale (né SMA né N): il programma è FeedLab 1.1.0.
  - Il feed si avvita alla guida tramite la **piastrina λ/4 di adattamento**, come in FeedLab: compaiono le schede **🔩 Montaggio feed + piastrina** (schema di montaggio, viti, fori, lamature, vista 3D dell'accoppiamento) e **🔲 Piastrina WR** (polarizzazione, Ø della guida circolare, raggio degli angoli, versione ottimizzata con openEMS, PDF e STEP). Spariscono le schede Ingresso coassiale e 🌀 Feed septum, che tornano scegliendo 23–6 cm.
- **Lavorazione CNC dell'esterno** (scheda 📐 Progetto feed): parete costante, cilindro pieno fino alla fine del primo cono, oppure esterno conico senza rientranze; raggio dei raccordi. La parete parte dai valori di FeedLab (2 mm a 10 GHz), non dai 2,5 mm di lamiera delle bande basse.
- **📦 Output di progetto**: controllo di produzione di feed e piastrina, disegni PDF del feed, della piastrina e del montaggio, STEP/STL di feed e piastrina, **stima del prezzo CNC** (Asia, Europa, USA, 1 e 10 pezzi) e l'elenco delle **officine CNC online**.
- **Procedura guidata**: a 3 cm parte da «Tornio / CNC» e da una parabola tipica di 240 cm, f/D 0,40, superficie precisa 0,5 mm.
- **Misure col Sole**: il flusso solare si interpola anche dal valore RSTN a 8800 MHz.

![3 cm: «Uscita del feed» WR-90 nella barra laterale e i feed di FeedLab nell'elenco di Progetto feed]({IMG}/x01_3cm_feed.jpg)

![3 cm con guida WR-90: la scheda Piastrina WR con le quote della piastrina λ/4]({IMG}/x02_3cm_piastrina.jpg)

![3 cm: stima del prezzo CNC di feed e piastrina e officine CNC online in Output di progetto]({IMG}/x03_3cm_stima_cnc.jpg)

Nei crediti tornano le fonti per i 10 GHz (W1GHZ, OE2IGL, CT1DMK, S57UUU, FeedLab). Le bande da 24 GHz in su restano in FeedLab.

## 2. Un po' di teoria, per le bande da 23 a 6 cm

Questo capitolo spiega in poche pagine cosa deve fare un feed e come si leggono i numeri che FeedLab LSCX mostra: f/D, taper al bordo, spillover, efficienza, centro di fase, cross-polarizzazione, S11, temperatura d'antenna e G/T. Le curve sono calcolate con gli stessi modelli dell'app.

### 2.1 Cosa deve fare un feed

Il feed sta nel fuoco della parabola e trasforma l'onda che arriva dal connettore in un'onda sferica che illumina il riflettore (in ricezione fa il contrario). Un buon feed:

- **illumina tutta la parabola** e manda poca energia oltre il bordo (spillover);
- ha **un solo centro di fase**, da mettere nel fuoco;
- ha **lobi uguali nei piani E e H**, così l'illuminazione è simmetrica e la cross-polarizzazione bassa (importante con la polarizzazione circolare dell'EME a 23 cm);
- è **adattato** (S11 basso, almeno −20 dB) e ha **poche perdite**;
- **ingombra poco** davanti alla parabola (blocking);
- per l'EME **guarda poco il terreno caldo**: ogni kelvin di rumore conta.

Non esiste il feed migliore in assoluto: esiste il feed giusto per una parabola, una banda e un obiettivo.

### 2.2 f/D e angolo di apertura

Il rapporto **f/D** (distanza focale diviso diametro) fissa l'angolo sotto cui il feed vede il bordo della parabola. Il semi-angolo è **θ₀ = 2 · arctan( 1 / (4 · f/D) )**.

![A sinistra tre parabole con f/D 0.3, 0.45 e 0.7 e il loro angolo di apertura; a destra il semi-angolo θ₀ e l'attenuazione di spazio al bordo in funzione di f/D]({IMG}/t01_geometry.jpg)

| f/D | θ₀ | Attenuazione di spazio al bordo | Uso tipico a 23–6 cm |
|---|---|---|---|
| 0.30 | 79.6° | 4.6 dB | parabole profonde: Chaparral |
| 0.35 | 71.1° | 3.6 dB | EME 23 cm (KB2SA 1,9 m): KB2SA, VE4MA, septum |
| 0.40 | 64.0° | 2.9 dB | primo fuoco classica EME: VE4MA, KB2SA |
| 0.45 | 58.1° | 2.3 dB | primo fuoco poco profonda |
| 0.50 | 53.1° | 1.9 dB | |
| 0.60 | 45.2° | 1.4 dB | W2IMU, offset (f/D equivalente) |
| 0.70 | 39.3° | 1.0 dB | W2IMU, offset |

Il bordo è più lontano dal fuoco del vertice: il segnale ci arriva più debole anche con un feed isotropo (**attenuazione di spazio**, 40·log₁₀(1/cos(θ₀/2)) dB). Il **taper al bordo** che FeedLab mostra è la somma di questa e del livello del lobo del feed a θ₀. Una parabola **offset** è un pezzo di una parabola più grande: il feed la vede sotto un angolo più piccolo e FeedLab usa l'**f/D equivalente** di quel pezzo.

### 2.3 Efficienza: spillover contro illuminazione

L'efficienza d'apertura η dice quanta parte della superficie della parabola lavora davvero. FeedLab la scompone in fattori che si moltiplicano:

| Fattore | Cosa misura | Come migliorarlo |
|---|---|---|
| **Spillover** | frazione della potenza del feed che la parabola intercetta | lobo più stretto o parabola più profonda |
| **Illuminazione** (taper) | quanto è uniforme l'illuminazione sull'apertura | lobo più largo |
| **Fase** | quanto l'onda riflessa è in fase sull'apertura | centro di fase nel fuoco |
| **Polarizzazione** | parte della potenza nella polarizzazione voluta | lobi E e H uguali |
| **Blocking** | ombra del feed e dei supporti (primo fuoco) | feed piccolo, supporti sottili o in vetroresina |
| **Rete** | potenza che passa attraverso le maglie (Otoshi) | maglia più fitta rispetto a λ |
| **Ruze** | errori della superficie (RMS) | superficie più precisa |

Spillover e illuminazione tirano in direzioni opposte: il prodotto ha un massimo piatto intorno a **10–11 dB di taper al bordo**.

![Spillover, illuminazione e loro prodotto in funzione del taper al bordo per un feed ideale cos^q su f/D 0.40. In giallo la zona 10–12 dB (guadagno massimo), in grigio 12–16 dB (G/T, EME)]({IMG}/t02_efficiency.jpg)

Per **ricevere** (EME, Sole) si sceglie un taper un po' più forte, **12–16 dB**: si perde qualche decimo di dB di guadagno ma il feed vede meno terreno caldo, la temperatura d'antenna scende e il **G/T** sale. È quello che fa l'obiettivo «G/T» della Procedura guidata.

### 2.4 Centro di fase e posizione del feed

Il **centro di fase** è il punto da cui l'onda del feed sembra partire e va messo nel fuoco. Con i feed a choke cade spesso **dentro** il feed: nel KB2SA a 23 cm il fuoco è circa 65 mm dietro l'apertura. FeedLab lo calcola (Simulazione & S11, openEMS) e nella scheda ⑥ di openEMS puoi spostare la **posizione del feed** rispetto al fuoco. Sul feed costruito la posizione si rifinisce col Sole (§14.3).

### 2.5 Piani E e H, modi, choke

In una guida circolare aperta il modo **TE11** dà un lobo più stretto nel piano E che nel piano H. Ci sono due modi classici di renderli uguali a queste bande:

1. **Dual-mode (W2IMU)**: uno scalino e un cono generano il modo **TM11**, e un cilindro di fasatura lo porta in fase con il TE11 all'apertura. Banda stretta, ma per l'EME basta.
2. **Anelli choke** (VE4MA, Chaparral, KB2SA): scanalature coassiali intorno all'apertura fermano le correnti sul bordo esterno, allargano il piano E e riducono la radiazione all'indietro. Sono adatti alle parabole profonde (f/D 0.3–0.45).

![Guida circolare aperta di 1.3 λ: piano E molto più stretto del piano H. Con circa il 20 % di modo TM11 in fase (dual-mode) il piano E diventa quasi uguale al piano H]({IMG}/t03_patterns.jpg)

### 2.6 La sonda coassiale

A 23–6 cm il feed si alimenta con una **sonda**: il pin di un connettore N o SMA (prolungato con un tondino) che entra nella guida d'ingresso. Il fondo della guida è chiuso da una piastra (**backshort**). Regole classiche (W1GHZ, VE4MA, W2IMU):

- la sonda sta a **λg/4 dal fondo** (λg = lunghezza d'onda nella guida): il corto del fondo diventa un circuito aperto sulla sonda e tutta la potenza va verso la tromba;
- la **seconda sonda**, ruotata di 90°, sta a **3λg/4**; con un ibrido 90° le due sonde danno la **polarizzazione circolare** (RHCP in TX, LHCP in RX per l'EME a 23 cm);
- dopo l'ultima sonda serve almeno **λg/2 di guida liscia**;
- la **lunghezza della sonda** (≈ 0,23 λ) si rifinisce a piccoli passi per il minimo S11; una sonda più grossa dà più banda.

### 2.7 Rumore, G/T ed elevazione

- **S11**: −20 dB vuol dire 1 % riflesso, 0,04 dB di perdita.
- **Perdite davanti all'LNA**: ogni decimo di dB tra la sonda e il preamplificatore aggiunge circa 7 K. Con antenne silenziose come le parabole EME a 23 cm questo costa circa **0,3 dB di G/T per ogni 0,1 dB** di cavo, relè o adattatore (KB2SA ha misurato fino a 1 dB di sensibilità). L'LNA va montato direttamente sul connettore del feed.
- **Temperatura d'antenna**: è la media del cielo e del terreno visti dal lobo dell'**antenna intera** (parabola + feed). Dipende dall'**elevazione**: puntando basso il lobo principale e i lobi laterali vedono il terreno caldo (circa 290 K). Con il primo fuoco, alzando la parabola il feed guarda verso il terreno e lo spillover dietro il bordo vede sempre più terreno: per questo il G/T a volte cala un poco verso lo zenit.
- **G/T** = guadagno − 10·log₁₀(Tsys), con Tsys = antenna + perdite + preamplificatore. Per l'EME conta più del guadagno.

### 2.8 Parabole a rete

A 23 e 13 cm molte parabole sono **a rete**. Una parte della potenza passa attraverso le maglie (perdita di guadagno) e da dietro entra il rumore del terreno. FeedLab usa la formula di **Otoshi** per la rete quadrata saldata e per la lamiera forata; per la rete esagonale e la stirata usa una rete quadrata equivalente per eccesso (la perdita vera è uguale o minore). Come regola, a 23 cm una rete da 12,7 mm (1/2") con filo da 1 mm lascia passare circa il 3 % della potenza (0,12 dB).

### 2.9 I feed di FeedLab LSCX

| Feed | Principio | f/D tipico | Costruzione | Simulazione |
|---|---|---|---|---|
| **W2IMU dual-mode** (Dick Turrin W2IMU) | guida tonda, cono, cilindro di fasatura | 0.55–0.7, offset | tubo + cono di lamiera | rapida + openEMS |
| **VE4MA / Super-VE4MA** (Barry VE4MA, da Kumar; Super misurato da WD5AGO) | guida tonda con un anello choke | 0.35–0.45 | tubo + choke di lamiera | openEMS / CST |
| **Chaparral** (Wohlleben; versione TVRO con W6HD) | guida tonda con 3 anelli bassi | 0.25–0.4 | tornio o lamiera | openEMS / CST |
| **KB2SA, un choke profondo** (Bill KB2SA, 2024) | choke Ø ≈ 2 λ, profondo ≈ λ/2, ottimizzato per il G/T | 0.33–0.40 | tubo + choke di lamiera | openEMS / CST |

Note dei progettisti, riportate anche in 📐 Progetto feed:

- **VE4MA**: circa 79 % calcolato, 65 % misurato (record per il primo fuoco). Spostando l'anello in avanti il feed va bene per un f/D maggiore, indietro per un f/D minore. Il fondo del choke deve fare contatto in almeno 6 punti o essere spesso λ/4.
- **Chaparral**: 78 % calcolato a f/D 0.35 (63–64 % misurato).
- **KB2SA**: l'arretramento del choke si regola per la f/D (KB2SA 30 mm, KA1GT 15 mm su f/D 0.33) col Sole e il cielo freddo, a passi di 5 mm; il fuoco cade dentro il feed.
- **W2IMU**: centro di fase circa all'apertura; banda stretta per la fasatura dei modi.

## 3. Installazione, avvio e aggiornamenti

### 3.1 Windows

1. Apri la pagina **Releases** del repository GitHub **IZ0JNY/FeedLab-LSC** e scarica l'ultima versione.
2. Scegli uno dei due pacchetti:
   - **Installer** `FeedLab-LSCX-Setup-{VERSION}.exe`: non servono diritti di amministratore; FeedLab LSCX compare nel menu Start, nella sua finestra o nel browser. La lingua si sceglie durante l'installazione.
   - **Portable** `FeedLab-LSCX-{VERSION}-portable.zip`: estrai la cartella dove vuoi e fai doppio clic su `FeedLab.bat` (oppure `FeedLab (browser).bat`). Non installa nulla.
3. Facoltativo: controlla il file scaricato con `SHA256SUMS.txt`, pubblicato con la release.

**Avviso SmartScreen.** Finché l'installer non è firmato, Windows può dire «Windows ha protetto il PC»: premi **Ulteriori informazioni → Esegui comunque**.

**Aggiornare.** Installa la versione nuova sopra quella vecchia: impostazioni, progetti e simulazioni openEMS restano. La cartella **output** con i tuoi progetti non viene toccata.

### 3.2 Linux (AppImage)

```
chmod +x FeedLab-LSCX-{VERSION}-x86_64.AppImage
./FeedLab-LSCX-{VERSION}-x86_64.AppImage
```

Python e tutte le librerie sono già dentro. La finestra usa GTK/WebKit2; se mancano, FeedLab LSCX si apre nel browser.

### 3.3 Dai sorgenti

```
pip install -e .
feedlab-gui
```

Serve Python 3.10 o più recente. In alternativa `streamlit run feedlab/app.py` apre l'interfaccia nel browser.

### 3.4 Nuove versioni

A ogni avvio FeedLab LSCX chiede a GitHub l'ultima release; se c'è una versione nuova si apre una finestra con le novità e il pulsante per scaricarla. In qualunque momento puoi premere **🔄 Controlla aggiornamenti** nella barra laterale. Non viene inviato nessun dato personale.

### 3.5 Dove FeedLab LSCX tiene i dati

| Cosa | Dove |
|---|---|
| Impostazioni, progetto corrente salvato in automatico, log | `%APPDATA%\FeedLab-LSC` su Windows, `~/.config/FeedLab-LSC` su Linux |
| Simulazioni openEMS | *Documenti\FeedLab-LSC\openEMS* |
| openEMS installato dalla procedura guidata | `%LOCALAPPDATA%\Programs\openEMS` (proposta, modificabile) |
| File generati in 📦 Output di progetto | cartella `output\<nome file>` dentro la cartella del programma (su Linux accanto all'AppImage); se non è scrivibile, *Documenti\FeedLab-LSC\output* |

## 4. Lo schermo e la barra laterale

![FeedLab LSCX all'avvio: barra laterale a sinistra, schede in alto, nessuna banda scelta]({IMG}/s01_start.jpg)

### 4.1 Le schede

La finestra ha la **barra laterale** a sinistra e le **schede** in alto, da usare da sinistra a destra:

| Scheda | Cosa ci fai | Capitolo |
|---|---|---|
| 🧭 **Procedura guidata** | parabola, obiettivo, mezzi, illuminazione, classifica dei feed | §5 |
| 📐 **Progetto feed** | quote, parete, piastra di fondo, sezione | §6 |
| 🎛️ **Laboratorio** | varianti, Δ S/N, G/T, sensibilità, ottimizzazione, tolleranze | §7 |
| 📈 **Simulazione & S11** | S11, modi, lobo, efficienza, HPBW, G/T | §8 |
| 🌐 **Lobo 3D** · 🧊 **Modello 3D** | lobo del feed e solido del feed | §9 |
| **Ingresso coassiale** | connettore, sonde, fori, supporti, cavo verso l'LNA | §10 |
| 📄 **Disegno & STEP** | PDF, STEP, STL | §11 |
| 🖥️ **Full-wave openEMS** | installazione, analisi, risultati, feed + parabola | §12 |
| 📦 **Output di progetto** | documenti, prezzo, officine, progetti | §13 |
| 🧪 **Misure vs simulazione** | S11, diagramma, Sole e cielo freddo, lobo esterno | §14 |
| ℹ️ **Credits** | autore, licenza, contributori, fonti | §15 |

**All'avvio non c'è nessuna banda scelta**: finché non scegli frequenza, parabola e feed, le schede dicono cosa manca e dove sceglierlo. Così nessun risultato nasce da un valore che non hai deciso tu. Il **materiale** parte invece da alluminio 6082/6061 T6, il più usato per questi feed.

### 4.2 La barra laterale, campo per campo

![Barra laterale con banda 1296 MHz, parabola, feed e materiale]({IMG}/s08_sidebar.jpg)

| Campo | Cos'è | Note |
|---|---|---|
| **📡 FeedLab LSCX {VERSION}** | nome e versione | citala quando segnali un problema; LSCX = bande IEEE L, S, C, X |
| **Banda** | frequenza di lavoro | **1296 MHz (23 cm)**, **2320 MHz (13 cm)**, **2304 MHz (13 cm, USA)**, **3400 MHz (9 cm)**, **5760 MHz (6 cm)**, **10368 MHz (3 cm)**, oppure **Altra frequenza…**. Scelto il feed, la frequenza del progetto resta **bloccata**: un cambio viene rifiutato con un avviso e, per cambiarla, si preme **🧭 Ricomincia dalla procedura guidata** (il feed scelto si perde) |
| **Frequenza (MHz)** | compare con «Altra frequenza…» | **1200–10500 MHz**, per esempio 8400 MHz |
| **λ** | lunghezza d'onda nello spazio libero, in cm | tutti i valori «in λ» si riferiscono a questa |
| **Parabola / Feed** | riepilogo della parabola (tipo, D in cm, f/D, angolo di apertura) e del feed scelto | compaiono dopo la scelta |
| **ℹ️ Informazioni sui materiali** | tabella di confronto dei materiali | §4.3 |
| **Materiale del feed** | il metallo del feed | fissa conducibilità σ e rugosità, quindi perdite e rumore; sotto: σ, profondità di penetrazione δ alla tua frequenza e una nota pratica |
| **Lingua / Language** | Italiano o English | cambia interfaccia, PDF e messaggi |

![Frequenza libera: «Altra frequenza…» e il campo in MHz (qui 8400 MHz)]({IMG}/s02_free_freq.jpg)

### 4.3 Informazioni sui materiali

![Informazioni sui materiali: confronto con voti a pallini]({IMG}/s03_materials.jpg)

La finestra mostra per ogni materiale conducibilità, rugosità, densità e **perdite rispetto al rame**, poi i voti a pallini (rosso = scarso … verde = ottimo) per lavorabilità, prezzo, reperibilità, resistenza agli agenti atmosferici e trattamenti, con pro e contro. A 23–6 cm le perdite ohmiche sono piccolissime (millesimi di dB): conta di più che il feed sia **facile da costruire** e **resista all'aperto**. L'alluminio è leggero ed economico; rame e ottone si saldano a stagno facilmente.

### 4.4 Pulsanti di servizio

| Pulsante | Cosa fa |
|---|---|
| **ℹ️ Credits** | autore, versione e fonti (come la scheda Credits) |
| **🔄 Controlla aggiornamenti** | chiede a GitHub se c'è una versione nuova |
| **📖 Manuale** | apre questo manuale in PDF |
| **🐞 Segnala un problema** | apre la pagina GitHub delle segnalazioni con versione, feed e banda già compilati |
| **🩺 Info diagnostica** | testo pronto da copiare per una segnalazione (§4.5) |
| **openEMS (opzionale)** | «✅ pronto» se openEMS funziona, altrimenti rimanda alla scheda Full-wave openEMS |

### 4.5 Info diagnostica e log

![La finestra «🩺 Info diagnostica»]({IMG}/s09_diagnostics.jpg)

**🩺 Info diagnostica** apre un testo da copiare con: versione di FeedLab LSCX, sistema operativo, Python e pacchetti; stato di openEMS e ultime simulazioni; progetto corrente (feed, frequenza, materiale, f/D e diametro); le ultime righe del log. Nella finestra: **💾 Salva come file**, **📂 Apri la cartella dei log**, **🐞 Segnala un problema**. FeedLab LSCX non invia nulla da solo: sei tu a copiare il testo. Il log completo è in `logs/feedlab.log` nella cartella di configurazione.

## 5. 🧭 Procedura guidata

Qui descrivi la parabola e cosa vuoi ottenere; FeedLab LSCX ti propone i feed adatti. La pagina ha tre colonne: **parabola** a sinistra, **obiettivo e illuminazione** al centro, **riepilogo della parabola** a destra. Sotto ci sono i grafici dell'illuminazione e la classifica dei feed.

![Procedura guidata: parabola primo fuoco da 190 cm, f/D 0,35, a rete, polarizzazione circolare, obiettivo G/T]({IMG}/s04_wizard.jpg)

### 5.1 Tipo di parabola

**Primo fuoco** oppure **Offset**. Su 23, 13 e 9 cm quasi tutte le parabole EME sono a primo fuoco; le offset si usano soprattutto a 6 cm. Non ci sono parabole a catalogo: le misure le scrivi tu, **in cm**.

### 5.2 Parabola a primo fuoco

| Campo | Cos'è |
|---|---|
| **Diametro (cm)** | diametro del bordo della parabola |
| **Conosco** | cosa sai della parabola: **f/D**, **Focale**, **Profondità al centro** oppure **Punti misurati** |
| **f/D** | rapporto focale/diametro, da 0,2 a 2 |
| **Focale (cm)** | distanza dal vertice al fuoco: FeedLab calcola f/D = focale / diametro |
| **Profondità (cm)** | profondità al centro, misurata con un'asta dritta appoggiata sul bordo: f = D² / (16 · profondità) |
| **Punti misurati** | tabella di punti (distanza dal centro, profondità) presi sulla superficie vera |

**Punti misurati.** Appoggia un'asta dritta sul bordo, attraverso il centro, e misura la profondità della superficie a varie distanze dal centro (almeno 3 punti a distanze diverse, meglio 6–10 su più diametri). FeedLab trova la parabola che passa meglio per i punti (minimi quadrati) e scrive **focale**, **f/D**, **profondità al centro** e lo **scarto dei punti**, che è una stima per eccesso della precisione della superficie. È il metodo di KB2SA: spesso la parabola vera ha un f/D diverso da quello dichiarato.

### 5.3 Parabola offset

| Dati disponibili | Campi |
|---|---|
| **Diametro + f/D (come nei datasheet)** | **Diametro / larghezza (cm)** e **f/D offset** (focale divisa per la larghezza, la convenzione dei costruttori; 0,6 se non lo sai) |
| **Misure del riflettore (assi + profondità)** | **Asse lungo**, **Asse corto** e **Profondità massima** in cm, misurati sul riflettore |
| **Diametro + focale** | **Diametro proiettato**, **Focale del paraboloide madre**, **Distanza asse → bordo inferiore** |
| **Diametro + angolo di illuminazione** | **Diametro proiettato** e **Angolo di illuminazione richiesto** (gradi totali) |

FeedLab calcola l'**f/D equivalente vista dal feed**, che è quello che conta per il progetto del feed.

![Parabola offset a 6 cm: i quattro modi di descriverla]({IMG}/s59_offset.jpg)

### 5.4 Superficie: piena o a rete

Con **A rete** scegli il **Tipo di rete** e ne scrivi le misure; un piccolo 3D di poche maglie mostra le lettere dei campi, così sai cosa misurare.

| Tipo di rete | Campi | Calcolo |
|---|---|---|
| **Rete quadrata saldata** | **A** passo della maglia da centro filo a centro filo (la misura nominale: 1/2" = 12,7 mm, 1/4" = 6,35 mm), **d** Ø filo | formula di Otoshi; foro libero A − d |
| **Rete esagonale (a torsione)** | **A** larghezza dell'esagono tra i lati, **d** Ø filo | Otoshi su una rete quadrata equivalente, per eccesso |
| **Rete stirata (romboidale)** | **A** diagonale lunga, **B** diagonale corta del rombo, **d** larghezza della lamella | Otoshi su una rete quadrata equivalente, per eccesso |
| **Lamiera forata (fori tondi)** | **A** passo dei fori, **B** Ø foro, **t** spessore della lamiera | formula di Otoshi per la lamiera forata (IEEE MTT 1972); ogni foro è una piccola guida sotto il taglio, che attenua circa 32 dB per ogni diametro di spessore |

Sotto il disegno FeedLab scrive la perdita e, per la lamiera forata, l'attenuazione attraverso la lamiera; sotto 20 dB avvisa che i fori sono troppo grandi per la banda.

![Rete quadrata saldata: passo A e filo d]({IMG}/s05_mesh.jpg)

### 5.5 Precisione, ostacolo centrale e valori di partenza

- **Precisione superficie RMS (mm)**: scarto quadratico medio della superficie dal paraboloide ideale; dà la **perdita di Ruze**.
- **Ø ostacolo centrale (mm)**: feed, supporto o altro davanti alla parabola. **Vuoto** = l'ingombro del feed calcolato da FeedLab.

Se non scrivi nulla, FeedLab parte da valori medi tipici per la banda:

| Banda | Ø primo fuoco | Ø offset | f/D | Rete (passo / filo) | RMS |
|---|---|---|---|---|---|
| 23 cm | 300 cm | 150 cm | 0,40 | 12,7 / 1,0 mm | 3,0 mm |
| 13 cm | 240 cm | 120 cm | 0,40 | 6,35 / 0,8 mm | 2,0 mm |
| 9 cm | 240 cm | 120 cm | 0,40 | 6,35 / 0,8 mm | 1,5 mm |
| 6 cm e oltre | 180 cm | 120 cm | 0,40 | 3,2 / 0,5 mm | 1,0 mm |

I valori della parabola sono separati per banda: cambiando banda ritrovi la parabola che avevi scritto per quella banda.

### 5.6 Obiettivo, mezzi e illuminazione

| Campo | Scelte | Effetto |
|---|---|---|
| **Polarizzazione** | Lineare · Circolare | con la circolare FeedLab tiene conto delle due sonde e della cross-polarizzazione |
| **Obiettivo** | **Massimo guadagno (TX/terrestre)** · **Massimo G/T (RX, EME, sole)** · **Massime prestazioni RX (minimo rumore)** | il G/T bilancia guadagno e rumore; le prestazioni RX scelgono un'illuminazione più morbida e feed con lobi laterali e posteriori più bassi |
| **Mezzi di costruzione** | **Tornio / CNC** · **Solo lamiera e saldatura** | con solo lamiera FeedLab preferisce feed fatti di tubi e lamiere |
| **Stima con simulazione rapida** | sì / no | la classifica usa il mode matching (circa 20 s) dove possibile |
| **Illuminazione della parabola** | **Automatica (consigliata)** · **Taper al bordo scelto da me** | automatica: il feed è progettato per l'obiettivo; altrimenti scegli tu il taper |
| **Taper al bordo (dB)** | 6–25 dB | 10–12 dB massimo guadagno; 12–16 dB più G/T (EME, RX); sotto 10 dB più spillover |

### 5.7 Il riquadro «Parabola» e l'illuminazione

A destra FeedLab riassume la parabola: **f/D** (equivalente se offset), **angolo di apertura**, **diametro in λ** con l'**HPBW** stimato, **guadagno al 60 %**, **perdita di Ruze** e **perdita della rete** con la percentuale di potenza che passa.

Il riquadro **☀️ Illuminazione della parabola** mostra a sinistra l'illuminazione lungo il diametro (in dB, con le soglie −3 e −10 dB) e a destra la parabola illuminata in 3D (chiaro = più segnale, cerchi verde e rosso a −3 e −10 dB). Sotto: spillover, illuminazione, efficienza totale del modello cos^q e la f/D per cui il feed viene progettato.

![Illuminazione della parabola: taper al bordo, spillover ed efficienza]({IMG}/s06_illumination.jpg)

### 5.8 Trova il feed migliore

Premi **🔎 Trova il feed migliore**. La tabella ordina i feed adatti alla parabola con:

| Colonna | Significato |
|---|---|
| **η stimata %** | efficienza calcolata = illuminazione × spillover × fase × cross-pol × blocking (modello d'apertura o design guide). Sulle parabole reali aspettati 12–15 punti in meno |
| **f/D ottimo del feed** | per i feed lisci, la f/D per cui il feed rende di più |
| **Ingombro Ø mm** | diametro esterno del feed, che fa ombra sulla parabola |
| **Perché** | il motivo, con i dati pubblicati (per esempio «Super-VE4MA: 79 % calc., 65 % misurato») |

Scegli il feed in **Feed da progettare** e premi **➡️ Usa questo feed**: la barra laterale mostra subito il feed scelto e le altre schede lavorano su quello.

![Classifica dei feed per la parabola da 190 cm, f/D 0,35, a 23 cm: VE4MA, KB2SA, Chaparral]({IMG}/s07_ranking.jpg)

Su parabole profonde (f/D 0,33–0,45) vincono i feed con choke; da f/D 0,55 in su compare il W2IMU:

![Classifica per una parabola piena da 120 cm, f/D 0,6, a 2320 MHz: W2IMU dual-mode]({IMG}/s45_ranking_w2imu.jpg)

## 6. 📐 Progetto feed

![Progetto feed: quote del KB2SA a 1296 MHz e sezione assiale]({IMG}/s10_design.jpg)

### 6.1 Tipo di feed e quote

- **Tipo di feed**: puoi cambiare feed anche qui, senza passare dalla classifica.
- **Spessore parete (mm)**: 2,5 mm di default su tutte le bande (tubi e lamiere comuni). Cambia l'esterno, non l'interno.
- **Spessore piastra di fondo (mm)**: il backshort; «automatico» lo sceglie FeedLab.
- **Quote (modificabili)**: tutte le quote interne in mm, con il loro nome tecnico. Per i feed con choke: **diametro della tromba** (horn_diam), **larghezza**, **profondità** e **arretramento dell'anello** (ring_width, ring_depth, ring_setback), **spessore della parete dell'anello** (ring_wall), **lunghezza** (length). Per il W2IMU: **Ø ingresso A**, **Ø apertura B**, **semiangolo del cono**, **lunghezza di fase C**.
- **Applica modifiche** usa le quote scritte; **Ripristina progetto** torna al progetto calcolato.

### 6.2 Sezione e note

A destra la **sezione assiale** (con la parete indicata), la **sezione laterale** e la **vista dalla bocca**. Passando il mouse su una quota la parte si colora sul disegno; passando sul disegno compare il nome della quota. Sotto:

- per quale f/D è progettato il feed e il taper al bordo sulla tua parabola;
- **lunghezza totale** e **Ø ingombro**, in mm e in λ, e la **tolleranza consigliata** (±0,1 mm a 23 cm);
- le **note del progettista** (§2.9);
- **Dati della regola di progetto**: i valori di partenza della regola pubblicata.

Connettore, sonde e fori non si scelgono qui ma nella scheda Ingresso coassiale.

![Progetto feed del W2IMU a 2320 MHz: ingresso A, apertura B, cono e cilindro di fasatura]({IMG}/s46_design_w2imu.jpg)

## 7. 🎛️ Laboratorio

Il Laboratorio fa provare varianti del feed e mostra subito se il rapporto segnale/rumore migliora o peggiora. Usa il simulatore rapido (mode matching), che calcola i feed **lisci** come il **W2IMU**. Per VE4MA, Chaparral e KB2SA il Laboratorio lo dice e rimanda a 📐 Progetto feed e a openEMS, dove lo **sweep di un parametro** prova da solo più valori di arretramento, profondità e larghezza del choke e del Ø della tromba.

Gli esempi di questo capitolo sono un **W2IMU a 2320 MHz** su una parabola piena da 120 cm, f/D 0,6.

![Laboratorio: taper al bordo, scenario d'uso e quote del W2IMU]({IMG}/s47_lab.jpg)

### 7.1 Taper e scenario d'uso

- **Taper al bordo (dB)**: lo stesso della Procedura guidata, sincronizzato.
- **Scenario d'uso (parabola, ricevitore, cielo)**: **Obiettivo** (TX massimo guadagno, RX massimo G/T, EME guadagno + G/T), **Elevazione (°)** (la stessa elevazione di lavoro del 3D di openEMS), **NF LNA (dB)**, **Perdita linea (dB)** tra feed e LNA, **RMS superficie (mm)**, **Att. zenitale (dB)** dell'atmosfera.

### 7.2 Quote del feed e risultato

Ogni quota ha un cursore con il valore in mm, in λ e la variazione percentuale dal progetto. Il W2IMU ha **Ø apertura B**, **lunghezza di fase C**, **semiangolo flare** e **Ø ingresso A**; sotto FeedLab scrive la lunghezza del cono e la lunghezza totale.

**Risultato rispetto al progetto di partenza**:

| Valore | Esempio W2IMU 2320 MHz |
|---|---|
| **Δ S/N** | +0,00 dB (variante uguale al progetto) |
| **Efficienza** | 57,3 % (con blocking e supporti) |
| **Guadagno** | 26,88 dBi |
| **G/T** | 6,29 dB/K |
| **T antenna** | 33,4 K |
| **S11** | −29,8 dB |
| **Taper al bordo** | 12,4 dB |

Sotto: perdita ohmica del feed (0,005 dB in alluminio), scomposizione di **Tsys** (antenna, perdite, preamplificatore), effetto dei **supporti del feed** (impostati in Ingresso coassiale), scomposizione dell'efficienza e posizione del centro di fase. A destra il **lobo** della variante (pieno) sopra quello del progetto (tratteggio) e l'**efficienza vs f/D**.

![Risultato rispetto al progetto, lobo variante/progetto ed efficienza vs f/D]({IMG}/s48_lab_result.jpg)

### 7.3 Consigli

**💡 Consigli** commenta il risultato: taper nella zona buona, f/D ottimo del feed rispetto alla parabola, quanto G/T costa la linea feed→LNA, dove mettere il centro di fase. **✅ Applica queste quote al progetto** porta le quote del Laboratorio in 📐 Progetto feed, così disegno, STEP e openEMS le usano.

![Consigli del Laboratorio]({IMG}/s49_lab_advice.jpg)

### 7.4 Sensibilità

**Calcola sensibilità (≈ 7 punti per quota)** fa variare una quota alla volta e disegna come cambiano G/T e S11: si vede subito quali quote sono critiche e in che direzione conviene muoverle.

![Sensibilità: G/T e S11 al variare di ogni quota]({IMG}/s50_lab_sens.jpg)

### 7.5 Ottimizzazione automatica

Scegli le **Quote da ottimizzare**, le **Valutazioni massime** e l'**S11 massimo accettato**, poi **Ottimizza per** l'obiettivo dello scenario. FeedLab cerca le quote migliori con il simulatore rapido e mostra il risultato prima di applicarlo.

![Ottimizzazione automatica]({IMG}/s51_lab_opt.jpg)

### 7.6 Tolleranze di lavorazione e resa

Ogni quota lavorata varia dentro la sua tolleranza: FeedLab stima con un **Monte Carlo** come si distribuiscono efficienza, guadagno, G/T e S11 dei pezzi prodotti.

| Campo | Significato |
|---|---|
| **Tolleranza di lavorazione ± (mm)** | tolleranza generale (consigliata ±0,1 mm a 13 cm) |
| **Distribuzione delle quote** | uniforme nell'intervallo (prudente) o normale |
| **Perdita ammessa (dB)** | quanta perdita di G/T accetti |
| **S11 massimo (dB)** | limite per la resa |

**🎲 Analizza tolleranze** dà la **resa** (pezzi buoni), la perdita media di G/T, l'efficienza (5–95 %), l'S11 peggiore, l'istogramma e la tabella delle **quote critiche** con la tolleranza consigliata per ognuna. L'**ottimizzazione robusta** cerca le quote che danno il miglior risultato medio meno k·σ dentro le tolleranze, invece del picco nominale.

![Tolleranze di lavorazione e resa: a 13 cm con ±0,1 mm la resa è del 100 %]({IMG}/s52_lab_tol.jpg)

## 8. 📈 Simulazione & S11

Simulazione rapida del feed (mode matching), per i feed lisci. Per i feed con anelli o choke la scheda lo dice e mostra l'efficienza attesa dalle simulazioni W1GHZ/WD5AGO e i dati del progetto; i risultati veri vengono da openEMS (§12).

![Simulazione rapida: comandi e S11 del W2IMU a 2320 MHz]({IMG}/s54_sim.jpg)

### 8.1 Comandi

**Banda di analisi ± %**, **Punti in frequenza**, **Modi (precisione)**: più modi = più preciso e più lento.

### 8.2 S11 e modi

Il grafico mostra l'**S11** sulla banda con la frequenza di progetto. Sotto: S11 alla frequenza (nell'esempio −29,1 dB), il bilancio di potenza (deve essere 1,000) e il **contenuto modale all'apertura** (W2IMU: TM11 0,263 rispetto al TE11, fase −19°). L'S11 rapido non comprende la sonda: quello vero, visto dal connettore, lo dà openEMS.

### 8.3 Lobo ed efficienza

![Lobo del feed nei piani E e H, polare e cartesiano, con il bordo della parabola]({IMG}/s55_sim_pattern.jpg)

Il **lobo** nei piani E (φ = 0°) e H (φ = 90°), polare e cartesiano, con il bordo della parabola e l'angolo a −10 dB. Poi l'**efficienza della parabola vs f/D** scomposta (totale, spillover, illuminazione, fase, cross-pol) con la tua parabola segnata, e i valori:

| Valore | Esempio W2IMU 2320 MHz, 120 cm f/D 0,6 |
|---|---|
| **η sulla tua parabola** | 67,5 % |
| **Taper al bordo** | 12,4 dB |
| **f/D ottimo del feed** | 0,65 |
| **Centro di fase** | +6,46 mm (davanti all'apertura) |
| **HPBW della parabola** | 7,1° (E 7,16° / H 7,05°) |
| **Primo lobo laterale** | −20,3 dB |
| **Guadagno teorico** | 27,6 dBi (reale ≈ 26,7 dBi, 13 punti in meno) |

Il riquadro **G/T (prime focus, modello W1GHZ 2014)** calcola il G/T con NF del ricevitore e attenuazione zenitale.

![Efficienza vs f/D e valori del feed sulla parabola]({IMG}/s56_sim_eff.jpg)

## 9. 🌐 Lobo 3D e 🧊 Modello 3D

**🌐 Lobo 3D** mostra il lobo del feed in 3D (dopo la simulazione rapida), con la **Dinamica (dB)** regolabile.

![Lobo 3D del W2IMU a 2320 MHz]({IMG}/s57_lobe3d.jpg)

**🧊 Modello 3D** mostra il solido del feed nel materiale scelto, con la casella **Sezione a quarto (vedi l'interno)**. Il modello è lo stesso dello STEP e dell'STL, con i fori del connettore. In tutte le viste 3D: **rotella** scorre la pagina, **Ctrl + rotella** (⌘ + rotella su Mac) fa lo zoom, **trascina** ruota, **🏠** torna al pezzo intero.

![Modello 3D del KB2SA a 1296 MHz, sezione a quarto]({IMG}/s12_model3d.jpg)

![Modello 3D del W2IMU a 2320 MHz]({IMG}/s58_model3d_w2imu.jpg)

## 10. Ingresso coassiale

Il feed si alimenta con una **sonda coassiale**: un connettore **N o SMA** avvitato sulla parete della guida d'ingresso, con il pin (o un tondino saldato al pin) che entra nella guida. Il fondo della guida è chiuso da una piastra piana (backshort). FeedLab LSCX calcola dove fare i fori e li mette nel modello 3D, nello STEP/STL e nel disegno PDF. Per il connettore FeedLab si limita ai fori e al montaggio: non progetta piastrine o adattatori.

![Ingresso coassiale: connettore, sonde, flangia, posizione della sonda e fori]({IMG}/s13_coax.jpg)

### 10.1 Connettore, sonde, flangia

| Campo | Scelte |
|---|---|
| **Connettore** | **N** (consigliato a 23 e 13 cm, potenza) · **SMA** (piccolo, a 9 e 6 cm o per RX) |
| **Sonde** | **1 sonda** (polarizzazione lineare) · **2 sonde a 90°** (doppia lineare, o circolare con ibrido 90°) |
| **Flangia del connettore** | **25,4 mm** (Telegärtner J01021A0202 / J01021C0103, Amphenol 172117) · **17,5 mm** (Coax-Connectors 25-371-2-B3, G-Wave N-KFD0901) · **Altra: inserisco le quote del mio connettore** |

Le flange N a 4 fori non sono tutte uguali: le due proposte sono quelle commerciali più comuni, con le quote prese dai disegni dei costruttori. Prima di forare controlla il datasheet del connettore che compri.

### 10.2 Posizione della sonda

La tabella dà, per il feed scelto (esempio: KB2SA a 1296 MHz):

| Dato | Esempio |
|---|---|
| Ø interno guida d'ingresso | 200,1 mm |
| λ in aria / λg nella guida | 231,3 / 314,5 mm |
| Sonda 1: dal fondo interno (backshort) | 78,6 mm (λg/4) |
| Sonda 1: dalla base esterna del feed | 81,6 mm, 0° |
| Lunghezza della sonda (dalla parete interna) | 53,2 mm (≈ 0,23 λ, da rifinire) |
| Ø della sonda | 4,0 mm |
| Guida d'ingresso minima (fondo → tromba) | 235,9 mm |
| Spessore piastra di fondo | 3,0 mm |

Con due sonde la seconda è a 3λg/4 dal fondo, ruotata di 90°. Se la guida è abbastanza larga da far propagare anche il modo TM01, FeedLab lo dice in giallo: la sonda deve restare ben centrata.

### 10.3 Fori per il connettore

![Fori per il connettore N e passi di montaggio]({IMG}/s14_coax_holes.jpg)

**Fori di fissaggio sul feed**: **filettati nella parete** oppure **passanti con vite e dado** (i dadi stanno dentro la guida e a queste frequenze non disturbano). La tabella dà il **foro centrale** (passa il PTFE, Ø 7,0 mm per l'N), la **flangia** (25,4 × 25,4 mm), l'**interasse dei 4 fori** (18,25 mm), i **fori della flangia** (Ø 3,30 mm: passa la M3), il **preforo per filettare** (M3: Ø 2,50 mm), i **fori passanti** (Ø 3,4 mm), la **lunghezza delle viti** (M3 × 5), il **pin centrale** e la **frequenza massima** del connettore.

**Come si monta**, passo per passo:

1. Traccia sul tubo la quota della sonda (dalla base) e la generatrice del connettore; per due sonde la seconda è a 90° attorno al tubo.
2. Fora il centro al diametro del PTFE, poi appoggia il connettore e segna i 4 fori di fissaggio.
3. Fora e filetta i 4 fori (oppure passanti, con i dadi all'interno).
4. Salda al pin un tondino di ottone o rame del diametro indicato e taglialo un po' più lungo del valore calcolato: si accorcia a piccoli passi misurando S11.
5. Chiudi il fondo con la piastra (backshort): deve fare un buon contatto su tutto il giro.

Sotto ci sono i **connettori consigliati** con i link ai datasheet.

### 10.4 Il tuo connettore («Altra»)

Con **Altra: inserisco le quote del mio connettore** compaiono i campi del tuo connettore e un **disegno quotato** che spiega le lettere:

| Campo | Cos'è |
|---|---|
| **Carica il datasheet** | PDF o immagine del disegno meccanico: FeedLab legge il testo (anche con OCR, senza internet) e propone i valori, **da controllare** |
| **A · Lato flangia** | lato della flangia quadrata |
| **B · Interasse fori** | distanza tra i centri dei fori |
| **C · Ø fori della flangia** | per scegliere la vite |
| **D · Ø foro centrale (PTFE)** | il foro da fare sul tubo |
| **E · Ø pin** | per scegliere il tondino della sonda |
| **F · Vite** | M2, M2.5, M3, M4… |
| **Ø preforo per filettare** | proposto dalla vite, modificabile |

![Connettore «Altra»: campi A–F e disegno quotato del connettore N]({IMG}/s19_coax_custom.jpg)

### 10.5 Appoggio della flangia sul tubo

La flangia è piana, il tubo è tondo: agli angoli resta una luce (nell'esempio 0,79 mm su un tubo Ø 205 mm). Tre modi:

| Scelta | Cosa fa FeedLab |
|---|---|
| **a mano (lima o spessore)** | dice quanta luce resta; spiana una piccola sede, o metti sotto la flangia uno spessore sagomato o un po' di stagno, così il connettore non si storce stringendo le viti |
| **adattatore a sella** | disegna una piastrina piana sopra e curva sotto come il tubo, con i fori: STEP e STL da stampare o fresare |
| **zona spianata sul feed** | fa una piccola zona piana sul tubo (nel 3D e nel disegno) e avvisa se la parete diventa troppo sottile |

![Adattatore a sella: piastrina curva con i fori del connettore]({IMG}/s18_coax_saddle.jpg)

### 10.6 Il connettore montato (3D)

Il 3D mostra la guida d'ingresso sezionata, la piastra di fondo, la flangia, il corpo del connettore, il PTFE nel foro centrale, il pin, la sonda e le viti. **Vista esplosa** separa i pezzi. Si ruota col mouse.

![Il connettore N montato sul feed, vista esplosa]({IMG}/s16_coax_3d.jpg)

### 10.7 Supporti del feed e isolamento delle sonde

I supporti del feed fanno ombra sulla parabola e riflettono un po' di rumore del terreno; con due sonde, il carico (o la linea TX) dell'altra porta entra in ricezione attenuato dall'isolamento. FeedLab li mette nel G/T del Laboratorio, dell'analisi openEMS e del file di progetto.

| Campo | Esempio (190 cm a 23 cm) |
|---|---|
| **Supporti (n.)** | 4 |
| **Larghezza dei supporti (mm)** | 20 |
| **Materiale** | metallo o vetroresina |
| **Isolamento tra le sonde (dB)** | 25 (con 2 sonde) |
| → Ombra dei supporti sulla parabola | 2,68 % |
| → Guadagno perso per l'ombra | −0,24 dB |
| → Rumore del terreno riflesso dai supporti | +2,3 K |

Supporti in vetroresina fanno molta meno ombra e meno rumore (KB2SA: circa 3 K in meno su 1,9 m a 23 cm).

### 10.8 Cavo tra la sonda e il preamplificatore

La tabella mostra quanto rumore aggiunge e quanto G/T costa ogni perdita tra la sonda e l'LNA (0,05–0,5 dB). Nell'esempio **ogni 0,1 dB costa 0,29 dB di G/T**. Metti l'LNA direttamente sul connettore del feed, con il relè coassiale migliore che hai e niente adattatori o cavi in mezzo.

![Supporti del feed, isolamento delle sonde e cavo verso l'LNA]({IMG}/s17_coax_struts.jpg)

## 11. 📄 Disegno & STEP

![Disegno & STEP: materiale, titolo, tolleranza, nome file e pulsanti]({IMG}/s21_drawing.jpg)

| Campo / pulsante | Cosa fa |
|---|---|
| **Materiale** | testo del cartiglio (materiale e finitura interna) |
| **Titolo** | titolo del disegno |
| **Tolleranza generale di lavorazione ±** | consigliata per la frequenza (±0,1 mm a 23 cm) |
| **Nome file** | nome dei file generati |
| **📄 Genera PDF** | disegno quotato in A4 orizzontale: sezione assiale con le quote, tabella delle quote in mm e in λ, note del progetto e cartiglio; secondo foglio con i **fori del connettore** |
| **🧊 Genera STEP** | modello 3D per CAD/CAM, con i fori |
| **🖨️ Genera STL** | per la stampa 3D |
| **🧾 Parametri JSON** | tutte le quote in un file di testo |

![Il disegno PDF del KB2SA, primo foglio]({IMG}/s22_drawing_pdf1.jpg)

![Il disegno PDF, foglio dei fori del connettore]({IMG}/s22_drawing_pdf2.jpg)

## 12. 🖥️ Full-wave openEMS

FeedLab LSCX funziona anche senza openEMS: le altre schede usano il simulatore rapido. **openEMS** (FDTD, gratuito) serve per un'analisi di riferimento e per i feed con choke. Una simulazione richiede da minuti a molte ore: la avvii tu e gira in background, anche se chiudi FeedLab.

| Sottoscheda | Cosa fa |
|---|---|
| **① Installazione openEMS** | installazione guidata e controllo |
| **② Nuova analisi** | simulazione del feed: singola, convergenza della mesh, sweep di un parametro |
| **③ Simulazioni** | simulazioni in corso e terminate |
| **④ Risultati** | analisi dei risultati e G/T vs elevazione da un campo lontano CST |
| **⑤ Space mapping** | openEMS corregge il modello rapido (feed lisci) |
| **⑥ Simulazione feed + parabola** | script openEMS e macro CST di feed e parabola insieme, 3D all'elevazione di lavoro |

### 12.1 ① Installazione openEMS

![Installazione guidata di openEMS]({IMG}/s23_openems.jpg)

Su **Windows** la procedura guidata scarica l'ultima versione ufficiale da GitHub (circa 100 MB), la estrae in una cartella dell'utente (senza diritti di amministratore), imposta `OPENEMS_INSTALL_PATH`, installa i binding Python nel Python di FeedLab e lancia una simulazione di prova. Sorgente: **Scarica da GitHub**, **Zip già scaricato** oppure **Già installato in una cartella**. **🔎 Mostra l'ultima versione disponibile** e **⬇️ Installa openEMS** fanno il resto. Su **Linux/macOS** installa openEMS dal gestore di pacchetti o compilalo, poi indica la cartella.

### 12.2 ② Nuova analisi

![Nuova analisi: tipo, banda, mesh]({IMG}/s24_openems_new.jpg)

In testa il feed che verrà simulato (tipo, frequenza, Ø apertura, lunghezza).

| Campo | Significato |
|---|---|
| **Tipo di analisi** | **Singola simulazione** · **Convergenza della mesh** (stessa geometria a più densità) · **Sweep di un parametro** (una quota fatta variare: per i choke arretramento, profondità, larghezza, Ø tromba) |
| **Banda ± %** | 2–25 %, predefinita 10 % |
| **Frequenze del lobo** | 1, 3, 5 o 7 |
| **Fine simulazione (energia −dB)** | 30–60 dB: più alto = più preciso e più lungo |
| **Thread CPU (0 = tutti)** | quanti core usare |
| **Celle per λ** | densità della mesh nel feed, mai sotto 100 (predefinita 150) |
| **Sfera completa a f0** | direttività vera e potenza irradiata |
| **Salva il campo E (ParaView)** | per vedere il campo con ParaView |
| **Aria attorno al feed (λ)** | predefinita 0,5 λ |
| **Etichetta** | entra nel nome della simulazione |
| **Celle per λ in aria** | fuori dal feed la mesh si allarga gradualmente (predefinita 20) |
| **Gradazione mesh** | rapporto massimo tra celle vicine (1,2–1,5) |
| **Simmetria** | **modello intero**: la sonda coassiale non è simmetrica |
| **Feed + parabola nello stesso modello** | vedi §12.6 |

La riga **Ingresso coassiale** riassume il modello: connettore, Ø e lunghezza della sonda, distanza dal fondo, **porta concentrata da 50 Ω** tra parete e sonda. L'**S11 è quello visto dal connettore**.

![Stima di celle, RAM e durata, avvio o solo script]({IMG}/s25_openems_new2.jpg)

La tabella stima **celle (M)**, **RAM** e **durata** (nell'esempio KB2SA a 23 cm, 150 celle/λ: 64 M celle, 5,9 GB, circa 11 ore su un PC desktop tipico; la stima si calibra da sola sulle simulazioni già fatte). **▶️ Avvia in background** lancia la simulazione; **📦 Solo script (per un altro PC)** scarica lo script da far girare altrove.

### 12.3 ③ Simulazioni

Elenco delle simulazioni con stato (in coda, in corso, completata, errore, ferma), avanzamento e ultime righe del log. Per ognuna: **⏹️ Ferma**, **📂 Apri cartella**, **🗑️ Elimina**, **📊 Vedi i risultati**. **🔄 Aggiorna lo stato** rilegge tutto.

### 12.4 ④ Risultati

- **📥 Campo lontano CST dell'antenna intera: T antenna e G/T in funzione dell'elevazione.** Per chi simula parabola + feed in CST, come Bill KB2SA: esporta il campo lontano (Farfield > Export, ASCII, θ e φ a passi di 1°) e caricalo qui. Scegli **Frequenza (MHz)**, **NF LNA**, **Perdita linea** e **Cielo e terreno**: **ANTC (KB2SA)** (tabelle del codice ANTC) oppure **atmosfera FeedLab**. FeedLab fa il calcolo di ANTC e disegna **G/T e T antenna da 0° a 90°**. Va bene anche il campo lontano prodotto dagli script openEMS di FeedLab, che usa lo stesso formato.
- **…oppure carica un results.json** prodotto da un altro PC o da uno script.
- Per le simulazioni completate: efficienza sulla parabola, direttività, guadagno, G/T, centro di fase, HPBW, primo lobo laterale, **S11** (e **S21**, l'isolamento tra le sonde, con due sonde), lobi co- e cross-polari, efficienza vs f/D, report scaricabile.

![④ Risultati: carico del campo lontano dell'antenna intera]({IMG}/s26_results_antc.jpg)

![G/T e T antenna da 0° a 90° per la parabola KB2SA da 1,9 m (campo lontano openEMS): T antenna 54,2 / 20,5 / 10,5 K a 10° / 30° / 90°]({IMG}/s27_results_antc2.jpg)

### 12.5 ⑤ Space mapping

Il **modello rapido** esplora, **openEMS** verifica pochi candidati e le differenze **correggono** il modello rapido, che viene ottimizzato di nuovo, finché il risultato full-wave smette di migliorare. Ogni iterazione è una simulazione in background. Disponibile per i feed lisci (W2IMU).

### 12.6 ⑥ Simulazione feed + parabola

È il **metodo di Bill KB2SA**: feed e parabola nello stesso modello full-wave, perché l'interazione tra feed e parabola cambia guadagno, isolamento, rapporto assiale e diagramma. La temperatura d'antenna e il G/T in funzione dell'elevazione si calcolano col codice **ANTC** di Martin Macaš e Rastislav Galuščák (2009).

![⑥ Script per simulatori full-wave con feed + parabola]({IMG}/s29_feeddish.jpg)

| Campo | Significato |
|---|---|
| **Banda ± %**, **Celle per λ**, **Frequenze del lobo** | come in ② |
| **Feed + parabola nello stesso modello** | acceso: la parabola entra nel modello |
| **Posizione del feed: fuoco dall'apertura (mm)** | dove cade il fuoco rispetto all'apertura del feed (negativo = dentro il feed; KB2SA: −65 mm) |
| **Supporti** | presi da Ingresso coassiale (es. 4 × Ø 20 mm, metallo) |
| **Tutte e due le sonde (2 simulazioni)** | con 2 sonde, una simulazione per porta: S11, S21 e polarizzazione circolare |

La parabola è modellata **piena e in metallo perfetto**: la rete non è nel modello, il passaggio di potenza attraverso le maglie (Otoshi) lo aggiunge dopo l'analisi. Il feed resta a piena risoluzione; nell'aria e sulla parabola vale «Celle per λ in aria».

**🧊 Modello 3D: parabola + feed, all'elevazione di lavoro.** Il modello che va in simulazione: feed col fondo e le sonde, parabola, supporti e fuoco (punto rosso), sul palo all'elevazione scelta, col terreno e l'orizzonte. In giallo il fascio principale; attorno al bordo lo **spillover**, in rosso dove guarda il terreno caldo (290 K) e in azzurro dove guarda il cielo freddo. Il cursore **Elevazione °** cambia l'**elevazione di lavoro** di tutto il progetto (è la stessa del Laboratorio e dei Risultati e si salva nel progetto). Accanto: **T antenna**, **Tsys**, **G/T** e **Guadagno** del modello rapido e la curva del G/T con il punto all'elevazione scelta.

![Parabola da 190 cm e feed KB2SA a 30° di elevazione: T antenna 36,8 K, Tsys 63,5 K, G/T 6,82 dB/K]({IMG}/s30_feeddish_3d.jpg)

![Lo stesso 3D a 74° di elevazione, con un'altra parabola: il fascio si alza, la parabola si inclina e il punto sulla curva del G/T segue il cursore]({IMG}/s32_feeddish_elev.jpg)

Sotto il 3D FeedLab stima la simulazione (celle, RAM, durata: con la parabola sono molte ore e molti GB, si fa girare su un PC potente o di notte) e prepara:

- **⬇️ Script openEMS all'elevazione scelta (.zip)**: script Python con il modello, il calcolo del campo lontano dell'antenna intera, **T antenna e G/T a quell'elevazione col metodo ANTC** (campo lontano inclinato, cielo e terreno dalla tabella ANTC, NF 0,3 dB, perdita di linea 0,1 dB) e la **curva da 0° a 90°** (`gt_vs_elevation.csv`), più il campo lontano in formato CST da dare ad ANTC; opzioni `--elev N` e `--antc` per cambiare elevazione o rifare solo il calcolo.
- **⬇️ Macro CST all'elevazione scelta (.zip)**: macro VBA (.bas) che costruisce feed, sonde, supporti e parabola in CST Studio Suite (versioni vecchie e nuove), con le porte e i monitor del campo lontano, più lo script `antc_feedlab.py` per fare il calcolo ANTC sul campo lontano esportato da CST.

Ogni zip contiene le istruzioni (LEGGIMI).

![Stima della simulazione e i pulsanti degli script openEMS e CST]({IMG}/s31_feeddish_scripts.jpg)

**Esempio reale.** Feed KB2SA a due sonde N e parabola primo fuoco da 1,9 m, f/D 0,35, fuoco 65 mm dentro il feed, 4 supporti Ø 20 mm, simulati con openEMS a 100 celle/λ nel feed: guadagno 25,8 dBi, efficienza 57 %, S11 −14,5 dB, isolamento 17,8 dB, HPBW 8,7° (E) e 7,6° (H). Col campo lontano di questa simulazione il codice ANTC originale (Matlab) e FeedLab danno lo stesso G/T entro 0,02 dB: 10,2 dB/K allo zenit, 9,2 dB/K a 30°, 6,8 dB/K a 10°. I file sono nella cartella `examples/kb2sa_1900` del repository.

## 13. 📦 Output di progetto

![Output di progetto: documenti da generare]({IMG}/s33_output.jpg)

### 13.1 I documenti

Scegli quali documenti generare (**✅ Seleziona tutto** per il pacchetto completo), premi **⚙️ Genera** e scarica i file uno per uno o tutti insieme in uno ZIP.

| Documento | Contenuto |
|---|---|
| **📄 Report completo di progetto (PDF)** | copertina con i risultati, simulazioni, parabola, disegno, openEMS, tabella dei dati |
| **📈 Simulazioni veloci del feed (PDF)** | guadagno, G/T, efficienze, taper, S11, centro di fase, lobo E/H |
| **🖥️ Simulazioni openEMS del feed (PDF)** | i risultati delle simulazioni completate di questo feed |
| **📡 Parabola: dati ed efficienza (PDF)** | dati della parabola, illuminazione e scomposizione dell'efficienza |
| **🧪 Script per simulatori: openEMS + macro CST** | come in ⑥ (§12.6) |
| **📐 Disegno del feed (PDF)** | il disegno quotato con i fori del connettore |
| **🧊 Modello 3D del feed (STEP + STL)** | come in Disegno & STEP |
| **📋 Tabella di tutte le quote e i dati (PDF + CSV)** | tutto in tabella |
| **💾 File di progetto (.json)** | il progetto, da riaprire in FeedLab LSCX o da scambiare |

**Nome file** dà il nome a tutti i file. **💾 Salva anche nella cartella output** (attiva) li copia anche nella cartella mostrata sotto, con **📂 Apri la cartella**.

![Documenti generati, pronti da scaricare]({IMG}/s34_output_gen.jpg)

### 13.2 Quanto costa farlo? Stima del prezzo

FeedLab stima il prezzo **dalle quote del feed**: tubo commerciale tagliato e sfacciato al tornio, lamiera tagliata al laser (fondo, anelli, cono sviluppato), lamiera calandrata dove il tubo commerciale non basta, giunzioni (TIG per l'alluminio, brasatura per rame e ottone) e fori del connettore. La tabella dà il prezzo pezzo per pezzo in **Asia**, **Europa** e **USA**, per **1 feed** e **10 feed** (a pezzo), il **totale** e la riga **Fai da te** (tubo e lamiere già tagliati, calandri e rivetti o stagni tu).

È solo una **stima** (circa ±40 %), IVA e spedizione escluse: il prezzo vero lo dà l'officina quando carichi il pacchetto. Calandratura e saldatura dei cilindri larghi e del cono: pochi siti le prezzano subito, spesso serve una richiesta o un'officina vicina. Al posto della saldatura vanno bene rivetti o viti, purché il contatto elettrico sia continuo lungo tutta la giunzione.

![Stima del prezzo del KB2SA a 23 cm: tubo, fondo, choke, giunzioni, totale e fai da te]({IMG}/s35_price.jpg)

### 13.3 Pacchetto per il preventivo e officine online

**📦 Prepara il pacchetto (STEP + DXF + CSV)** crea lo STEP del feed, il **DXF delle lamiere** da tagliare al laser (fondo, fondi dei choke, cono sviluppato, con numero del pezzo e spessore) e la **distinta dei pezzi** in CSV. FeedLab non invia nessun file: sei tu a caricarlo sul sito di un'officina.

**🌍 Officine online** elenca i servizi che accettano questi file, divisi in **taglio laser e piegatura della lamiera**, **tornitura e fresatura CNC** e **stampa 3D**, per Asia, Europa (anche italiane) e USA, con il link.

![Officine online per lamiera, CNC e stampa 3D]({IMG}/s36_shops.jpg)

### 13.4 Aprire e confrontare progetti

- **📂 Apri un file di progetto**: carica un `.json` di FeedLab LSCX e premi **📂 Apri progetto**; tutte le schede tornano come quando l'hai salvato (parabola, feed, quote, connettore, supporti, elevazione, misure).
- **📁 Apri dai miei feed**: i progetti salvati nella cartella output, i più recenti in cima.
- **🌐 Progetti dal repository pubblico**: progetti pronti (file di progetto, disegno PDF, STEP) nella cartella `projects` del repository GitHub.
- **📊 Confronta progetti**: carica due o più file di progetto (anche con f/D, frequenze o parabole diverse) e confrontali; FeedLab usa i risultati salvati nei file, senza ricalcolare.

![Aprire un progetto, i miei feed, progetti pubblici e confronto]({IMG}/s37_projects.jpg)

## 14. 🧪 Misure vs simulazione

Carica le misure fatte sul feed e sulla stazione: FeedLab le sovrappone alla simulazione dello stesso feed sulla stessa parabola. Le misure si salvano nel file di progetto. Ogni sottoscheda ha **📘 Come fare la misura**.

### 14.1 ① S11 / ROS

Carica la misura di S11 (**Touchstone .s1p/.s2p** o **CSV** frequenza, dB): FeedLab la sovrappone alla simulazione e dice se l'accordo è buono, discreto o scarso. Accorcia la sonda a piccoli passi finché il minimo di S11 cade sulla frequenza di lavoro.

![① S11 / ROS]({IMG}/s38_measure.jpg)

### 14.2 ② Diagramma di radiazione

FeedLab dice la **distanza minima sorgente-feed** (2D²/λ e comunque più di 10 λ: a 23 cm circa 2,3 m). Incolla la tabella misurata (angolo; livello E; livello H, in dB) o carica un file .csv/.txt. Opzioni: **Livelli in potenza lineare** (mW, µW) e **Correggi lo zero del rotore** (centra i punti a −3 dB).

![② Diagramma di radiazione]({IMG}/s39_measure_pattern.jpg)

### 14.3 ③ Sole e cielo freddo

Si regola la stazione per il **massimo rapporto Sole/cielo freddo**, non per il massimo del Sole: il massimo del Sole è il massimo guadagno (TX), il massimo rapporto è il massimo G/T (RX). I due punti non coincidono (KB2SA).

**🎯 Regolare feed e choke col Sole e il cielo freddo**:

1. Monta il feed con le quote di FeedLab e la posizione del feed calcolata (con i feed a choke il fuoco cade spesso dentro il feed).
2. Scegli un cielo freddo lontano dalla Via Lattea, sopra 40° di elevazione, e il Sole sopra 40°.
3. Leggi il rumore sul cielo freddo, poi sul Sole: annota la differenza in dB.
4. Sposta il **feed** avanti e indietro a **passi di 10 mm** e ripeti: tieni la posizione con la differenza più alta.
5. Con un feed a choke, sposta l'**arretramento del choke a passi di 5 mm** e ripeti.
6. Rifai i punti 3–5 due o tre volte: le regolazioni si influenzano.

Il ricevitore: AGC, riduttore di rumore e noise blanker **spenti**, banda stretta, ricevitore **lineare** (abbassa il guadagno RF finché il Sole non lo satura). Il Sole varia di giorno in giorno: confronta le regolazioni a distanza di pochi minuti.

**Stazione al momento della misura**: elevazione del cielo freddo e del Sole, NF del preamplificatore, perdita tra feed e preamplificatore, temperatura del terreno, attenuazione zenitale, RMS della parabola. **Misure**: **Y terreno / cielo freddo** e **Y Sole / cielo freddo** in dB. **Flusso solare**: alla tua frequenza (SFU) oppure interpolato dai dati **RSTN 1415, 2695 e 4995 MHz**. Con il lobo simulato (openEMS) FeedLab confronta il rapporto misurato con quello atteso.

![③ Sole e cielo freddo: la guida alla taratura]({IMG}/s40_measure_sun.jpg)

![Stazione, misure Y e flusso solare]({IMG}/s41_measure_sun2.jpg)

### 14.4 ④ Lobo da CST / HFSS / GRASP

Carica il lobo del feed esportato da un altro simulatore (**CST .txt**, **HFSS .csv/.ffd**, **GRASP .cut**): FeedLab lo confronta con la propria simulazione e calcola l'efficienza sulla tua parabola con le stesse formule. **Feed polarizzato lungo y** scambia i piani E e H. Per il campo lontano dell'**antenna intera** (feed + parabola) usa invece ④ Risultati di openEMS (§12.4).

![④ Lobo da CST / HFSS / GRASP]({IMG}/s42_measure_cst.jpg)

## 15. ℹ️ Credits

La scheda riporta versione, autore e contatti, il riquadro **💙 Sostieni FeedLab LSCX** (livelli Alluminio 5 €, Ottone 10 €, Rame 20 €, Argento 50 €, Oro 100 €, Platino offerta libera, con **Dona con PayPal**), la **licenza** GNU GPL v3, i **contributori e beta tester** (tra cui **Bill KB2SA** per il modello feed + parabola, il G/T in funzione dell'elevazione, il codice ANTC e le tabelle) e le **fonti tecniche** per 23–6 cm: W1GHZ, VE4MA, WD5AGO, KB2SA, OK1DFC, OM6AA, KA1GT, Otoshi, Ruze, Kildal, Balanis, ANTC (Macaš, Galuščák).

![Credits: autore, donazioni, licenza]({IMG}/s43_credits.jpg)

![Fonti tecniche]({IMG}/s44_credits_sources.jpg)

## 16. Esempi completi

### 16.1 23 cm EME: parabola a rete da 190 cm con feed KB2SA

1. **Barra laterale**: Banda **1296 MHz (23 cm)**, materiale alluminio.
2. **🧭 Procedura guidata**: **Primo fuoco**, Diametro **190 cm**, Conosco **f/D**, f/D **0,35**, Superficie **A rete**, rete quadrata saldata **A 12,7 mm, d 1 mm**, RMS 3 mm; Polarizzazione **Circolare**, Obiettivo **Massimo G/T**, Mezzi **Solo lamiera e saldatura**, Illuminazione **Automatica**. Il riquadro Parabola dice angolo di apertura 142°, perdita della rete −0,12 dB.
3. **🔎 Trova il feed migliore** → VE4MA 66,5 %, KB2SA 65 %, Chaparral 64,8 %. Scegli **KB2SA** (ottimizzato per il G/T proprio su questa parabola) → **➡️ Usa questo feed**.
4. **📐 Progetto feed**: tromba Ø 200,1 mm, choke Ø 460 mm profondo 110 mm, arretramento 30 mm, lunghezza 472 mm, parete 2,5 mm.
5. **Ingresso coassiale**: **N**, **2 sonde a 90°** (circolare con ibrido), flangia **25,4 mm**; sonda 1 a 78,6 mm dal fondo, lunga 53,2 mm, Ø 4 mm; fori Ø 7 mm + 4 × M3. Supporti 4 × 20 mm; LNA sul connettore.
6. **📄 Disegno & STEP**: PDF, STEP, STL.
7. **🖥️ Full-wave openEMS → ⑥**: posizione del feed −65 mm (fuoco dentro il feed), tutte e due le sonde, elevazione di lavoro **30°**; scarica gli script openEMS o la macro CST. Dopo la simulazione: ④ Risultati → G/T vs elevazione.
8. **📦 Output di progetto**: genera i documenti, guarda la stima del prezzo (in Europa circa 200 € in officina, 85 € fai da te), prepara il pacchetto per l'officina.
9. Feed costruito: **🧪 Misure** → S11 (accorcia la sonda), poi **③ Sole e cielo freddo** (posizione del feed a passi di 10 mm, arretramento del choke a passi di 5 mm).

### 16.2 13 cm: parabola piena da 120 cm con W2IMU

1. Banda **2320 MHz (13 cm)**.
2. Primo fuoco, **120 cm**, f/D **0,6**, **Piena**, polarizzazione **Lineare**.
3. Classifica → **W2IMU dual-mode** (f/D ottimo 0,65).
4. **🎛️ Laboratorio**: G/T 6,29 dB/K, guadagno 26,9 dBi, S11 −29,8 dB; sensibilità e tolleranze (con ±0,1 mm resa 100 %); eventuale ottimizzazione e **✅ Applica**.
5. **📈 Simulazione & S11**: η 67,5 %, taper 12,4 dB, centro di fase 6,5 mm davanti all'apertura: metti lì il fuoco.
6. **Ingresso coassiale**: N o SMA, 1 sonda; poi Disegno, Output, openEMS per confermare l'S11 visto dal connettore.

### 16.3 6 cm: parabola offset

Banda **5760 MHz**, **Offset**, **Diametro + f/D (come nei datasheet)** con f/D offset 0,6 (o le misure del riflettore). FeedLab calcola l'f/D equivalente vista dal feed (circa 0,69, quindi un feed stretto) e la classifica propone i feed adatti. Connettore **SMA**.

### 16.4 Frequenza libera

Con **Altra frequenza…** e per esempio **8400 MHz** tutto funziona come sulle bande fisse: la parabola parte dai valori tipici dei 6 cm, il feed e il connettore si calcolano per quella frequenza.

## 17. Domande frequenti

**Il Laboratorio dice che non sa calcolare il mio feed.** VE4MA, Chaparral e KB2SA hanno i choke, che il simulatore rapido non modella. Cambia le quote in 📐 Progetto feed e verificale con openEMS (sweep di un parametro).

**Perché l'efficienza della classifica è più alta di quella che misuro?** È calcolata su una parabola ideale: sulle parabole reali aspettati 12–15 punti in meno. Le differenze tra feed restano valide.

**La simulazione feed + parabola stima molte ore.** È normale: la parabola è grande in λ. Abbassa le «Celle per λ in aria» (non quelle del feed), usa «Solo script» e falla girare su un PC più potente o di notte.

**La rete è nel modello openEMS?** No: la parabola è simulata piena; la perdita della rete (Otoshi) si aggiunge dopo nel G/T.

**Il connettore che ho comprato non è tra quelli proposti.** Scegli **Altra** e scrivi le quote A–F, oppure carica il datasheet e controlla i valori letti.

**Dove trovo i file generati?** Nella cartella output mostrata in 📦 Output di progetto (pulsante **📂 Apri la cartella**).

**Come segnalo un problema?** **🩺 Info diagnostica** → copia il testo → **🐞 Segnala un problema**.

FeedLab LSCX è software libero (GNU GPL v3): github.com/IZ0JNY/FeedLab-LSC.
