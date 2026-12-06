"""Credits tab: author, version and every source used by FeedLab.

Texts are Italian; the streamlit proxy (`i18n.wrap`) translates them through `i18n_catalog`.
"""
from __future__ import annotations

from . import __version__, dishes

AUTHOR = "Ivan De Cesaris, IZ0JNY"
EMAIL = "ivan@iz0jny.it"
REPO = "https://github.com/IZ0JNY/FeedLab-LSC"
COPYRIGHT = "© 2026 Ivan De Cesaris, IZ0JNY"
LICENSE_NAME = "GNU General Public License v3.0 o successiva (GPL-3.0-or-later)"
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"

# beta testers and contributors (also in CONTRIBUTORS.md): (name and call sign, contribution)
CONTRIBUTORS: list[tuple[str, str]] = [
    ("HB9DRI", "feedback dettagliato sulla 0.4.30: flusso Skobelev 10.368 GHz con openEMS, convergenza della mesh, "
               "stato delle simulazioni, versione di openEMS, stima dei tempi (0.4.32)"),
    ("Luis CT1DMK", "feedback e prove di FeedLab (0.4.32)"),
    ("Barry VE4MA", "feedback sulla 0.4.34: sezione a quarto della tromba diagonale, nota OE2IGL sulle parabole "
                    "prime focus, flangia WR-22 rotonda nel modello 3D (0.4.35)"),
    ("Bill KB2SA", "modello feed + parabola insieme, G/T in funzione dell'elevazione, codice ANTC e tabelle (0.2.0)"),
]

TECH_SOURCES = [
    ("Paul W1GHZ", "*The W1GHZ Online Microwave Antenna Book*, FEEDPATT/PHASEPAT, Microwave Update 2006–2024",
     "efficienza del riflettore, feed W2IMU, VE4MA e Chaparral (cap. 6.3), trombe rettangolari, misure col rumore solare (cap. 10)",
     "https://www.w1ghz.org/antbook/contents.htm"),
    ("Gerald OE2IGL", "design guide (openEMS)",
     "W2IMU, Pickett-Potter, corrugato assiale, piastrina λ/4 guida circolare→rettangolare (ottimizzazione HB9PZK)",
     "https://wettersat.bplaced.net/index.html"),
    ("Per-Simon Kildal", "*Foundations of Antenna Engineering*",
     "fattorizzazione dell'efficienza, ottimo del subriflettore", "https://www.kildal.se"),
    ("Constantine A. Balanis", "*Antenna Theory: Analysis and Design*, Wiley (4ª ed. 2016)",
     "trombe piramidali, settoriali e coniche, efficienza dei riflettori, relazioni di base (VSWR, polarizzazione, Friis)", ""),
    ("P. D. Potter (1963), H. M. Pickett et al. (1984), Skobelev", "horn dual-mode", "", ""),
    ("Kumar, Barry VE4MA, Wohlleben (Chaparral), G3RPE, Granet", "feed a choke, tromba rettangolare per f/D, Cassegrain/Gregorian",
     "", ""),
    ("Bill KB2SA", "*High performance 1.9m station for 23cm EME* (2024) e metodo feed + parabola nello stesso modello full-wave (CST)",
     "feed a un choke profondo, arretramento del choke, supporti del feed, isolamento delle sonde, perdita sonda → LNA, "
     "posizione del feed in RX e TX, taratura col sole e col cielo freddo; interazione tra feed e parabola su guadagno, "
     "S12, rapporto assiale e lobo, G/T in funzione dell'elevazione dal lobo intero", ""),
    ("Martin Macaš, Rastislav Galuščák", "*ANTC*, codice Matlab per la temperatura d'antenna (2009)",
     "temperatura d'antenna e G/T in funzione dell'elevazione dal campo lontano CST, tabella di temperatura di brillanza", ""),
    ("T. Y. Otoshi (JPL)", "*Noise Temperature Theory and Applications for Deep Space Communications Antenna "
     "Systems*, Artech House 2008", "trasmissione e perdita delle parabole a rete", ""),
    ("T. Y. Otoshi (JPL)", "*A study of microwave leakage through perforated flat plates*, IEEE Trans. MTT-20, "
     "pp. 235–236 (1972)", "perdita della lamiera forata a fori tondi, con la correzione per lo spessore",
     "https://ntrs.nasa.gov/citations/19720037893"),
    ("T. Y. Otoshi (JPL)", "*A Study of Microwave Transmission Through Perforated Flat Plates*, JPL Space Programs / "
     "DSN Progress Report vol. II, pp. 80–85 (1971)", "prove della formula: fori da 1,6 a 12,7 mm, lamiere da 0,08 a "
     "2,3 mm, scarto entro 1 dB in banda S", "https://ipnpr.jpl.nasa.gov/progress_report/II/IIO.html"),
    ("C. C. Chen", "*Transmission of Microwave Through Perforated Flat Plates of Finite Thickness*, IEEE Trans. "
     "MTT-21, pp. 1–6 (1973)", "teoria completa della lamiera forata spessa (fori tondi e rettangolari)",
     "https://doi.org/10.1109/TMTT.1973.1127906"),
    ("J. W. M. Baars", "*The Paraboloidal Reflector Antenna in Radio Astronomy and Communication*, Springer 2007",
     "ombra e diffusione dei supporti del feed", ""),
    ("J. Ruze (1966), Hammerstad & Bekkadal", "perdita per errori di superficie, rugosità e perdite ohmiche", "", ""),
    ("J. D. Kraus", "*Radio Astronomy* (1966)", "temperatura della Luna in funzione della fase", ""),
    ("Jeff WA6KBL", "*Easy to Manufacture and Extremely High Performance Dual Mode Feedhorns with Direct "
     "Waveguide Input For the 10GHz and 24GHz Bands*, DUBUS (parte 1: DUBUS 3/2015)", "feed dual-mode con ingresso diretto in guida rettangolare",
     "https://www.researchgate.net/publication/384900000"),
    ("Luis CT1DMK", "*EME and Radio Astronomy*", "radiometro (Dicke), G/T da radiosorgenti, tabella delle radiosorgenti", ""),
    ("Luis CT1DMK, Willi LX1DB", "*Circular Polarized antenna feed (for EME on 10 GHz and 5.7 GHz)*",
     "polarizzatore senza tarature, rapporto assiale, isolamento, polarizzazione circolare in EME", ""),
    # 23, 13, 9 and 6 cm: septum, VE4MA and Chaparral feeds with coaxial input, EME at 1296 MHz
    ("Zdeněk Samek OK1DFC", "*Feed-horn with circular polarization for parabolic dish*; *Dimensions of Flare for Septum "
     "polarization feed-horn* (2003)", "septum per 1296 e 2320 MHz, f/D 0,35, flare per f/D 0,5 e 0,7 da 1296 a 5760 MHz, "
     "tolleranze di 0,5 mm fino a 2,3 GHz", "http://www.ok1dfc.com/EME/Technic/septum/pppresnt.pdf"),
    ("Rastislav Galuščák OM6AA, Pavel Hazdra", "*Prime-focus circular waveguide feed with septum polarization transformer* "
     "(2006)", "septum a 5 gradini in guida circolare 0,8λ per 23 e 13 cm, choke 0,61λ × 0,47λ a 0,15λ dietro l'apertura, "
     "rapporto assiale, confronto col VE4MA col rumore solare", "https://www.ok2kkw.com/prime_fv_om6aa.pdf"),
    ("Paul W1GHZ", "*Enhancing the OK1DFC Square Septum Feed With a Choke Ring or Chaparral-style Horn* (Microwave Update 2007)",
     "anello choke 2,0λ × 0,375λ a 0,15–0,2λ dietro l'apertura, Chaparral a tre anelli, confronto dei polarizzatori a setto",
     "http://www.w1ghz.org/antbook/conf/Enhanced_Septum_Feed_MUD07.pdf"),
    ("Paul W1GHZ, Tommy WD5AGO", "*High-Efficiency Feedhorns for Prime-focus Dishes: VE4MA and Chaparral feeds with "
     "Septum Polarizers* (2006)", "VE4MA, Super-VE4MA e Chaparral con septum a 2,3 GHz; efficienze misurate 12–14% sotto "
     "quelle simulate", ""),
    ("Barry VE4MA", "*VE4MA 5760 MHz Linear Polarization Feedhorn*, Microwave Update '95 (ARRL)",
     "tromba circolare con choke coassiale e sonda coassiale", ""),
    ("R. Wohlleben, H. Mattes, O. Lochner", "*Simple, small, primary feed for large opening angles and high aperture "
     "efficiency*, Electronics Letters (1972)", "origine del feed Chaparral", ""),
    ("R. H. Turrin W2IMU", "*Dual mode small-aperture antennas*, IEEE Trans. Antennas and Propagation (1967)",
     "origine della tromba dual-mode W2IMU", ""),
    ("Bob Atkins KA1GT", "*EME dish feed optimization – what f/d?* (2014); *1296MHz Septum Feed with Flare and Choke* (2020)",
     "illuminazione al bordo di circa −15 dB per il miglior G/T in ricezione e −13 dB in TX/RX, taratura del feed col rumore "
     "solare", "https://bobatkins.com/radio/EME_dish_illumination.html"),
    ("Miroslav Kasal OK2AQ", "*Extended 23 cm Septum feed for f/d = 0,8*", "septum con tromba per parabola offset f/D 0,8",
     "https://www.radio.feec.vutbr.cz/esl/files/EME/Doc/OK2AQ_23cm.pdf"),
    ("Paul W1GHZ", "*Analysis of the G3LTF Dual Band Feed for 23 cm and 13 cm* (2004)",
     "feed doppio 23/13 cm: dipoli a 1296 MHz e tromba circolare a 2304 MHz, isolamento tra le bande",
     "http://www.w1ghz.org/antbook/conf/G3LTF_DualBand_Feed.pdf"),
    ("Paul Wade N1BWT (oggi W1GHZ)", "*Antennas for 5760 MHz*, QEX (gennaio 1995)",
     "feed Kumar con connettore SMA, trombe e misure di efficienza a 6 cm",
     "https://www.qsl.net/w1ghz/QEX/High-Performance_Antennas_for_5760_MHz.pdf"),
    ("Ivan IZ0JNY", "Dual-Flare, IZ0JNY (FeedLab, 2026)",
     "feed a scalino + doppio cono con sezione di fasatura, ottimizzato per EME con il solutore di FeedLab", ""),
    ("Gerald OE2IGL", "*High performance axial corrugated feed* v1.4 (foglio di calcolo e presentazione, Dorsten 2026)",
     "Axial Corrugated Feedhorn CT1DMK, parametric calculation OE2IGL: quote in funzione dell'angolo di apertura, efficienza 81-86%",
     "https://wettersat.bplaced.net/feed-simulation.html"),
    ("Flann Microwave", "*Waveguide and Flange Data*; MIL-DTL-3922/67C", "foratura delle flange standard delle guide WR",
     "https://flann.com/wp-content/uploads/2025/02/Waveguide-and-Flange-Data.pdf"),
    ("Paul W1GHZ", "*Large W2IMU Feedhorns for Improved G/T on Offset Dishes* (2024); *Design of Optimized Cassegrain "
     "Antenna Systems* (2022); *Dual-mode feedhorns for parabolic dishes*", "W2IMU grandi per il G/T, Cassegrain",
     "http://www.w1ghz.org/antbook/conf/"),
    ("Paul W1GHZ, OK1DFC", "*Septum Polarizers and Feeds* (Microwave Update 2003)",
     "polarizzatore a setto per la polarizzazione circolare: septum a gradini, tromba quadrata 0,635λ per f/D 0,35–0,4, "
     "flare quadrati e ottagonali per f/D 0,5–0,85, guida circolare 0,71λ", "http://www.w1ghz.org/antbook/conf/SEPTUM.pdf"),
    # bibliography of «Septum Polarizers and Feeds» (W1GHZ, MUD 2003)
    ("Zdeněk Samek OK1DFC", "*Feed for Parabolic Dish with Circular Polarization*, 10th International EME Conference "
     "(Prague 2002); *Information and practical hints for the construction of a septum feed*, DUBUS 1/2003, pp. 39-47",
     "costruzione del septum feed: sonde, taratura e tolleranze", "https://www.qsl.net/ok1dfc"),
    ("Paul W1GHZ", "*Analysis of the OK1DFC Septum Feed*, DUBUS 1/2003, pp. 22-38",
     "analisi del septum OK1DFC: isolamento, polarizzazione incrociata, efficienza in funzione di f/D", ""),
    ("A. W. Love", "*The Diagonal Horn Antenna*, Microwave Journal 3/1962, pp. 117-122 (Electromagnetic Horn Antennas, "
     "IEEE 1976, pp. 189-194)", "origine della tromba diagonale", ""),
    ("R. Miller N7ART", "*A 23cm Diagonal Waveguide Feed*, DUBUS 2/1997, pp. 5-14", "feed in guida diagonale a 23 cm", ""),
    ("D. Turrin W2IMU", "*A Circularly Polarized Feed Antenna for 1296 mc/s*, Crawford Hill Technical Report #9 (1971); "
     "Proceedings of Microwave Update '99 (ARRL 1999), pp. 487-491", "feed a polarizzazione circolare per 1296 MHz", ""),
    ("D. Davis, O. J. Digiondomenico, J. A. Kempic", "*A new type of circularly polarized antenna element*, "
     "IEEE G-AP International Symposium Digest, vol. 5, pp. 26-33 (1967)", "origine del polarizzatore a setto", ""),
    ("H. Schrank", "*Antenna designer's notebook*, IEEE Antennas and Propagation Society Newsletter, vol. 25, "
     "pp. 23-24 (1983)", "polarizzatore a setto: principio di funzionamento", ""),
    ("Ming Hui Chen, G. N. Tsandoulas", "*A wide-band square-waveguide array polarizer*, IEEE Trans. Antennas and "
     "Propagation, vol. 21, pp. 389-391 (1973)", "septum a gradini in guida quadrata, base del progetto OK1DFC",
     "http://ok1dfc.com/EME/Technic/septum/Chen_Tsand.pdf"),
    ("C. C. Cutler", "*Parabolic-Antenna Design for Microwaves*, Proceedings of the IRE, pp. 1284-1294 (1947)",
     "progetto delle parabole a microonde e illuminazione dal feed", ""),
    ("B. Larkin W7PUA", "*Dipole-Reflector Parabolic Dish Feeds for f/D of 0.2-0.4*, QEX 2/1996, pp. 3-11",
     "feed a dipolo e riflettore per parabole profonde", ""),
    ("B. W. Malowanchuk VE4MA", "*Selection of an Optimum Dish Feed*, Proceedings of the 23rd Conference of the Central "
     "States VHF Society (ARRL 1989), pp. 35-43", "scelta del feed ottimo per la parabola, feed VE4MA", ""),
    ("R. Behe, P. Brachat", "*Compact duplexer-polarizer with semicircular waveguide*, IEEE Trans. Antennas and "
     "Propagation, vol. 39, pp. 1222-1224 (1991)", "polarizzatore a setto in guida circolare", ""),
    ("S57UUU", "*A simple circular polarizer for 10 GHz* (EME 2006)", "polarizzatore a lamina dielettrica a 10 GHz",
     "https://lea.hamradio.si/~s57uuu/emeconf/eme06.htm"),
    ("DL4MUP", "note sul septum feed e sul trasformatore a setto in guida rettangolare", "polarizzatore a setto",
     "https://www.qsl.net/dl4mup/Septum/septum.html"),
    ("DUBUS", "rivista tecnica per VHF, UHF e microonde", "articoli di Jeff WA6KBL e della comunità EME", "https://www.dubus.org"),
    ("Thorsten Liebig — openEMS", "FDTD, tutorial \"Conical Horn\"", "", "https://openems.de"),
]

GITHUB = ["rusk2ua/offset-microwave-dish-comparisons", "david-deboer/hera-cst",
          "diablowu/dish-fd-feed", "IRNAS/SatelliteDishHeadHolder", "vantalane/dual_band_LHCP_helical_feed"]

# (name, url, licence): every library keeps its own licence, all compatible with the GPLv3
LIBRARIES = [("Python", "https://www.python.org", "PSF"), ("NumPy", "https://numpy.org", "BSD-3-Clause"),
             ("SciPy", "https://scipy.org", "BSD-3-Clause"), ("Matplotlib", "https://matplotlib.org", "Matplotlib (PSF-based)"),
             ("Plotly", "https://plotly.com/python/", "MIT"), ("Streamlit", "https://streamlit.io", "Apache-2.0"),
             ("CadQuery / Open CASCADE", "https://cadquery.readthedocs.io", "Apache-2.0 / LGPL-2.1"),
             ("openEMS", "https://openems.de", "GPL-3.0")]


def issue_url(feed_kind: str = "", f_ghz=None) -> str:
    """GitHub 'new issue' page with version, system and current design filled in."""
    import platform
    from urllib.parse import urlencode
    from . import i18n
    T = i18n.tr
    body = (f"**{T('Versione FeedLab:')}** {__version__}\n**{T('Sistema:')}** {platform.system()} {platform.release()}\n"
            f"**{T('Feed / frequenza:')}** {feed_kind} {f_ghz if f_ghz is not None else ''} GHz\n\n"
            f"**{T('Info diagnostica:')}** {T('incolla qui il testo del pulsante 🩺 Info diagnostica (barra laterale)')}\n\n"
            f"**{T('Cosa è successo:')}**\n\n**{T('Cosa ti aspettavi:')}**\n\n**{T('Passi per riprodurre:')}**\n1. \n")
    return f"{REPO}/issues/new?" + urlencode({"title": "", "body": body})


def dish_sources() -> list[str]:
    return sorted({d.source for d in dishes.CATALOG if d.source})


def render(st, header: bool = True) -> None:
    if header:
        st.header("ℹ️ Credits")
    st.markdown(f"**FeedLab LSC — feed per parabole a 23, 13, 9 e 6 cm**  \n"
                f"Versione **{__version__}**")
    st.markdown(f"Software sviluppato da **{AUTHOR}**  \n"
                f"✉️ [{EMAIL}](mailto:{EMAIL}) · GitHub: [{REPO.split('//')[1]}]({REPO})")
    from . import donate, i18n
    _lang = i18n.get_lang()
    if donate.account():   # «Sostieni FeedLab LSC» box: choose the level below, then the big PayPal button above
        _key = "donate_box_tab" if header else "donate_box_dlg"
        st.markdown(donate.BOX_CSS.format(key=_key), unsafe_allow_html=True)
        _en = _lang == "en"
        with st.container(key=_key):
            st.markdown(f"**💙 {donate.TITLE_EN if _en else donate.TITLE_IT}**  \n"
                        f"{donate.TEXT_EN if _en else donate.TEXT_IT}")
            _btn = st.empty()
            _lv = donate.levels(_lang)
            _sk = _key + "_level"
            if st.session_state.get(_sk) not in range(len(_lv)):
                st.session_state[_sk] = len(_lv) - 1          # Platinum = free amount
            st.caption(donate.TIERS_EN if _en else donate.TIERS_IT)
            for _j, _col in enumerate(st.columns(len(_lv), gap="small")):
                with _col:      # coloured feed of the metal + its button: click = choose the level
                    _sel = _j == st.session_state[_sk]
                    st.markdown(f'<div class="feedlab-feed">{donate.feed_svg(_lv[_j][0], _sel)}'
                                f'<div><b>{_lv[_j][2]}</b></div></div>', unsafe_allow_html=True)
                    st.button(_lv[_j][1], key=f"{_sk}_{_j}", type="primary" if _sel else "secondary",
                              use_container_width=True, on_click=st.session_state.__setitem__, args=(_sk, _j))
            _i = st.session_state[_sk]
            _btn.link_button(donate.button_label(_lv[_i][1], _lv[_i][2], _lang), donate.url(_lv[_i][3]), type="primary")
    st.subheader("Licenza")
    st.markdown(f"{COPYRIGHT}  \nFeedLab è software libero: puoi ridistribuirlo e modificarlo secondo i termini della "
                f"[{LICENSE_NAME}]({LICENSE_URL}), pubblicata dalla Free Software Foundation. "
                f"Il testo completo è nel file LICENSE del programma e del [repository]({REPO}/blob/main/LICENSE).")
    st.caption("FeedLab è distribuito nella speranza che sia utile, ma SENZA ALCUNA GARANZIA, nemmeno implicita di "
               "commerciabilità o di idoneità a uno scopo particolare. Chi lo modifica e lo ridistribuisce deve "
               "pubblicarne il codice sorgente con la stessa licenza e citare l'autore originale.")
    st.subheader("Contributori e beta tester")
    if CONTRIBUTORS:
        st.markdown("\n".join(f"- **{who}** — {what}" for who, what in CONTRIBUTORS))
    st.caption("Grazie a chi prova FeedLab, segnala errori e condivide misure: chi contribuisce viene citato qui e nel "
               "file CONTRIBUTORS.md del repository (regole in CONTRIBUTING.md).")
    st.subheader("Fonti tecniche")
    lines = []
    for who, what, topics, url in TECH_SOURCES:
        s = f"- **{who}** — {what}"
        if topics:
            s += f": {topics}"
        if url:
            s += f" — [{url.split('//')[1].rstrip('/')}]({url})"
        lines.append(s)
    st.markdown("\n".join(lines))
    st.subheader("Progetti GitHub di riferimento")
    st.markdown("\n".join(f"- [{g}](https://github.com/{g})" for g in GITHUB))
    st.subheader("Dati delle parabole commerciali")
    st.markdown("\n".join(f"- {x}" for x in dish_sources()))
    st.caption("I marchi citati appartengono ai rispettivi proprietari. I dati vengono dai datasheet pubblici e possono "
               "contenere stime, indicate nel catalogo.")
    st.subheader("Librerie software")
    st.markdown(" · ".join(f"[{n}]({u}) ({lic})" for n, u, lic in LIBRARIES))
    st.caption("Ogni libreria resta coperta dalla propria licenza. openEMS si installa a parte, come programma esterno.")
    st.caption("FeedLab è una reimplementazione indipendente: non contiene codice né file di dati originali delle fonti "
               "citate. I risultati sono stime di progetto: verificarli con simulazione full-wave e misure prima della "
               "produzione.")
