# Collects model results into numbers_brsh.json, from which all reported numbers, tables and figures are drawn.
import os, json, glob, hashlib
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results_std3"); SK = os.path.dirname(os.path.dirname(HERE))
r = lambda f: pd.read_csv(os.path.join(RES, f), encoding="utf-8-sig")
J = {"meta": {"tag": "BRSH", "results": RES}}
INFO = json.load(open(os.path.join(HERE, "panel_INFO_BRSH_std3.json"), encoding="utf-8"))
MAIN = r("S3_main_OR.csv"); HYP = MAIN[MAIN["role"] == "hypothesis"]["cov"].tolist(); FORCED = MAIN[MAIN["role"] == "forced"]["cov"].tolist()
def orrow(d): return {k: (bool(v) if k == "cred" else (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v)) for k, v in d.items() if k in ("OR", "lo", "hi", "P_gt1", "cred")}

PN = pd.read_csv(os.path.join(HERE, "panel_BRSH_std3.csv"), encoding="utf-8-sig"); FO = pd.read_csv(os.path.join(SK, "02_panel", "BRSH_fh_outcomes.csv"), encoding="utf-8-sig")
J["desc"] = {"n_districts": int(PN.fbd_region.nunique()), "n_years": int(PN.year.nunique()), "n_obs": int(len(PN)), "year0": int(PN.year.min()), "year1": int(PN.year.max()),
  "N_resp_total": float(FO.N.sum()), "N_resp_median": float(FO.N.median()), "N_resp_min": float(FO.N.min()), "SE_median": float(FO.SR_SE.median()),
  "SR_min": float(FO.SR.min()), "SR_max": float(FO.SR.max()), "vif_dropped": INFO.get("vif_dropped"), "n_jeju_corrected": 22, "n_sejong_restored": 11}
yr = FO.groupby("year").SR.agg(["mean", "median", lambda s: s.quantile(.1), lambda s: s.quantile(.9)]); yr.columns = ["mean", "median", "p10", "p90"]
J["year"] = {str(y): {k: float(v) for k, v in row.items()} for y, row in yr.iterrows()}
MY = r("S6_moran_year.csv"); J["year_moran"] = {str(int(a.year)): {"I": float(a.moran_I), "p": float(a.p), "SR_popw": float(a.SR_popweighted)} for _, a in MY.iterrows()}
WIN = INFO["windows"]; J["windows"] = {}
RAWC = [c for c in PN.columns if c.endswith("_raw")]
for w, (a, b) in WIN.items():
    s = PN[(PN.year >= a) & (PN.year <= b)]; f = FO[(FO.year >= a) & (FO.year <= b)]
    J["windows"][w] = {"n_cells": int(len(s)), "SR_mean": float(f.SR.mean()), "SR_sd": float(f.SR.std()), "SR_p10": float(f.SR.quantile(.1)), "SR_p90": float(f.SR.quantile(.9)),
      "N_resp": float(f.N.sum()), "cov": {c[:-4]: {"mean": float(s[c].mean()), "sd": float(s[c].std())} for c in RAWC}}

S0 = r("S0_screen.csv").iloc[0]; J["screen"] = {k: (float(S0[k]) if k != "track" else str(S0[k])) for k in ["moran_I_pooled_logitSR", "moran_p", "moran_I_year_min", "moran_I_year_max", "persistence_rank_rho", "P90_P10_SR", "phi_forced_only", "n_hot", "n_cold", "track"]}
J["screen"]["kendall_W"] = float(r("S6_kendallW.csv").kendall_W.iloc[0])
F = r("S3_main_fit.csv").iloc[0]; J["fit"] = {k: float(F[k]) for k in ["WAIC", "DIC", "phi", "sd_area", "sd_cell", "resid_moran_I", "resid_moran_p", "obs_moran_I"]}
VS = r("S3_vs_forced_only.csv").iloc[0]; J["fit"].update({"WAIC_forced": float(VS.WAIC_forced), "spearman_spatial_main_forced": float(VS.spearman_spatial_OR), "hot_main": int(VS.hot_main), "cold_main": int(VS.cold_main)})
VP = r("S3_varpart.csv"); J["varpart"] = {a.component: float(a.share) for _, a in VP.iterrows()}
J["main"] = {a["cov"]: orrow(a) | {"role": a["role"], "label_en": a.label_en, "expected": str(a.expected)} for _, a in MAIN.iterrows()}
NC = r("S3_negcontrol.csv"); J["negcontrol"] = {a["cov"]: orrow(a) | {"label_en": a.label_en} for _, a in NC.iterrows()}
SET = r("S2_setcompare.csv"); J["sets"] = {a.set: {"WAIC": float(a.WAIC), "nvar": int(a.nvar)} for _, a in SET.iterrows()}
YE = r("S3_year_effect.csv"); J["year_effect"] = {str(int(a.year)): {"rw1": float(a.rw1), "lo": float(a.lo), "hi": float(a.hi)} for _, a in YE.iterrows()}
SP = r("S3_spatial_OR.csv"); SP["cls"] = SP["class"]
J["spatial"] = {"n_hot": int((SP.cls == "hotspot").sum()), "n_cold": int((SP.cls == "coldspot").sum()), "OR_p10": float(SP.OR.quantile(.1)), "OR_p90": float(SP.OR.quantile(.9)),
  "by_sido": {s: {"hot": int((g.cls == "hotspot").sum()), "cold": int((g.cls == "coldspot").sum()), "n": int(len(g))} for s, g in SP.groupby("sido")}}

def bymodel(f, col):
    d = r(f); out = {}
    for m, g in d.groupby(col): out[str(m)] = {a["cov"]: orrow(a) for _, a in g.iterrows()}
    return out
J["KH"] = bymodel("S8_KH.csv", "model"); J["between_within"] = bymodel("S9_between_within.csv", "component"); J["lag"] = bymodel("S10_lag.csv", "lag")
J["window"] = bymodel("S4_window_OR.csv", "window"); J["window_interaction"] = bymodel("S4_interaction.csv", "window")
C5 = r("S5_covid.csv"); J["covid_interaction"] = {a["cov"]: orrow(a) for _, a in C5.iterrows()}
for f, key, col in [("S11_leave_one_sido.csv", "loo", "left_out"), ("S12_likelihood.csv", "likelihood", "likelihood"), ("S13_graph_prior.csv", "graph_prior", "model"),
                    ("S14_rural_OR.csv", "rural", "model"), ("S19_breaks.csv", "break", "split"), ("S16_RSR.csv", "rsr", "variant"), ("S18_influence.csv", "influence", "variant"), ("S20_slopes_OR.csv", "slopes", "variant"), ("S17_region_slopes.csv", "region", "region")]:
    p = os.path.join(RES, f)
    if os.path.exists(p):
        d = pd.read_csv(p, encoding="utf-8-sig"); c = col if col in d.columns else next((x for x in d.columns if x not in ("cov", "OR", "lo", "hi", "P_gt1", "cred", "label_en", "role", "expected", "WAIC")), None)
        J[key] = {str(m): {a["cov"]: orrow(a) for _, a in g.iterrows()} for m, g in d.groupby(c)} if c else {"all": {a["cov"]: orrow(a) for _, a in d.iterrows()}}
        J[key + "_col"] = c
for f, key in [("S14_rural_summary.csv", "rural_summary"), ("S20_slope_summary.csv", "slope_summary")]:
    p = os.path.join(RES, f)
    if os.path.exists(p): J[key] = {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else str(v)) for k, v in pd.read_csv(p).iloc[0].items()}
p = os.path.join(RES, "S20_gap_trend.csv")
if os.path.exists(p): J["gap"] = {str(int(a["year"])): {k: float(v) for k, v in a.items() if k != "year"} for _, a in pd.read_csv(p).iterrows()}

MS = os.path.join(RES, "S7_multiverse_summary.csv")
if os.path.exists(MS):
    m = pd.read_csv(MS, encoding="utf-8-sig"); J["multiverse"] = {a["cov"]: {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in a.items() if k != "cov"} for _, a in m.iterrows()}
else:
    parts = sorted(glob.glob(os.path.join(RES, "S7_multiverse_results_part_*.csv"))); m = pd.concat([pd.read_csv(p) for p in parts]) if parts else pd.DataFrame()
    J["multiverse_partial"] = {v: {"n": int((m["cov"] == v).sum()), "cred_frac": float(m[m["cov"] == v].cred.mean()), "pos_frac": float((m[m["cov"] == v].OR > 1).mean())} for v in HYP if (m["cov"] == v).any()} if len(m) else {}

J["verdict"] = {}
for v in HYP:
    mn = J["main"][v]; mv = J.get("multiverse", {}).get(v, {})
    cf = mv.get("cred_frac", mv.get("credible_frac")); sg = mv.get("same_sign_frac", mv.get("sign_frac", mv.get("sign_agree")))
    kh = all(J["KH"].get(k, {}).get(v, {}).get("cred", False) for k in ("KH_II", "KH_IV"))
    ncnull = not any(J["negcontrol"][c]["cred"] for c in J["negcontrol"])
    if not mn["cred"]: vd = "null"
    elif cf is not None and sg is not None and cf >= 0.75 and sg >= 0.95 and kh and ncnull: vd = "robust"
    elif cf is not None and sg is not None and cf >= 0.75 and sg >= 0.95 and kh: vd = "robust_except_negcontrol"
    else: vd = "fragile"
    J["verdict"][v] = {"verdict": vd, "mv_cred_frac": cf, "mv_sign_frac": sg, "KH_II_IV_cred": kh, "negcontrols_null": ncnull}

import math
def ev(rr): rr = rr if rr >= 1 else 1 / rr; return rr + math.sqrt(rr * (rr - 1))
J["evalue"] = {}
for v in HYP:
    m = J["main"][v]
    if m["cred"]:
        near = m["lo"] if m["OR"] > 1 else m["hi"]
        J["evalue"][v] = {"point": ev(math.sqrt(m["OR"])), "ci": ev(math.sqrt(near))}
J["spatial"]["n_OR_ge_110"] = int((SP.OR >= 1.10).sum()); J["spatial"]["n_OR_le_091"] = int((SP.OR <= 1 / 1.10).sum())
p50 = os.path.join(RES, "S50_extra_sensitivity.csv")
if os.path.exists(p50):
    d = pd.read_csv(p50); J["extra"] = {str(m): {a["cov"]: orrow(a) for _, a in g.iterrows()} for m, g in d.groupby("variant")}
p51 = os.path.join(RES, "S51_extra_sensitivity2.csv")
if os.path.exists(p51):
    d = pd.read_csv(p51); J["extra2"] = {str(m): {a["cov"]: orrow(a) for _, a in g.iterrows()} for m, g in d.groupby("variant")}
p17 = os.path.join(RES, "S17_region_slopes.csv")
if os.path.exists(p17):
    d = pd.read_csv(p17); J["region_dwaic"] = {c: float(g.dWAIC_vs_common.iloc[0]) for c, g in d.groupby("covariate")}
J["meta"]["input_sha256"] = {f: hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest() for f in ["panel_BRSH_std3.csv", "sets_BRSH_std3.json"]}
json.dump(J, open(os.path.join(HERE, "numbers_brsh.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("numbers keys", list(J.keys())); print({v: J["verdict"][v]["verdict"] for v in HYP})
