# FeedLab LSC — feed per parabole a 23, 13, 9 e 6 cm

*(repository: [IZ0JNY/FeedLab-LSC](https://github.com/IZ0JNY/FeedLab-LSC))*

Software per **progettare e simulare illuminatori (feed) per parabole EME sulle bande L, S e C: 23, 13, 9 e 6 cm
(1,2–9,5 GHz)**. È la versione di [FeedLab](https://github.com/IZ0JNY/FeedLab) (10–134 GHz) per le bande basse: progetto
separato, con versioni, release, installer e cartella di installazione propri, così i due programmi convivono sullo
stesso PC. Piano di lavoro, bande, feed e fasi in [`PIANO_LSC.md`](PIANO_LSC.md).

Differenze da FeedLab:
- **bande** 1296 MHz (23 cm), 2320 e 2304 MHz (13 cm), 3400 MHz (9 cm), 5760 MHz (6 cm) e frequenza libera da 1200 a 9500 MHz (anche non canonica, es. 8400 MHz);
- **feed**: W2IMU dual-mode, VE4MA / Super-VE4MA, Chaparral e i feed a septum OK1DFC, W1GHZ e OM6AA (due connettori, RHCP e LHCP);
- **parabola** solo custom: primo fuoco o offset, piena o a rete (maglia e Ø del filo, con perdita e fuga calcolate),
  precisione della superficie e ostacolo centrale; se non li inserisci partono valori tipici della banda;
- **ingresso coassiale** N o SMA al posto di flange WR e piastrina λ/4: una sonda (lineare) o due a 90° (circolare con
  ibrido), posizione a λg/4 e 3λg/4 dal fondo (backshort), lunghezza di partenza ≈ 0,23 λ, fori del connettore
  (centrale e 4 di fissaggio) nel modello 3D, nello STEP/STL e nel disegno PDF, connettori commerciali consigliati;
- parete da **lamiera** o tubo commerciale (1–3 mm) e niente opzioni di lavorazione CNC dell'esterno.

Le basi di conoscenza sono:
- il *W1GHZ Online Microwave Antenna Book* e gli articoli di Paul W1GHZ;
- le design guide e le simulazioni openEMS/GRASP di Gerald OE2IGL;
- la teoria classica: Kildal, Milligan, Baars, Silver, Balanis.

> Stato: **v0.2.1** (beta), software libero con licenza **GPLv3**. Una release si pubblica alzando la versione in `pyproject.toml` sul main.

## Cosa fa oggi
| Modulo | Funzioni |
|---|---|
| `waveguide` | Cutoff dei modi circolari (TE11, TM01, TM11, TE21, TE12…), λg, guide WR-90…WR-5, bande radioamatoriali |
| `reflector` | Geometria prime-focus e offset (angoli ai bordi, f/D equivalente, puntamento del feed offset); fit di parabola offset da misure; Ruze, blocking (Baars), defocus (Milligan), beam factor/HPBW |
| `patterns` | Pattern BOR1 (E/H complessi). Modelli analitici: gaussiano, cos^q. **Integrazione d'apertura** con miscela di modi (TE11 + TM11 = dual-mode, HE11 = corrugato) e fase quadratica del flare; apertura rettangolare (horn piramidale). Lettura e scrittura dei file `.dat` W1GHZ FEEDPATT/PHASEPAT |
| `efficiency` | Efficienza d'apertura (Kildal/W1GHZ) con decomposizione in spillover, illuminazione, fase, cross-pol e blocking; curva η vs f/D; **centro di fase** (metodo PHASEPAT e formula di W1GHZ); curva di defocus; riproduzione esatta dell'algoritmo FEEDPATT per confronti |
| `horns` | Calcolatori: W2IMU dual-mode e W2IMU Dual-Mode Feedhorn, parametric calculation OE2IGL, Large W2IMU a 30° (47/78/122/241 GHz), Skobelev optimum dual-mode (tabella HFSS di W1GHZ), Pickett-Potter, **IZ0JNY Dual-Flare** (nuovo, per EME; studio in `docs/IZ0JNY_DualFlare.md`), Axial Corrugated Feedhorn CT1DMK , parametric calculation OE2IGL (foglio v1.4), VE4MA, Super-VE4MA, Chaparral, horn rettangolare G3RPE, centro di fase del piramidale (Fresnel), horn conico ottimo, horn diagonale |
| `cassegrain` | Progetto del subriflettore iperbolico (procedura W1GHZ verificata sul suo foglio di calcolo), sub ottimo di Kildal, profilo e G-code per tornio |
| `noise` | T_sky (con correzione di Planck), T_rx, T_spillover, T_antenna integrata sul pattern, G/T, sun noise atteso |


## 💙 Sostieni FeedLab LSC

FeedLab LSC è il frutto di centinaia di ore di progettazione e sviluppo. Se lo usi e lo apprezzi, considera una piccola donazione per il suo continuo sviluppo. FeedLab LSC te ne sarà grato! Nella finestra **ℹ️ Credits** del programma scegli il livello, ognuno con un piccolo feed colorato nel suo metallo (Alluminio 5 €, Ottone 10 €, Rame 20 €, Argento 50 €, Oro 100 €, Platino offerta libera), e premi **Dona con PayPal**; gli stessi livelli sono anche in fondo alla [pagina di download](https://github.com/IZ0JNY/FeedLab-LSC/releases/latest).

*FeedLab LSC is the result of hundreds of hours of design and development. If you use it and find it useful, please consider a small donation towards its continued development. FeedLab LSC will be grateful! In the program's **ℹ️ Credits** window choose the level, each with a little feed coloured in its metal (Aluminium €5, Brass €10, Copper €20, Silver €50, Gold €100, Platinum any amount), and press **Donate with PayPal**; the same levels are also at the bottom of the [download page](https://github.com/IZ0JNY/FeedLab-LSC/releases/latest).*

## FeedLab LSC per Windows

Scarica **`FeedLab-LSC-Setup-<versione>.exe`** dalla pagina [Releases](https://github.com/IZ0JNY/FeedLab-LSC/releases) e avvialo: si installa per l'utente corrente in `%LOCALAPPDATA%\Programs\FeedLab-LSC` (accanto a FeedLab, senza toccarlo), senza diritti di amministratore, con icona nel menu Start (e sul desktop, se vuoi). C'è anche lo zip *portable*: estrai e avvia `FeedLab.bat`.

- **Bilingue**: italiano e inglese, sia nell'installer sia nell'app (selettore nella barra laterale; la lingua scelta nell'installazione è quella iniziale). Disegni PDF e report seguono la lingua scelta.
- Tutte le schede di FeedLab in una **finestra propria** (Microsoft Edge WebView2); funziona senza internet. Se WebView2 manca, si apre nel browser.
- **openEMS è facoltativo.** Il simulatore rapido interno risponde in secondi; openEMS serve solo per l'analisi full-wave di riferimento, che richiede da minuti a ore. Si installa dall'interno del programma, nella scheda **🖥️ Full-wave openEMS → ① Installazione**, con la procedura guidata: scarica l'ultima versione ufficiale per Windows, la estrae in `%LOCALAPPDATA%\Programs\openEMS`, imposta `OPENEMS_INSTALL_PATH`, installa i binding Python nel Python di FeedLab e fa una simulazione di prova. L'installer di FeedLab non scarica nulla.
- **② Nuova analisi**: singola simulazione, **convergenza della mesh** (più risoluzioni) o **sweep di una quota**, con stima di celle, RAM e durata. Gli script openEMS sono generati in automatico dal feed corrente; puoi anche solo scaricarli per un altro PC.
- **Feed + parabola nello stesso modello** (opzione di ② Nuova analisi, metodo di Bill KB2SA): la parabola a fuoco primario e i supporti entrano nella simulazione insieme al feed, così si vede l'interazione tra feed e parabola su guadagno, isolamento S12 tra le due sonde, rapporto assiale e lobo. Con due sonde si fanno due simulazioni (sonda 1 e sonda 2) e FeedLab le combina come un ibrido a 90°. Nei risultati c'è anche il **G/T in funzione dell'elevazione** dal lobo intero, col metodo ANTC (Martin Macaš e Rastislav Galuščák, 2009) che Bill usa con CST. È molto più lunga del solo feed: su 23 cm una parabola da 1 m richiede alcune ore. Gli stessi modelli si scaricano anche come script openEMS o macro CST (scheda dei file per la produzione).
- **③ Simulazioni**: girano in background una dopo l'altra, con avanzamento (energia residua, tempo stimato), e continuano anche se chiudi FeedLab. Si trovano in `Documenti\FeedLab-LSC\openEMS`.
- **④ Risultati (deep analysis)**: S11, VSWR, banda a −15/−20 dB, impedenza; lobi co/cross-polari (Ludwig-3) a più frequenze; direttività dalla sfera completa e verifica dell'ipotesi BOR1; potenza irradiata/accettata come controllo di convergenza; **centro di fase** (metodo PHASEPAT e formula W1GHZ) e sua deriva in banda; **efficienza vs f/D** scomposta; guadagno, T antenna e **G/T** sulla tua parabola; confronto con il modello rapido; confronto fra simulazioni; report HTML, CSV e file `.dat` W1GHZ. Il lobo full-wave si può usare anche nelle altre schede.

- **Firma digitale**: l'installer è predisposto per la firma gratuita di SignPath Foundation (policy e attivazione in [`docs/CODE_SIGNING.md`](docs/CODE_SIGNING.md)); finché non è attiva, SmartScreen può chiedere *Ulteriori informazioni → Esegui comunque*.

Compilazione: GitHub Actions (`.github/workflows/windows.yml`) esegue i test su Windows e crea installer e zip; in locale `windows\build.ps1` (Python embedded + pacchetti + Inno Setup).

## FeedLab LSC per Linux

Nella stessa pagina [Releases](https://github.com/IZ0JNY/FeedLab-LSC/releases) c'è il file per Linux (x86_64) (dalla 0.4.30 solo AppImage, niente più .deb):

- **`FeedLab-LSC-<versione>-x86_64.AppImage`**, per qualsiasi distribuzione e senza installazione: un solo file; rendilo eseguibile (`chmod +x FeedLab-LSC-*.AppImage`, oppure Proprietà → «Consenti l'esecuzione») e avvialo con un doppio clic. Se il sistema non ha FUSE (`libfuse2`), avvialo con `--appimage-extract-and-run`.

L'app si apre in una finestra propria (GTK/WebKit, pacchetti `gir1.2-webkit2-4.1` e `gir1.2-gtk-3.0`); se mancano, si apre nel browser (`feedlab-lsc --browser` per sceglierlo). openEMS su Linux si installa dal gestore di pacchetti o si compila, poi si indica la cartella nella scheda **🖥️ Full-wave openEMS → ① Installazione**.

Compilazione: lo stesso workflow GitHub Actions compila anche per Linux (`linux/build.sh`: Python autonomo + pacchetti + app, poi AppImage) e mette i file nella stessa release di Windows.

## Interfaccia grafica

```bash
pip install -e .
feedlab-gui          # oppure: streamlit run feedlab_main.py
```
Si apre nel browser (Windows, Linux, macOS). Schede:

| Scheda | Cosa fa |
|---|---|
| 🧭 Procedura guidata | Descrivi la parabola: **primo fuoco o offset** (da f/D, focale, profondità, misure o angolo di illuminazione), **piena o a rete** (maglia e Ø del filo), precisione della superficie, ostacolo centrale; valori tipici della banda se non li inserisci. Indica polarizzazione, obiettivo (guadagno o G/T) e mezzi di costruzione: FeedLab LSC confronta i feed adatti e li ordina per efficienza stimata |
| 📐 Progetto feed | Quote del feed modificabili, sezione assiale, regola di progetto usata |
| 🎛️ Laboratorio | **Cursori sulle quote** con ricalcolo immediato e confronto col progetto di partenza: Δ S/N, efficienza, guadagno, G/T, T antenna, S11, taper, perdite ohmiche del materiale. Obiettivo **TX / RX / EME**, consigli ragionati, **analisi di sensibilità** per ogni quota, **ottimizzazione automatica**. **Tolleranze di lavorazione**: Monte Carlo della resa, quote critiche con la tolleranza che serve a ciascuna (anche nel PDF), **ottimizzazione robusta** |
| 📈 Simulazione & S11 | S11 in banda e contenuto modale (mode matching), lobo polare e cartesiano con fase, efficienza vs f/D scomposta, centro di fase, G/T |
| 🌐 Lobo 3D | Diagramma di irradiazione 3D del feed |
| 🧊 Modello 3D | Modello del feed con sezione |
| 📄 Disegno & STEP | Disegno meccanico **PDF** (sezione quotata, tabella, cartiglio, tolleranze, foglio della foratura del connettore), **.stp** e **.stl** |
| 🔌 Ingresso coassiale | Connettore **N o SMA**, una sonda o due a 90°: posizione dal fondo (λg/4, 3λg/4), lunghezza e Ø della sonda, guida d'ingresso minima, **fori del connettore** (centrale per il PTFE e 4 di fissaggio, filettati o passanti), come si monta, connettori commerciali consigliati con i datasheet. I fori vanno nel modello 3D, nello STEP/STL e in un foglio del PDF |
| 🖥️ Full-wave openEMS | **Opzionale**: installazione guidata di openEMS, simulazioni FDTD in background (singola, convergenza, sweep) e **deep analysis** dei risultati. **⑤ Space mapping**: openEMS verifica pochi candidati e corregge il modello rapido, fino alla convergenza |
| 🧪 Misure vs simulazione | Le misure fatte sul feed e in stazione sovrapposte alla simulazione: **S11** da file Touchstone (.s1p/.s2p) o CSV, con scarto e spostamento della risonanza; **diagramma di radiazione** misurato nei piani E e H (larghezza a −10 dB, asimmetria, livello al bordo, spillover × illuminazione); **Sun noise e Y cielo freddo / terreno** confrontati con η e T antenna attese. Guida pratica a ogni misura; i dati si salvano nel file di progetto |

Nella barra laterale si scelgono la banda (23, 13, 9, 6 cm o frequenza libera 1200–9500 MHz), il **materiale del feed** (rame, rame argentato, dorato, ottone, alluminio, stampa 3D metallizzata…), con calcolo delle perdite e del rumore.

### Simulatori e loro limiti
- **Rapido (mode matching interno, secondi).**
  - Feed a guida circolare con gradini e coni: open, W2IMU, Skobelev/Pickett-Potter, conico. Il bilancio energetico è verificato a 1.000.
  - L'apertura è modellata come flangia: S11 è una stima, ottimistica per aperture sotto 1λ.
  - Feed con choke o anelli coassiali (VE4MA, Chaparral): non simulati qui, si stimano dalle design guide.
- **Full-wave openEMS** (gratuito, https://openems.de): S11 e lobo di riferimento, per tutti i feed a simmetria di rotazione.
  - Lo script è generato sul modello del tutorial ufficiale "Conical Horn" (porta TE11 in guida circolare + nf2ff).
  - Va eseguito sul PC dove openEMS è installato (nella versione per Windows l'installazione è guidata).

## Distribuzione
FeedLab si distribuisce solo come **programma per Windows** (vedi sopra): non è pensato per essere pubblicato come app web e
non si avvia su Streamlit Community Cloud. Per usarlo da sorgente sul proprio PC: `streamlit run feedlab_main.py`.

## Validazione (`pytest`)
- Feed cos^n: η massima uguale all'integrazione analitica indipendente (scarto entro 0.3%).
- W2IMU 1.63λ e 1.79λ: flare 27.4° e 24.9°, C 2.8λ e 3.52λ (W1GHZ, libro §6.5).
- Cassegrain: M, e, distanze e d_sub/D di Kildal identici al foglio `Cassegrain_design.xls` di W1GHZ.
- Pickett-Potter a 47.048 GHz: dimensioni identiche al foglio OE2IGL.
- Guida circolare aperta 0.76λ: ~68% a f/D 0.35 (W1GHZ con NEC2: 67%, f/D 0.35–0.4).
- W2IMU 1.31λ: ottimo a f/D ~0.56 (W1GHZ: 0.5–0.6).
- Ruze a 122 e 241 GHz, correzione di Planck a 47 GHz (OE2IGL).
- Balanis: efficienza del riflettore con feed cos^n uguale al motore di FeedLab entro 0.0002; horn piramidale con integrali di Fresnel uguale all'integrale 2D dell'apertura entro 0.01 dB (`tests/test_balanis.py`).
- EME a 24 GHz (W5LUA 2012, calcolatori VK3UM): perdita di percorso EME 295.24 dB, rumore di Luna 2.23 dB e di Sole 12.8 dB, assorbimento atmosferico e rumore del cielo; feed W2IMU modificato di W5LUA con centro di fase ~2.5 mm dietro la faccia (`tests/test_w5lua.py`).

## Uso rapido
```bash
pip install -e .[test]
```
```bash
pytest -q
```
```bash
python examples/design_report.py
```
```python
from feedlab import horns, patterns, efficiency
print(horns.skobelev(122.25, fD=0.7))
p = patterns.circular_aperture_pattern(1.7, {"TE11": 1, "TM11": 0.2})
print(efficiency.best_fD(p))
```

## Ottimizzazione full-wave iterativa (`fdtd/`)

Strumento di ricerca separato dal programma: installa openEMS in modo riproducibile (script per container
cloud, Dockerfile) e ottimizza le geometrie dei feed con centinaia di simulazioni FDTD, con figura di merito
l'efficienza d'illuminazione sulla f/D della parabola (spillover, taper, fase, cross-pol, S11). Feed pubblicati
simulati con le stesse regole come riferimento. Istruzioni in [`fdtd/README.md`](fdtd/README.md).

## Roadmap
1. **Import dei pattern full-wave.** openEMS (script Python con nf2ff), CST/HFSS (CSV), GRASP (.cut), NEC2. Tagli a 45° e polarizzazione circolare.
2. **Generatore di geometrie** per openEMS e STL/STEP: W2IMU, Skobelev/Pickett-Potter, corrugato, choke, septum. Fabbricazione: dime, G-code, punte da centri.
3. **Ottica fisica (PO) del riflettore**: pattern secondario, offset, diffrazione del subriflettore Cassegrain/Gregorian (Granet), supporti e blocking.
4. **Mode matching** per gradini e coni in guida circolare: progetto veloce di dual-mode e corrugati senza FDTD.
5. **G/T completo per offset**, rete (Otoshi), atmosfera ITU-R P.676 fino a 134 GHz.
6. **GUI** (Qt o web) con confronto di più feed e report PDF.

Nella barra laterale: **ℹ️ Credits** (autore, versione, fonti), **📖 Manuale** (PDF nella lingua scelta) e **🐞 Segnala un problema**, che apre la pagina GitHub delle segnalazioni con versione e progetto già compilati.

## Documentazione
- `docs/KNOWLEDGE_BASE.md`: sintesi strutturata di formule, regole e dati.
- `docs/VALIDATION.md`: quanto il simulatore rapido si discosta da openEMS sui feed pubblicati, e le misure reali.
- `docs/notes/`: appunti dettagliati per capitolo e articolo (W1GHZ, OE2IGL).

## Altri riferimenti usati
rusk2ua/offset-microwave-dish-comparisons (formule e test incrociati), david-deboer/hera-cst (formato dei pattern CST/HFSS), IRNAS/SatelliteDishHeadHolder (portaLNB Ø40), diablowu/dish-fd-feed, vantalane/dual_band_LHCP_helical_feed (script openEMS).

## Autore
Software sviluppato da **Ivan De Cesaris, IZ0JNY**, ivan@iz0jny.it. Nel programma, la scheda **ℹ️ Credits** riporta la versione e tutte le fonti.

## Licenza
Copyright © 2026 Ivan De Cesaris, IZ0JNY.

FeedLab è **software libero**: puoi usarlo, studiarlo, ridistribuirlo e modificarlo secondo i termini della **GNU General Public License v3.0 o successiva** ([GPL-3.0-or-later](https://www.gnu.org/licenses/gpl-3.0.html)); il testo completo è nel file [LICENSE](LICENSE). In breve: chi ridistribuisce FeedLab, anche modificato e anche a pagamento, deve rendere disponibile il codice sorgente con la stessa licenza e mantenere le note di copyright dell'autore. FeedLab è fornito **senza alcuna garanzia**: i risultati sono stime di progetto da verificare con simulazione full-wave e misure.

Le librerie usate restano coperte dalle proprie licenze (Python PSF; NumPy e SciPy BSD; Matplotlib; Plotly MIT; Streamlit Apache-2.0; CadQuery Apache-2.0 e Open CASCADE LGPL-2.1); openEMS (GPL-3.0) si installa a parte come programma esterno.

## Contribuire
Prove, misure, segnalazioni e codice sono benvenuti: le regole sono in [CONTRIBUTING.md](CONTRIBUTING.md) (i contributi sono distribuiti con la stessa licenza GPLv3 e restano di chi li ha fatti). Chi contribuisce è citato in [CONTRIBUTORS.md](CONTRIBUTORS.md) e nella finestra **ℹ️ Credits**.

## Crediti e licenze delle fonti
- Algoritmi e dati da Paul W1GHZ (w1ghz.org). Il suo materiale è gratuito per uso radioamatoriale; per uso commerciale chiede un contributo all'ARRL Foundation.
- Design guide di Gerald OE2IGL (wettersat.bplaced.net), incluso il *High performance axial corrugated feed* v1.4 (foglio di calcolo e presentazione, Dorsten 2026) → tipo di feed `axial_corrugated`.
- C. A. Balanis, *Antenna Theory: Analysis and Design*, Wiley (4ª ed. 2016): formule chiuse di horn e riflettori usate come verifica (`feedlab.balanis`).
- Flann Microwave, *Waveguide and Flange Data*; MIL-DTL-3922/67C: foratura delle flange standard (`feedlab.flanges`).
- Jeff WA6KBL, *Easy to Manufacture and Extremely High Performance Dual Mode Feedhorns with Direct Waveguide Input For the 10GHz and 24GHz Bands*, DUBUS: criterio TM11 ≈ 15% per il Pickett-Potter (controllo in Simulazione e nei consigli del Laboratorio), avvertenza sulle quote Skobelev.
- Luis CT1DMK, *EME and Radio Astronomy*; Luis CT1DMK e Willi LX1DB, *Circular Polarized antenna feed* (5.7/10 GHz): verifiche in `tests/test_eme_refs.py`.
- Paul W1GHZ e OK1DFC (septum); S57UUU (polarizzatore 10 GHz); DL4MUP (septum); la rivista **DUBUS** (articoli di Jeff WA6KBL e della comunità EME).
- Per 23, 13, 9 e 6 cm (feed septum, VE4MA e Chaparral con uscita coassiale, EME a 1296 MHz):
  - Zdeněk Samek OK1DFC, *Feed-horn with circular polarization for parabolic dish* e *Dimensions of Flare for Septum polarization feed-horn* (2003): [ok1dfc.com](http://www.ok1dfc.com/EME/Technic/septum/pppresnt.pdf).
  - Rastislav Galuščák OM6AA e Pavel Hazdra, *Prime-focus circular waveguide feed with septum polarization transformer* (23 e 13 cm, 2006): [ok2kkw.com](https://www.ok2kkw.com/prime_fv_om6aa.pdf).
  - Paul W1GHZ, *Septum Polarizers and Feeds* (MUD 2003, [pdf](http://www.w1ghz.org/antbook/conf/SEPTUM.pdf)); *Enhancing the OK1DFC Square Septum Feed With a Choke Ring or Chaparral-style Horn* (MUD 2007, [pdf](http://www.w1ghz.org/antbook/conf/Enhanced_Septum_Feed_MUD07.pdf)); *High-Efficiency Feedhorns for Prime-focus Dishes: VE4MA and Chaparral feeds with Septum Polarizers* (2006, misure di Tommy WD5AGO); *Analysis of the G3LTF Dual Band Feed for 23 cm and 13 cm* (2004, [pdf](http://www.w1ghz.org/antbook/conf/G3LTF_DualBand_Feed.pdf)); *Antennas for 5760 MHz*, QEX gennaio 1995 (come N1BWT, [pdf](https://www.qsl.net/w1ghz/QEX/High-Performance_Antennas_for_5760_MHz.pdf)).
  - Barry VE4MA, *VE4MA 5760 MHz Linear Polarization Feedhorn*, Microwave Update '95 (ARRL).
  - R. Wohlleben, H. Mattes, O. Lochner, *Simple, small, primary feed for large opening angles and high aperture efficiency*, Electronics Letters 1972 (Chaparral); R. H. Turrin W2IMU, *Dual mode small-aperture antennas*, IEEE Trans. AP 1967.
  - Bob Atkins KA1GT, *EME dish feed optimization – what f/d?* (2014, [bobatkins.com](https://bobatkins.com/radio/EME_dish_illumination.html)) e *1296MHz Septum Feed with Flare and Choke* (2020).
  - Miroslav Kasal OK2AQ, *Extended 23 cm Septum feed for f/d = 0,8* ([pdf](https://www.radio.feec.vutbr.cz/esl/files/EME/Doc/OK2AQ_23cm.pdf)).
  - Bibliografia di *Septum Polarizers and Feeds* (W1GHZ): Zdeněk Samek OK1DFC, *Feed for Parabolic Dish with Circular Polarization* (10th International EME Conference, Praga 2002) e *Information and practical hints for the construction of a septum feed* (DUBUS 1/2003, pp. 39-47); P. Wade W1GHZ, *Analysis of the OK1DFC Septum Feed* (DUBUS 1/2003, pp. 22-38); A. W. Love, *The Diagonal Horn Antenna* (Microwave Journal, marzo 1962, pp. 117-122); R. Miller N7ART, *A 23cm Diagonal Waveguide Feed* (DUBUS 2/1997, pp. 5-14); D. Turrin W2IMU, *A Circularly Polarized Feed Antenna for 1296 mc/s* (Crawford Hill Technical Report #9, 1971; Microwave Update '99, pp. 487-491); D. Davis, O. J. Digiondomenico, J. A. Kempic, *A new type of circularly polarized antenna element* (IEEE G-AP Symposium Digest, vol. 5, pp. 26-33, 1967); H. Schrank, *Antenna designer's notebook* (IEEE AP-S Newsletter, vol. 25, pp. 23-24, 1983); Ming Hui Chen e G. N. Tsandoulas, *A wide-band square-waveguide array polarizer* (IEEE Trans. AP, vol. 21, pp. 389-391, 1973, [pdf](http://ok1dfc.com/EME/Technic/septum/Chen_Tsand.pdf)); C. C. Cutler, *Parabolic-Antenna Design for Microwaves* (Proc. IRE, novembre 1947, pp. 1284-1294); B. Larkin W7PUA, *Dipole-Reflector Parabolic Dish Feeds for f/D of 0.2-0.4* (QEX, febbraio 1996, pp. 3-11); B. W. Malowanchuk VE4MA, *Selection of an Optimum Dish Feed* (23rd Central States VHF Conference, ARRL 1989, pp. 35-43); R. Behe e P. Brachat, *Compact duplexer-polarizer with semicircular waveguide* (IEEE Trans. AP, vol. 39, pp. 1222-1224, 1991).
  - Bill KB2SA, *High performance 1.9m station for 23cm EME* (EME 2024, Trenton, [pdf](https://ok2kkw.com/eme/Trenton/papers/KB2SA-High_performance_1.9m_station_for_23cm_EME.pdf)).
- Parabole a rete: T. Y. Otoshi (JPL), *Noise Temperature Theory and Applications for Deep Space Communications Antenna Systems*, Artech House 2008 (rete quadrata); T. Y. Otoshi, *A study of microwave leakage through perforated flat plates*, IEEE Trans. MTT-20, pp. 235–236, 1972 ([NTRS](https://ntrs.nasa.gov/citations/19720037893)) e *A Study of Microwave Transmission Through Perforated Flat Plates*, JPL 1971 ([ipnpr](https://ipnpr.jpl.nasa.gov/progress_report/II/IIO.html)) per la lamiera forata; C. C. Chen, *Transmission of Microwave Through Perforated Flat Plates of Finite Thickness*, IEEE Trans. MTT-21, pp. 1–6, 1973 ([doi](https://doi.org/10.1109/TMTT.1973.1127906)). Per la rete esagonale e la rete stirata non si è trovata una formula pubblicata: FeedLab usa una rete quadrata equivalente scelta per eccesso.
- Bill KB2SA: metodo feed + parabola nello stesso modello full-wave e G/T in funzione dell'elevazione; codice Matlab ANTC di Martin Macaš e Rastislav Galuščák (2009), riscritto in Python in `feedlab.noise` (tabella di temperatura di brillanza) e `feedlab.dish_fullwave`.
- Il codice qui è una reimplementazione indipendente: non contiene codice né file di dati originali. I pattern `.dat` di W1GHZ si scaricano a parte (`feedpatt.zip`) e si leggono con `patterns.load_w1ghz_dat`.
