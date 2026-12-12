#!/usr/bin/env python3
"""v4.0 Pre-Registration PDF generator. Reads only: the published v3.7 per-seed file
(seeds 150-199), the v4.0 analytic expectation, the VELO geometry module, the pre-freeze
closure (G0) result, the smoke log and the logic-test output. No v4.0 quantity on a
registered seed is read."""
import os, io, json, csv, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
import velo_geom_v40 as G

_DIR = os.path.dirname(os.path.abspath(__file__))
DOI = '10.5281/zenodo.25037192'
V37_POST = '10.5281/zenodo.24999100'
V37_PRE = '10.5281/zenodo.24975644'
V36_POST = '10.5281/zenodo.24964324'
V36_PRE = '10.5281/zenodo.24958008'
DATE = '2026-12-10'

# ── inputs ──
P37 = {}
with open(os.path.join(_DIR, 'v37_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        P37.setdefault((r['arm'], int(r['x'])), []).append(r)


def p37(what, e, arm='M', x=0):
    rs = P37[(arm, x)]
    if what.startswith('rho'):
        suf = 'ho' if what == 'rhoho' else ''
        return float(np.mean([float(r[f'ul2s{suf}_{e}']) / float(r['ul_full']) for r in rs]))
    if what == 'RUL':
        return float(np.mean([float(r['ul_pos']) / float(r['ul_full']) for r in rs]))
    return float(np.mean([float(r[f'{what}_{e}']) for r in rs]))


_ZZ = np.linspace(200, 2500, 2300001)
FRAC_PIX_R = float((np.abs(_ZZ[:, None] - np.array([230, 300, 450, 620, 820, 1100, 1500, 1900, 2300])) < 50).any(1).mean())
AN = json.load(open(os.path.join(_DIR, 'analytic_expectations_v40.json')))
CLO = json.load(open(os.path.join(_DIR, 'v40_prefreeze_closure.json')))
SMOKE = open(os.path.join(_DIR, 'smoke_run.log')).read()
LT = re.search(r'(\d+)/(\d+) tests passed', open(os.path.join(_DIR, 'logic_tests_v40_output.txt')).read())

# ── styles (as v3.7) ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
                   ('DejaVu-BoldItalic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, path))
registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-BoldItalic')
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTGREEN = HexColor('#e8f5e9')
sTitle = ParagraphStyle('T', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE, alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('S', fontName=FONT, fontSize=10, leading=13, textColor=GREY, alignment=TA_CENTER, spaceAfter=6*mm)
sSubMain = ParagraphStyle('SM', parent=sSub, fontSize=11, textColor=BLUE)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE, spaceBefore=7*mm, spaceAfter=3*mm, keepWithNext=1)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE, spaceBefore=4*mm, spaceAfter=2*mm, keepWithNext=1)
sBody = ParagraphStyle('B', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bu', parent=sBody, leftIndent=6*mm, firstLineIndent=-3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('C', fontName=FONTI, fontSize=8, leading=10, textColor=GREY, spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFoot = ParagraphStyle('F', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY, alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Bx', parent=sBody, backColor=LTYELLOW, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sGreen = ParagraphStyle('G', parent=sBody, backColor=LTGREEN, borderPadding=4, spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)
lp, ffit, epss = "λ<sub>pos</sub>", "f<sub>fit</sub>", "ε*"
ULf, UL2, ULp, rho, ell = "UL<sub>full</sub>", "UL<sub>2s</sub>", "UL<sub>pos</sub>", "ρ", "ℓ"
t1ho, rhoho, ffho, e1ho = "t<sub>1</sub><super>ho</super>", "ρ<super>ho</super>", "f<sub>fit</sub><super>ho</super>", "ε<sub>1</sub><super>ho</super>"
X0 = "X/X<sub>0</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def H(c):
    return [P(x, sTH) for x in c]


def table(h, rows, w):
    t = Table([h] + rows, colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


def pc(v, d=2):
    return f"{(v - 1) * 100:+.{d}f}%"


# published v3.7 numbers (reference geometry, arm M, x = 0, seeds 150-199)
R_HO97, R98, R97, R965 = p37('rhoho', '0.970'), p37('rho', '0.980'), p37('rho', '0.970'), p37('rho', '0.965')
F_HO97, F98, F965 = p37('ffitho', '0.970'), p37('ffit', '0.980'), p37('ffit', '0.965')
E_HO97 = p37('eps1ho', '0.970')
RUL_R = p37('RUL', None)
L97, L98 = p37('ell', '0.970'), p37('ell', '0.980')
AR, AV, AI = AN['R'], AN['V'], AN['V_idealised_stage1_at_3pct']
NS_V = AV['expected_signal_in_fiducial_of_300k']
bsd = float(np.sqrt(0.97 * 0.03 / NS_V))
SH = float(np.sinh(2.0))


def fig():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0), dpi=200, gridspec_kw=dict(width_ratios=[1.15, 1]))
    a = ax[0]
    zz = np.linspace(0, 200, 10)
    a.axhspan(0, G.R_FOIL_IN, color='#eef3f8', zorder=0)
    a.fill_between([0, 200], G.R_FOIL_IN, G.R_FOIL_OUT, color='#f3d9b1', zorder=1, label='RF-foil crossing (r = 3.5–5.0 mm)')
    for z in sorted([25.0 * k for k in range(9)] + [12.5 + 25.0 * k for k in range(8)]):
        hit = z in G.MODULE_Z
        a.plot([z, z], [G.R_ACTIVE_IN, G.R_ACTIVE_IN + G.TILE_LEN], color='#1f6fb4' if hit else '#b9c7d6',
               lw=1.4 if hit else 0.9, zorder=2)
    a.plot([], [], color='#1f6fb4', lw=1.4, label='module crossed (12)')
    a.plot([], [], color='#b9c7d6', lw=0.9, label='module not crossed')
    a.plot(zz, zz / SH, color='#d0611a', lw=1.3, zorder=3, label='line of flight, η = 2')
    a.axvspan(G.VELO['z_lo'], G.VELO['z_hi'], color='#2a9d5c', alpha=0.06, zorder=0)
    a.set_xlim(0, 200); a.set_ylim(0, 56)
    a.set_xlabel('z (mm)', fontsize=7.5); a.set_ylabel('r (mm)', fontsize=7.5)
    a.set_title('(a) simplified VELO, side view (toy)', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    a.legend(fontsize=5.6, frameon=False, loc='upper left')
    a = ax[1]
    for zc, x0, hw in G.VELO_BANDS:
        foil = zc < 20
        a.bar(zc, 100 * x0 * (1 / np.tanh(2.0)), width=2 * hw, color='#e0a458' if foil else '#1f6fb4', align='center')
    a.axvspan(G.VELO['z_lo'], G.VELO['z_hi'], color='#2a9d5c', alpha=0.06)
    a.text(95, 1.05, 'fiducial 10–180 mm', fontsize=6, color='#2a7a4c', ha='center')
    a.set_xlim(0, 200); a.set_ylim(0, 1.15)
    a.set_xlabel('z (mm)', fontsize=7.5); a.set_ylabel(r'generated $X/X_0$ per band (%), before $f$', fontsize=7.5)
    a.set_title('(b) the 13 material bands', fontsize=8, loc='left'); a.tick_params(labelsize=6.5)
    fig.tight_layout()
    bb = io.BytesIO(); fig.savefig(bb, format='png'); plt.close(fig); bb.seek(0)
    return bb


OUT = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v4.0_Pre-Registration_Two-Stage-Discriminator-at-3pct-Loss-Budget-'
                   f'in-Simplified-Run3-LHCb-VELO-Geometry_{DATE}.pdf')
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v4.0 Pre-Registration', author='W. S. Paik')
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v4.0 — Pre-Registration", sTitle))
S.append(P("Two-Stage Discriminator at a 3% Loss Budget in a Simplified Run 3 LHCb VELO Upgrade I Material Geometry", sSubMain))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;DOI: {DOI}"
           f"&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>Predecessor: v3.7 post-registration, DOI {V37_POST}", sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY)); S.append(Spacer(1, 4*mm))

# 1
S.append(P("1. Abstract", sH1))
S.append(P(
    f"v3.7 (post-registration DOI {V37_POST}, verdict SUPPORTED) showed that, in the CMS-like toy geometry used since "
    f"v2.2, the two-stage scheme — a position-based pre-selection {lp} ≥ t<sub>1</sub> keeping a fraction {epss} of the "
    f"signal, then the full material tag on the survivors — keeps its 3% operating point ({epss} = 0.97) when the "
    f"stage-1 threshold is set on an independent calibration seed: mean cost {pc(R_HO97, 4)}, mean achieved signal "
    f"retention {E_HO97 * 100:.3f}%, {ffit} = {F_HO97:.3f} (arm M, x = 0). v4.0 changes the material geometry; the "
    f"toy's response rules are unchanged. The band list along the toy's fixed-η line of flight is replaced by a simplified Run 3 LHCb VELO "
    f"Upgrade I geometry: the RF foil and the twelve pixel modules the line crosses (13 bands, z = 10–180 mm), with "
    f"positions and thicknesses from public LHCb documents. Generator, kinematics, resolutions, B field, material scale, "
    f"tag formula, overlay, scans, stage-1 rule and held-out calibration are the published v3.7 code, imported unchanged. "
    f"Because those rules depend on where the material is, the vertex resolution actually applied and the fit term change "
    f"with the geometry (§2.1): v4.0 compares two material layouts and selection ranges under the same toy response rules."))
S.append(P(
    f"On 50 new evaluation seeds (i = 250–299, calibration seeds 300–349) the published reference geometry (R) and the "
    f"VELO geometry (V) are run on the same seeds, at {epss} = 0.98, 0.97 and 0.965 with in-sample and held-out "
    f"thresholds. Four Core predictions ask whether the 3% point carries over to V: held-out cost under 1%, mean "
    f"retention at least 96.5%, a larger {ffit} than in R, and a 2% budget costing under 0.5%. Six Secondary and two "
    f"Diagnostic predictions are fixed as well."))
S.append(P(
    f"<b>No pilot.</b> Seeds 250–349 have not been run, and no quantity of the VELO geometry has been computed on any "
    f"seed except in a smoke test on the unregistered seeds 0 and 1, which printed PASS/FAIL only. The predictions rest "
    f"on the published v3.7 results and on an analytic calculation from the band lists and the generator's "
    f"distributions. Before freezing, gate G0 set the reference geometry through the same replacement mechanism and "
    f"reproduced the {CLO['g0']['n_rows']} published v3.7 rows exactly.", sBox))

# 2
S.append(P("2. Motivation and Change of Plan", sH1))
S.append(P(
    f"The v3.0–v3.7 toy places material in 17 z bands motivated by a CMS Phase-2-like endcap (z = 200–2500 mm). The "
    f"stage-1 cost found there depends on how much of the signal overlaps the material: with a flat signal in z, "
    f"{AR['signal_in_band_fraction_flat'] * 100:.1f}% of it lies inside a band. In the VELO the material sits much closer "
    f"together — modules every 12.5 mm along the line of flight, and the RF foil a few millimetres from the beam — and "
    f"the in-band fraction rises to {AV['signal_in_band_fraction_flat'] * 100:.1f}%. If a 3% stage-1 loss budget is "
    f"cheap only because little signal overlaps the material, it should become expensive here. v4.0 tests this "
    f"before any change of generator (v4.x), so that a difference cannot be attributed to the event model."))
S.append(P(
    f"<b>Change of plan (disclosed).</b> The v3.7 pre-registration (§8.1) planned a simplified three-dimensional "
    f"material model and lost signal counted per material component. v4.0 instead keeps the toy's one-dimensional "
    f"line-of-flight representation and changes only the band list, so that geometry is the only change; a 3D model "
    f"would also require a new tag. The in-band share of the lost signal is reported for all bands together, not per "
    f"component. Resolutions and the 3.8 T field of the toy are also kept, although the VELO sits in an almost "
    f"field-free region and resolves vertices better; changing them is planned as a separate step (§9).", sBox))
S.append(P("2.1 What “Only the Geometry Changes” Means", sH2))
S.append(P(
    f"The response formulas and their parameters are fixed: the frozen generator's z-resolution choice (pixel quality "
    f"1.0 mm, strip quality 3.0 mm, a 0.05 mm floor and the kinematic term), the angular and momentum resolutions, the "
    f"3.8 T field and the Δχ²<sub>3D</sub> construction. Three of these rules, however, read the material list: (i) a "
    f"vertex gets pixel-quality z resolution only if its true z lies within 50 mm of a generator band, strip quality "
    f"otherwise; (ii) the longitudinal fit term Δχ²<sub>L</sub> is the distance to the nearest generator band in units of "
    f"the resolution; (iii) the base selection and the flat signal prior use the fiducial z range. Replacing the bands "
    f"therefore also changes the <b>applied</b> resolution, the fit term and the selection range. In R only "
    f"{FRAC_PIX_R * 100:.0f}% of the fiducial range (200–2500 mm) lies within 50 mm of one of the 9 generator disks; in V "
    f"the whole range (10–180 mm) does, so every V vertex gets pixel-quality resolution. The bands are also 12.5 mm "
    f"apart in V, so Δχ²<sub>L</sub> is bounded by a much shorter distance. v4.0 is therefore a comparison of <b>two "
    f"material layouts and selection ranges under the same toy response rules</b>, not of two layouts with identical "
    f"effective resolution; the differences between R and V include these consequences of the layout.", sBox))

# 3
S.append(P("3. Simplified VELO Geometry", sH1))
S.append(P(
    f"The toy places every vertex on the line r = z / sinh η<sub>ref</sub> with η<sub>ref</sub> = 2.0 (unchanged), so a "
    f"material element is represented by the z interval in which this line crosses it. velo_geom_v40.py builds the band "
    f"list from the values below and replaces the corresponding module attributes at run time; no frozen or published "
    f"file is edited."))
src = [
    ["Stations", "26 stations; C side at z = 12.5 + 25k mm, A side at 25k mm (z &gt; 0 used)", "LHCb-PUB-2019-008, Table 2 [V4]"],
    ["Modules", "52 modules in two retractable halves; 4 sensor tiles per module in an L shape", "[V1], [V5]"],
    ["Active silicon", "inner edge 5.1 mm from the beam; tile ~43 × 15 mm", "[V5], [V6]"],
    ["Module material", "200 µm sensor + 200 µm ASIC + 500 µm Si microchannel substrate", "[V5], [V1]"],
    ["RF foil", "aluminium alloy, nominal 250 µm (minimum 150 µm), inner radius 3.5 mm", "[V1], [V5]"],
    ["Radiation lengths", "X<sub>0</sub>(Si) = 93.7 mm, X<sub>0</sub>(Al) = 88.97 mm", "PDG [P1]"],
]
S.append(table(H(["Element", "Value used", "Source"]), [[P(a, sTDL), P(b, sTDL), P(c, sTDL)] for a, b, c in src],
               [26*mm, 104*mm, 40*mm]))
S.append(P("Table 1. Public inputs.", sCap))
asm = [
    ["Modules crossed", f"line between r = 5.1 and 5.1 + 43 mm: z = {G.Z_MOD_LO:.1f}–{G.Z_MOD_HI:.1f} mm → the 12 modules at z = 25, 37.5, …, 162.5 mm"],
    ["Module band", f"{X0} = {G.MODULE_X0 * 100:.3f}% at normal incidence; × 0.5 because the toy has no azimuth while each "
                    f"half covers about half of it → {G.MODULE_BAND_X0 * 100:.3f}%; half-width {G.HW_MODULE} mm (tile + substrate + tile, ~1.3 mm)"],
    ["RF-foil band", f"crossing at r = 3.5–5.0 mm → z = {G.Z_FOIL_LO:.2f}–{G.Z_FOIL_HI:.2f} mm, one band of half-width "
                     f"{(G.Z_FOIL_HI - G.Z_FOIL_LO) / 2:.2f} mm; foil surface taken parallel to the beam: path 0.25 mm × cosh η = "
                     f"{G.T_FOIL * np.cosh(2):.2f} mm, {X0} = {G.FOIL_PATH_X0 * 100:.3f}%"],
    ["Oblique factor", f"the frozen generator multiplies every band by 1/tanh η (plane perpendicular to the beam); the foil "
                       f"entry is {G.FOIL_BAND_X0 * 100:.3f}% so that the generated path is {G.FOIL_PATH_X0 * 100:.3f}%"],
    ["Fiducial range", "z = 10–180 mm (flat signal prior of the tag and base selection)"],
    ["Generator = tag", "the same 13 bands (the reference geometry has 9 generator disks and 17 tag bands)"],
    ["Unchanged", "η<sub>ref</sub> = 2.0, material scale f = 0.25 (E3), resolution formulas and parameters, B = 3.8 T, "
                  "ALP mass 17 MeV and cτ, sample sizes (1.5 M photons, 300 k ALPs), all seed formulas"],
    ["Follows the layout", "applied z resolution (pixel quality within 50 mm of a band), Δχ²<sub>L</sub> (distance to the "
                           "nearest band), base selection and signal prior (fiducial range); see §2.1"],
]
S.append(table(H(["Toy assumption", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in asm], [30*mm, 140*mm]))
S.append(P("Table 2. Toy assumptions of the line-of-flight model. Each is a simplification, not a measured LHCb value.", sCap))
S.append(RLImage(fig(), width=170*mm, height=170*mm * 3.0 / 7.2))
S.append(P("Figure 1. (a) Side view of the toy VELO: the η = 2 line of flight (orange) leaves the beam volume through the "
           "RF-foil crossing region and then crosses the twelve modules drawn in dark blue (active silicon from r = 5.1 mm "
           "to 48.1 mm); modules it misses are light. (b) The resulting 13 bands as generated ("
           "X/X<sub>0</sub> after the oblique factor, before the material scale f = 0.25). The shaded range is the fiducial "
           "region.", sCap))
S.append(P(
    f"<b>What this geometry is not.</b> There is no azimuthal structure, no corrugation of the foil, no overlap between "
    f"the halves, no hybrid, cables or vacuum tank, and no material beyond the last crossed module. The line of flight "
    f"starts at the nominal interaction point. The model keeps the two features that matter for the stage-1 question: "
    f"closely spaced thin layers and a dominant foil near the beam.", sBody))

# 4
S.append(P("4. Experimental Design", sH1))
S.append(P("4.1 Configuration", sH2))
cfg = [
    ["Geometries", "R: published reference (9 generator disks, 17 tag bands, z = 200–2500 mm). V: VELO (13 bands, z = 10–180 mm)."],
    ["Evaluation seeds", "i = 250–299 (new; data seeds 100i+5, 100i+11, pile-up 100i+77, 100i+78); the same seeds for R and V"],
    ["Calibration seeds", "j = i + 50 = 300–349 (new); used only to set the held-out stage-1 threshold"],
    ["Budgets", f"{epss} ∈ {{0.98, 0.97, 0.965}}, each with the in-sample and the held-out threshold; integer rule ⌈{epss}·n⌉"],
    ["Arms, overlay", "T, M (primary), M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.2 overlay unchanged"],
    ["Grid, trimming, UL proxy", "v3.4 threshold grid (max 100); 1% trimming; max(3, 2√B)/S over the registered mass windows"],
    ["Code path", "run_v37_prereg.py imported unchanged (and through it v3.6–v3.2); new code: velo_geom_v40.py, run_v40_prereg.py"],
    ["Frozen modules", "endcap_sim.py, mtag_v24.py, mtag_v22.py (MD5-verified, files unchanged since v3.0)"],
    ["Worker processes", "start method spawn on every platform; geometry applied and verified inside each worker (§4.3)"],
]
S.append(table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg], [36*mm, 134*mm]))
S.append(P("4.2 Quantities (definitions of v3.6/v3.7)", sH2))
S.append(P(
    f"Stage 1 keeps {lp} ≥ t<sub>1</sub>({epss}); stage 2 applies the full-tag scan to the survivors. {ffit} is the "
    f"fraction of base conversions with {lp} ≥ t<sub>1</sub>, a toy proxy for the number of full vertex fits, not a CPU "
    f"time. The sensitivity cost is {rho}({epss}) = {UL2}/{ULf}. The held-out threshold {t1ho} is the same rule applied "
    f"to calibration seed j = i + 50 and used unchanged on seed i; only t<sub>1</sub> is transferred, while stage 2 and the "
    f"full-tag reference are optimised on seed i. {e1ho} is the achieved signal retention. The lost signal is the "
    f"full-tag selection K with {lp} &lt; t<sub>1</sub>; {ell} is its fraction of K; a vertex is in-band if its true z lies in "
    f"one of the bands of the geometry being run. In-band shares are pooled over seeds. Every prediction uses means over "
    f"seeds 250–299; a mean of per-seed ratios is used for {rho}."))
S.append(P(
    f"<b>Paired comparison.</b> R and V use the same seed formulas, so the same random streams; the samples still differ "
    f"because the material, the fiducial range and the base selection differ. The pairing removes common fluctuations, "
    f"not the effect of the geometry, which is the quantity of interest.", sBody))
S.append(P("4.3 Gates", sH2))
gates = [
    ["G0", "Identity and reproduction", f"The geometry is set with apply(REFERENCE) in the parent and inside every worker "
     f"process; every replaced attribute must equal the value recorded from the unchanged modules exactly, in each process. Then, on seeds 150–199 (calibration 200–249), the published v3.7 rows "
     f"must be reproduced: full tag, {lp}, in-sample two-stage and lost-signal location at {epss} = 0.98, 0.97, 0.965 and "
     f"held-out at 0.97, 0.965 — relative 1e-9; t<sub>full</sub>, t<sub>pos</sub>, t<sub>1</sub>, t<sub>2s</sub>, {t1ho} and "
     f"t<sub>2s</sub><super>ho</super> exactly; NaN, missing or finite/non-finite mismatch fails. On failure the run writes "
     f"v40_g0_failure.json and stops (exit code 2) before any seed 250–349 is run."],
    ["G1", "Structure", f"For each geometry on seeds 250–299: every per-seed result comes from a worker whose replaced "
     f"attributes equalled the intended geometry exactly, before and after the seed, and is tagged with that geometry; "
     f"in-sample ε<sub>1</sub> ≥ {epss}; in-sample {ffit} non-increasing as {epss} falls; window-tracking scan equal to the "
     f"published scan; 0 ≤ {ell} ≤ 1; {UL2} ≤ {ULf}/(1 − {ell}) (relative 1e-9) for both thresholds; every {t1ho} is a "
     f"{lp} value of the calibration seed; all used quantities finite; evaluation and calibration seeds disjoint from each "
     f"other and from seeds 50–249."],
    ["G2", "Ceiling", f"For every geometry, arm, x, {epss} and threshold mode: at most 5% of seeds with the two-stage optimum "
     f"at λ = 100 and B &gt; 0."],
]
S.append(table(H(["ID", "Gate", "Criterion"]), [[P(a, sTDB), P(b, sTD), P(c, sTDL)] for a, b, c in gates], [12*mm, 26*mm, 132*mm]))
S.append(P(
    "<b>Worker processes.</b> The runner uses the <i>spawn</i> start method on every platform (the default on macOS), so "
    "a worker never inherits module state from the parent. Every task applies its geometry inside the worker, checks "
    "the worker's module state exactly before and after the seed, and returns the result tagged with the geometry. A "
    "mismatch raises an error, writes v40_geometry_failure.json and stops the run (exit code 2).", sBox))

# 5
S.append(P("5. Pre-Freeze Work (Disclosed)", sH1))
S.append(P("5.1 Analytic Expectation", sH2))
S.append(P(
    "analytic_expectations_v40.py uses only the band lists and the generator's analytic distributions "
    "(p<sub>T</sub> = 20 + Exp(80) GeV, η = 2, exponential decay length); no toy sample is generated."))
rows = [[P(a, sTDL), P(b, sTD), P(c, sTD)] for a, b, c in [
    ["Fiducial z range (mm)", "200–2500", "10–180"],
    ["Bands (generator / tag)", f"{AR['n_gen_bands']} / {AR['n_tag_bands']}", f"{AV['n_gen_bands']} / {AV['n_tag_bands']}"],
    ["Flat signal inside a tag band", f"{AR['signal_in_band_fraction_flat'] * 100:.2f}%", f"{AV['signal_in_band_fraction_flat'] * 100:.2f}%"],
    ["Conversion probability per photon (f = 0.25)", f"{AR['conversion_probability_per_photon'] * 100:.2f}%", f"{AV['conversion_probability_per_photon'] * 100:.2f}%"],
    ["Expected conversions of 1.5 M photons (before cuts)", f"~{AR['expected_conversions_of_1p5M_photons']:,.0f}", f"~{AV['expected_conversions_of_1p5M_photons']:,.0f}"],
    ["ALP decays in the fiducial range, of 300 k", f"~{AR['expected_signal_in_fiducial_of_300k']:,.0f}", f"~{NS_V:,.0f}"],
    ["Share of conversions in the RF foil", "–", f"{AV['band_share_of_conversions'][0] * 100:.1f}%"],
]]
S.append(table(H(["Quantity", "R", "V"]), rows, [86*mm, 42*mm, 42*mm]))
S.append(P("Table 3. Analytic expectation (analytic_expectations_v40.json). The signal count before the base p<sub>T</sub> "
           "cuts; in R the sample is capped at 50 000 base signal vertices.", sCap))
S.append(P(
    f"<b>Idealised stage 1 in V.</b> With perfect resolution, stage 1 at the 3% budget removes the signal where the "
    f"conversion density is highest — the module bands ({AI['conversion_density_per_mm']['module']:.4f} per mm, against "
    f"{AI['conversion_density_per_mm']['foil']:.4f} in the foil band). {AI['signal_in_module_bands'] * 100:.1f}% of a flat signal "
    f"lies in module bands, so the 3% cut takes about {AI['share_of_module_band_signal_removed'] * 100:.0f}% of it, and "
    f"with it about the same share of the module conversions: {ffit} ≈ {AI['ffit_idealised']:.2f}, against the measured "
    f"{F_HO97:.3f} in R (v3.7). This heuristic sets only the direction of C3; resolution smears it in either direction."))
S.append(P("5.2 Other Pre-Freeze Runs", sH2))
smoke_ok = 'PASS' in SMOKE
for t in [
    "• <b>Review fix before publication (disclosed).</b> The first build applied the geometry in the parent process "
    "only and relied on worker processes inheriting it. A review reproduced that under the spawn start method a worker "
    "then reads the reference geometry although the parent holds VELO, and the parent-side state check did not see "
    "this. The runner was changed as described in §4.3, the tests below include this case, and the smoke test and G0 "
    "were rerun with the corrected runner; the earlier closure log is kept as closure_run_fork_superseded.log. No "
    "registered seed was run in either build.",
    f"• <b>G0 (closure mode, seeds 150–199, calibration 200–249, reference geometry applied in every worker):</b> geometry "
    f"identity {CLO['g0']['geometry_identity']}; {CLO['g0']['n_rows']} rows, {CLO['g0']['n_mismatches']} mismatches, "
    f"maximum relative deviation {CLO['g0']['max_rel_deviation']:g}. Only published v3.7 quantities were computed.",
    f"• <b>Smoke test (pre-freeze seeds i = 0 and 1, not registered):</b> {'PASS' if smoke_ok else 'FAIL'}. It first checks the "
    f"worker geometry under spawn (a worker that applies nothing holds the reference although the parent holds VELO; after "
    f"the in-worker apply it holds exactly R or V), then runs seed 0 for both geometries through the registered worker "
    f"path, but prints PASS/FAIL only; no value is written, read or used.",
    f"• <b>Logic and geometry tests:</b> {LT.group(1)}/{LT.group(2)} passed: band positions and {X0}, exact identity of "
    f"apply(REFERENCE) and restoration after V, worker-side geometry under spawn and failure on a worker mismatch, every prediction margin and tie, the verdict map, G0 failing on a "
    f"one-ulp threshold shift, NaN or a missing value, and G1/G2 failure modes on synthetic rows.",
    "• <b>Data at freeze:</b> seeds 250–349 have not been run; no output exists for them.",
]:
    S.append(P(t, sBullet))

# 6
S.append(P("6. Hypothesis and Predictions", sH1))
S.append(P(
    "<b>Hypothesis.</b> In this toy the 3% operating point of the two-stage scheme carries over to a simplified Run 3 "
    "LHCb VELO geometry: with a held-out stage-1 threshold the cost stays below 1% and the mean retention at or above "
    "96.5%, the 2% budget costs under 0.5%, and the closer-packed material sends a larger fraction of conversions to "
    "the full fit than the reference geometry.", sGreen))
PR = [
    ["C1", "Core", f"{rhoho}<sub>V</sub>(0.97) &lt; 1.01", "M, x = 0"],
    ["C2", "Core", f"{e1ho}<sub>V</sub>(0.97) ≥ 0.965", "M, x = 0"],
    ["C3", "Core", f"{ffho}<sub>V</sub>(0.97) &gt; {ffho}<sub>R</sub>(0.97) (same seeds)", "M, x = 0"],
    ["C4", "Core", f"{rhoho}<sub>V</sub>(0.98) &lt; 1.005", "M, x = 0"],
    ["S1", "Secondary", f"{rhoho}<sub>R</sub>(0.97) &lt; 1.01 (reference replicates v3.7 on new seeds)", "M, x = 0"],
    ["S2", "Secondary", f"{ffho}<sub>R</sub>(0.97) &lt; 0.30", "M, x = 0"],
    ["S3", "Secondary", "pooled in-band share of lost signal, V, held-out, ε* = 0.97, &gt; 0.5", "M, x = 0"],
    ["S4", "Secondary", f"{rho}<sub>V</sub>(0.965) &gt; {rho}<sub>V</sub>(0.97), in-sample", "M, x = 0"],
    ["S5", "Secondary", f"|mean ({UL2}<super>ho</super> − {UL2})/{ULf}|<sub>V</sub> &lt; 0.002 at ε* = 0.97", "M, x = 0"],
    ["S6", "Secondary", f"mean ({ULp}/{ULf})<sub>V</sub> &gt; mean ({ULp}/{ULf})<sub>R</sub>", "M, x = 0"],
    ["D1", "Diagnostic", f"{rhoho}<sub>V</sub>(0.97, x = 400) &lt; 1.01", "M, x = 400"],
    ["D2", "Diagnostic", f"max over ε* ∈ {{0.98, 0.97, 0.965}} of |{e1ho}<sub>V</sub> − ε*| &lt; 0.005", "M, x = 0"],
]
S.append(table(H(["ID", "Tier", "Criterion (means over seeds 250–299)", "Arm, x"]),
               [[P(a, sTDB), P(b, sTD), P(c, sTDL), P(d, sTD)] for a, b, c, d in PR], [12*mm, 22*mm, 110*mm, 26*mm]))
S.append(P(f"Subscripts R and V denote the geometry; superscript ho the held-out threshold.", sCap))
S.append(P("6.1 Rationale and Margins", sH2))
for t in [
    f"<b>C1, C4.</b> The bound {UL2} ≤ {ULf}/(1 − {ell}) caps the cost by the share of the full-tag selection that stage 1 "
    f"removes. In R this share was {L97 * 100:.3f}% at 3% and {L98 * 100:.4f}% at 2% (v3.7), because the stage-1 cut fell "
    f"almost entirely on signal the full tag rejected anyway. In V three times as much signal overlaps the material, so "
    f"stage 1 at 3% must cut inside the bands, where the full tag also keeps some signal through its fit term. If the "
    f"full tag keeps most in-band signal, {ell} approaches the budget and the cost approaches 3% (2% at {epss} = 0.98); if "
    f"it rejects most of it, the cost stays small. The margins — the v3.6/v3.7 margins of 1% at 3% and 0.5% for a "
    f"near-free point — sit between these limits; C1 and C4 are the open questions of this study.",
    f"<b>C2, D2.</b> The calibration and evaluation seeds come from the same toy. With about {NS_V:,.0f} ALP decays in the "
    f"V fiducial range per seed, the binomial spread of the passing fraction at 0.97 is about {bsd * 100:.2f} percentage "
    f"points per sample, {bsd * np.sqrt(2) * 100:.2f} for the difference of two samples, and about "
    f"{bsd * np.sqrt(2) / np.sqrt(50) * 100:.2f} for a mean over 50 seeds; ties in {lp}, more likely with fewer events, can "
    f"shift the quantile systematically. C2 is one-sided (retention above the target passes); D2 tests both directions.",
    f"<b>C3.</b> Analytic direction (§5.1): idealised {ffit} ≈ {AI['ffit_idealised']:.2f} in V against {F_HO97:.3f} "
    f"measured in R. C3 asks only for the order, on the same seeds.",
    f"<b>S1, S2.</b> Replication of the v3.7 reference values ({pc(R_HO97, 4)}, {ffit} = {F_HO97:.3f}) on seeds 250–299 "
    f"with the v3.7 margins; they check that the geometry replacement leaves R unchanged beyond seed fluctuations.",
    f"<b>S3.</b> In V most of the removed signal is in-band by construction of the idealised picture; whether the lost "
    f"part (signal also kept by the full tag) is in-band too is less certain, because the full tag keeps in-band signal "
    f"mainly when its fit term is large.",
    f"<b>S4.</b> In R the cost rose from {pc(R97, 4)} at 3% to {pc(R965, 3)} at 3.5% (v3.7); C1 of v3.7 found strict order. "
    f"S4 asks for the same order in V.",
    f"<b>S5.</b> As v3.7 S6 (observed 3.4e-5 in R); the margin 0.002 is kept although the V sample is smaller.",
    f"<b>S6.</b> {ULp}/{ULf} was {RUL_R:.3f} in R (v3.7). With more signal in the bands, the position term alone should "
    f"lose more relative to the full tag, which can recover in-band signal through the fit term.",
    "<b>D1.</b> The overlay inflates the vertex resolution by up to √2.5 at x = 400; with bands 12.5 mm apart and "
    "a resolution of order 1 mm this blurs the bands but does not merge them. D1 is diagnostic only.",
]:
    S.append(P(t, sBody))
S.append(P("6.2 Interpretation Map and Decision Rules", sH2))
imap = [
    ["C1–C4 ✓", "SUPPORTED", "The 3% (and 2%) operating point carries over to the simplified VELO geometry with a "
     "held-out threshold, at the price of more full fits than in the reference geometry."],
    ["C1 ✗ and C4 ✗", "NOT SUPPORTED", "In the VELO-like geometry both the 3% and the 2% budgets cost more than their "
     "margins: the reference operating point does not carry over; a smaller budget or a different stage-1 criterion is needed."],
    ["otherwise", "PARTIAL", "For example: the 2% point carries over but the 3% point does not (C1 ✗), or the "
     "retention falls short (C2 ✗), or V does not need more full fits (C3 ✗)."],
]
S.append(table(H(["Core outcome", "Verdict", "Reading"]), [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap],
               [32*mm, 30*mm, 108*mm]))
for t in [
    "• <b>Order.</b> G0 on seeds 150–199 (reference geometry), then seeds 250–299 with calibration 300–349 in geometry R, "
    "then the same seeds in geometry V; G1 and G2 before any prediction.",
    "• <b>Gate failures.</b> G0 fails: v40_g0_failure.json, exit code 2, no seed 250–349 run, verdict NOT EVALUATED "
    "(code failure). G1 fails: every prediction NOT EVALUATED. G2 fails: every prediction NOT EVALUABLE, verdict "
    "INDETERMINATE (ceiling); all values are still reported.",
    "• <b>Margins.</b> Means rounded to 10 decimals; a value equal to a margin is REFUTED, except C2 (≥ 0.965). C3, S4 and "
    "S6 need strict inequality. Non-finite values give NOT EVALUABLE.",
    "• <b>Verdict.</b> NOT EVALUATED if G0 or G1 fails; INDETERMINATE if G2 fails or any of C1–C4 is not evaluable; "
    "SUPPORTED if C1–C4 are all confirmed; NOT SUPPORTED if C1 and C4 are both refuted; PARTIAL otherwise.",
    "• <b>Reporting.</b> Every geometry, budget, threshold mode, arm and x is reported, including values no prediction uses.",
]:
    S.append(P(t, sBullet))

# 7
S.append(P("7. Interpretive Limits", sH1))
for t in [
    "• The VELO geometry is a one-dimensional line-of-flight caricature at a single η, with azimuth averaged; it is not "
    "a description of the LHCb VELO and its numbers are not LHCb performance figures.",
    "• The applied resolution and fit term follow the band layout (§2.1), so R and V differ in more than the material "
    "itself; the study does not separate these effects.",
    "• Resolutions, the 3.8 T field and the generator are those of the earlier toy; at LHCb the VELO is nearly field-free, "
    "vertex resolution is much better than the toy's ~1 mm, and momentum is measured downstream.",
    f"• {ffit} is a toy proxy for the number of full fits, not a CPU time; the UL proxy is not an analysis sensitivity.",
    "• The held-out threshold tests statistical transfer within one toy, not a transfer from simulation to data.",
    "• Nothing here is calibrated to LHCb or any other detector.",
]:
    S.append(P(t, sBullet))

# 8
S.append(P("8. Archived Code and Outputs", sH1))
S.append(P(
    "run_v40_prereg.py (registered runner: --closure, --smoke, full run), velo_geom_v40.py, logic_tests_v40.py and "
    "output, analytic_expectations_v40.py with its JSON and output, v40_prefreeze_closure.json, closure_run.log, "
    "smoke_run.log, closure_run_fork_superseded.log and v40_prefreeze_closure_fork_superseded.json (first build, superseded), generate_v40_prereg.py; unchanged and MD5-verified: run_v37_prereg.py, v37_prereg_per_seed.csv, "
    "run_v36_prereg.py, v36_prereg_per_seed.csv, run_v35_prereg.py, v35_prereg_per_seed.csv, run_v34_prereg.py, "
    "run_v33_prereg.py, fitterm_v33.py, run_v32_prereg.py, pileup_v32.py, v34_prereg_per_seed.csv, "
    "v32_prereg_per_seed.csv, and frozen/ (endcap_sim.py, mtag_v24.py, mtag_v22.py). The registered run writes "
    "v40_prereg_results.json, v40_prereg_per_seed.csv and v40_prereg_prediction_scorecard.csv."))

# 9
S.append(P("9. Future Directions", sH1))
S.append(P("Plan only: criteria, margins and validation of later studies are fixed in their own pre-registrations.", sBox))
for t in [
    "• <b>v4.1 — VELO-like response.</b> One change at a time on the v4.0 geometry: vertex resolution and the absence of "
    "a field inside the VELO; then an η scan (for example η = 3 and 4, where the line crosses more modules and the foil "
    "at larger z).",
    "• <b>Three-dimensional material model.</b> The plan of v3.7 §8.1: foil corrugation, the two halves, azimuth, and "
    "lost signal per component (foil, modules, other), with a tag defined on reconstructable quantities.",
    "• <b>v4.x — MadGraph5_aMC@NLO + Pythia 8.</b> tt̄ + ALP events from a public ALP UFO model [G1–G3], changing only the "
    "signal generator on a fixed geometry; Delphes [G4] and Geant4 [G5] later and separately.",
    "• <b>Material and timing programme (v4.x–v5.0).</b> X/X<sub>0</sub> scans from the Run 3 VELO to LHCb Upgrade II "
    "scenarios [E12, E13] and FCC-ee vertex detectors [F3, F4]; timing as an effective overlay strength at LHCb and "
    "time-of-flight at FCC-ee [F5].",
    "• <b>Later.</b> A cost model with a stated cost ratio, and a dimuon control channel.",
]:
    S.append(P(t, sBullet))

# 10
S.append(P("10. DOI Chain", sH1))
chain = [("<b>v4.0 prereg</b>", DOI, "Two-Stage Discriminator at a 3% Loss Budget in a Simplified Run 3 LHCb VELO Geometry (this document)"),
         ("v3.7 post-reg", V37_POST, "Fine Loss-Budget Scan and Held-Out Threshold Calibration — results (SUPPORTED)"),
         ("v3.7 prereg", V37_PRE, "Fine Loss-Budget Scan Between 3% and 5% and Held-Out Threshold Calibration"),
         ("v3.6 post-reg", V36_POST, "Loss-Budget Scan and Location of the Removed Signal — results (SUPPORTED)"),
         ("v3.6 prereg", V36_PRE, "Loss-Budget Scan of the Two-Stage Discriminator and Location of the Removed Signal")]
S.append(table(H(["Version", "DOI", "Description"]), [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                                                       for a, b, c in chain], [28*mm, 50*mm, 92*mm]))
S.append(P("Earlier versions are listed in the DOI chains of the v3.1, v3.4 and v3.7 records.", sCap))

# 11
REFS = ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
        "[V1] LHCb Collaboration, The LHCb Upgrade I, JINST 19 (2024) P05065, arXiv:2305.10515, https://arxiv.org/abs/2305.10515.",
        "[V4] LHCb Collaboration, VELO Upgrade Module Nomenclature, LHCb-PUB-2019-008, "
        "https://inspirehep.net/files/dc7dff1e304a5829e120762e29446cf8 (Table 2, module z layout).",
        "[V5] LHCb VELO Upgrade group, The LHCb VELO Upgrade Module Construction, LHCb-DP-2024-001, arXiv:2404.13615, "
        "https://arxiv.org/abs/2404.13615.",
        "[V6] K. Hennessy, LHCb VELO Upgrade, arXiv:1604.05045, https://arxiv.org/abs/1604.05045; INFIERI 2016 workshop (Lisbon) "
        "slides (sensor tile ~43 × 15 mm, L-shaped module), https://indico.cern.ch/event/497415/contributions/1176956/.",
        "[P1] Particle Data Group, Review of Particle Physics, Atomic and Nuclear Properties of Materials (Si, Al), pdg.lbl.gov.",
        "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 (2025), "
        "https://doi.org/10.17181/CERN.2RXP.HDK0.",
        "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, arXiv:2504.03088 (2025).",
        "[F3] A. Ilg, F. Palla, Design, performance and future prospects of vertex detectors at the FCC-ee, arXiv:2506.02675 (2025).",
        "[F4] A. Ilg, A. Macchiolo, F. Palla, The vertexing challenge at FCC-ee, arXiv:2502.04071 (2025).",
        "[F5] R. Aleksan, E. Perez, G. Polesello, N. Valle, Timing-based mass measurement of exotic long-lived particles at "
        "the FCC-ee, arXiv:2406.05102 (2024).",
        "[G1] J. Alwall et al., JHEP 07 (2014) 079, arXiv:1405.0301. [G2] I. Brivio et al., Eur. Phys. J. C 77 (2017) 572, "
        "arXiv:1701.05379. [G3] C. Bierlich et al., SciPost Phys. Codebases 8 (2022), arXiv:2203.11601.",
        "[G4] J. de Favereau et al., JHEP 02 (2014) 057, arXiv:1307.6346. [G5] S. Agostinelli et al., Nucl. Instrum. Meth. A "
        "506 (2003) 250.",
        f"[I1] W. S. Paik, v3.7 post-registration, DOI: {V37_POST}. [I2] W. S. Paik, v3.7 pre-registration, DOI: {V37_PRE}."]
S.append(KeepTogether([P("11. References", sH1), P(REFS[0])]))
for r in REFS[1:]:
    S.append(P(r))
S.append(Spacer(1, 5*mm)); S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration DOI {DOI}.", sFoot))
doc.build(S)
print(OUT)
