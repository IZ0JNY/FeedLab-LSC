# FeedLab — User Manual

**Microwave feed / illuminator design laboratory, 10–134 GHz**
Version {VERSION} · Software designed by Ivan De Cesaris, IZ0JNY

## 1. Welcome to FeedLab

FeedLab designs **dish feeds** (the illuminator at the focus of the reflector) for the amateur microwave bands from **10 to 134 GHz**, and produces everything the workshop needs to build them. It is meant for EME, tropo and satellite operators: from choosing the right feed for *your* dish to the dimensioned drawing, the STEP file for the CNC and a check with a full-wave simulator.

The program grew from a simple idea: numerical simulation of feeds should not be a privilege of those who own expensive licences. FeedLab brings together the published design rules (W1GHZ, OE2IGL, Skobelev, IZ0JNY…), a fast mode-matching solver that answers in a few seconds and, when needed, openEMS, a free FDTD simulator that FeedLab installs and drives by itself.

### 1.1 What FeedLab does

- **Chooses the feed** best suited to your dish (commercial catalogue of 36 models, or a dish you measured), your goal (TX gain, RX G/T, EME) and your workshop (lathe/CNC or sheet metal only).
- **Designs the feed for the illumination you choose** (edge taper in dB) and computes every internal dimension from the published rules; every dimension stays editable.
- **Simulates the feed in seconds** with mode matching: S11 over the band, modes at the aperture, E- and H-plane patterns with the −10 dB angle, phase centre, efficiency on the dish, gain, system temperature and G/T.
- Lets you **try variants** and see at once whether the signal-to-noise ratio gets better or worse (**Laboratory**), with sensitivity, **automatic optimisation**, **machining-tolerance analysis** (Monte Carlo) and robust optimisation.
- Designs the **λ/4 matching plate** from the feed's circular waveguide to the rectangular WR waveguide, and decides **how feed and plate are fixed** to the external waveguide: holes, threads, counterbores, screws, alignment pins.
- Produces the **dimensioned PDF drawing** (with tolerances), the **STEP** file for CAD/CAM and the **STL** for 3D printing, of the feed and of the plate.
- Exports **ready-to-run openEMS scripts and a CST Studio Suite macro**, for those who want to simulate elsewhere.
- Installs and drives **openEMS** for a **full-wave check** (single simulation, mesh convergence, parameter sweep, space mapping).
- Generates the **project documents** (complete report, simulations, dish, plate, assembly, table of all data) and a **project file** `.feedlab.json` to share and reopen.
- **Compares your measurements** (S11, radiation pattern, Sun noise and cold sky) with the simulation and tells you whether the agreement is good, fair or poor, with the likely causes.

### 1.2 What FeedLab does not do

- **It does not replace measurements**: the results are *design estimates*. On real dishes the efficiency is usually 12–15 points below the computed value (W1GHZ, WD5AGO).
- **It does not cover feeds below 10 GHz** (for example septum feeds for 1296 MHz).
- The fast solver does not see everything: transitions from the WR, screws, fillets and machining defects are left out. For a new or heavily modified design the confirmation is openEMS.

> **Rule of thumb.** Use the fast solver to *choose and tune*, openEMS to *confirm* a new or heavily modified design, and a return-loss or Sun-noise measurement to *verify* the real part. FeedLab accompanies you through all three steps.

### 1.3 The workflow in ten steps

| # | Where | What you do |
|---|---|---|
| 1 | Sidebar | choose band, material, WR waveguide and base shape |
| 2 | 🧭 Guided procedure | choose the dish, the goal and the illumination; FeedLab ranks the suitable feeds |
| 3 | 📐 Feed design | check and touch up the dimensions; wall and base thickness; CNC outer profile |
| 4 | 🎛️ Laboratory | try variants, optimise, analyse tolerances |
| 5 | 📈 Simulation & S11 · 🌐 3D pattern · 🧊 3D model | look at S11, patterns, efficiency, G/T and the part in 3D |
| 6 | 🔩 Feed + matching plate assembly | decide how everything is fixed to the external waveguide |
| 7 | 🔲 WR plate | design the λ/4 plate and download its drawing and STEP |
| 8 | 📄 Drawing & STEP | download PDF, STEP, STL and the simulator scripts |
| 9 | 🖥️ Full-wave openEMS | (optional) confirm the design with a full-wave simulation |
| 10 | 📦 Project outputs · 🧪 Measurements vs simulation | generate the documents, save the project and, once the part is built, compare the measurements |

### 1.4 What's new in versions 1.0.3, 1.0.2 and 1.0.1

| What's new | Where | Section |
|---|---|---|
| **1.0.3 · «Ready for production» check**: a box checks hole alignment, screws and threads, screw lengths, heads, minimum walls, counterbores and the RF interior; green, yellow or red result with the fix for each problem, also on a page of the assembly PDF | 🔩 Feed + matching plate assembly | §13.5 |
| **1.0.3 · Recommended screws and recommended scheme**: for each scheme FeedLab proposes the commercial screw length (e.g. «4 × M3×12») and marks the recommended scheme with the reason; new field for the thickness of your waveguide flange | 🔩 Feed + matching plate assembly | §13.1, §13.2 |
| **1.0.3 · Plate screwed to the base**: the feed base can stay without holes (default) or have through holes only as room for the tip of the waveguide screws; warning when the counterbore exceeds 40% of the plate thickness; when the screw heads would end up inside the horn the outside of the feed is narrowed above the base (interior unchanged); M2 thread also on round flanges; at 24 GHz on thin plates M2 Phillips pan-head screws | 🔩 Feed + matching plate assembly | §13.2, §13.3 |
| **1.0.3 · Holes in the 3D views**: hovering a hole of plate or feed shows type, diameter, screw, counterbore or thread with pitch; threaded holes have the true thread, coloured as in the detail; the mouse wheel scrolls the page, zoom is Ctrl + wheel | 🔩 Feed + matching plate assembly | §13.3 |
| **1.0.3 · 3D coupling detail**: **See-through parts** (screws and counterbores show inside flange, plate and base), longer feed and waveguide, and next to the cut-away the **Feed + plate assembled, whole** view | 🔩 Feed + matching plate assembly | §13.4 |
| **1.0.3 · Section scheme with numbered legend** and **robust band change**: every part of the scheme has a number explained in the legend; changing band several times in a row, plate and assembly always use the waveguide of the chosen band, and the cutoff error says which waveguide, its cutoff and the minimum size | 🔩 Assembly · 🔲 WR plate · sidebar | §13.1, §14 |
| **1.0.3 · Other fixes**: units stay in mm; only holes and screws also show inches when the screws are UNC; with the English interface the generated files have English names (`_plate`, `_data`, `_dish`…); no more grey rectangle around the page after keyboard scrolling | various | §13.1, §17.1 |
| **1.0.2 · Waveguide with round flange**: from 47 GHz up (WR-22, WR-19, WR-15, WR-12, WR-10, WR-8, WR-6, round MIL flanges) the sidebar field is called **Waveguide, round flange** instead of «Rectangular waveguide»; the same in the WR plate tab, in the PDF drawings and in the report | sidebar · 🔲 WR plate | §3.1, §6.1, §14 |
| **1.0.2 · UNC screws by default**: standard flanges use inch (UNC) screws, so FeedLab starts with **Inch (UNC)**; with **Metric (M)** it proposes the metric screw that fits the standard holes (WR-90 M4, WR-75 … WR-34 M3, WR-28 and the round flanges from 47 GHz M2.5) | 🔩 Feed + plate assembly | §13.1, §22.3 |
| **1.0.2 · 3D views without distortion**: every 3D view uses an orthographic projection and shows the whole part at 90% of the frame; round plates no longer look bent and the 3D pattern is shown whole | 🌐 3D pattern · 🧊 3D model · 🔩 Assembly · 🔲 WR plate | §11, §12, §13.3 |
| **1.0.2 · Axial section**: next to the side section there is the **View from the mouth**; hovering over a dimension highlights the part in orange, with no text over the drawing | 📐 Feed design | §8.2 |
| **1.0.2 · Open from my feeds**: the three ways to open a project sit side by side; the middle block lists the projects saved in the output folder, newest first | 📦 Project outputs | §17.3 |
| **1.0.2 · Feed list without horns**: conical horn, rectangular horn and diagonal horn are no longer feed types | 🧭 Guided procedure · 📐 Feed design | §7.7 |
| **1.0.2 · Other fixes**: proposed wall thickness at least 2 mm; changing band after opening a project redesigns the feed for the new frequency; openEMS always proposes at least 100 cells per λ; aligned fields in the rows of controls; the Windows installer says when FeedLab is already installed and overwrites the program without touching the output folder | various | §4.1, §8.1, §16.3 |
| **Default output folder**: with **💾 Also save to the output folder** (on by default) the generated files are also saved to `output\<file name>\` inside the FeedLab folder (on Linux next to the .AppImage file); if it is not writable, *Documents\FeedLab\output* is used. The path is shown, with an **📂 Open the folder** button | 📦 Project outputs | §17.1 |
| **Interactive axial section**: hovering over a dimension highlights the part in orange on the drawing; hovering over the drawing shows the dimension's name and value | 📐 Feed design | §8.2 |
| **3D plate – feed coupling**: counterbores and λ/4 aperture of the plate on the waveguide side, as in the drawing; no more flickering between screws and threads; the 3D views start further back and show the whole part | 🔩 Feed + plate assembly | §13.3, §13.4 |

### 1.5 What's new in version 1.0.0

| What's new | Where | Section |
|---|---|---|
| **FeedLab 1.0.0**: first stable version, no longer labelled BETA TEST (follows 0.4.35) | sidebar · ℹ️ Credits | §4.4 |
| **💙 Support FeedLab LSCX**: highlighted box with six little feeds coloured in the metal of each level (Aluminium €5, Brass €10, Copper €20, Silver €50, Gold €100, Platinum any amount): choose the level and press **Donate with PayPal**. The same levels are also at the bottom of the download page | ℹ️ Credits | §19 |

## 2. Feed theory in brief

This chapter explains in a few pages what a feed (illuminator) has to do and how to read the numbers FeedLab shows in every tab: f/D, edge taper, spillover, efficiency, phase centre, cross-pol, S11, G/T. Then it describes the feeds most often cited in the amateur literature and the ones FeedLab can design. The curves are computed with the same models the app uses.

### 2.1 What a feed has to do

The feed sits at the focus of the dish and turns the wave coming from the waveguide into a spherical wave that illuminates the reflector (on receive it does the opposite). A good feed:

- **illuminates the whole dish** and sends little energy past the rim (spillover);
- has **a single phase centre**, i.e. the wave seems to start from one point, which goes at the focus;
- has **equal patterns in the E and H planes**, so the dish is illuminated symmetrically and cross-polarisation is low;
- is **matched** to the waveguide (low S11, at least −20 dB) and has **low ohmic loss**;
- **blocks little** in front of a prime-focus dish;
- for EME: **sees little of the warm ground** behind and around the dish, because every kelvin of noise counts.

There is no best feed overall: there is the right feed for a given dish (f/D, offset or prime focus), band and goal (maximum gain or maximum G/T).

### 2.2 f/D and opening angle

The **f/D** ratio (focal length divided by diameter) sets the angle at which the feed sees the rim of the dish. The half-angle is

**θ₀ = 2 · arctan( 1 / (4 · f/D) )**

![Left: three dishes with f/D 0.3, 0.45 and 0.7 and their opening angle; right: half-angle θ₀ and space attenuation at the rim against f/D]({IMG}/t01_geometry.jpg)

| f/D | θ₀ | Space attenuation at the rim | Kind of dish |
|---|---|---|---|
| 0.25 | 90.0° | 6.0 dB | deep, focus in the rim plane |
| 0.30 | 79.6° | 4.6 dB | deep prime focus |
| 0.35 | 71.1° | 3.6 dB | prime focus |
| 0.40 | 64.0° | 2.9 dB | classic EME prime focus |
| 0.45 | 58.1° | 2.3 dB | shallow prime focus |
| 0.50 | 53.1° | 1.9 dB | |
| 0.60 | 45.2° | 1.4 dB | offset (equivalent f/D) |
| 0.70 | 39.3° | 1.0 dB | offset |
| 0.80 | 34.7° | 0.8 dB | long offset |
| 1.00 | 28.1° | 0.5 dB | |

The rim of the dish is farther from the focus than the vertex: the signal reaches it weaker even with an isotropic feed. This is the **space attenuation**, 40·log₁₀(1/cos(θ₀/2)) dB. The **edge taper** FeedLab shows is the sum of this and of the feed pattern level at θ₀.

An **offset** dish is a piece of a larger paraboloid: the feed sees it under a smaller angle and FeedLab uses the **equivalent f/D** of that piece (§7.2). That is why feeds for offset dishes are narrower and longer than prime-focus ones.

The **OE2IGL** design guides (W2IMU and axial corrugated) start from the **full opening angle** 2·θ₀ instead of the f/D. For a prime-focus dish it is the same information: FeedLab converts it by itself and writes the angle it used in the feed notes (f/D 0.6 gives 90.5°). With an offset dish the angle comes from the dish geometry (equivalent f/D), not from the "F/D" of TV dish datasheets, which uses another convention: in that case the notes remind you of it.

### 2.3 Efficiency and the spillover / illumination trade-off

The aperture efficiency η tells how much of the dish surface really works. FeedLab splits it into factors that multiply:

| Factor | What it measures | How to improve it |
|---|---|---|
| **Spillover** (spillover efficiency η_spill) | fraction of the power radiated by the feed that the dish intercepts: η_spill = intercepted power / total power. The rest, the spillover, falls past the rim and is lost | narrower pattern or deeper dish |
| **Illumination** (taper efficiency) | how uniform the illumination is over the aperture; not to be confused with the *edge taper* (§2.2), the level at the rim relative to the centre in dB | wider pattern: rim lit almost like the centre |
| **Phase** | how much the reflected wave is in phase over the aperture | phase centre at the focus, spherical wavefront |
| **Polarisation (cross-pol)** | share of the power in the wanted polarisation | equal E and H patterns |
| **Blockage** | shadow of the feed and struts (prime focus) | small feed; zero on offset dishes |
| **Ohmic loss** | power lost in the metal | good conductor, smooth surfaces (§22.1) |

Spillover and illumination pull in opposite directions: a wide pattern lights the rim well but sends a lot past it, a narrow pattern wastes nothing outside but leaves the rim in the dark. The product has a flat maximum around **10–11 dB edge taper**, about **82 %** for an ideal cos^q feed.

![Spillover, illumination and their product against edge taper for an ideal cos^q feed on f/D 0.40. Yellow: 10–12 dB (maximum gain); grey: 12–16 dB (G/T, EME)]({IMG}/t02_efficiency.jpg)

For **receiving** (EME, radio astronomy) a somewhat stronger taper is chosen, **12–16 dB**: a few tenths of a dB of gain are lost but the feed sees much less warm ground past the rim, the antenna temperature drops and **G/T** rises. That is what the «G/T» goal of the wizard does (§7.4).

On real dishes a good feed reaches **70–80 %** after all factors; more than 85 % is an exceptional result. FeedLab shows η and its factors in Simulation & S11 (§10) and checks them with openEMS (§16).

### 2.4 Phase centre

The **phase centre** is the point the feed's spherical wave seems to start from. It goes at the focus: with an error of a few tenths of λ along the axis the efficiency drops (phase error), with a sideways error the beam moves (squint). In feeds the phase centre is usually inside the feed, behind the aperture, and moves with frequency and a little between the E and H planes. FeedLab computes it as the point that maximises efficiency and shows it in Simulation & S11 (§10) and in the openEMS results (§16).

### 2.5 E and H planes, modes and cross-polarisation

In a feed polarised along x the **E plane** contains the electric field (φ = 0°) and the **H plane** is perpendicular to it (φ = 90°). In an open circular waveguide the fundamental **TE11** mode has a field that is almost uniform along the E plane and goes to zero towards the walls along the H plane: that is why the E-plane pattern is narrower and has higher sidelobes.

![1.3 λ open circular waveguide: the E plane (solid grey) is much narrower than the H plane. Adding about 20 % of TM11 mode in phase (dual-mode feed) widens the E plane until it nearly matches the H plane, which does not change]({IMG}/t03_patterns.jpg)

If the two planes differ, the dish is illuminated elliptically and at φ = 45° a component in the wrong polarisation appears: the **cross-polarisation** (Ludwig 3), proportional to the difference between the E and H patterns. There are three classic ways of making the planes equal:

1. **Dual-mode (Potter)**: a step or a cone generates the **TM11** mode and a phasing cylinder brings it in phase with TE11 at the aperture. Narrow band (a few per cent) because the phase depends on length.
2. **Corrugations** (slots about λ/4 deep): they force the hybrid **HE11** mode, with nearly identical E/H patterns, very low cross-pol and wide bandwidth.
3. **Choke rings** (coaxial slots around the aperture): they stop the currents on the outer rim, widen the E plane and reduce back radiation. They suit the wide patterns of deep dishes.

### 2.6 Match, loss and noise

- **S11 / VSWR**: the power reflected back into the waveguide. −20 dB (VSWR 1.22) means 1 % reflected, 0.04 dB of loss: fine for every use. Steps and λ/4 plates are there to get it (§14).
- **Ohmic loss**: small (hundredths of a dB) with copper, silver-plated brass or aluminium at 10 GHz; it grows with frequency (skin depth δ) and with roughness.
- **Antenna temperature** and **G/T**: every tenth of a dB of loss before the LNA adds about 7 K; spillover onto the ground (about 290 K) adds noise in proportion. For EME, G/T matters more than gain.

### 2.7 Blockage

On a prime-focus dish the feed and its struts shadow the centre of the aperture. With a feed of diameter d on a dish D the loss is about (1 − (d/D)²)² and sidelobes rise too. On large dishes (D > 30 λ) it is almost negligible; on small dishes a narrow feed (open waveguide, VE4MA) is better than a wide corrugated one. On offset dishes there is no blockage.

### 2.8 The most cited feeds

| Feed | Principle | Typical f/D | Bandwidth | Construction |
|---|---|---|---|---|
| **Open circular waveguide (coffee-can)** | TE11 mode only | 0.25–0.4 | wide | tube |
| **W2IMU dual-mode** (Turrin, 1967) | TE11 + TM11 generated by a step, phasing cylinder | 0.5–0.95, offset | narrow (phasing) | lathe |
| **Pickett-Potter** (Potter 1963, Pickett 1984) | dual-mode with step, cone and cylinder | 0.5–0.95 | narrow (phasing) | lathe |
| **Dual-mode 'optimum' Skobelev** (Skobelev 2001, W1GHZ 2006 table) | dual-mode: 1.016 λ to 1.3 λ step and cone, optimised dimensions | > 0.9 | narrow (phasing) | lathe |
| **Dual-Flare** | step + cone + phasing cylinder + second cone | 0.6–0.9 | narrow (phasing) | lathe |
| **Chaparral** | circular waveguide + coaxial rings | < 0.4 | medium | lathe |
| **VE4MA / Super-VE4MA** | circular waveguide + choke (derived from the Kumar feed) | 0.35–0.45 | medium | lathe |
| **Corrugated (scalar, axial)** | hybrid HE11 mode forced by slots about λ/4 deep | 0.33–0.9 | wide | lathe |

The range of each feed is in §7.7; the ranking in §7.6 computes the efficiency of each feed on your dish. Some notes:

- **Open waveguide and coffee-can**: a tube of the right diameter, with or without a cup (coffee-can). The E and H planes are not equal (§2.5). Above about 0.95 λ diameter higher modes can propagate and distort the pattern (squint): FeedLab warns about it.
- **W2IMU, Pickett-Potter, Skobelev and Dual-Flare**: smooth-wall dual-mode feeds. The dimensions (diameters, cone angle, phasing length) matter to a tenth of a millimetre on the high bands: the Lab shows which ones are critical (§9).
- **VE4MA and Chaparral**: feeds with choke rings around the aperture, for deep prime-focus dishes. FeedLab's fast model does not describe them accurately (§10.4): for them openEMS (§16) and the repository projects (§17.4) are the reference.
- **Corrugated**: FeedLab designs the axial-slot version (CT1DMK, OE2IGL calculation), turned from the front instead of with radial slots.

Further reading: Paul Wade W1GHZ's online «Microwave Antenna Book» (feed chapter), the articles by OE2IGL and VE4MA, and P.-S. Kildal, «Foundations of Antenna Engineering». The authors of each feed are also listed in ℹ️ Credits (§19).

## 3. Every function at a glance

This chapter lists **every function** of FeedLab, tab by tab. Each entry points to the chapter that explains it in detail.

### 3.1 Sidebar (§6)

- Choice of the amateur **band** (10.368, 24.048, 47.088, 76.032, 122.25, 134.928 GHz) or of **any frequency** between 10 and 140 GHz; wavelength λ shown at once.
- **Name and version** at the top of the sidebar (📡 FeedLab 1.0.3): you always see which version you are using.
- **Summary** of the chosen dish (type, D, f/D, opening angle) and feed.
- **ℹ️ About materials**: comparison table of 27 materials (conductivity, roughness, losses relative to copper, machinability, price, availability, weather resistance, treatments, pros and cons).
- **Feed material** (at start-up **Aluminium 6082/6061 T6**) with σ, skin depth δ at your frequency and a practical note.
- **Rectangular waveguide** WR of the band (sizes the plate, the drilling and the base); from 47 GHz up, where the flanges are round, the field is called **Waveguide, round flange**.
- **Feed base** circular or square like the flange.
- **Language** (Italiano / English), **ℹ️ Credits**, **🔄 Check for updates**, **📖 Manual**, **🐞 Report a problem**, **🩺 Diagnostic info**, openEMS status, **⏻ Close FeedLab** (browser version).

### 3.2 🧭 Guided procedure (§7)

- Dish from the **catalogue** (11 manufacturers, 36 models, with the source of every figure) or **custom** (offset with four ways of entering the data; prime focus with f/D or depth).
- **I measured my dish**: measured axes and depth instead of the datasheet.
- **Dish summary**: equivalent f/D, opening angle, D in λ, HPBW, gain at 60 %, Ruze loss from the surface accuracy.
- Options: **polarisation**, **goal** (gain, G/T, minimum noise), **workshop tools**, **fast-simulation estimate**.
- **Dish illumination** automatic or with the **edge taper** you choose: illumination along the diameter, illuminated dish in 3D, spillover, illumination efficiency, areas within −3 and −10 dB, design f/D.
- **🔎 Find the best feed**: ranking of the feeds with estimated η, optimum f/D, size, reasons and cautions; **➡️ Use this feed**.

### 3.3 📐 Feed design (§8)

- **Feed type** (13 types), **internal dimensions** all editable with name and symbol, colours for lengths, diameters and angles.
- **Wall thickness** and **base thickness** (automatic or yours).
- **Dimensioned axial section**, with the dimension under the mouse highlighted in orange and its name on the drawing; total length, size, recommended tolerance, design-rule notes, "Designed for f/D …".
- **🛠️ CNC machining of the outside**: simplified outer profile and fillets, without touching the inside.
- **Apply changes / Reset design**; openEMS reminder for large changes.

### 3.4 🎛️ Laboratory (§9)

- **Use case**: TX/RX/EME goal, elevation, LNA NF, line loss, surface RMS, zenith attenuation.
- **Dimension sliders** and **result compared with the starting design**: Δ S/N, efficiency, gain, G/T, antenna temperature, S11, taper; ohmic loss, **Tsys** broken down.
- Variant/design pattern with the −10 dB points; efficiency vs f/D.
- **💡 Advice** in plain words, **🔬 Sensitivity**, **🤖 Automatic optimisation**.
- **🎯 Fabrication tolerances and yield** (Monte Carlo), critical dimensions, tolerances in the PDF drawing, **🛡️ Robust optimisation**.

### 3.5 📈 Simulation & S11 · 🌐 3D pattern · 🧊 3D model (§10–§12)

- **S11** over the band (smooth-walled feeds), **mode content** at the aperture, E/H **pattern** with −10 dB and dish rim, **efficiency vs f/D** broken down, phase centre, HPBW, sidelobe, theoretical and real gain, **G/T**.
- Use of the **openEMS full-wave pattern** instead of the fast one.
- **3D pattern** with adjustable dynamic range; **3D model** of the real solid with a quarter cut.

### 3.6 🔩 Assembly · 🔲 WR plate · 📄 Drawing & STEP (§13–§15)

- Five **assembly schemes**, metric or UNC screws, **Advanced** menu with every hole, thread, counterbore, screw, pin, plate size and thickness; **section of the stack** and **live 3D** with warnings; **🔍 3D detail of the plate – feed coupling** with the threads, plate counterbores on the waveguide side, view from above or **from below (waveguide side)** and hole check.
- **λ/4 plate**: polarisation, circular-guide Ø, cutter radius, version optimised with openEMS, views, plate **PDF** and **STEP**.
- Feed **PDF drawing** (dimensioned section, table of dimensions, title block, sheet of the drilled flange, tolerance table), **STEP**, **STL**, **JSON parameters**, **openEMS script** and **CST macro** with an estimate of cells, RAM and run time.

### 3.7 🖥️ Full-wave openEMS (§16)

- Guided **① Installation** (Windows), check of the Python bindings and of the Python version, notice of new versions.
- **② New analysis**: single, mesh convergence, parameter sweep; cells per λ in the feed and in air, grading, symmetry, full sphere, E field for ParaView, calibrated estimate of cells, RAM and run time, geometry preview; check box **Include λ/4 plate + WR waveguide (complete assembly)** to simulate WR waveguide, plate and feed together.
- **③ Simulations**: status, log, stop, open folder, delete.
- **④ Results**: S11, patterns, efficiency, gain, G/T, phase centre, comparison between simulations, convergence check, HTML report, upload of a `results.json` from another PC.
- **⑤ Space mapping**: openEMS corrects the fast model until the full-wave result stops improving.

### 3.8 📦 Project outputs · 🧪 Measurements vs simulation · ℹ️ Credits (§17–§19)

- Eleven **documents** to choose from (PDF, CSV, JSON, STEP/STL, scripts; the plate as PDF + STEP), a **ZIP** with everything, automatic copy to the **output folder** with **📂 Open the folder**, **📂 Open a project file**, **🌐 Projects from the public repository**, **📊 Compare projects**.
- Measured **① S11 / VSWR** (Touchstone or CSV) with cable correction; measured **② Radiation pattern**; **③ Sun and cold sky** (antenna temperature and efficiency from the measurement); **④ Pattern from CST / HFSS / GRASP**; practical measurement guide; measurements saved in the project.
- **Credits**: author, GPL v3 licence, contributors, technical sources, dish data, libraries.

## 4. Installation, start-up and updates

### 4.1 Windows (recommended)

1. Open the **Releases** page of the GitHub repository **IZ0JNY/FeedLab** and download the latest version.
2. Choose one of the two packages:
   - **Installer** `FeedLab-Setup-x.y.z.exe` — no administrator rights needed; FeedLab appears in the Start menu with two entries: **FeedLab** (its own window) and **FeedLab (in the browser)**. The **language** is chosen during installation.
   - **Portable** `FeedLab-x.y.z-portable.zip` — extract it to any folder and double-click `FeedLab.bat`. It installs nothing; the language follows Windows and can be changed in the sidebar.
3. Optional: check the downloaded file against `SHA256SUMS.txt`, published with the release.

**SmartScreen warning.** As long as the installer is not digitally signed, Windows **SmartScreen** may say "Windows protected your PC": click **More info → Run anyway**. From 0.4.33 signing is prepared: when the certificate arrives (SignPath Foundation), `FeedLab-Setup-x.y.z.exe` will be signed with a verified publisher and the warning will go away. The portable zip and the AppImage are not signed.

FeedLab opens in its own window (Microsoft Edge WebView2, included in Windows 10 and 11). Without WebView2 it opens in the default browser.

**Updating.** Installing a new version over the old one updates the existing installation: same folder, same Start-menu entries. Settings, projects and openEMS simulations are kept (§4.6). From 1.0.2, if FeedLab is already installed the installer says so and asks whether to overwrite it: only the program files are replaced, the **output** folder with your projects stays as it is.

### 4.2 Linux (AppImage)

Every release also contains `FeedLab-x.y.z-x86_64.AppImage`, with Python and all the libraries inside:

```
chmod +x FeedLab-x.y.z-x86_64.AppImage
./FeedLab-x.y.z-x86_64.AppImage
```

The native window uses GTK/WebKit2 (present in almost every desktop distribution); if they are missing, FeedLab opens in the browser.

### 4.3 From the sources (Linux, macOS, Windows)

```
pip install -e .
feedlab-gui
```

Python 3.10 or newer is required. Alternatively `streamlit run feedlab/app.py` opens the interface in the browser.

### 4.4 Versions

From **1.0.0** FeedLab is a stable version: it does not expire and has no usage limits; it is free software under the GPL v3 licence. Earlier versions (up to 0.4.35) were labelled BETA TEST. The version number is at the top of the sidebar and in the ℹ️ Credits tab.

### 4.5 New versions

At every start FeedLab asks GitHub for the latest release. If there is a newer version, the **🆕 New version available** window opens with **what's new** (in your language) and the **⬇️ Download the new version** button. At any time you can press **🔄 Check for updates** in the sidebar: it answers with the new version, with "You already have the latest version.", or with the exact reason why GitHub does not answer.

GitHub's certificate is checked by **the operating system**, as the browser does: the check also works with antivirus programs that inspect HTTPS connections. No personal data is sent.

### 4.6 Where FeedLab keeps its data

| What | Where |
|---|---|
| Settings, current project saved automatically, log | configuration folder: `%APPDATA%\FeedLab` on Windows, `~/.config/FeedLab` on Linux |
| openEMS simulations (one folder per simulation) | *Documents\FeedLab\openEMS*; each simulation opens with **📂 Open folder** in ③ Simulations |
| openEMS installed by the guided procedure | `%LOCALAPPDATA%\Programs\openEMS` (proposed, can be changed) |
| Files generated in 📦 Project outputs (PDF, STEP, STL, ZIP) | `output\<file name>` folder inside the FeedLab folder (on Linux next to the .AppImage file); if it is not writable, *Documents\FeedLab\output* (§17.1). You can also download them with the ⬇️ buttons |

The **open project** is saved automatically, in the background, every time it changes: **EMELab** (the twin program for EME link budgets) also reads it with its *Take from FeedLab* button.

## 5. The screen at a glance

![FeedLab at start-up: no default choice]({IMG}/s01_start.jpg)

### 5.1 Sidebar and tabs

The window has two parts:

- the **sidebar** on the left: band, material, waveguide, feed base and the service buttons;
- the **tabs** at the top, to be used from left to right. The tab bar wraps onto several rows, so every tab is visible without scrolling.

| Tab | What you do there | Chapter |
|---|---|---|
| 🧭 **Guided procedure** | choose dish, goal, workshop and illumination; FeedLab ranks the suitable feeds | §7 |
| 📐 **Feed design** | see and edit every dimension; wall and base thickness; CNC outer profile | §8 |
| 🎛️ **Laboratory** | variants, Δ S/N, noise budget, sensitivity, optimisation, tolerances | §9 |
| 📈 **Simulation & S11** | S11, modes at the aperture, pattern with −10 dB angle, efficiency, phase centre, G/T | §10 |
| 🌐 **3D pattern** | radiation pattern of the feed in 3D | §11 |
| 🧊 **3D model** | the solid of the feed, with the drilled base, rotatable | §12 |
| 🔩 **Feed + matching plate assembly** | how feed and plate are fixed to the external waveguide | §13 |
| 🔲 **WR plate** | λ/4 plate to the WR waveguide: aperture, thickness, views, PDF and STEP | §14 |
| 📄 **Drawing & STEP** | PDF drawing, STEP, STL, openEMS and CST scripts | §15 |
| 🖥️ **Full-wave openEMS** | optional full-wave check | §16 |
| 📦 **Project outputs** | documents, project file, public projects, comparison | §17 |
| 🧪 **Measurements vs simulation** | your measurements over the simulation | §18 |
| ℹ️ **Credits** | author, licence, contributors, sources | §19 |

### 5.2 No default choice (except the material)

**At start-up there is no default choice**, except the **feed material**, which starts as **Aluminium 6082/6061 T6** (since 0.4.34; change it whenever you like, and an opened project keeps its own). Until you choose **frequency**, **dish** and **feed type**, the tabs show a short message such as "To start, select: band, dish", with what is missing and where to choose it. This way no result ever comes from a value you did not decide.

### 5.3 The invitation to validate

Every **5 changes** to the design (dimensions, material, illumination, base, assembly…) a notice appears for a few seconds inviting you to run a simulation in the 🖥️ Full-wave openEMS tab: it is slower but more accurate than the fast simulator, validates the data and shows whether the two results converge. It is only a reminder.

### 5.4 An interface that answers at once

The heavy calculations (mode matching, 3D models with OpenCascade, the complete project for the automatic save) are **cached** and recomputed only when the data they depend on change; the project is saved in the background.

From 0.4.33, in many parts of the app a click or a slider **updates only that part**, not all 13 tabs: in the Laboratory the 🔬 Sensitivity, 🤖 Automatic optimisation and 🎯 Fabrication tolerances and yield sections and the robust optimisation; the **Dynamic range (dB)** slider of the 🌐 3D pattern; the **Quarter cut** box of the 🧊 3D model; the simulator scripts in Drawing & STEP; **📊 Compare projects** and the whole **🧪 Measurements vs simulation** tab. The real 3D models (drilled base, square base, plate) are not recomputed at every click if the geometry does not change. **Apply the optimum to the design** and **Apply the robust design**, instead, refresh the whole page, so drawing, STEP and openEMS use the new dimensions at once.

While a calculation is running, Streamlit's indicator appears at the top right; the long calculations (feed search, tolerances, optimisation) have their own waiting message.

## 6. The sidebar, field by field

![Sidebar after choosing band, material, dish and feed]({IMG}/s02_sidebar.jpg)

### 6.1 Design

| Field | What it is | Notes |
|---|---|---|
| **📡 FeedLab 0.4.34** | program name and **version**, at the top of the sidebar | (0.4.34) the version sits next to the name, at the same size: quote it when you report a problem |
| **Band** | operating frequency | 10.368, 24.048, 47.088, 76.032, 122.25, 134.928 GHz, or **Other frequency…** (field **Frequency (GHz)**, 10–140 GHz, to the MHz) |
| **λ** | free-space wavelength | every "in λ" value in FeedLab refers to it |
| **Dish / Feed** | summary of the dish (offset or prime focus, D, f/D, opening angle) and of the feed | appears once chosen |
| **ℹ️ About materials** | comparison table of the materials | see §6.2 |
| **Feed material** | the metal or plating of the feed, in alphabetical order; at start-up **Aluminium 6082/6061 T6** | sets conductivity σ and roughness → ohmic losses and noise; below: σ, **skin depth δ** at your frequency and a practical note (§22.1) |
| **Rectangular waveguide** (from 47 GHz: **Waveguide, round flange**) | the WR waveguide the feed is fixed to through the λ/4 plate | only the waveguides of the band: 10 GHz **WR-90** or **WR-75**, 24 GHz **WR-42**, 47 GHz **WR-22** or **WR-19**, 76 GHz **WR-12** or **WR-10**… Sizes the plate, the drilling and the square base (from 47 GHz round MIL flange and round base) |
| **Feed base** | **Circular** or **Square** | square (default at 10 and 24 GHz) only for standard square flanges: side equal to the flange (WR-90 41.40 mm, WR-75 38.30 mm, WR-42 22.41 mm); it widens by itself if holes or counterbores need it. With round flanges (from 47 GHz) the base is circular |

### 6.2 About materials

![About materials: comparison with coloured-dot ratings]({IMG}/s03_materials.jpg)

For each material the window shows conductivity, roughness, density and **losses relative to copper**, then coloured-dot ratings (red = poor … green = excellent) for **machinability**, **price**, **availability**, **weather resistance** and **treatments** (silver plating, gold plating, protection), with **pros** and **cons** in plain words. The chosen material is highlighted in yellow. Materials carrying the name of an online CNC service (JLCCNC, PCBWay, Weerg) are those that service machines, with its standard finish.

### 6.3 Service buttons

| Button | What it does |
|---|---|
| **Lingua / Language** | Italiano or English; chosen in the installer, here it is mainly for the portable version. The whole interface, the PDFs and the messages change language |
| **ℹ️ Credits** | author, version and every source (like the Credits tab) |
| **🔄 Check for updates** | asks GitHub whether there is a newer version (§4.5) |
| **📖 Manual** | downloads this manual as a PDF in the chosen language |
| **🐞 Report a problem** | opens the GitHub issue page with version, feed and band already filled in |
| **🩺 Diagnostic info** | (0.4.33) opens a window with a text ready to copy (see below) |
| **openEMS (optional)** | "✅ ready" if openEMS and its Python bindings work, otherwise it points to the Full-wave openEMS tab |
| **⏻ Close FeedLab** | browser version only: stops the program (running openEMS simulations go on) |

### 6.4 Diagnostic info and error log (0.4.33)

![The «🩺 Diagnostic info» window: text to copy, save as a file or paste into the bug report]({IMG}/s40_diagnostics.jpg)

**🩺 Diagnostic info** opens a window with a text ready to copy (📋 icon at the top right of the box) containing:

- FeedLab version, operating system, Python and package versions (numpy, scipy, streamlit, cadquery…);
- openEMS: version, folder, last 3 simulations with their status, any error and the last lines of the log;
- current project: feed, frequency, material, f/D and diameter of the dish;
- the last 60 lines of the log file.

In the window: **💾 Save as file** (.txt), **📂 Open the log folder**, **🐞 Report a problem** (the GitHub page has a "Diagnostic info:" line where you paste the text). **FeedLab sends nothing by itself**: you copy the text.

**The log.** Every error, including those the interface shows only as a short message or not at all and those of background processes, goes to `FeedLab/logs/feedlab.log` in the configuration folder: `%APPDATA%\FeedLab\logs` on Windows, `~/.config/FeedLab/logs` on Linux. The file rotates at 1 MB and keeps 3 old copies.

## 7. 🧭 Guided procedure

![Guided procedure with a catalogue dish]({IMG}/s04_wizard.jpg)

The tab has three columns: **dish** (left), **options** (centre) and **dish summary** (right).

### 7.1 Catalogue dish

Choose **Commercial catalogue (datasheets)**, then **Manufacturer** and **Model** (in alphabetical order). The catalogue contains **36 dishes from 11 manufacturers**:

| Manufacturer | Models |
|---|---|
| Channel Master | 1 m · Type 123 1.2 m · Type 243 2.4 m (Andrew / Skyware) |
| Dish Network | 18" |
| Edmund Optics | 12", 18", 24" paraboloids (prime focus) |
| Fracarro | RO125AP |
| Fuba | DAA 650 · DAA 780 · DAA 850 · DAA 110 · DAL 800 |
| Gibertini | OP 65 XP · OP 75 XP · OP 85 XP · OP 100 XP · OP 75 LN · OP 85 LN · OP 125 L · OP 150 S · OP 150 L |
| Kathrein | CAS 60 · CAS 90 · CAS 120 · CAS 180 |
| Prodelin | 1.2 m Series 1123/1125 · 1.8 m Series 1183/1184 · 2.4 m Series 1250/1251 |
| RCA | DSS 18" |
| SHF Microwave | 300 mm f/D 0.6 (prime focus) |
| Triax | TDS 80LG · TDS 80A · TDS PRO 65 · TDS PRO 80 · TDA 64 |

Below the model you find the **source** of every figure and a table: type (offset or prime focus), outer size, active area, manufacturer's f/D, **focal length** (and where it comes from), offset angle, required illumination, declared efficiency, gains at the datasheet frequencies, LNB collar and material.

**Kathrein CAS (0.4.33).** The CAS dishes are not square reflectors: the **CAS 120** measures 1234 × 1335 mm (technical data of the Kathrein manual), with a focal length of ≈ 747 mm (f/D 0.61 on the width) and a 22.4° offset **estimated** from the axes with the same rule used for the Channel Master 243 (lower rim on the axis). The **CAS 90** has a diameter of 987 mm and the datasheet gains; for the CAS 60 and CAS 180 the long axis is estimated with the ratio of the CAS 120 and the focal length has to be measured. Estimates are marked as such in the table.

**I measured my dish.** Tick the box to enter **long axis**, **short axis** and **maximum depth** (up to 12 m): your measurements are more accurate than many datasheets. If the **focal length is not published**, the table says so and the box is already ticked: stretch a string across the rim along the long axis and measure the maximum depth from the string to the surface.

### 7.2 Custom dish

| Dish type | Available data | Fields |
|---|---|---|
| **Offset (TV/sat)** | Diameter + f/D (as in datasheets) | diameter / width, offset f/D (f / width) |
| | Reflector measurements (axes + depth) | long axis, short axis, maximum depth |
| | Diameter + focal length | projected diameter, focal length of the parent paraboloid, distance axis → lower rim |
| | Diameter + illumination angle | projected diameter, required illumination angle (total °) |
| **Prime focus** | f/D | diameter, f/D |
| | Depth at the centre | diameter, depth |

Offset dishes are treated as an **equivalent circular aperture** with the equivalent f/D seen by the feed.

### 7.3 Dish summary

The right-hand column shows the **f/D** (equivalent for offset dishes), the **opening angle** seen from the focus, the **diameter in λ**, the beam **HPBW**, the **gain at 60 %** efficiency and the **Ruze loss** for the **Surface accuracy RMS (mm)** you enter (0.2 mm by default).

### 7.4 Options

| Field | Choices | What changes |
|---|---|---|
| **Polarisation** | Linear · Circular | circular adds a polariser (septum or dielectric) to the advice |
| **Goal** | Maximum gain (TX/terrestrial) · **Maximum G/T (RX, EME, sun)** — default · Maximum RX performance (minimum noise) | G/T and RX design the feed for a slightly larger f/D (softer edge illumination: less spillover and less ground noise); RX also prefers feeds with low side and back lobes |
| **Workshop tools** | Lathe / CNC · Sheet metal and soldering only | with sheet metal, open waveguide and W2IMU are preferred |
| **Fast-simulation estimate** | yes / no | runs mode matching on every candidate (~20 s): the ranking uses the computed pattern instead of the tabulated one |
| **Dish illumination** | **Automatic (recommended)** · Edge taper chosen by me | see §7.5 |
| **Edge taper (dB)** | 6–25 dB, default **10 dB** | active with "Edge taper chosen by me" |

### 7.5 Dish illumination

![Dish illumination: profile, illuminated dish in 3D, spillover and taper]({IMG}/s05_illumination.jpg)

The **edge taper** says how much weaker the signal at the rim of the dish is than at the centre: it is the sum of the feed pattern at that angle and the space loss, because the rim is farther from the focus than the vertex.

- **Automatic**: the feed is designed for the chosen goal; the box shows the resulting taper (for example about 12.8 dB on an f/D 0.69 dish with the G/T goal).
- **Edge taper chosen by me**: you set the taper; FeedLab designs the feed for the f/D that gives it.

**The illumination really changes the feed.** Every tab builds the feed for the resulting **design f/D**, updated at once when you move the taper. Feed design shows it in words: "Designed for f/D 0.65: edge taper 10.0 dB on the dish (f/D 0.69)".

The **☀️ Dish illumination** box shows:

- the **illumination along the diameter**, with the −3 and −10 dB lines;
- the **illuminated dish** in 3D (bright = more signal, −3/−10 dB rings, feed at the focus and illumination cone);
- the **spillover**, the **illumination (taper) efficiency** and their product;
- the **area within −3 and −10 dB** and the **design f/D**.

| Edge taper | Typical use |
|---|---|
| 8–10 dB | maximum gain, terrestrial TX; more spillover |
| 10–12 dB | the classic optimum: about 81–82 % (spillover efficiency × illumination) |
| 12–16 dB | more G/T: EME and RX, less ground noise, slightly less gain |
| > 16 dB | very soft illumination: a good part of the surface is wasted |

The model uses a cos^q feed pattern (Balanis, Kildal); blockage, phase errors and losses are in the Simulation tab.

### 7.6 Find the best feed

Press **🔎 Find the best feed**: FeedLab tries every feed suited to dish, goal, workshop and illumination and ranks them.

![Ranking of the candidate feeds]({IMG}/s06_ranking.jpg)

| Column | Meaning |
|---|---|
| **Feed** | name of the feed (author after the comma) |
| **Estimated η %** | efficiency on your dish: illumination × spillover × phase × cross-pol × blockage |
| **Feed's optimum f/D** | where this feed would perform best |
| **Size Ø mm** | blockage diameter (it matters on prime-focus dishes) |
| **Why / Caution** | reasons for the choice and limits, for example "check with openEMS" |

Choose the feed in **Feed to design** and press **➡️ Use this feed**: the feed is set and every tab uses it. You can also choose any feed directly in Feed design, without going through the ranking.

### 7.7 Feed types

| Feed | Range | Notes |
|---|---|---|
| **Axial Corrugated Feedhorn CT1DMK**, parametric calculation OE2IGL | 10–76 GHz, f/D 0.33–0.9 (offset ≤ 0.8) | axial slots (OE2IGL v1.4); nearly identical E/H patterns; check with openEMS |
| **Chaparral 3 rings** | prime focus f/D < 0.33 | coaxial rings: check with openEMS |
| **Dual-Flare** | f/D 0.6–0.9, EME | step + cone + phasing cylinder + second cone; verified with openEMS at 24 GHz |
| **Dual-mode 'optimum' Skobelev**, W1GHZ | f/D > 0.9 | check full-wave before building |
| **Large W2IMU flare 30°**, W1GHZ/W1FKF | offset f/D 0.65–0.85, 47–241 GHz | 30° flare (W1GHZ/W1FKF) |
| **Open circular waveguide (coffee-can)** | small, deep dishes, f/D 0.25–0.4 | minimum blockage; beyond 0.95λ squint |
| **Pickett-Potter** | f/D 0.5–0.95, also above 76 GHz | TM11/TE11 ≈ 15 % (WA6KBL) |
| **VE4MA / Super-VE4MA (choke)** | prime focus f/D 0.35–0.45 | choke: check with openEMS |
| **W2IMU dual-mode** | offset / f/D 0.5–0.95 | W1GHZ rules |
| **W2IMU Dual-Mode Feedhorn**, parametric calculation OE2IGL | offset / f/D 0.5–0.95 | OE2IGL parametric calculation from the opening angle |

**Feeds optimised for one specific f/D.** Feeds optimised with openEMS for a particular f/D are not separate feed types: they are **project files** in the `projects/` folder of the repository, with PDF drawing and STEP model (for example f/D 0.4 at 10 and 24 GHz, 3 and 3.7 m dishes: corrugated, Chaparral, VE4MA, W2IMU, with the openEMS results stored in the file). They open from **📦 Project outputs → 🌐 Projects from the public repository** (§17.4) or with **📂 Open project**, and set feed, dish and dimensions in one go. A 0.4.28 project with «Feed 0.4 f/D» opens as Axial Corrugated with its dimensions.

## 8. 📐 Feed design

![Feed design: editable dimensions and dimensioned section]({IMG}/s07_design.jpg)

### 8.1 Dimensions

| Field | Meaning |
|---|---|
| **Feed type** | every feed, in alphabetical order; changing it here is the same as "Use this feed" |
| **Wall thickness (mm)** | metal wall of the feed (proposed from the band, never less than 2 mm) |
| **Feed base thickness (mm)** | empty = **automatic** (as much as holes and threads need); minimum 1 mm. Threads and screw lengths adapt |
| **Internal dimensions** | they depend on the feed. Every field has the name of the dimension in your language and the symbol shown on the section (e.g. «cone length · flare_length»); **lengths in blue, diameters in green, flare angles in red** |
| **input_length** | lengthens the straight input waveguide: longer feed, same performance (useful to make room for the screws) |
| **Flare angles** | changing an angle recomputes the cone length; the diameters stay |
| **Apply changes** | **every** change, including wall and base thickness, is applied only when you press this button |
| **Reset design** | back to the dimensions of the design rule |

### 8.2 Section and notes

On the right you find the **axial section** of the feed with every dimension, the **total length**, the **size**, the **recommended tolerance** for the band, the notes of the design rule (open **Design rule data** for the starting values) and the line **"Designed for f/D …"** that comes from the illumination (§7.5). The base holes are chosen in the **🔩 Assembly** tab (§13).

Next to the side section there is the **View from the mouth** (1.0.2): the feed seen from its aperture, with the diameters as circles.

**Which dimension is which (1.0.1).** Hover over a dimension field on the left (for example «cone 1 length · L1»): the matching part turns **orange** on the drawing, in both halves of the section, and the field gets an orange outline; there is no text covering the part on the drawing. The other way round, hovering over the drawing shows a box with the **dimension's name** and its **value**, and lights up the field to edit. The drawing stays in view while you scroll through the fields further down. This works for every feed with an axial section.

![Mouse on a dimension field: the part turns orange on the section]({IMG}/s50_design_hover.jpg)

![Mouse on the drawing: name and value of the dimension]({IMG}/s51_design_hover_plot.jpg)

> **openEMS reminder.** If you change a dimension by more than 5 % or an angle by more than 2°, a note suggests checking the feed with openEMS. It is only advice: the fast solver remains valid, but far from the published rules a full-wave confirmation is wise.

### 8.3 CNC machining of the outside (optional)

![Options for CNC machining of the outside]({IMG}/s08_cnc.jpg)

| Field | Choices | Effect |
|---|---|---|
| **Outer profile** | Constant wall · Option 1: solid up to the end of the 1st cone · Option 2: outside without recesses | simpler and cheaper on the lathe or CNC; metal is only added outside |
| **Outer fillet radius (mm)** | 0 = sharp edges | rounds the outer edges; it shrinks by itself where the wall would become too thin |

The **inside never changes**: the electrical performance stays the same.

## 9. 🎛️ Laboratory

The Laboratory is where you play with the feed: move the dimensions and see at once whether the link gets better or worse.

![Laboratory: use case and feed dimensions]({IMG}/s09_lab.jpg)

### 9.1 Use case

Open **Use case (dish, receiver, sky)**:

| Field | Meaning |
|---|---|
| **Goal** | TX — maximum gain · RX — maximum G/T (weak signals) · EME — gain + G/T (own echoes) |
| **Elevation** | antenna elevation: it matters for ground noise and the atmosphere |
| **LNA NF (dB)** | noise figure of the preamplifier |
| **Feed→LNA/PA line loss (dB)** | loss of waveguide, relay and transitions before the LNA |
| **Surface RMS (mm)** | accuracy of the dish surface (Ruze) |
| **Zenith att. (dB)** | atmospheric attenuation at the zenith |

The use case also applies to the documents of **📦 Project outputs**.

### 9.2 Result compared with the starting design

![Result of the variant and system temperature]({IMG}/s10_lab_result.jpg)

Move the sliders in **Feed dimensions**: FeedLab recomputes **Δ S/N**, efficiency, gain, **G/T**, antenna temperature, S11 and edge taper, and compares them with the starting design.

| Goal | Δ S/N |
|---|---|
| TX | ΔG |
| RX | Δ(G/T) |
| EME | ΔG + Δ(G/T) (the echo goes through the antenna twice) |

Below the values you find:

- the **ohmic loss** of the feed in the chosen material and the noise it adds;
- the **system temperature**: **Tsys = antenna temperature attenuated by the losses + noise of the losses (feed + line) + preamplifier**, and G/T = G − 10·log10(Tsys). Example at 10 GHz: with a 1 dB NF the preamplifier adds 75 K, with 2 dB 170 K; on a cold dish (antenna ~20–40 K) Tsys almost doubles and G/T drops by about 2.5–3 dB. That is why a good LNA matters so much;
- **spillover**, **illumination**, **phase**, **polarisation**, **blockage** and position of the **phase centre**.

The **pattern** (variant solid, design dashed) shows the **−10 dB points** in the E and H planes and the **dish rim**, with the angles in the subtitle (for example "−10 dB: 66.3° (E) / 71.3° (H) · dish: 79.6°"). The **efficiency vs f/D** chart has ticks every 0.1 and a dashed line at your dish.

### 9.3 Advice

![Advice in plain words]({IMG}/s11_lab_advice.jpg)

**💡 Advice** turns the numbers into sentences: for example "the rim is under-illuminated: a smaller aperture raises the efficiency", or "S11 gets worse: go back towards the design value". **✅ Apply these dimensions to the design** copies the variant into Feed design (and therefore into drawing, STEP, openEMS…).

### 9.4 Sensitivity

![Sensitivity: what happens when each dimension changes]({IMG}/s12_lab_sens.jpg)

**🔬 Sensitivity** → **Compute sensitivity (≈ 7 points per dimension)**: for every editable dimension FeedLab computes how the result (Δ S/N, S11) changes when it moves around its current value. Steep curves mark the critical dimensions, flat ones the dimensions you can machine with wide tolerances.

### 9.5 Automatic optimisation

![Automatic optimisation]({IMG}/s13_lab_opt.jpg)

In **🤖 Automatic optimisation** choose the **Dimensions to optimise**, the **Maximum evaluations** and the maximum accepted **S11**, then press **Optimise for: …** (the goal of the use case). At the end you see the optimum dimensions, the gain in Δ S/N and the S11; **Apply the optimum to the design** carries them into Feed design.

Dimensions that can be optimised, per feed type:

| Feed | Dimensions |
|---|---|
| Open circular waveguide | guide Ø, length |
| W2IMU dual-mode | aperture Ø B, phasing length C, flare half-angle, input Ø A |
| W2IMU, OE2IGL | aperture Ø B, length C, flare half-angle, input Ø A |
| Large W2IMU | aperture Ø B, length C, flare half-angle |
| Skobelev · Pickett-Potter | aperture Ø, flare half-angle, Ø after the step |
| Dual-Flare | aperture Ø, phasing-cylinder Ø, phasing length, cone 2 length, Ø after the step, cone 1 half-angle, cone 2 half-angle |

### 9.6 Fabrication tolerances and yield

![Fabrication tolerances: yield and critical dimensions]({IMG}/s14_lab_tol.jpg)

| Field | Meaning |
|---|---|
| **Machining tolerance ± (mm)** | your workshop's tolerance (proposed from the band) |
| **Distribution of the dimensions** | Uniform within ±t (conservative) · Normal, ±t = 3σ (capable CNC) |
| **Allowed loss (dB)** | how much S/N you are willing to lose |
| **Maximum S11 (dB)** | the worst acceptable S11 |
| **🎲 Analyse tolerances (≈ 20 fast simulations)** | Monte Carlo: FeedLab builds many feeds "as they will come out of the workshop" and simulates them |

![Tolerances: critical dimensions and the tolerance each one needs]({IMG}/s15_lab_tol2.jpg)

The result gives the **yield** (how many parts stay within the allowed loss and S11), the mean loss, the spread, the worst S11 and the **critical dimensions**, with the tolerance each one needs. Then:

- **📄 Use these tolerances in the PDF drawing** adds the table of critical tolerances to the feed drawing (§15);
- **🛡️ Robust optimisation** looks for dimensions that stay good *within the tolerances* (it maximises mean − k·σ instead of the nominal value alone); **Apply the robust design** carries them into Feed design.

## 10. 📈 Simulation & S11

![Fast simulation: S11 and mode content]({IMG}/s16_sim.jpg)

### 10.1 Controls

| Control | Meaning |
|---|---|
| **Analysis band ± %** | width of the sweep around the operating frequency (1–20 %, default 6 %) |
| **Frequency points** | 5–41 (default 15) |
| **Modes (accuracy)** | 8, 12, 16 or 24 modes in the mode matching: more modes = more accuracy, more time |

### 10.2 S11 and modes

- **S11 at the TE11 input (mode-matching estimate)** over the band, with a line at the operating frequency; below it, S11 and return loss at the operating frequency and the computing time. The transition from the WR is not included: it is the λ/4 plate (§14).
- **Mode content at the aperture** relative to TE11: TE11, TM11, TE12… For Pickett-Potter and Skobelev FeedLab compares the TM11/TE11 power ratio with the 15 % given by WA6KBL.

### 10.3 Pattern and efficiency

![Feed pattern with the −10 dB points and the dish rim]({IMG}/s17_sim_pattern.jpg)

The **feed pattern** shows the E and H planes, the **−10 dB points** (diamonds) and the **dish rim** (green dashed line), with "−10 dB: …° (E) / …° (H) · dish: …°" below the title. If the −10 dB angle is close to the opening of the dish, the edge taper is about 10 dB plus the space loss.

If you loaded an openEMS result (§16.5), the box **Use the loaded openEMS full-wave pattern** replaces the fast pattern with the full-wave one in every calculation of the tab.

![Dish efficiency vs f/D, phase centre, G/T]({IMG}/s18_sim_eff.jpg)

| Result | Meaning |
|---|---|
| **Dish efficiency vs f/D** | total, spillover, illumination, phase, cross-pol; ticks every 0.1; dashed line = your dish |
| **η on your dish** | efficiency at the real f/D |
| **Edge taper** | from the computed pattern |
| **Feed's optimum f/D** | with the efficiency it would give |
| **Phase centre** | position relative to the aperture: it is the point to put at the focus |
| **Dish HPBW, HPBW E/H, first sidelobe** | from the illumination of this feed |
| **Theoretical gain** | and "real ≈", 13 efficiency points lower, as on real dishes |

The **G/T (prime focus, W1GHZ 2014 model)** box asks for **Elevation**, **Receiver NF** and **Zenith atmospheric attenuation** and gives sky, antenna and receiver temperature, **Tsys** and **G/T**, with the effect of 1 dB more NF.

### 10.4 Choke, ring and corrugated feeds

For feeds with coaxial rings or chokes (**VE4MA / Super-VE4MA**, **Chaparral**) and with slots (**Axial Corrugated**) the fast simulation is not available: the tab says so and shows the design-rule data. The Guided-procedure ranking uses the efficiency published by the author. For these feeds **openEMS** (§16) is the reference: the validation page (§23) shows that the fast models tried underestimate them by 13–14 points.

## 11. 🌐 3D pattern

![3D radiation pattern of the feed]({IMG}/s19_lobe3d.jpg)

The normalised **3D radiation pattern** of the feed, coloured in dB. The **Dynamic range (dB)** slider (from −60 to −15, default −35) sets the lowest level shown: with −20 you see the shape of the main lobe, with −50 also the side and back lobes. Axes: x = E plane, y = H plane, z = towards the reflector. You can rotate, zoom and save the image with the mouse (camera icon at the top right of the chart). Open the Simulation & S11 tab first.

**3D views (1.0.2).** Every 3D view in FeedLab uses an **orthographic projection**: no perspective effect, round parts stay round and the proportions are the real ones. When it opens, the whole part fills 90% of the frame.

## 12. 🧊 3D model

![3D model of the feed with a quarter cut]({IMG}/s20_model3d.jpg)

The **real solid** of the feed, the same as in the STEP and STL: inner and outer profile, circular or square base with holes, threads (at the tap-drill diameter) and counterbores. The colour follows the material. **Quarter cut (see inside)** removes a quarter of the part to show steps, cones and slots. Axis z = 0 at the input flange.

## 13. 🔩 Feed + matching plate assembly

This tab decides **how the feed and the λ/4 plate are fixed to the external waveguide stub**: the WR-90, WR-75 or WR-42 flange of your relay or LNA, or a round MIL flange from 47 GHz up. The plate and the feed base always have **the same hole pattern as the standard flange**, in the same position.

![Assembly: scheme, section of the stack and holes]({IMG}/s21_mount.jpg)

### 13.1 Screws and scheme

**Screws**: **Inch (UNC)**, the default from 1.0.2 because standard flanges are in inches, or **Metric (M)**. With metric FeedLab proposes the screw that fits the standard holes of the flange: WR-90 M4, WR-75 … WR-34 M3, WR-28 and all round flanges from 47 GHz M2.5 (an M3 does not fit 3.05 mm holes). The hole diameters stay those of the standard flange. Below the Ø field the reference screw appears, for example «Ø3.10 mm · clearance hole for M2.5 screws»; only with UNC screws inches too: «Ø3.10 mm (0.122") · clearance hole for 4-40 UNC screws». Every other size in the app stays in mm. Then choose the **Assembly scheme**: from **1.0.3** the best scheme for your flange is marked **— recommended** and a green box explains why (square flanges: plate screwed to the base; round flanges: waveguide screws threaded into the base + pins).

| Scheme | How it is assembled | What FeedLab sets |
|---|---|---|
| **Screws from the feed side** | the screws enter from the feed side, head in the counterbore of the base, go through base and plate and screw into the waveguide flange | clearance holes in base and plate (flange Ø rounded to the tenth: WR-42 3.07 → 3.1), counterbore in the base |
| **Screws from the waveguide side** | the waveguide screws go through flange and plate and screw into the base | threaded through holes in the base (24 GHz M3, 10 GHz M4…), clearance holes in the plate |
| **Plate screwed to the feed base with counterbored screws (waveguide screwed into the plate)** | the waveguide screws into the plate; 4 socket-head screws (WR-42: M2.5) in the plate counterbores fix it to the base | flange holes threaded M3 6H in the plate, 4 plate → feed screws on the axes (WR-42: at 9.00 mm), blind threaded holes in the feed; at the flange positions the base has **no hole** (default) or **through holes** only as room for the tip of the waveguide screws (1.0.3) |
| **From 47 GHz: screws from the feed side + pins / waveguide screws threaded into the base + pins** | round MIL flange; the flange pins align everything | clearance or threaded holes (4-40 UNC, M2.5 with metric; from 1.0.3 also M2, 3-48 or 2-56, with a warning), pin holes in plate and base |
| **No holes** | fixing is up to you | nothing |

![Scheme with the plate screwed to the feed base]({IMG}/s22_mount_plate.jpg)

On the right, the **section** of the stack (external waveguide flange | plate | feed base | feed) shows where screws, threads and counterbores are, with the screw lengths. From **1.0.3** every part has a **number** explained in the legend at the top right: 1 waveguide flange screw (with its name, e.g. M3 or 4-40 UNC), through hole (white around the screw), threaded hole (thread lines), counterbore for the head, alignment pin (silver), plate → feed screw (purple). With «No holes» the scheme says «no holes: fixing is up to you».

**Recommended screws (1.0.3).** Below the options, a blue box lists for each group of screws the nearest **commercial length** that does not bottom out (ISO 4762 / ASME B18.3; plate → feed screws: 2 × thickness rule), for example «4 × M3×12» or «4 × 4-40 UNC × 5/16" (7.9 mm)». When no commercial length fits exactly, FeedLab proposes the next one with one or two **flat washers** under the head (ISO 7089 / SAE), draws it in 3D and flags it as a warning in the check (§13.5). At 47 GHz with metric screws, when the feed base needs an M2.5 with two washers, the check also suggests the feed-side scheme and the M2 thread with no washers (for example M2 × 8 mm). To compute them FeedLab uses the **Thickness of the external waveguide flange (mm, measure yours)**: measure it on your flange. The 3D detail (§13.4) draws the screws at that length, and tooltips and the «Screw» column of the hole table show the same size.

When you change band, plate and assembly always use the feed's circular waveguide and the WR waveguide of the band chosen now. If one of the two is below cutoff, the error says which one, its cutoff and the minimum size, for example «24.048 GHz is below the cutoff of the feed's circular waveguide: Ø2.50 mm (0.098") has its TE11 cutoff at 70.27 GHz. At 24.048 GHz the diameter must be at least 7.31 mm (0.288")».

Below the 3D views of plate and feed there is the **🔍 3D detail of the plate – feed coupling** (§13.4).

### 13.2 Advanced: every detail

Open **⚙️ Advanced: holes, threads, counterbores, screws, plate**. Each scheme keeps its own settings: you can switch between them without losing them.

![Advanced menu: holes and threads of the base]({IMG}/s23_mount_adv.jpg)

| Field | Default | Limits / notes |
|---|---|---|
| **Thread of the base holes** | 10 GHz M4 (or M3), 24 GHz M3 (M2.5, M2); UNC equivalents; MIL 4-40 | threaded through the whole base thickness |
| **Ø holes in the feed base** | flange hole rounded (WR-42 3.1) | from the screw size + 0.1 to the largest Ø that leaves **1 mm of metal** towards the nearest edge |
| **Counterbore for the screw head (horn side of the base)** | active with "screws from the feed side" | diameter and depth editable (M3: 6.5 × 3.1); the base thickens up to counterbore + 1.5 mm |
| **Flange holes threaded in the plate** | active with the "plate screwed to the feed base" scheme | 6H thread: the waveguide screws into the plate |
| **Ø flange holes in the plate** | as the base | one-millimetre-of-metal rule |
| **4 plate → feed screws (in the 4 free spots)** | active with the "plate screwed to the feed base" scheme | 24 GHz M2.5 or M2, 10 GHz M3 or M4; length = 2 × plate thickness |
| **Screw head** | **Automatic: socket head; on thin plates M2 Phillips pan head** (1.0.3) | at 24 GHz, when less than 0.8 mm would be left under a socket-head counterbore, it uses M2 (2-56 UNC) Phillips pan-head screws ISO 7045, Ø4.0 × 1.6 mm, in a Ø4.4 × 1.7 mm counterbore; by hand: Socket head in a counterbore (ISO 4762), Phillips pan head in a counterbore (ISO 7045; M2.5 with a warning), Flat countersunk Phillips head (ISO 7046) |
| **Plate screw counterbore: diameter / depth** | standard for the head (M2.5: 5.5 × 2.5) | editable |
| **Holes for the alignment pins** | active with MIL flanges | through the plate, 3 mm into the base |
| **Plate outer size (mm, empty = automatic)** | as the flange, larger if the plate screws need it (WR-42 + M2.5: 25.5 mm) | you can type your own (for example 27.86) |
| **Outer corner radius (mm)** | 2 mm (square plates) | |
| **Plate thickness (mm, empty = computed λ/4)** | the computed λ/4 | it changes **only if you set it**; a thicker body has a pocket on the feed side |
| **Feed-base holes at the flange positions** (1.0.3, «plate screwed to the base» scheme) | No hole (the waveguide screws end in the plate) | or **Through holes** (only room for the tip of the waveguide screws); 3D, table, PDF and STEP follow the choice |
| **Thickness of the external waveguide flange (mm, measure yours)** (1.0.3) | standard flange thickness | used for the recommended screws |

![Advanced menu: plate screws, size and thickness]({IMG}/s24_mount_adv2.jpg)

### 13.3 Live 3D and warnings

![Plate and feed with the drilled base in 3D]({IMG}/s25_mount_3d.jpg)

Below, the **plate** and the **feed with the drilled base** in 3D are **updated at every change**, with plate size and thickness and base thickness. FeedLab also checks the assembly and warns you, for example:

- "the screw heads touch the feed body" → lengthen the input waveguide or use screws from the waveguide side; from 1.0.3, when the heads on the feed side would end up inside the horn (for example a WR-12), FeedLab **narrows the outside of the feed** above the base and says so; if no wall is left it warns that the scheme cannot be assembled;
- "deep counterbore" (1.0.3): when the counterbore of the plate → feed screws exceeds 40% of the plate thickness (for example M4: Ø8 × 4.4 in 9.3 mm) FeedLab suggests the flat countersunk head;
- "the feed flare overhangs the screws: an L-shaped hex key is needed";
- "square base widened to keep holes and counterbores inside".

**Holes on hover (1.0.3).** Hovering a hole of the plate or the feed shows a box with the type of hole (**Waveguide flange hole**, **Plate → feed fixing hole**, **Alignment pin hole**), the diameter, the screw and the counterbore or countersink, for example «Ø 3.2 mm through · screw M3 · counterbore Ø 6.5 mm, depth 3.1 mm». **Threaded holes** are drawn with the true thread, coloured as in the detail (orange = waveguide flange, magenta = plate → feed), and the box gives thread, pitch, tap drill and depth: «Threaded M3, pitch 0.5 mm» or «Threaded 4-40 UNC, pitch 40 threads per inch (0.635 mm)». Sizes are in mm; with UNC screws inches too, in brackets. The feed view shows the whole feed, turned with the drilled base up. Over these 3D views the **mouse wheel scrolls the page** and does not zoom: to zoom use **Ctrl + wheel** (⌘ + wheel on a Mac); 🏠 in the chart toolbar goes back to the whole part.

### 13.4 🔍 3D detail of the plate – feed coupling (0.4.34, updated in 1.0.3)

![3D detail: flange, plate and feed base cut through the holes]({IMG}/s45_mount_detail.jpg)

Below the 3D views, FeedLab assembles **external waveguide flange, plate and feed base** and **cuts them through the holes**, so you look inside the stack as in a workshop section. The **threads** of holes and screws are drawn **with their true pitch**:

- in **orange** (**grey** screws) the threads of the screws fixing feed and plate to the **external waveguide**;
- in **magenta** (**purple** screws) those of the screws holding the **plate on the feed**;
- the **dashed axes** of the holes cross every part: a hole that does not line up shows at once.

| Control | What it does |
|---|---|
| **Section** | **Cut-away: flange holes + plate → feed screws or pins** (two cuts at once), **Section through the flange holes**, **Section through the plate → feed screws or the pins**, or **No section (whole parts)** |
| **Screws and pins** | shows or hides screws and pins; turned off, the internal threads of the holes show |
| **Waveguide flange** | shows or hides the flange of the external waveguide |
| **Parts apart (exploded, mm)** | 0–20 mm: moves the parts apart along the axis |
| **Point of view** | **From above** or **From below (waveguide side: plate counterbores)** |
| **See-through parts** (1.0.3) | on by default: waveguide flange, plate and feed base become semi-transparent, screws, threads and pins stay solid with the legend colours (silver pins) |

From **1.0.3** there are two views side by side: the **Cut-away** on the left, **Feed + plate assembled, whole** on the right, the complete feed mounted on plate and waveguide flange, not cut. They share the view direction and height, each at 90% of its frame; the controls apply to both, transparency only to the cut-away. The stretch of feed above the base and of waveguide below the flange are longer, so the assembly reads better.

![View from below, waveguide side: the plate counterbores]({IMG}/s46_mount_detail_below.jpg)

The **From below (waveguide side)** view looks at the stack from the WR waveguide side: you see the plate **counterbores** and the screw heads. Since **1.0.1** the plate is mounted as in the drawing, with **counterbores and λ/4 aperture on the waveguide side**; screws and threads no longer flicker when you rotate the view, and every 3D view starts with the camera further away (even more in the exploded view), so you see the whole part. In any case the view rotates by dragging with the mouse; from 1.0.3 the wheel scrolls the page and you zoom with Ctrl + wheel (⌘ + wheel on a Mac).

![Hole check: flange, plate and feed base compared hole by hole]({IMG}/s47_mount_holes.jpg)

Below, the **hole table** compares flange, plate and base **hole by hole**: position, kind of hole, screw and result. When everything matches it says "The *n* holes line up in waveguide flange, plate and feed base (largest offset … mm) and every screw fits its through holes"; otherwise **Holes to check** with the reason (hole missing in a part, through hole too narrow for the screw). With a scheme without holes the table does not appear.

### 13.5 🏭 Check: ready for production? (1.0.3)

![«Ready for production» check with the result of each item]({IMG}/s53_mount_check.jpg)

Below the recommended screws, the **🏭 Check: ready for production?** box tells you at a glance whether plate and feed can go to the workshop as they are. The same check is on an extra page of the **assembly PDF**.

- **Green, «Ready for production»**: every item is fine.
- **Yellow, «Can be produced, with warnings»**: it can be built, but something needs a look.
- **Red, «Not ready yet»**: at least one problem prevents assembly; for each one FeedLab says how to fix it.

| Item | What it checks | Threshold |
|---|---|---|
| Holes aligned | every hole lines up in waveguide flange, plate and feed base | offset ≤ 0.01 mm |
| Clearance holes | every clearance hole is wider than its screw | clearance ≥ 0.05 mm |
| Threads and tap drills | thread and tap drill match the chosen screw | — |
| Screw length | a commercial length exists with thread engagement ≥ 1 × d and the tip does not come out | — |
| Blind holes | metal remains below the bottom of a blind hole | ≥ 0.8 mm |
| Screw heads | the heads sit in the counterbore and clear of the feed body | — |
| Minimum walls | metal between hole and edge and between two holes | ≥ 0.8 mm from the edge, ≥ 0.6 mm between holes |
| Counterbores | counterbore depth compared with the plate thickness | ≤ 40 % |
| RF interior | the holes do not touch the WR aperture or the circular waveguide | ≥ 0.6 mm from the WR aperture, ≥ 0.8 mm from the circular waveguide |

Each item also says what it measured: in mm, with inches in brackets when the screws are UNC.

## 14. 🔲 WR plate

![λ/4 plate: aperture, thickness and tolerance]({IMG}/s26_plate.jpg)

The **λ/4 plate** connects the feed's circular waveguide to the rectangular WR waveguide (OE2IGL design guide, HB9PZK optimisation). The orientation of the WR sets the polarisation: the E field is parallel to the short side *b*.

| Field | Meaning |
|---|---|
| **Polarisation** | Vertical / Horizontal: rotates aperture and holes by 90° |
| **Feed circular-waveguide Ø** | input diameter of the feed, proposed from the design |
| **Aperture corner radius** | cutter radius in the corners; FeedLab compensates the width (with R2.00 on WR-42 the aperture is 9.50 × 6.21 mm) |
| **Optimised version (b and thickness corrected with openEMS)** | recommended |

**Results**: aperture a × b, **λ/4 thickness** with its critical tolerance (WR-42: ±0.087 mm) and intermediate impedance Z0. The holes come from the **Assembly** tab (a note recalls the chosen scheme).

![Front view with the holes coloured by function and 3D view]({IMG}/s27_plate_views.jpg)

The **front view** colours the holes by function: **black** = waveguide flange holes, **magenta** = plate fixing (counterbore or countersink), **grey** = alignment pins. Next to it, the plate in 3D.

- **📄 Plate PDF drawing**: dimensioned workshop drawing with outer size and half size, hole positions, aperture, radii, hole callouts grouped by function (**WAVEGUIDE FLANGE**, **PLATE FIXING**, **ALIGNMENT PINS**) and a hole table with coordinates and tolerances.
- **🧊 Plate STEP**: the solid for CAD/CAM.

## 15. 📄 Drawing & STEP

![Drawing & STEP: dimensioned PDF, STEP, STL]({IMG}/s28_drawing.jpg)

### 15.1 Drawing and models

| Field / button | Meaning |
|---|---|
| **Material** | written in the title block (proposed: chosen material + "inside polished Ra ≤ …") |
| **Title** | short title of the drawing (e.g. "Dual-Flare 24 GHz") |
| **General machining tolerance ±** | default: the recommended value for the band (§22.2); written in the feed and plate PDFs together with the hole tolerances |
| **File name** | name of the downloaded files, editable |
| **📄 Create PDF** | A4 drawing: dimensioned section, table of dimensions (mm and λ), title block; **sheet 2** = drilled flange; table of critical tolerances if you added it from the Laboratory (§9.6). A preview appears below the buttons |
| **🧊 Create STEP** | solid for CAD/CAM (threads at the tap-drill Ø) |
| **🖨️ Create STL** | for 3D printing |
| **🧾 JSON parameters** | every dimension and setting of the feed |

A green line confirms the active **base drilling** ("Base drilling active for the WR-42 flange …: 4 holes in the PDF, STEP and STL"); if the base has no holes, a notice points to the Assembly tab.

**Hole tolerances in the drawings:** ISO 6H threads · H7 dowel holes (m6 pins) · clearance holes +0.1/0 · counterbores +0.2/0.

### 15.2 Scripts for full-wave simulators (openEMS, CST)

After version 0.2.0 this section is in the 🖥️ Full-wave openEMS tab, sub-tab **⑥ Feed+Dish simulation** (no longer under Drawing & STEP), without the λ/4 plate and WR waveguide.

![openEMS script and CST macro]({IMG}/s29_scripts.jpg)

For those who have openEMS or CST Studio Suite on another PC: the designed feed, with a TE11 waveguide port, open boundaries and far-field monitors, ready to simulate. Each ZIP contains the instructions (README).

| Field | Meaning |
|---|---|
| **Band ± %** | 2–25 %, default 10 % |
| **Cells per λ** | mesh density in the feed; preset per band (§16.3) |
| **Pattern frequencies** | 1, 3, 5 or 7 |
| **openEMS estimate** | millions of cells, RAM and run time on a typical desktop PC |
| **Include λ/4 plate + WR waveguide (complete assembly)** | (0.4.34) openEMS script only: WR waveguide with TE10 port + plate + base + feed (§16.3); the README says which model it contains. The CST macro keeps the feed alone |
| **⬇️ openEMS script (.zip)** | stand-alone Python script (FeedLab not needed): `python -u sim_<feed>.py`, then load `results.json` in the 🖥️ Full-wave openEMS tab → ④ Results |
| **⬇️ CST macro (.zip)** | VBA macro: in an empty CST project, *Home → Macros → Run Macro*. It builds the model in the History List; you start the solver |

## 16. 🖥️ Full-wave openEMS (optional)

FeedLab also works without openEMS: the other tabs use the fast simulator (seconds). **openEMS** (FDTD, free) is for a reference analysis: a simulation takes from a few minutes to hours, so you start it yourself, when needed, and it runs in the background even if you close FeedLab.

![Full-wave openEMS: installation]({IMG}/s30_openems.jpg)

### 16.1 The five sub-tabs

| Sub-tab | What it does |
|---|---|
| **① openEMS installation** | guided installation, Python bindings, version check |
| **② New analysis** | single simulation, mesh convergence, parameter sweep |
| **③ Simulations** | running and finished simulations |
| **④ Results** | analysis and comparison of the results |
| **⑤ Space mapping** | openEMS corrects the fast model |

### 16.2 ① openEMS installation

- **Status**: "openEMS found in …" with version and origin, and "Working Python bindings: openEMS …, CSXCAD … · Python …". If the bindings do not import, **Install the Python bindings into FeedLab** installs the wheels shipped with openEMS.
- **Python version check (0.4.33).** openEMS Python wheels exist only for certain 64-bit Python versions. FeedLab compares its own Python with the wheels shipped and says plainly what to do: Python too old or too new, 32-bit, a version without wheels, or everything fine; it also lists the suitable Python installations already on the PC. No more useless installations.
- **Guided installation** (Windows): **Installation folder** (in the user folder, no administrator rights), source **Download from GitHub** (with **🔎 Show the latest available version**), **Zip already downloaded** (path of the `openEMS_win…zip`) or **Existing folder** (**Use this folder** with the folder containing `openEMS.exe`). **Run the test simulation at the end** checks that everything works. **⬇️ Install openEMS** starts the procedure: progress bar, MB downloaded, **Details** with the log, **Retry** on error. FeedLab sets `OPENEMS_INSTALL_PATH` and the bindings by itself.
- On **Linux/macOS** install openEMS from the package manager or build it, then point to the folder.
- **New versions**: once a day FeedLab checks whether a newer openEMS has been released and shows the download link. If the installed version is **too old** (the circular-waveguide port `AddCircWaveGuidePort` is missing) start and preview are blocked and **⬆️ Update openEMS to the latest version** updates it with the guided procedure.

### 16.3 ② New analysis

![New analysis: type, band, mesh and estimate]({IMG}/s31_openems_new.jpg)

At the top, the line with the **feed** to be simulated: type, frequency, aperture Ø and length, with the dimensions from Feed design and Laboratory.

| Field | Meaning |
|---|---|
| **Analysis type** | **Single simulation** · **Mesh convergence** (the same geometry at several mesh densities) · **Parameter sweep** (one dimension varied: **Parameter**, **From**, **To**, **Values** 2–15) |
| **Band ± %** | 2–25 %, default 10 % |
| **Pattern frequencies** | 1, 3, 5 or 7 far-field frequencies |
| **End of simulation (energy −dB)** | 30, 40, 50, 60 dB: higher = more accurate and longer |
| **CPU threads (0 = all)** | how many cores to use |
| **Cells per λ** | mesh density in the feed. Preset per band and never below 100: 150 at 10 GHz, 100 from 24 GHz up. In the convergence study you choose several values (10 GHz: 60/120/150, 24 GHz: 40/80/120) |
| **Full sphere at f0** | true directivity, radiated power, symmetry check |
| **Save the E field (ParaView)** | to look at the field with ParaView |
| **Air around the feed (λ)** | 0.25–1 λ, default 0.5 |
| **Label (optional)** | for example "DRI-FEED_v1": it appears in the name of every simulation, with the analysis type and the cells per λ |
| **Cells per λ in air** | 10–60 or "as in the feed", default 20: outside the feed the mesh widens gradually; the feed dimensions keep full resolution, RAM and time drop a lot |
| **Mesh grading (ratio of neighbouring cells)** | 1.2–1.5 (default 1.4): lower = smoother transition, more cells |
| **Symmetry** | **full model** · **half model (PEC wall x = 0)** — same result within 0.1 efficiency points, half the RAM and time · **quarter model (PEC + PMC, approximate)** — a quarter of the RAM and time, about half a point of difference |
| **Include λ/4 plate + WR waveguide (complete assembly)** | (0.4.34) off by default: see below |

**Complete assembly: WR waveguide + λ/4 plate + feed (0.4.34).** With the check box **Include λ/4 plate + WR waveguide (complete assembly)** openEMS simulates the whole stack instead of the feed alone: a length of **rectangular WR waveguide** (for example WR-90) with its **TE10** port, the **λ/4 plate** designed in the 🔲 WR plate tab (aperture with rounded corners, plus the pocket on the feed side if the plate is thicker), the **feed base** and the **feed**. The **S11** is the one seen from the WR waveguide, as you would measure it on the assembled part.

![Complete-assembly check box with the plate data]({IMG}/s48_openems_plate.jpg)

- The check box is enabled only when the plate is designed: just open the 🔲 WR plate tab **once**. When it is on, the waveguide, aperture, λ/4 thickness and circular-guide Ø of the plate used are shown below it.
- It works with the **full, half and quarter model**. In the model the waveguide is turned so that the E field lies along x as in the feed; the real vertical or horizontal polarisation only rotates the whole assembly.
- The name of every simulation carries **«WR-xx + λ/4»**, so in ③ Simulations and ④ Results it stands apart from the feed alone.
- The same option is in the exported **openEMS scripts** (§15.2): the README in the zip says which model it contains.
- The **fast simulator** (mode matching) and the **CST macro** keep the feed alone.
- The feature came from a request by **Alex HB9DRI**.

![Estimate of cells, RAM and run time, and start]({IMG}/s32_openems_new2.jpg)

The **table** below shows for every simulation the **cells (M)**, **RAM** and **estimated time**, and is updated at every change. The time estimate is **calibrated** on the simulations already completed on that PC. Grid lines always sit on every edge of the feed: radii and lengths are exact; with few cells per λ the shape of slots and sloping walls is lost. The **geometry preview** shows the model openEMS will see (and, if something is wrong, the error and the full log). Then start the simulation, or download the **script** to run it on another PC.

### 16.4 ③ Simulations

List of the simulations with their status (queued, running, completed, error, stopped, interrupted), progress and last lines of the log. For each one: **⏹️ Stop**, **📂 Open folder**, **🗑️ Delete**, **📊 View results**. **🔄 Refresh status** reads everything again; a simulation is called "interrupted" only if its log has not moved for at least 3 minutes.

### 16.5 ④ Results

- **Dish and receiver for the analysis**: type, D, f/D, elevation, LNA NF, zenith attenuation, surface RMS, line loss (the feed's ohmic losses are added by themselves).
- **…or upload a results.json** produced on another PC or by the exported script.
- **Simulations to analyse (more than one = comparison)**.
- Metrics: **efficiency on the dish**, **feed directivity**, **gain**, **G/T**, **phase centre** (+ = in front of the aperture), **HPBW**, **first sidelobe**; **S11** with the band below −15 and −20 dB and the minimum; **co-polar pattern** and cross-polar pattern at the chosen **Pattern frequency**; **phase referred to the phase centre**; **efficiency vs f/D** with the optimum; spillover, illumination, phase, antenna temperature, phase-centre shift over the band.
- **Download the report** (HTML) and **load the full-wave pattern** into the Simulation & S11 tab.
- **Convergence**: table with cells/λ, millions of cells and minutes; "Mesh converged" when between the two finest meshes D changes by less than 0.1 dB, η by less than 0.5 % and S11 by less than 2 dB.
- **Sweep**: the value with the **best G/T**.

### 16.6 ⑤ Space mapping

![Space mapping]({IMG}/s33_spacemap.jpg)

The **fast model** explores, **openEMS** checks a few candidates and the differences **correct** the fast model, which is optimised again. This repeats until the full-wave result stops improving. Every iteration is an openEMS simulation in the background.

| Field | Meaning |
|---|---|
| **Goal** | TX, RX or EME |
| **Dimensions to optimise** | as in the Laboratory |
| **Cells per λ** | mesh of the simulations |
| **Maximum openEMS simulations** | 2–8 |
| **Convergence: dimension change < (mm)** | it stops when the dimensions move less than this |
| **Maximum S11 (dB)** | constraint |
| **Advance automatically when a run ends** | with the tab open, FeedLab checks every 10 s and starts the next candidate |

Available for open waveguide, W2IMU, Skobelev, Pickett-Potter. Each study has its own box with status, iterations and result.

## 17. 📦 Project outputs

![Project outputs: documents to generate]({IMG}/s34_output.jpg)

### 17.1 The documents

Choose which documents to generate (**✅ Select all** at the top ticks them all for the complete package), press **⚙️ Generate** and download the files one by one or all together with **⬇️ Download all (ZIP)**. Every document shows feed, band, dish and material at the top, and the FeedLab version and UTC date at the bottom.

| Document | Content |
|---|---|
| **📄 Complete project report (PDF)** | cover with the main results, fast simulations, dish, feed drawing, plate, assembly, openEMS and table of all data |
| *Simulations* | |
| **📈 Fast simulations of the feed (PDF)** | gain, G/T, efficiencies, taper, S11, phase centre, Tsys and the use case; S11 over ±5 % of the band; E- and H-plane pattern with the dish rim |
| **🖥️ openEMS simulations of the feed (PDF)** | for every completed simulation of this feed and band: gain, G/T, efficiency, phase centre, beam, S11 and full-wave pattern |
| **📡 Dish: data and efficiency (PDF)** | dish data, opening angle, design f/D of the feed, illumination and efficiency breakdown |
| **🧪 Simulator scripts: openEMS + CST macro** | as in Drawing & STEP (§15.2) |
| *Mechanical drawings* | |
| **📐 Drawing of the feed (PDF)** | the dimensioned drawing of Drawing & STEP |
| **🔲 Drawing of the λ/4 plate (PDF)** | the dimensioned drawing of the plate (included once you have opened the 🔲 WR plate tab) |
| **🔩 Mounting of feed + plate (PDF)** | assembly scheme, screws, thicknesses and section |
| *Fabrication files* | |
| **🧊 3D model of the feed (STEP + STL)** | as in Drawing & STEP |
| **🧊 3D model of the plate (STEP + STL)** | the 3D .stp and .stl models of the plate (like the drawing, once you have opened the 🔲 WR plate tab) |
| *Data* | |
| **📋 Table of all dimensions and data (PDF + CSV)** | every value entered or computed: design data, feed dimensions, plate, results, openEMS; the CSV opens in Excel or LibreOffice |
| **💾 Project file (.json)** | the whole project: data entered and results computed |

The use case of the simulations (elevation, NF, losses, surface, attenuation) is the one of the **Laboratory**; if you have not opened it, its default values apply.

**Output folder (1.0.1).** With **💾 Also save to the output folder** (on by default), **⚙️ Generate** also saves the files to a subfolder named after the chosen **file name**, inside FeedLab's `output` folder; files with the same name are replaced. Before generating, the line **📁 Folder: …** shows the path; afterwards **💾 *n* files saved to: …** appears with the **📂 Open the folder** button. If you change the file name after generating, **💾 Save to the output folder** saves them to the new subfolder.

| Installation | Output folder |
|---|---|
| Windows, installer (in `%LOCALAPPDATA%\Programs\FeedLab`) or portable zip | `<FeedLab folder>\output` |
| Linux, AppImage | `output` next to the `.AppImage` file |
| Folder not writable (all-users install in Program Files, /opt…) | *Documents\FeedLab\output*, with a note explaining it |

The `output` folder is left untouched by updates and by uninstalling.

![Output folder: path and Open the folder button]({IMG}/s52_output_folder.jpg)

### 17.2 The project file

The `.feedlab.json` file contains band, dish, feed, edited dimensions, material, illumination, thicknesses, waveguide, assembly, plate, Laboratory use case and **measurements** (§18), plus the computed results. Share it with other amateurs, attach it to a bug report and reopen it in FeedLab.

### 17.3 Open a project file

![Open a project, public projects]({IMG}/s35_output2.jpg)

**📂 Open a project file**: upload a `.feedlab.json` in **FeedLab project file (.json)** and press **📂 Open project**: everything comes back as you saved it.

**📁 Open from my feeds (1.0.2)**: next to it, FeedLab lists the `.feedlab.json` projects it saved in the output folder (§17.1), newest first, with date and time. Choose a project and press **📂 Open in FeedLab**, with no file to look for. The three ways to open a project (file, my feeds, public repository) sit side by side in three columns; on narrow windows they wrap.

A project saved with a feed type that was removed from the list (for example a horn) does not open: FeedLab says so with a message.

**The session starts clean (0.4.34).** Opening a project first removes everything from the project opened before: dimensions, wall and base thicknesses, plate, mounting, Lab use case, dish chosen in the wizard and drawings already generated. Fields missing or empty in the file go back to their automatic value; mounting, plate and Lab use case saved in the file return to their own fields. So two projects opened one after the other never mix.

### 17.4 Projects from the public repository

**🌐 Projects from the public repository** → **🌐 Show the projects** lists the ready-made projects in the `projects/` folder on GitHub (network needed). Choose a name and press **📂 Open in FeedLab**, or open the **PDF drawing** and the **🧊 STEP model**. Newly published projects appear there without updating FeedLab. Without network a message and the link to the folder appear.

### 17.5 📊 Compare projects (0.4.33)

![📊 Compare projects: the open project and two f/D 0.4 projects at 24 GHz from the repository, best in green and worst in red]({IMG}/s41_compare.jpg)

![Below the table: overlaid E/H patterns, efficiency factors and S11 in band]({IMG}/s42_compare2.jpg)

At the bottom of the tab, the **📊 Compare projects** section puts two or more projects side by side:

- **Project files to compare**: upload one or more `.json` files at once;
- **Include the open project** (ticked by default);
- from the public-repository projects (§17.4): **📊 Add to the comparison**, and **🗑️ Remove from the comparison** to take them out.

At least two projects are needed. FeedLab shows:

- a **table** with one column per project: feed, frequency, dish, material, source of the results, gain, G/T, aperture efficiency, spillover, illumination, phase, cross-pol, blockage, edge level, antenna temperature, S11 at f0, phase centre, ohmic losses. **The best value is green, the worst red** (on the rows where "higher" or "lower" is better);
- the **differences** of every project from the first (gain, G/T, efficiency, S11);
- the E (solid) and H (dashed) **patterns** overlaid, the **efficiency factors** as bars and the **S11 over the band** (if the file contains the sweep);
- **⬇️ Comparison table (CSV)**.

The comparison **recomputes nothing**: it uses the results saved in the files, so you can also compare projects made with other versions, other f/D or other dishes. For the f/D 0.4 projects of the repository the results are the openEMS ones saved in the file. It is the quickest way to choose between two feeds for the same dish, or to see what an optimisation gained.

## 18. 🧪 Measurements vs simulation

Load the measurements made on the feed and on the station, or a pattern computed with another simulator: FeedLab overlays them on the simulation of the same project (mode matching, or openEMS if you loaded a full-wave result) and gives a verdict of **good, fair or poor agreement**, with the **likely causes**. Each sub-tab has its own guide **📘 How to make the measurement**. The measurements are **saved in the project file** and restored when you reopen it.

![Measurements vs simulation: S11 / VSWR]({IMG}/s36_measure.jpg)

### 18.1 ① S11 / VSWR

| Field | Meaning |
|---|---|
| **S11 measurement file** | Touchstone `.s1p` / `.s2p` (RI, MA, DB formats; units Hz…GHz) or CSV frequency, dB (also with a decimal comma and positive return loss) |
| **Loss of uncalibrated cable and adapter, one way (dB)** | if the calibration does not reach the feed: FeedLab corrects the measurement by twice this value |

Result: the measurement overlaid on the mode matching and on the loaded openEMS S11, with **RMS and mean deviation**, **S11 at f0**, **resonance shift** (if the minima fall within the band) and **band below −15 dB**.

### 18.2 ② Radiation pattern

![Measured radiation pattern]({IMG}/s37_measure_pattern.jpg)

Paste or upload the **angle; E; H** table (in dB or in linear power; the H column is optional). FeedLab corrects the rotator zero, then compares the **−10 dB width**, the **asymmetry**, the **feed level at the dish rim** and the **RMS deviation** within the rim. With both planes it computes **spillover × illumination** from the measured patterns. It also shows the **minimum source-to-feed distance** for the far field (2D²/λ with the feed aperture).

### 18.3 ③ Sun and cold sky

![Sun noise and cold sky]({IMG}/s38_measure_sun.jpg)

**Station at the time of the measurement**: **elevation** of the cold sky and of the Sun, **preamplifier NF**, **loss between feed and preamplifier**, **ground or absorber temperature**, **zenith attenuation**, **dish surface rms error**.

**Measurements (dB)**: **ground/sky** (or absorber/sky) Y and **Sun noise**. The **solar flux** is entered at the operating frequency or interpolated from the RSTN values at 8.8 and 15.4 GHz (above 15.4 GHz it is extrapolated, with greater uncertainty).

Results:

- from the cold-sky Y: the **measured antenna temperature** compared with the simulated one, with the sensitivity to the NF ("with NF ± 0.2 dB the antenna temperature goes from … to … K": the real NF matters most);
- from the Sun noise: the **measured efficiency** compared with the expected one (feed at the phase centre, Ruze included), with the expected HPBW and temperatures.

### 18.4 How to read the verdict

Each sub-tab ends with "**…: good / fair / poor agreement**" and a list of likely causes: for example a shifted resonance usually points to a diameter out of tolerance, an asymmetric pattern to an off-centre feed or a misaligned rotator, a too-high antenna temperature to a preamplifier NF worse than the one entered.

### 18.5 ④ Pattern from CST / HFSS / GRASP (0.4.33)

![④ Pattern from CST / HFSS / GRASP with a GRASP .cut file: imported pattern (solid) against FeedLab (dashed)]({IMG}/s43_measure_cst.jpg)

![The «Imported file / FeedLab / Difference» table]({IMG}/s44_measure_cst2.jpg)

This sub-tab imports a **pattern simulated with another program** and compares it with FeedLab's on your dish.

**Pattern file (CST .txt, HFSS .csv/.ffd, GRASP .cut)**: the format is recognised from the content, not from the extension.

| Program | Accepted export |
|---|---|
| **CST Studio Suite** | *Farfield → Export → ASCII* (.txt): Abs/Phase columns of Theta and Phi, or Abs/Phase(Copol) (Ludwig-3), in dB or linear |
| **HFSS** | pattern report exported as .csv: dB(rETheta), dB(rEPhi), or dB(GainTotal)/dB(DirTotal); phase with ang_deg(rETheta)/ang_deg(rEPhi); one column per φ trace, or Phi [deg] and Theta [deg] columns |
| **HFSS** | far-field .ffd file (real and imaginary parts of Eθ and Eφ) |
| **TICRA GRASP** | .cut file with polar cuts (ICUT = 1) at φ = 0° and 90°, Eθ/Eφ components or Ludwig-3 co/cross |

**Feed polarised along y (swap the E and H planes)**: tick it if in your model the E field is along y.

FeedLab shows the line "Read as …; angles up to …°; phase: yes/no", the chart with the **imported pattern** (solid lines) and the **FeedLab simulation** (dashed) in the E and H planes with the dish rim, and the **Imported file / FeedLab / Difference** table: −10 dB width (E and H), edge level (E and H), aperture efficiency, spillover, illumination, phase, cross-pol and phase centre (mm, + towards the dish). The efficiency is computed on the chosen dish with the same formulas as FeedLab.

**Limits.** The feed is assumed polarised along x (E plane = φ 0°, H plane = φ 90°). Without the phase in the file the phase efficiency is 100 % and the phase centre is not computed. Beyond the largest exported angle the pattern is taken as −60 dB.

## 19. ℹ️ Credits

![Credits]({IMG}/s39_credits.jpg)

The tab shows author and version, the **licence** (GNU GPL v3 or later: you may redistribute and modify FeedLab, publishing the source under the same licence and crediting the author), the **contributors and beta testers**, every **technical source** (W1GHZ, OE2IGL, Balanis, Kildal, Skobelev, Love, HB9PZK, WA6KBL and the others), the reference GitHub projects, the sources of the commercial **dish data** and the **software libraries** with their licences. FeedLab is an independent re-implementation.

Whoever tests FeedLab, reports bugs and shares measurements is credited here and in the `CONTRIBUTORS.md` file of the repository.

### 19.1 💙 Support FeedLab LSCX

At the top of Credits there is the light-blue **💙 Support FeedLab LSCX** box: «FeedLab LSCX is the result of hundreds of hours of design and development. If you use it and find it useful, please consider a small donation towards its continued development. FeedLab LSCX will be grateful!» Below the button there are six little feeds, each coloured in the metal of its level: **Aluminium €5**, **Brass €10**, **Copper €20**, **Silver €50**, **Gold €100** and **Platinum**, which is any amount (selected when the window opens). Press the button under a feed to choose that level: the chosen feed has a blue frame. The large **💳 Donate with PayPal** button shows the chosen level and opens the PayPal donation page in the browser with that amount (with Platinum you type the amount yourself). The same levels are at the bottom of the download page on GitHub.

## 20. Complete example: 24 GHz EME feed for a 2.4 m offset dish

1. **Sidebar:** Band **24.048 GHz**, material **Brass silver-plated** (instead of the Aluminium 6082/6061 T6 offered at start-up; Brass CuZn39Pb3 is fine too), waveguide **WR-42**, base **Square** or **Circular**.
2. **Guided procedure:** catalogue → **Channel Master** → **Type 243 2.4 m**; goal **Maximum G/T**; illumination **Automatic** or for example 12 dB; **🔎 Find the best feed** → **Dual-Flare** → **➡️ Use this feed**.
3. **Feed design:** check "Designed for f/D …"; automatic base thickness; **Apply changes** after every change.
4. **Laboratory:** goal **EME**, LNA NF and line loss; read **Tsys** and Δ S/N; **🎲 Analyse tolerances** at ±0.1 mm; if you like, **🤖 Automatic optimisation** with S11 ≤ −20 dB.
5. **Simulation & S11:** S11 < −20 dB over the band; compare the **−10 dB angle** with the dish opening; η and phase centre.
6. **Assembly:** scheme **Plate screwed to the feed base with counterbored screws (waveguide screwed into the plate)**: M3 6H in the plate, 4 M2.5 socket-head screws at 9.00 mm; in Advanced set the outer size (for example 27.86 mm, R2) if you like.
7. **WR plate:** aperture corner radius **2.00** (your cutter); **📄 Plate PDF drawing** and **🧊 Plate STEP**.
8. **Drawing & STEP:** general tolerance ±0.1 mm; **📄 Create PDF** (feed + drilled flange) and **🧊 Create STEP**.
9. **Full-wave openEMS:** a **Single simulation** at 100 cells/λ with the **half model**: confirm S11 and efficiency before cutting metal.
10. **Project outputs:** **📄 Complete project report** + **💾 Project file** → **⬇️ Download all (ZIP)**.
11. **Once the part is built:** in **🧪 Measurements vs simulation** load the measured S11 and the Sun noise.

## 21. Practical tips

- **The phase centre goes at the focus.** FeedLab gives it relative to the aperture: measure the feed position from there, not from the flange.
- **Offset dishes** behave like a prime-focus dish with a larger equivalent f/D: that is what FeedLab uses throughout.
- **For EME and RX** illuminate a little less (12–14 dB): you lose a few tenths of gain but gain a lot in antenna temperature.
- **Material**: brass and aluminium are fine at 10 GHz; above 24 GHz silver plating or copper make a difference, above all in RX. Ask CNC services for a polished inside (Ra ≤ 0.8 µm).
- **Tolerances**: before ordering the part, run the tolerance analysis and put in the drawing only the tight tolerances that are really needed.
- **openEMS**: start with the half model and the preset cells; use mesh convergence when the result has to be "the reference".

## 22. Reference tables

### 22.1 Materials

| Material | σ (10⁷ S/m) | δ (µm) at 10 / 24 / 47 / 76 GHz | Rq (µm) | Losses × copper | Practical note |
|---|---|---|---|---|---|
| Silver-plated copper (Ag ≥ 3 µm) | 6.10 | 0.63 / 0.42 / 0.30 / 0.23 | 0.3 | 1.0× | plating ≥ 3-5 δ; best for mm-wave RX |
| Silver-plated brass | 6.10 | 0.63 / 0.42 / 0.30 / 0.23 | 0.3 | 1.0× | brass machinability + silver losses |
| Copper C101 OFE (Weerg) | 5.85 | 0.65 / 0.42 / 0.30 / 0.24 | 2 | 1.0× | oxygen-free copper; ask for Ra ≤ 0.8 inside |
| Copper OFHC (Cu-ETP) | 5.80 | 0.65 / 0.43 / 0.30 / 0.24 | 0.4 | 1.0× | excellent conductor, oxidises: protect it |
| Copper C110 ETP (PCBWay) | 5.80 | 0.65 / 0.43 / 0.30 / 0.24 | 2 | 1.0× | electrolytic copper; ask for Ra ≤ 0.8 inside |
| Copper T2 (JLCCNC) | 5.70 | 0.65 / 0.43 / 0.31 / 0.24 | 2 | 1.0× | 99.9 % pure copper; ask for Ra ≤ 0.8 inside |
| 3D print + copper electroplating | 5.00 | 0.70 / 0.46 / 0.33 / 0.26 | 3 | 1.1× | print roughness dominates above 24 GHz |
| Gold-plated copper (Au flash on Ni) | 4.10 | 0.77 / 0.51 / 0.36 / 0.29 | 0.3 | 1.2× | avoid nickel underneath: it is magnetic and lossy |
| Pure aluminium 1050 | 3.50 | 0.84 / 0.55 / 0.39 / 0.31 | 0.6 | 1.3× | more conductive but soft |
| Aluminium 6082-T6 Anticorodal (Weerg) | 2.60 | 0.97 / 0.64 / 0.45 / 0.36 | 2 | 1.5× | corrosion resistant |
| Aluminium 6082/6061 T6 | 2.50 | 0.99 / 0.65 / 0.46 / 0.37 | 0.6 | 1.5× | light; anodise only outside |
| Aluminium 6061-T6 (JLCCNC, PCBWay) | 2.50 | 0.99 / 0.65 / 0.46 / 0.37 | 2 | 1.5× | the most common |
| Aluminium 2011 (Weerg) | 2.30 | 1.03 / 0.68 / 0.48 / 0.38 | 2 | 1.6× | for the lathe, excellent machinability |
| Aluminium 5052 (PCBWay) | 2.00 | 1.11 / 0.73 / 0.52 / 0.41 | 2 | 1.7× | corrosion resistant |
| Aluminium 7075-T6 Ergal (JLCCNC, PCBWay, Weerg) | 1.90 | 1.13 / 0.74 / 0.53 / 0.42 | 2 | 1.7× | very strong, conducts less than 6061 |
| Aluminium 2A12 / 2024 (PCBWay) | 1.74 | 1.18 / 0.78 / 0.56 / 0.44 | 2 | 1.8× | aerospace, poor conductor |
| Aluminium 5083 (Weerg) | 1.60 | 1.24 / 0.81 / 0.58 / 0.46 | 2 | 1.9× | marine grade, poor conductor |
| Brass H59 (JLCCNC) | 1.60 | 1.24 / 0.81 / 0.58 / 0.46 | 2 | 1.9× | machining brass |
| Brass H62 (JLCCNC) | 1.57 | 1.25 / 0.82 / 0.59 / 0.46 | 2 | 1.9× | brass |
| Brass CuZn39Pb3 | 1.50 | 1.28 / 0.84 / 0.60 / 0.47 | 0.4 | 2.0× | excellent on the lathe; losses ~2× copper |
| Brass C360 (PCBWay) | 1.50 | 1.28 / 0.84 / 0.60 / 0.47 | 2 | 2.0× | free-machining brass (like CuZn39Pb3) |
| Brass OT58 CuZn40Pb2 (Weerg) | 1.50 | 1.28 / 0.84 / 0.60 / 0.47 | 2 | 2.0× | free-machining brass |
| Bronze CuSn12 (Weerg) | 0.55 | 2.11 / 1.38 / 0.99 / 0.78 | 2 | 3.2× | high losses: not recommended for the inside |
| Stainless steel AISI 304 | 0.14 | 4.18 / 2.74 / 1.96 / 1.54 | 0.4 | 6.4× | structures only: high losses |
| Stainless steel 316L (JLCCNC, PCBWay, Weerg) | 0.13 | 4.29 / 2.81 / 2.01 / 1.58 | 2 | 6.6× | structures only: high losses |
| 3D print + copper paint | 0.10 | 4.94 / 3.25 / 2.32 / 1.83 | 5 | 7.6× | high losses, prototypes and low bands only |
| Titanium Ti-6Al-4V (PCBWay) | 0.06 | 6.49 / 4.26 / 3.05 / 2.40 | 2 | 10.0× | structures only: very high losses |

Materials carrying the name of a service (JLCCNC, PCBWay, Weerg) are those machined by these online CNC services; the roughness given (Rq ≈ 2 µm) is their standard finish (Ra 1.6–3.2 µm): asking for a polished inside (Ra ≤ 0.8 µm) lowers the losses. RF current flows in a layer a few δ thick: platings must be ≥ 3–5 δ, and a roughness comparable with δ increases the losses. FeedLab turns the ohmic loss into added noise temperature (Laboratory).

### 22.2 General machining tolerance

| Band | Recommended | Notes |
|---|---|---|
| 10, 24 GHz | ±0.1 mm | inner diameters ≈ λ/100 |
| 47 GHz | ±0.05 mm | |
| 76 GHz | ±0.02 mm | |
| 122 / 134 GHz | ±0.01 mm | |

The thickness of the λ/4 plate has its own tighter tolerance (WR-42: ±0.087 mm). The tolerance analysis (§9.6) tells which dimensions need more accuracy.

### 22.3 Standard flanges (Flann; MIL-DTL-3922/67C)

| WR | Flange | Shape | Size (mm) | Hole positions (mm) | Hole Ø (published → FeedLab) | Screw |
|---|---|---|---|---|---|---|
| WR-90 | UBR 100 | square | 41.40 | x ±15.49, y ±16.26 | 4.255 → 4.3 | M4 / 8-32 UNC |
| WR-75 | UBR 120 | square | 38.30 | x ±13.21, y ±14.25 | 4.085 → 4.1 | M3 / 6-32 UNC |
| WR-42 | UBR 220 (UG-595/U) | square | 22.41 | x ±8.13, y ±8.51 | 3.07 → 3.1 | M3 / 4-40 UNC |
| WR-28 | UG-599/U | square | 19.05 | x ±6.73, y ±6.35 | 2.98 → 3.0 | M2.5 / 4-40 UNC |
| WR-22, WR-19 | UG-383/U | round | Ø28.55 | PCD 23.81 (4 holes + 4 pins) | 3.05 → 3.1 | M2.5 / 4-40 UNC |
| WR-15 … WR-5 | UG-385/387/U | round | Ø19.05 | PCD 14.29 (4 holes + 4 pins) | 3.05 → 3.1 | M2.5 / 4-40 UNC |

The default is the UNC screw; the metric one (first in the column) is chosen with **Screws → Metric (M)** in 🔩 Assembly.

### 22.4 Screws, holes and heads

| Screw | Tap drill | Clearance (normal / medium) | Socket-head counterbore Ø × depth | Flat-head countersink Ø |
|---|---|---|---|---|
| M2 | 1.6 | 2.4 / 2.4 | 4.4 × 2.1 | 4.0 |
| M2.5 | 2.05 | 2.8 / 2.9 | 5.5 × 2.5 | 4.9 |
| M3 | 2.5 | 3.2 / 3.4 | 6.5 × 3.1 | 5.7 |
| M4 | 3.3 | 4.3 / 4.5 | 8.0 × 4.4 | 8.6 |
| 2-56 UNC | 1.78 | 2.6 | 4.2 × 2.3 | 4.6 |
| 4-40 UNC | 2.26 | 3.0 / 3.4 | 5.3 × 3.0 | 5.9 |
| 6-32 UNC | 2.70 | 3.7 / 3.9 | 6.1 × 3.7 | — |
| 8-32 UNC | 3.45 | 4.3 / 4.5 | 7.9 × 4.4 | 8.6 |

Socket heads ISO 4762 / ASME B18.3; flat heads ISO 7046 (90°) / UNC 82°. Blind threaded holes are drilled to an even number of millimetres; the thread reaches the end of the screw and stops 3 pitches (≥ 1 mm) before the bottom.

## 23. How far can you trust it: validation

A design program is only as good as its verification. From 0.4.33 the repository contains a **validation page**, `docs/VALIDATION.md` (linked from the README, Documentation section; it is not a tab of the app), that compares the **fast simulator** with **openEMS** using the same definition of efficiency:

- the **published feeds** at f/D 0.6 and 0.4, at 10.368 GHz (dimensions in λ, so valid for every band);
- the **f/D 0.4 projects** at 10.368 and 24.048 GHz on a 3 m dish;
- for each one: efficiency, gain, edge level and S11.

In short:

| Feed | Fast simulator compared with openEMS |
|---|---|
| Smooth-walled feeds (waveguide, cones, steps: W2IMU, Dual-Flare, Pickett-Potter, Skobelev…) | within about ±5 efficiency points (mean deviation +1.4) |
| VE4MA and Chaparral | underestimated by 13–14 points: openEMS is the reference |
| Axial Corrugated f/D 0.4 | not covered by the fast simulator |

The page also has a **Measurements** table to be filled with the results of amateurs (measured S11, −10 dB E/H width, η from Sun noise, who and when), from the file `docs/VALIDATION_MISURE.json`; it is rebuilt with `python tools/build_validation.py`. If you have measured a feed built with FeedLab, send us the data with **🐞 Report a problem**: it will go into the table and the Credits.

## 24. Troubleshooting

### 24.1 Common problems

| Problem | What to do |
|---|---|
| "Windows protected your PC" | More info → Run anyway (§4.1) |
| The update window does not appear | press **🔄 Check for updates**: it shows the exact error. 0.4.17/0.4.18: install the current version by hand once |
| A tab only shows "To start, select…" | choose band and material (sidebar), dish (Guided procedure), feed type (Feed design) |
| I changed a dimension but nothing happens | press **Apply changes** (Feed design) |
| The base is thicker than expected | the blind holes of the plate screws need depth: set the base thickness yourself, or use smaller screws or another scheme |
| The plate is larger than the flange | the plate screws need room (1 mm outside the counterbore): M2, flat heads, or set the size in Assembly → Advanced |
| "the screw heads touch the feed body" | lengthen the input waveguide or use the "screws from the waveguide side" scheme |
| VE4MA, Chaparral or Axial Corrugated show no S11 | the fast simulation is not available for these feeds: use openEMS (§10.4) |
| The project comparison does not appear | at least two projects are needed (the open project counts if its box is ticked) |
| The CST/HFSS/GRASP pattern cannot be read | check the export format (§18.5); GRASP needs polar cuts at φ = 0° and 90° |
| openEMS does not install or the bindings do not import | read the **Python version check** box in ① Installation: it says which Python is needed |
| An openEMS simulation shows "interrupted" | press **🔄 Refresh status**; if the log has really stopped, look at the log in ③ Simulations or at **🩺 Diagnostic info** |
| The results differ from my measurement | real dishes are 12–15 points lower; check focal length and feed position (phase centre at the focus); use **🧪 Measurements vs simulation** |

### 24.2 Reporting a problem

1. Press **🩺 Diagnostic info** and copy the text (or save it as `.txt`).
2. Press **🐞 Report a problem**: a GitHub issue opens with version, feed and band already filled in.
3. Paste the diagnostic text, describe what you did and, if you can, attach the project file (**📦 Project outputs → 💾 Project file**).

## 25. Glossary

| Term | Meaning |
|---|---|
| **f/D** | focal length / diameter; for offset dishes: the equivalent f/D seen by the feed |
| **Design f/D** | the f/D the feed is designed for, from the chosen illumination |
| **Edge taper** | level at the rim of the dish relative to the centre (dB) |
| **Spillover** | feed power that misses the dish: lost, and it picks up ground noise |
| **Illumination (taper) efficiency** | how uniformly the aperture is used |
| **Tsys** | system noise temperature: antenna + losses + preamplifier |
| **G/T** | gain over system temperature, the figure of merit for RX and EME |
| **Δ S/N** | change of the link signal-to-noise ratio compared with the starting design |
| **S11 / return loss** | mismatch at the feed input |
| **Phase centre** | the point the feed seems to radiate from: it goes at the focus |
| **Mode matching** | fast solver for circular-waveguide feeds made of steps and cones |
| **FDTD / openEMS** | free time-domain full-wave simulator; slower, but it sees the whole geometry |
| **Space mapping** | optimisation in which full-wave simulations correct the fast model |
| **Monte Carlo** | statistical analysis: many parts with random errors within the tolerance |
| **λ/4 plate** | quarter-wave matching section between circular and rectangular waveguide |
| **Counterbore / countersink** | flat-bottomed seat for a cylindrical head / conical seat for a flat head |
| **6H, H7, m6** | ISO tolerance classes for internal threads, holes and pins |
| **Sun noise / Y** | ratio between the noise pointing at the Sun (or the ground) and the cold sky |

*FeedLab is free software (GNU GPL v3.0 or later), © 2026 Ivan De Cesaris, IZ0JNY, with no warranty of any kind: the results are design estimates to be verified with full-wave simulation and measurements. Sources: W1GHZ Online Microwave Antenna Book, OE2IGL design guide, Balanis, Kildal and the works listed in the Credits tab.*
