# Prepares the outcome (age-sex standardised prevalence of toothbrushing after lunch), its standard error and logit variance; restores Sejong and replaces Jeju/Seogwipo from the original KOSIS table.
import os, sqlite3, unicodedata, glob
import numpy as np, pandas as pd
NFC = lambda s: unicodedata.normalize("NFC", str(s))
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, ".."))
DB = os.environ["ST_GPT_DB"]
RAW = os.environ["ST_BRUSH_RAW"]
Y = list(range(2014, 2025)); K = "kchs__DT_H_OR_BRUSH__"
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
d = pd.read_sql(f'select year, fbd_region, population, "{K}SR" SR, "{K}SR_SE" SR_SE, "{K}N" N, "{K}CR" CR, "{K}CR_SE" CR_SE from region_year where year between 2014 and 2024', c)
d["fbd_region"] = d.fbd_region.map(NFC); SJ = NFC("세종시세종시")
assert len(d) == 229 * 11 and not d.duplicated(["year", "fbd_region"]).any()
miss = d[d.SR.isna()]; assert set(miss.fbd_region) == {SJ} and len(miss) == 11, miss.fbd_region.unique()

r = pd.read_csv(RAW, header=[0, 1], encoding="utf-8")
r.columns = [f"{a}|{b}" if not str(a).startswith("시군구") and not str(a).startswith('"') else str(a).strip('"') for a, b in r.columns]
idc = r.columns[:3]; r = r.rename(columns=dict(zip(idc, ["s1", "s2", "s3"])))
sj = r[(r.s1.map(NFC) == NFC("세종특별자치시")) & (r.s2.map(NFC) == NFC("세종시"))]; assert len(sj) == 1
def rawv(row, y, kind):
    col = [cc for cc in r.columns if cc.startswith(f"{y}|") and kind in cc.split("|")[1]]
    assert len(col) == 1, (y, kind, col); return float(row[col[0]])

for y in Y:
    vals = pd.to_numeric(r.loc[(r.s2 != "소계") & (r.s3 == "소계"), [cc for cc in r.columns if cc.startswith(f"{y}|") and "표준화율" in cc][0]], errors="coerce")
    sq = d.loc[d.year == y, "SR"].dropna()

    s_raw = set(np.round(vals.dropna(), 1)); nm = int((~np.round(sq, 1).isin(s_raw)).sum())
    if nm: print('[99BR] harmonised value not in original table', y, d.loc[(d.year==y)&d.SR.notna()&~np.round(d.SR,1).isin(s_raw),['fbd_region','SR']].values.tolist())
    assert nm <= 12, (y, nm)
sjrows = []
for y in Y:
    N_ = rawv(sj.iloc[0], y, "응답자수"); CR_ = rawv(sj.iloc[0], y, "조율"); SR_ = rawv(sj.iloc[0], y, "표준화율")
    sjrows.append(dict(year=y, N=N_, CR=CR_, SR=SR_))
sjd = pd.DataFrame(sjrows)

d["deffR"] = d.SR_SE / np.sqrt((d.SR / 100) * (1 - d.SR / 100) / d.N) / 100
d["deffRc"] = d.CR_SE / np.sqrt((d.CR / 100) * (1 - d.CR / 100) / d.N) / 100
med = d.groupby("year")[["deffR", "deffRc"]].median()
for _, s in sjd.iterrows():
    m = (d.year == s.year) & (d.fbd_region == SJ); p, pc = s.SR / 100, s.CR / 100
    d.loc[m, ["SR", "N", "CR"]] = [s.SR, s.N, s.CR]
    d.loc[m, "SR_SE"] = round(med.loc[s.year, "deffR"] * np.sqrt(p * (1 - p) / s.N) * 100, 2)
    d.loc[m, "CR_SE"] = round(med.loc[s.year, "deffRc"] * np.sqrt(pc * (1 - pc) / s.N) * 100, 2)
d["sejong_imputed_SE"] = (d.fbd_region == SJ).astype(int)

JJ = {NFC("제주도제주시"): NFC("제주시"), NFC("제주도서귀포시"): NFC("서귀포시")}; jrows = []
for reg, nm in JJ.items():
    rr = r[(r.s1.map(NFC) == NFC("제주특별자치도")) & (r.s2.map(NFC) == nm) & (r.s3.map(NFC) == NFC("소계"))]; assert len(rr) == 1, nm
    for y in Y:
        m = (d.year == y) & (d.fbd_region == reg); assert m.sum() == 1
        N_, CR_, SR_ = rawv(rr.iloc[0], y, "응답자수"), rawv(rr.iloc[0], y, "조율"), rawv(rr.iloc[0], y, "표준화율")
        jrows.append(dict(year=y, fbd_region=reg, SR_sqlite=float(d.loc[m, "SR"].iloc[0]), N_sqlite=float(d.loc[m, "N"].iloc[0]), SR_raw=SR_, N_raw=N_, CR_raw=CR_))
        p, pc = SR_ / 100, CR_ / 100; d.loc[m, ["SR", "N", "CR"]] = [SR_, N_, CR_]
        d.loc[m, "SR_SE"] = round(med.loc[y, "deffR"] * np.sqrt(p * (1 - p) / N_) * 100, 2); d.loc[m, "CR_SE"] = round(med.loc[y, "deffRc"] * np.sqrt(pc * (1 - pc) / N_) * 100, 2)
d["jeju_raw_subtotal"] = d.fbd_region.isin(list(JJ)).astype(int)
JP = os.path.join(ROOT, "04_analysis", "BRSH", "gate", "tables"); os.makedirs(JP, exist_ok=True)
pd.DataFrame(jrows).to_csv(os.path.join(JP, "G_JEJU_subtotal_corrections.csv"), index=False, encoding="utf-8-sig"); print("[99BR] Jeju subtotal corrections", len(jrows), "cells")
print("[99BR] Sejong original SR and imputed SE", d.loc[d.fbd_region == SJ, ["year", "SR", "SR_SE", "N"]].to_dict("records"))
print("[99BR] design effect (SE/binomial SE) median by year", med.deffR.round(2).to_dict())
assert d[["SR", "SR_SE", "N", "CR", "CR_SE"]].notna().all().all() and (d.SR > 0).all() and (d.SR < 100).all() and (d.SR_SE > 0).all()
d["SE_used"] = d.SR_SE.clip(lower=0.05); d["CRSE_used"] = d.CR_SE.clip(lower=0.05)
p = d.SR / 100; d["y_logit"] = np.log(p / (1 - p)); d["v_logit"] = (d.SE_used / 100) ** 2 / (p * (1 - p)) ** 2
pc = d.CR / 100; d["y_logit_cr"] = np.log(pc / (1 - pc)); d["v_logit_cr"] = (d.CRSE_used / 100) ** 2 / (pc * (1 - pc)) ** 2
d["n_eff"] = np.maximum(np.round(p * (1 - p) / (d.SE_used / 100) ** 2), 10); d["y_eff"] = np.round(p * d.n_eff)
rel = 1 - d.v_logit / d.groupby("year").y_logit.transform("var")
print(f"[99BR] rows {len(d)} | SR {d.SR.min():.1f}-{d.SR.max():.1f} | N median {d.N.median():.0f} | n_eff median {d.n_eff.median():.0f} | reliability median {rel.median():.2f}")
print("[99BR] mean SR by year", d.groupby("year").SR.mean().round(2).to_dict())
pv = d.pivot(index="fbd_region", columns="year", values="SR")
print("[99BR] break check Spearman 2018-19 %.3f · 2019-20 %.3f · 2020-21 %.3f" % (pv[2018].corr(pv[2019], method="spearman"), pv[2019].corr(pv[2020], method="spearman"), pv[2020].corr(pv[2021], method="spearman")))
d = d.drop(columns=["deffR", "deffRc"])
fp = os.path.join(ROOT, "02_panel", "BRSH_fh_outcomes.csv"); d.to_csv(fp, index=False, encoding="utf-8-sig"); print("[99BR] saved", fp, d.shape)
