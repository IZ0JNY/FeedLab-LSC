"""Reflector geometry and closed-form loss models (prime focus and offset).

Sources: W1GHZ Antenna Book ch.4/5/6, OE2IGL 'Antenna Basics' (Baars, Milligan, Stutzman).
Angles in degrees unless the name ends with _rad.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

DEG = math.pi / 180.0


# ---------------- prime focus ----------------
def half_angle_from_fD(fD: float) -> float:
    """Illumination half-angle psi0 (deg) of a prime-focus dish."""
    return 2.0 * math.atan(1.0 / (4.0 * fD)) / DEG


def fD_from_half_angle(psi_deg: float) -> float:
    return 1.0 / (4.0 * math.tan(psi_deg * DEG / 2.0))


def focal_length_from_depth(D: float, depth: float) -> float:
    return D * D / (16.0 * depth)


def space_attenuation_db(fD: float) -> float:
    """Free-space (spherical spreading) taper at the rim, dB (positive)."""
    psi = half_angle_from_fD(fD) * DEG
    return -20.0 * math.log10(math.cos(psi / 2.0) ** 2)


def feed_taper_for_edge(fD: float, edge_taper_db: float = 10.0) -> float:
    """Feed pattern level (dB below peak) needed at the rim for a given total edge taper."""
    return edge_taper_db - space_attenuation_db(fD)


def kelleher_bw3(psi_deg: float, feed_taper_db: float) -> float:
    """Kelleher universal horn: half-power beamwidth (full, deg) giving feed_taper at +-psi."""
    return 2.0 * psi_deg * math.sqrt(3.0 / feed_taper_db)


def gain_dbi(D: float, lam: float, eta: float) -> float:
    return 10.0 * math.log10(eta * (math.pi * D / lam) ** 2)


# ---------------- closed-form efficiency models ----------------
def gaussian_taper_spill(edge_taper_db: float) -> tuple[float, float]:
    """Gaussian illumination (Baars/Milligan): (taper eff, spillover eff)."""
    a = edge_taper_db * math.log(10) / 20.0
    eta_t = 2.0 * (1 - math.exp(-a)) ** 2 / (a * (1 - math.exp(-2 * a)))
    eta_s = 1.0 - math.exp(-2 * a)
    return eta_t, eta_s


def cos2n_taper_spill(N: float, fD: float) -> tuple[float, float]:
    """cos^(2N)(psi/2) feed (Milligan): (taper eff, spillover eff)."""
    psi0 = half_angle_from_fD(fD) * DEG
    u = math.cos(psi0 / 2)
    eta_t = 4 * (N + 1) * (1 - u ** N) ** 2 / (N ** 2 * (1 - u ** (2 * (N + 1))) * math.tan(psi0 / 2) ** 2)
    eta_s = 1 - u ** (2 * (N + 1))
    return eta_t, eta_s


def ruze(rms: float, lam: float) -> float:
    return math.exp(-(4 * math.pi * rms / lam) ** 2)


def ruze_loss_db(rms: float, lam: float) -> float:
    """Ruze in dB: −685.8·(rms/λ)². Sergei RW3BP: 0.31 mm rms at 77 GHz (λ 3.9 mm) → −4.3 dB."""
    return -685.8 * (rms / lam) ** 2


def mesh_transmission_db(g: float, d: float, lam: float) -> float:
    """Attenuation of the wave that goes through a square wire mesh (positive dB): opening g (centre to centre),
    wire Ø d, g << λ. T = 20·log10(λ / (2·g·V)), V = ln(1 / (1 − exp(−π·d/g))): T. Y. Otoshi (JPL), «Noise
    temperature theory and applications for deep space communications antenna systems», Artech 2008, pp. 271-276,
    as used by KB2SA (2024) for 23 cm EME dishes."""
    if g <= 0 or d <= 0:
        raise ValueError("maglia e filo devono essere > 0")
    v = math.log(1.0 / (1.0 - math.exp(-math.pi * d / g)))
    return 20 * math.log10(lam / (2 * g * v))


def mesh_leakage(g: float, d: float, lam: float) -> float:
    """Fraction of the power that goes through the mesh (lost behind the dish, and ground noise seen through it)."""
    return min(1.0, 10 ** (-mesh_transmission_db(g, d, lam) / 10))


def mesh_loss_db(g: float, d: float, lam: float) -> float:
    """Gain loss of a mesh reflector (negative dB): 10·log10(1 − leakage) (Otoshi: 10·log10(X / (X − 1)))."""
    return 10 * math.log10(max(1e-9, 1 - mesh_leakage(g, d, lam)))


# FeedLab LSCX (Ivan, 5/12/2026): the kinds of mesh a dish can have, with the dimensions the user measures (letters
# as in the 3D sketch). Otoshi's formula is for a square wire grid; the other kinds go through an equivalent square
# grid, chosen on the safe side (more leakage, never less):
#   square      A = pitch, centre to centre (the nominal 1/2", 1/4"...), d = wire Ø         -> g = A, d
#   hex         A = width of the hexagon across the flats, d = wire Ø (twisted "chicken" wire) -> g = A·2/√3
#               (the width across the corners: the widest opening)
#   expanded    A = long diagonal, B = short diagonal of the diamond, d = width of the strand  -> g = side of
#               the diamond ½·√(A² + B²) (a square grid turned by 45° gives back g); a flat strip of width d acts
#               like a round wire of Ø d/2 (equivalent radius of a strip = width/4)
#   perforated  A = pitch of the round holes (60° staggered), B = hole Ø, t = sheet thickness: T. Y. Otoshi,
#               «A study of microwave leakage through perforated flat plates», IEEE Trans. MTT-20, pp. 235-236,
#               March 1972 (formula in perforated_transmission_db). Its loss grows with 20·log10(λ) like Otoshi's
#               square-grid formula, so a square grid with g = A and a wire Ø chosen to give the same loss is exact
#               at every frequency: the rest of FeedLab keeps using mesh_mm / wire_mm.
# For the hexagonal and the expanded mesh no closed formula was found (5/12/2026): equivalent grid, safe side.
MESH_KINDS = ("square", "hex", "expanded", "perforated")


def perforated_transmission_db(A: float, B: float, t: float, lam: float, theta_deg: float = 0.0) -> float:
    """Loss of the wave that goes through a sheet with round holes (positive dB): holes Ø B, 60° staggered with
    pitch A (area per hole ab = A²·√3/2), sheet thickness t. T = 20·log10(3·a·b·λ / (2·π·B³·cos θ)) + 32·t/B:
    the small-hole (Bethe) term and the attenuation of the hole seen as a circular guide below cut-off
    (λc = 1.706·B: 2π/λc in dB = 32 dB per diameter of length). T. Y. Otoshi (JPL), IEEE Trans. MTT-20,
    pp. 235-236, 1972; checked by Otoshi on samples with losses over 20 dB (within 1 dB at S band, 2 dB at X band).
    See also C. C. Chen, IEEE Trans. MTT-21, pp. 1-6, 1973."""
    if B <= 0 or A <= B:
        raise ValueError("il foro deve essere più piccolo del passo")
    ab = A * A * math.sqrt(3) / 2
    return 20 * math.log10(3 * ab * lam / (2 * math.pi * B ** 3 * math.cos(math.radians(theta_deg)))) + 32 * t / B


def mesh_equivalent(kind: str, A: float, B: float | None = None, d: float | None = None,
                    t: float | None = None) -> tuple[float, float]:
    """(g, wire Ø) of the square grid that Otoshi's formula uses for a mesh of `kind` (see MESH_KINDS)."""
    if kind == "square":
        return float(A), float(d)
    if kind == "hex":
        return A * 2 / math.sqrt(3), float(d)
    if kind == "expanded":
        return 0.5 * math.hypot(A, B), d / 2
    if kind == "perforated":
        if not B or B >= A:
            raise ValueError("il foro deve essere più piccolo del passo")
        # same loss as Otoshi's perforated plate: 2·g·V = λ / 10^(T(λ)/20) (independent of λ)
        two_gv = 1.0 / 10 ** ((perforated_transmission_db(A, B, t or 0.0, 1.0)) / 20)
        v = two_gv / (2 * A)
        return float(A), -(A / math.pi) * math.log(1 - math.exp(-v))
    raise ValueError(f"tipo di rete sconosciuto: {kind}")


def lens_thickness_mm(deviation_mm: float, phi_deg: float, eps_r: float) -> float:
    """Dielectric correcting lens in front of the feed (Sergei RW3BP, 77 GHz): a surface deviation d along
    the axis changes the path by d·(cos φ + 1); a dielectric slab of thickness h adds h·(√ε − 1), so
    h = d·(cos φ + 1)/(√ε − 1). φ: angle of the ray from the focus. PTFE: ε ≈ 2.1."""
    return deviation_mm * (math.cos(math.radians(phi_deg)) + 1) / (math.sqrt(eps_r) - 1)


def blocking_efficiency(d_block: float, D: float, eta_illum: float = 1.0) -> float:
    """Baars: (1 - (1/eta_i)(dB/D)^2)^2."""
    return (1 - (d_block / D) ** 2 / eta_illum) ** 2


def defocus_efficiency_gaussian(z_lambda: float, fD: float, edge_taper_db: float) -> float:
    """Axial defocus with gaussian illumination (Milligan). z in wavelengths."""
    a = edge_taper_db / 8.686
    s = z_lambda * (1 - math.cos(half_angle_from_fD(fD) * DEG))
    x = 2 * math.pi * s
    return a * a * (1 - 2 * math.exp(-a) * math.cos(x) + math.exp(-2 * a)) / ((a * a + x * x) * (1 - math.exp(-a)) ** 2)


def beam_factor(edge_taper_db: float) -> float:
    """Baars beam factor b (HPBW = b*lambda/D rad) for parabolic-on-pedestal taper."""
    tau = 10 ** (-edge_taper_db / 20)
    return 1.269 - 0.566 * tau + 0.534 * tau ** 2 - 0.208 * tau ** 3


def hpbw_deg(D: float, lam: float, edge_taper_db: float = 10.0) -> float:
    return beam_factor(edge_taper_db) * lam / D / DEG


# ---------------- offset ----------------
@dataclass
class OffsetGeometry:
    F: float          # focal length
    D: float          # projected aperture diameter
    H: float          # height of aperture centre above axis (h + D/2)
    psi_L: float      # lower rim angle (deg)
    psi_U: float      # upper rim angle (deg)
    psi_S: float      # half subtended angle (deg)
    psi_B: float      # bisector (deg)
    psi_C: float      # direction to aperture centre (deg)
    fD_equiv: float   # prime-focus f/D with same subtended half-angle

    def feed_pointing(self, edge_taper_db: float = 10.0) -> float:
        """OE2IGL/Stutzman: feed axis angle psi_F balancing the two rim tapers (gaussian feed)."""
        dft = 40 * math.log10(math.cos(self.psi_L * DEG / 2) / math.cos(self.psi_U * DEG / 2))
        bw = 2 * self.psi_S
        psi_p = dft * bw / (4.01 * (2 * edge_taper_db - dft)) + self.psi_S
        return self.psi_L + psi_p


def offset_geometry(F: float, D: float, h: float = 0.0) -> OffsetGeometry:
    """Offset paraboloid (Stutzman/Milligan). h = clearance from axis to lower rim
    (0 for TV dishes whose lower rim is the parent vertex)."""
    H = h + D / 2
    # rim angles from the focus (exact): tan(psi/2) = y/(2F)
    psi_L = 2 * math.atan(h / (2 * F)) / DEG
    psi_U = 2 * math.atan((h + D) / (2 * F)) / DEG
    psi_S = (psi_U - psi_L) / 2
    psi_B = (psi_U + psi_L) / 2
    psi_C = 2 * math.atan(H / (2 * F)) / DEG
    return OffsetGeometry(F, D, H, psi_L, psi_U, psi_S, psi_B, psi_C, fD_from_half_angle(psi_S))


def offset_from_tv_measurements(long_axis: float, short_axis: float, depth: float) -> dict:
    """OE2IGL/Legon quick formula for TV offset dishes (lower rim at vertex):
    f = short^3/(16*long*depth); tilt = arccos(short/long)."""
    f = short_axis ** 3 / (16 * long_axis * depth)
    tilt = math.acos(short_axis / long_axis) / DEG
    geo = offset_geometry(f, short_axis, 0.0)
    # string lengths: bottom rim = f (vertex), top rim distance from focus
    y_top = short_axis
    x_top = y_top ** 2 / (4 * f)
    top_string = math.hypot(f - x_top, y_top)
    return {"f": f, "tilt_from_vertical_deg": tilt, "bottom_string": f, "top_string": top_string, "geometry": geo}


def fit_offset_parabola(points_xy: np.ndarray, f_range=(0.2, 3.0), steps: int = 2000) -> dict:
    """Least-squares fit of profile points (x along beam axis depth, y along long axis, measured in the
    dish's own frame) to a rotated parabola with vertex at the lower rim (W1GHZ HDL_ANT v3 approach).
    Returns f, tilt and rms error. points_xy[:,0]=depth, [:,1]=position from lower rim."""
    pts = np.asarray(points_xy, float)
    best = None
    for tilt in np.linspace(-45, 45, int(steps) * 5 + 1):
        t = tilt * DEG
        # rotate measured frame into parabola frame; for fixed tilt, 1/(4f) is a linear LSQ
        xr = pts[:, 0] * math.cos(t) + pts[:, 1] * math.sin(t)
        yr = -pts[:, 0] * math.sin(t) + pts[:, 1] * math.cos(t)
        g = float(np.sum(xr * yr ** 2) / np.sum(yr ** 4))
        if g <= 0:
            continue
        e = float(np.sqrt(np.mean((xr - g * yr ** 2) ** 2)))
        if best is None or e < best[0]:
            best = (e, 1.0 / (4 * g), tilt)
    return {"f": best[1], "tilt_deg": best[2], "rms": best[0]}
