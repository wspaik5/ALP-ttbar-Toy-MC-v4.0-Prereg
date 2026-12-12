#!/usr/bin/env python3
"""Decision-logic and geometry tests for run_v40_prereg.py (no seed is run)."""
import math, copy
import numpy as np
import run_v40_prereg as R
import velo_geom_v40 as G

N = 0
FAILS = []


def check(name, cond):
    global N
    N += 1
    print(f"{'PASS' if cond else 'FAIL'}  {name}")
    if not cond:
        FAILS.append(name)


# ── Geometry ──
check('VELO: 13 bands', len(G.VELO_BANDS) == 13)
check('VELO: modules at 25..162.5 mm step 12.5', G.MODULE_Z == [25.0 + 12.5 * k for k in range(12)])
check('VELO: module window 18.5-174.5 mm (175 excluded)', abs(G.Z_MOD_LO - 18.497) < 1e-3 and abs(G.Z_MOD_HI - 48.1 * np.sinh(2.0)) < 1e-12 and G.Z_MOD_HI < 175.0)
check('VELO: module X0 = 0.961%', abs(100 * G.MODULE_X0 - 0.9605) < 1e-4)
check('VELO: module band X0 = 0.480%', abs(100 * G.MODULE_BAND_X0 - 0.4803) < 1e-4)
check('VELO: foil path X0 = 1.057%', abs(100 * G.FOIL_PATH_X0 - 1.0572) < 1e-4)
check('VELO: foil entry x 1/tanh = path', abs(G.FOIL_BAND_X0 / np.tanh(2.0) - G.FOIL_PATH_X0) < 1e-15)
check('VELO: foil band 12.69-18.13 mm', abs(G.VELO_BANDS[0][0] - G.VELO_BANDS[0][2] - 12.694) < 1e-3
      and abs(G.VELO_BANDS[0][0] + G.VELO_BANDS[0][2] - 18.134) < 1e-3)
check('VELO: all bands inside fiducial range', all(G.VELO['z_lo'] < z - h and z + h < G.VELO['z_hi'] for z, _, h in G.VELO_BANDS))
check('VELO: bands do not overlap', all(a[0] + a[2] < b[0] - b[2] for a, b in zip(G.VELO_BANDS[:-1], G.VELO_BANDS[1:])))
check('VELO: generator bands == tag bands', G.VELO['gen'] == G.VELO['tag'])

snap = R.REF['_snapshot']
check('REF: recorded from unchanged modules (9 generator, 17 tag bands)',
      len(R.REF['gen']) == 9 and len(R.REF['tag']) == 17 and R.REF['z_lo'] == 200.0 and R.REF['z_hi'] == 2500.0)
ok, st = R.set_geometry(R.REF)
check('apply(REF) is the identity (state == snapshot)', ok and st == snap)
ok, st = R.set_geometry(G.VELO)
check('apply(VELO): state == expected', ok and st == G.expected_state(G.VELO))
import endcap_sim, mtag_v24, run_v32_prereg as v32, run_v36_prereg as R36
check('apply(VELO): endcap_sim Z range 10-180', endcap_sim.Z_LO == 10.0 and endcap_sim.Z_HI == 180.0)
check('apply(VELO): endcap_sim DISK_X0 = X0 * 0.25', np.allclose(endcap_sim.DISK_X0, np.array([b[1] for b in G.VELO_BANDS]) * 0.25, rtol=0, atol=0))
check('apply(VELO): p_conv default bound to VELO bands', mtag_v24.p_conv.__defaults__[0] == G.VELO_BANDS)
check('apply(VELO): p_conv normalised over the bands',
      abs(np.trapezoid(mtag_v24.p_conv(np.linspace(0, 200, 400001), np.full(400001, 0.5)), np.linspace(0, 200, 400001)) - 1) < 1e-6)
check('apply(VELO): flat signal prior 1/170', abs(mtag_v24.p_sig(np.array([50.0]))[0] - 1 / 170) < 1e-15)
check('apply(VELO): in_band uses VELO bands', bool(R36.in_band(np.array([25.3]))[0]) and not bool(R36.in_band(np.array([31.0]))[0]))
check('apply(VELO): v32 D_BAND = 4.79 mm (foil-module gap / 2)', abs(v32.D_BAND - (25.0 - G.VELO_BANDS[0][0]) / 2) < 1e-12)
ok, st = R.set_geometry(R.REF)
check('apply(REF) after VELO restores snapshot exactly', ok and st == snap)
check('restored: p_conv default is the 17-band list', mtag_v24.p_conv.__defaults__[0] == R.REF['tag'])
bad_geom = copy.deepcopy(G.VELO); bad_geom['gen'] = bad_geom['gen'][:-1]
st = G.apply(bad_geom)
check('state check detects a geometry different from VELO', st != G.expected_state(G.VELO))
R.set_geometry(R.REF)

# ── Predictions ──
EPS = R.EPS


def agg_ok():
    a = {}
    for g in ('R', 'V'):
        for x in R.X_GRID:
            d = {}
            for e in EPS:
                k = R.ek(e)
                d[f'rhoho_{k}'] = 1.001; d[f'rho_{k}'] = 1.001; d[f'ffitho_{k}'] = 0.2
                d[f'eps1ho_{k}'] = e; d[f'inband_lostho_{k}'] = 0.7; d[f'drho_ho_{k}'] = 0.0
            d['rho_0.965'] = 1.002
            d['R_UL'] = 1.1
            a[f'geom={g},arm=M,x={x}'] = d
    a['geom=V,arm=M,x=0']['ffitho_0.970'] = 0.5
    a['geom=V,arm=M,x=0']['R_UL'] = 1.2
    return a


def st(preds):
    return {p['id']: p['status'] for p in preds}


GOK = dict(g0_passed=True, g1_passed=True, g2_passed=True)
p = R.evaluate_predictions(agg_ok(), True, True)
check('all twelve confirmed on a consistent table', all(s == 'CONFIRMED' for s in st(p).values()) and len(p) == 12)
check('verdict SUPPORTED', R.overall_verdict(GOK, p) == 'SUPPORTED')

def with_(key, val, g='V', x=0):
    a = agg_ok(); a[f'geom={g},arm=M,x={x}'][key] = val
    return st(R.evaluate_predictions(a, True, True))

check('C1 boundary: rho_V,ho(0.97) = 1.01 refuted (strict <)', with_('rhoho_0.970', 1.01)['C1'] == 'REFUTED')
check('C1 just below 1.01 confirmed', with_('rhoho_0.970', 1.0099999)['C1'] == 'CONFIRMED')
check('C2 boundary: eps1 = 0.965 confirmed (>=)', with_('eps1ho_0.970', 0.965)['C2'] == 'CONFIRMED')
check('C2 just below refuted', with_('eps1ho_0.970', 0.9649999)['C2'] == 'REFUTED')
check('C3 equal f_fit refuted (strict >)', with_('ffitho_0.970', 0.2)['C3'] == 'REFUTED')
check('C3 smaller f_fit refuted', with_('ffitho_0.970', 0.1)['C3'] == 'REFUTED')
check('C4 boundary 1.005 refuted', with_('rhoho_0.980', 1.005)['C4'] == 'REFUTED')
check('S1 uses geometry R', with_('rhoho_0.970', 1.02, g='R')['S1'] == 'REFUTED' and with_('rhoho_0.970', 1.02, g='R')['C1'] == 'CONFIRMED')
check('S2 boundary 0.30 refuted', with_('ffitho_0.970', 0.30, g='R')['S2'] == 'REFUTED')
check('S3 boundary 0.5 refuted (strict >)', with_('inband_lostho_0.970', 0.5)['S3'] == 'REFUTED')
check('S4 equal refuted', with_('rho_0.965', 1.001)['S4'] == 'REFUTED')
check('S5 |drho| = 0.002 refuted', with_('drho_ho_0.970', -0.002)['S5'] == 'REFUTED')
check('S5 negative inside limit confirmed', with_('drho_ho_0.970', -0.0019)['S5'] == 'CONFIRMED')
check('S6 equal R_UL refuted', with_('R_UL', 1.1)['S6'] == 'REFUTED')
check('D1 uses x = 400', with_('rhoho_0.970', 1.02, x=400)['D1'] == 'REFUTED' and with_('rhoho_0.970', 1.02, x=400)['C1'] == 'CONFIRMED')
check('D2 deviation 0.005 refuted', with_('eps1ho_0.965', 0.96)['D2'] == 'REFUTED')
check('D2 deviation 0.0049 confirmed', with_('eps1ho_0.980', 0.9849)['D2'] == 'CONFIRMED')
check('NaN value -> NOT EVALUABLE', with_('rhoho_0.970', float('nan'))['C1'] == 'NOT EVALUABLE')
check('missing key -> NOT EVALUABLE', st(R.evaluate_predictions({}, True, True))['C1'] == 'NOT EVALUABLE')
check('gates failed -> NOT EVALUATED', set(st(R.evaluate_predictions(agg_ok(), False, True)).values()) == {'NOT EVALUATED'})
check('ceiling failed -> NOT EVALUABLE', set(st(R.evaluate_predictions(agg_ok(), True, False)).values()) == {'NOT EVALUABLE'})


def verdict_for(**chg):
    preds = R.evaluate_predictions(agg_ok(), True, True)
    for q in preds:
        if q['id'] in chg:
            q['status'] = chg[q['id']]
    return R.overall_verdict(GOK, preds)

check('C1 and C4 refuted -> NOT SUPPORTED', verdict_for(C1='REFUTED', C4='REFUTED') == 'NOT SUPPORTED')
check('C1 refuted only -> PARTIAL', verdict_for(C1='REFUTED') == 'PARTIAL')
check('C2 and C3 refuted -> PARTIAL', verdict_for(C2='REFUTED', C3='REFUTED') == 'PARTIAL')
check('all core refuted -> NOT SUPPORTED', verdict_for(C1='REFUTED', C2='REFUTED', C3='REFUTED', C4='REFUTED') == 'NOT SUPPORTED')
check('secondary refuted does not change SUPPORTED', verdict_for(S1='REFUTED', S6='REFUTED', D1='REFUTED') == 'SUPPORTED')
check('core NOT EVALUABLE -> INDETERMINATE', verdict_for(C3='NOT EVALUABLE') == 'INDETERMINATE')
p = R.evaluate_predictions(agg_ok(), True, True)
check('G0 fail -> NOT EVALUATED (code failure)', R.overall_verdict(dict(GOK, g0_passed=False), p) == 'NOT EVALUATED (code failure)')
check('G1 fail -> NOT EVALUATED (code failure)', R.overall_verdict(dict(GOK, g1_passed=False), p) == 'NOT EVALUATED (code failure)')
check('G2 fail -> INDETERMINATE (ceiling)', R.overall_verdict(dict(GOK, g2_passed=False), p) == 'INDETERMINATE (ceiling)')

# ── G0 comparison ──
ref = R.load_v37()
key = (150, 'M', 0)
q = ref[key]


def row_from(q):
    r = {}
    for k in R.G0_PAIRS + R.G0_T1:
        r[k] = R._fval(q[k])
    for k in R.G0_T:
        r[k] = R._tval(q[k])
    for k in R.G0_B:
        r[k] = q[k] == 'True'
    r['arm'], r['x'] = 'M', 0
    return r


def g0_bad(r):
    return R.g0_compare([dict(seed_i=150, rows=[r])], ref)[0]

r0 = row_from(q)
check('G0: published row reproduces itself', g0_bad(r0) == [])
r = dict(r0); r['ul_full'] = r0['ul_full'] * (1 + 2e-9)
check('G0: relative 2e-9 deviation fails', len(g0_bad(r)) == 1)
r = dict(r0); r['ul_full'] = r0['ul_full'] * (1 + 5e-10)
check('G0: relative 5e-10 deviation passes', g0_bad(r) == [])
r = dict(r0); r['t1_0.970'] = math.nextafter(r0['t1_0.970'], math.inf)
check('G0: stage-1 threshold shifted by one ulp fails', len(g0_bad(r)) == 1)
r = dict(r0); r['t1ho_0.965'] = r0['t1ho_0.965'] * (1 + 5e-10)
check('G0: held-out threshold shifted by 5e-10 fails (exact)', len(g0_bad(r)) == 1)
r = dict(r0); r['ffitho_0.970'] = float('nan')
check('G0: NaN in a computed value fails', len(g0_bad(r)) == 1)
r = dict(r0); del r['ell_0.965']
check('G0: missing computed value fails', len(g0_bad(r)) == 1)
r = dict(r0); r['t_full'] = (r0['t_full'] or 0) + 1
check('G0: different tag threshold fails', len(g0_bad(r)) == 1)
r = dict(r0); r['t1ho_in_cal_0.970'] = not r0['t1ho_in_cal_0.970']
check('G0: calibration flag mismatch fails', len(g0_bad(r)) == 1)
ref2 = dict(ref); q2 = dict(q); q2['ul2s_0.980'] = 'nan'; ref2[key] = q2
check('G0: NaN in the published reference fails', len(R.g0_compare([dict(seed_i=150, rows=[r0])], ref2)[0]) == 1)
check('G0: row with no published counterpart fails', len(R.g0_compare([dict(seed_i=999, rows=[r0])], ref)[0]) == 1)
check('G0 compares every published v3.7 budget checked',
      {'ul2s_0.980', 'ul2s_0.970', 'ul2s_0.965', 'ul2sho_0.970', 'ul2sho_0.965', 'eps1ho_0.965'} <= set(R.G0_PAIRS))
check('G0 does not compare quantities v3.7 never published (held-out 0.98)', not any('ho_0.980' in k for k in R.G0_PAIRS + R.G0_T + R.G0_T1))
d = R.g0_check([dict(seed_i=150, cal_seed_j=200, rows=[r0])], True)[1]
check('g0_check: incomplete seed list fails', not R.g0_check([dict(seed_i=150, cal_seed_j=200, rows=[r0])], True)[0] and not d['seeds_ok'])
check('g0_check: worker without state flag fails identity',
      not R.g0_check([dict(seed_i=150, cal_seed_j=200, rows=[r0])], True)[1]['geometry_identity'])
check('g0_check: worker of geometry V fails identity',
      not R.g0_check([dict(seed_i=150, cal_seed_j=200, geom='V', worker_state_ok=True, rows=[r0])], True)[1]['geometry_identity'])
check('g0_check: identity failure alone fails', not R.g0_check([dict(seed_i=150, cal_seed_j=200, rows=[r0])], False)[0])

# ── G1 on synthetic rows ──
def fake_row(arm, x):
    r = dict(arm=arm, x=x, ul_full=1.0, ul_pos=1.1, scanw_dev=0.0, scanw_same_t=True)
    for i, e in enumerate(EPS):
        k = R.ek(e)
        for s in ('', 'ho'):
            r[f'ffit{s}_{k}'] = 0.5 - 0.1 * i
            r[f'ell{s}_{k}'] = 0.01
            r[f'ul2s{s}_{k}'] = 1.005
            r[f't1{s}_{k}'] = -1.0
            r[f't2s{s}_{k}'] = 10
            r[f'B2s{s}_{k}'] = 1.0
        r[f'eps1_{k}'] = e
        r[f'eps1ho_{k}'] = e
        r[f't1ho_in_cal_{k}'] = True
    return r


def fake_res():
    ps = [dict(seed_i=i, cal_seed_j=i + 50, geom='R', worker_state_ok=True,
               rows=[fake_row(a, x) for a in R.ARMS for x in R.X_GRID]) for i in R.SEEDS]
    pv = copy.deepcopy(ps)
    for o in pv:
        o['geom'] = 'V'
    return {'R': dict(per_seed=ps, state_ok=True), 'V': dict(per_seed=pv, state_ok=True)}

res = fake_res()
check('G1 passes on consistent synthetic rows', R.g1_check(res)[0])
res = fake_res(); res['V']['state_ok'] = False
check('G1 fails when the geometry state is not exact', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][7]['worker_state_ok'] = False
check('G1 fails when one worker did not hold the intended geometry', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][7]['geom'] = 'R'
check('G1 fails when a V result was produced under geometry R', not R.g1_check(res)[0])
res = fake_res(); del res['V']['per_seed'][7]['worker_state_ok']
check('G1 fails when a worker state flag is missing', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][3]['rows'][0]['eps1_0.970'] = 0.9699
check('G1 fails when in-sample eps1 < eps*', not R.g1_check(res)[0])
res = fake_res(); res['R']['per_seed'][0]['rows'][0]['ffit_0.965'] = 0.9
check('G1 fails when f_fit increases as eps* decreases', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][0]['rows'][0]['ul2sho_0.970'] = 1.0102
check('G1 fails when UL_2s exceeds UL_full/(1-ell)', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][0]['rows'][0]['t1ho_in_cal_0.980'] = False
check('G1 fails when a held-out threshold is not from the calibration seed', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][0]['rows'][0]['ul2s_0.970'] = float('nan')
check('G1 fails on a non-finite value', not R.g1_check(res)[0])
res = fake_res(); res['V']['per_seed'][0]['cal_seed_j'] = 260
check('G1 fails when calibration and evaluation seeds overlap', not R.g1_check(res)[0])
res = fake_res(); res['R']['per_seed'][0]['cal_seed_j'] = 249
check('G1 fails when a seed was used by v3.7', not R.g1_check(res)[0])
check('seed sets: evaluation 250-299, calibration 300-349, disjoint from 50-249',
      R.SEEDS == list(range(250, 300)) and R.CAL_SEEDS == list(range(300, 350)) and not set(R.SEEDS + R.CAL_SEEDS) & set(range(50, 250)))

# ── G2 ──
res = fake_res()
check('G2 passes with no ceiling optimum', R.g2_check(res)[0])
res = fake_res()
for o in res['V']['per_seed'][:3]:
    o['rows'][0]['t2sho_0.970'] = 100.0
check('G2 fails at 3/50 = 6% > 5%', not R.g2_check(res)[0])
res = fake_res()
for o in res['V']['per_seed'][:2]:
    o['rows'][0]['t2sho_0.970'] = 100.0
check('G2 passes at 2/50 = 4%', R.g2_check(res)[0])
res = fake_res()
for o in res['V']['per_seed'][:3]:
    o['rows'][0]['t2sho_0.970'] = 100.0; o['rows'][0]['B2sho_0.970'] = 0.0
check('G2 ignores a ceiling optimum with no background left', R.g2_check(res)[0])

# ── Worker processes (spawn) ──
import subprocess, sys, json as _json
check('registered start method is spawn', R.START_METHOD == 'spawn')
out = subprocess.run([sys.executable, '-c', 'import json, run_v40_prereg as R; print("SC" + json.dumps(R.spawn_check()))'],
                     capture_output=True, text=True, cwd=R._DIR)
sc = _json.loads([l for l in out.stdout.splitlines() if l.startswith('SC')][0][2:])
check('spawn: a worker that applies nothing holds the reference geometry although the parent applied VELO '
      '(geometry is not inherited)', sc['raw_worker_not_inherited'])
check('spawn: _ensure("V") gives the exact VELO state in the worker', sc['worker_V_exact'])
check('spawn: _ensure("R") gives the exact reference state in the worker', sc['worker_R_exact'])
try:
    G.apply(G.VELO)
    R._ensure('R')
    ok_ens = G.state() == R.REF['_snapshot']
except Exception:
    ok_ens = False
check('_ensure overrides whatever geometry the process held', ok_ens)
_orig = G.expected_state
G.expected_state = lambda g: {}
try:
    R._ensure('V'); raised = False
except R.GeometryStateError:
    raised = True
G.expected_state = _orig
R.set_geometry(R.REF)
check('_ensure raises GeometryStateError on a state mismatch', raised)

print(f"\n{N - len(FAILS)}/{N} tests passed")
raise SystemExit(1 if FAILS else 0)
