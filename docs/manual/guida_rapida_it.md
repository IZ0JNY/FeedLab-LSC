# FeedLab LSCX — Guida rapida

**Progettazione di feed per parabole a 23, 13, 9, 6 e 3 cm (1,2–10,5 GHz)**
Versione {VERSION} · Software progettato da Ivan De Cesaris, IZ0JNY

## 1. Cos'è FeedLab LSCX

FeedLab LSCX progetta il **feed (illuminatore) della tua parabola** per le bande EME e microonde basse: **23 cm (1296 MHz), 13 cm (2320 e 2304 MHz), 9 cm (3400 MHz) e 6 cm (5760 MHz)**, oppure una **frequenza libera da 1200 a 10500 MHz**, e **3 cm (10368 MHz)**, dove il programma lavora come FeedLab. Fino alla 0.3.1 si chiamava FeedLab LSC. Il nome **LSCX** viene dalle bande IEEE: **L** (1–2 GHz: 23 cm), **S** (2–4 GHz: 13 e 9 cm), **C** (4–8 GHz: 6 cm), **X** (8–12 GHz: 3 cm). Dalla parabola che hai in giardino arriva al feed finito: quote, disegno PDF, modello STEP e STL, fori del connettore, prezzo indicativo e officine online, e infine la verifica full-wave di **feed e parabola insieme** con openEMS (gratuito) o CST, con il **G/T in funzione dell'elevazione**.

In breve:

- **Parabola solo custom**: primo fuoco oppure offset, **piena o a rete** (rete quadrata, esagonale, stirata o lamiera forata), con misure in **cm**. Se non conosci un valore FeedLab usa un valore medio tipico.
- **Feed per 23–6 cm**: W2IMU dual-mode, VE4MA / Super-VE4MA, Chaparral e **KB2SA** (un choke profondo). FeedLab li ordina per efficienza sulla tua parabola.
- **3 cm = FeedLab**: a 10 GHz compaiono i feed di FeedLab (Pickett-Potter, Skobelev, Axial Corrugated, Dual-Flare…) e l'uscita si sceglie tra **WR-90 o WR-75** (niente SMA: il programma è FeedLab 1.1.0); ci sono piastrina λ/4, montaggio, file CNC, stima CNC e officine CNC.
- **Uscita coassiale a 23–6 cm, connettore N o SMA**: FeedLab calcola dove mettere la sonda e prepara i fori del connettore sul tubo, nel 3D, nello STEP/STL e nel disegno.
- **Feed e parabola nello stesso modello** (metodo di Bill KB2SA) con **temperatura d'antenna e G/T da 0° a 90° di elevazione** col codice ANTC (Macaš, Galuščák).
- **Quanto costa farlo**: stima del prezzo (Asia, Europa, USA, fai da te) e pacchetto STEP + DXF + distinta da caricare sul sito di un'officina.

> **Regola pratica.** Il simulatore rapido serve a **scegliere e mettere a punto** in pochi secondi, openEMS o CST a **confermare** con feed e parabola insieme, la misura col Sole e il cielo freddo a **verificare** il feed costruito.

Il manuale completo, con ogni scheda e ogni campo spiegati, è nel pulsante **📖 Manuale** della barra laterale.

## 2. Installazione

Scarica l'ultima versione dalla pagina **Releases** del repository GitHub **IZ0JNY/FeedLab-LSC**:

| Sistema | File | Come si avvia |
|---|---|---|
| Windows | `FeedLab-LSCX-Setup-{VERSION}.exe` | installer, senza diritti di amministratore; voce **FeedLab LSCX** nel menu Start |
| Windows | `FeedLab-LSCX-{VERSION}-portable.zip` | estrai la cartella e doppio clic su `FeedLab.bat` |
| Linux | `FeedLab-LSCX-{VERSION}-x86_64.AppImage` | `chmod +x` sul file, poi doppio clic |

Se Windows mostra «Windows ha protetto il PC», premi **Ulteriori informazioni → Esegui comunque**. A ogni avvio FeedLab LSCX controlla se esiste una versione nuova; il pulsante **🔄 Controlla aggiornamenti** lo fa quando vuoi.

openEMS non serve per iniziare: si installa dopo, dalla scheda **🖥️ Full-wave openEMS**, solo se vuoi la verifica full-wave.

## 3. Un esempio completo: 23 cm, parabola a rete da 190 cm

Seguiamo un progetto vero: parabola **primo fuoco da 190 cm, f/D 0,35, a rete**, per **EME a 1296 MHz in polarizzazione circolare**. È la stazione descritta da Bill KB2SA.

### 3.1 Banda e materiale

Nella **barra laterale** scegli la **Banda** (1296 MHz) o **Altra frequenza…** per scrivere i MHz che vuoi (1200–9500). Il **materiale** parte da alluminio 6082/6061: va benissimo per un feed in lamiera e tubo. Sotto compaiono λ, i dati della parabola e del feed scelti.

![Barra laterale: banda, λ, parabola e feed scelti, materiale e pulsanti di servizio]({IMG}/s08_sidebar.jpg)

### 3.2 La parabola (🧭 Procedura guidata)

Nella prima scheda scrivi la parabola: **tipo** (primo fuoco o offset), **diametro in cm**, cosa conosci (**f/D**, focale, profondità al centro o punti misurati), **superficie** piena o a rete, **precisione RMS** e l'eventuale **ostacolo centrale**. Poi polarizzazione (circolare per i 23 cm EME), obiettivo (**Massimo G/T** per ricevere l'eco) e mezzi di costruzione (**Solo lamiera e saldatura** se non hai un tornio).

![Procedura guidata: parabola da 190 cm, f/D 0,35, a rete, polarizzazione circolare, obiettivo G/T]({IMG}/s04_wizard.jpg)

Con la parabola **a rete** scegli il tipo di rete e scrivi **A** (passo della maglia) e **d** (diametro del filo). Il piccolo disegno mostra quali misure prendere. FeedLab calcola quanta potenza passa attraverso le maglie (formula di Otoshi) e la toglie dal guadagno e dal G/T.

![Rete quadrata saldata: passo A e filo d, con la perdita della rete calcolata nel riquadro Parabola]({IMG}/s05_mesh.jpg)

### 3.3 Il feed migliore

Premi **🔎 Trova il feed migliore**. La tabella ordina i feed adatti con l'**efficienza stimata**, l'**ingombro** (diametro, che fa ombra sulla parabola) e il perché. Su f/D 0,35 vincono i feed con choke. Scegli il feed in **Feed da progettare** e premi **➡️ Usa questo feed**. Qui scegliamo **KB2SA, un choke profondo**.

![Classifica dei feed per la parabola da 190 cm f/D 0,35]({IMG}/s07_ranking.jpg)

### 3.4 Le quote (📐 Progetto feed)

La scheda mostra tutte le quote in mm, modificabili, con la **sezione assiale**, la vista laterale e la vista dalla bocca. Passando il mouse su una quota la parte si colora sul disegno. **Spessore parete** (2,5 mm di default) e **piastra di fondo** si cambiano qui. Sotto ci sono la lunghezza totale, l'ingombro, la tolleranza consigliata e le note del progettista: per il KB2SA l'arretramento del choke si regola col Sole a passi di 5 mm.

![Progetto feed: quote del KB2SA a 1296 MHz e sezione assiale]({IMG}/s10_design.jpg)

### 3.5 Il connettore (Ingresso coassiale)

Il feed esce **sempre su connettore N o SMA**: una sonda (il pin del connettore con un tondino saldato) entra nella guida a **λg/4 dal fondo**. Scegli **connettore**, **1 sonda** (lineare) o **2 sonde a 90°** (doppia lineare, o circolare con ibrido 90°) e la **flangia** del connettore: due flange N commerciali con i codici veri, oppure **Altra** per scrivere le quote del tuo connettore (o caricare il datasheet in PDF o immagine). FeedLab dà la posizione e la lunghezza della sonda, i diametri dei fori, le viti e i passi di montaggio.

![Ingresso coassiale: connettore N, posizione della sonda e fori del connettore]({IMG}/s13_coax.jpg)

Il **3D del connettore montato** (anche esploso) mostra tubo sezionato, flangia, PTFE, pin, sonda e viti. Più sotto: **supporti del feed** e **isolamento tra le sonde**, e quanto G/T costa ogni 0,1 dB di cavo tra sonda e preamplificatore.

![Il connettore N montato sul feed, vista esplosa]({IMG}/s16_coax_3d.jpg)

### 3.6 Disegno e file (📄 Disegno & STEP)

Qui si scaricano il **disegno PDF quotato** (con il foglio dei fori del connettore), lo **STEP** per il CAD, l'**STL** per la stampa 3D e i parametri JSON.

![Disegno PDF del KB2SA generato da FeedLab LSCX]({IMG}/s22_drawing_pdf1.jpg)

### 3.7 Feed + parabola con openEMS o CST (🖥️ Full-wave openEMS → ⑥)

Nella sottoscheda **⑥ Simulazione feed + parabola** FeedLab prepara gli **script openEMS** e la **macro CST** con feed, sonde, supporti e parabola nello stesso modello. Il **3D all'elevazione di lavoro** mostra la parabola sul palo, il fascio e lo spillover (rosso verso il terreno caldo, azzurro verso il cielo). Muovi il cursore **Elevazione** e leggi subito T antenna, Tsys, G/T e la curva del G/T: gli script vengono generati per quell'elevazione.

![Modello 3D feed + parabola all'elevazione di lavoro, con T antenna, Tsys, G/T e guadagno]({IMG}/s30_feeddish_3d.jpg)

Finita la simulazione (openEMS sul tuo PC o CST), in **④ Risultati** carichi il **campo lontano CST** dell'antenna intera: FeedLab calcola **T antenna e G/T da 0° a 90°** col metodo ANTC. Nell'esempio KB2SA: G/T 10,2 dB/K allo zenit, 9,2 dB/K a 30°.

![④ Risultati: G/T e temperatura d'antenna in funzione dell'elevazione dal campo lontano dell'antenna intera]({IMG}/s27_results_antc2.jpg)

### 3.8 Quanto costa (📦 Output di progetto)

**⚙️ Genera** prepara i documenti scelti (report, simulazioni, disegno, STEP+STL, tabella dei dati, file di progetto `.json` da riaprire o scambiare). **💶 Quanto costa farlo?** stima il prezzo pezzo per pezzo in Asia, Europa e USA, per 1 o 10 feed, più la riga **fai da te**. **📦 Prepara il pacchetto** crea STEP + DXF delle lamiere + distinta da caricare sul sito di un'officina (elenco in **🌍 Officine online**). È una stima, ±40 %: il prezzo vero lo dà l'officina.

![Stima del prezzo del feed KB2SA a 23 cm]({IMG}/s35_price.jpg)

### 3.9 Messa a punto col Sole (🧪 Misure vs simulazione)

A feed montato carichi **S11** (Touchstone o CSV), il **diagramma di radiazione** misurato o il lobo da CST/HFSS/GRASP. La sottoscheda **③ Sole e cielo freddo** guida la taratura: posizione del feed a passi di 10 mm e arretramento del choke a passi di 5 mm, cercando il massimo rapporto Sole/cielo freddo.

![Sole e cielo freddo: come regolare feed e choke]({IMG}/s40_measure_sun.jpg)

## 4. Laboratorio e simulazione rapida (W2IMU a 13 cm)

Il **🎛️ Laboratorio** e la **📈 Simulazione & S11** usano il simulatore rapido (mode matching), che calcola i feed lisci come il **W2IMU**. Per i feed con choke (VE4MA, Chaparral, KB2SA) le quote si cambiano in Progetto feed e si verificano con openEMS («sweep di un parametro»).

Esempio: **2320 MHz, parabola piena da 120 cm, f/D 0,6, polarizzazione lineare**, feed **W2IMU dual-mode**. Nel Laboratorio muovi le quote (Ø apertura B, lunghezza di fase C, semiangolo del cono, Ø ingresso A) e vedi subito Δ S/N, efficienza, guadagno, G/T, T antenna, S11 e taper al bordo rispetto al progetto di partenza, con il lobo sovrapposto. Più sotto: consigli, sensibilità, ottimizzazione automatica e tolleranze di lavorazione.

![Laboratorio: quote del W2IMU a 2320 MHz e risultato rispetto al progetto]({IMG}/s47_lab.jpg)

## 5. Le schede in un colpo d'occhio

| Scheda | Cosa ci fai |
|---|---|
| 🧭 Procedura guidata | parabola (primo fuoco o offset, piena o a rete), obiettivo, illuminazione, classifica dei feed |
| 📐 Progetto feed | tutte le quote, parete, piastra di fondo, sezione assiale |
| 🎛️ Laboratorio | varianti, Δ S/N, G/T, sensibilità, ottimizzazione, tolleranze (feed lisci) |
| 📈 Simulazione & S11 | S11, modi, lobo E/H, efficienza vs f/D, HPBW, G/T (feed lisci) |
| 🌐 Lobo 3D · 🧊 Modello 3D | lobo del feed in 3D, solido del feed con sezione a quarto |
| Ingresso coassiale | connettore N/SMA, sonde, fori, appoggio della flangia, supporti, cavo verso l'LNA |
| 📄 Disegno & STEP | PDF quotato, STEP, STL, parametri |
| 🖥️ Full-wave openEMS | installazione, analisi, risultati, space mapping, **feed + parabola** con G/T vs elevazione |
| 📦 Output di progetto | documenti, prezzo, officine, file di progetto, confronto progetti |
| 🧪 Misure vs simulazione | S11, diagramma, Sole e cielo freddo, lobo da CST/HFSS/GRASP |
| ℹ️ Credits | autore, licenza, contributori (tra cui Bill KB2SA), fonti tecniche |

FeedLab LSCX è software libero (GNU GPL v3). Segnalazioni e idee: pulsante **🐞 Segnala un problema** nella barra laterale, oppure github.com/IZ0JNY/FeedLab-LSC.
