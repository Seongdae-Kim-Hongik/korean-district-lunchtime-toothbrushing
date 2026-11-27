# Builds the district-year covariate pool from the harmonised research dataset (read-only).
import os, hashlib, sqlite3, unicodedata
import numpy as np, pandas as pd
NFC = lambda s: unicodedata.normalize("NFC", str(s))
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); PAN = os.path.join(ROOT, "02_panel"); GT = os.path.join(HERE, "gate")
DB = os.environ["ST_GPT_DB"]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); h0 = sha(DB); m0 = os.stat(DB).st_mtime
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
M = {
 "urban_population_share": "urban_population_share", "physicians_per_1000": "physicians_per_1000", "sex_ratio": "sex_ratio", "fiscal_independence": "fiscal_independence", "pop80_share": "pop80_share",
 "hit_and_run_rate": "hit_and_run_rate", "traffic_culture_index": "traffic_culture_index", "fires_per_10000": "fires_per_10000",
 "walking_rate": "walking_practice_rate", "moderate_pa_rate": "moderate_pa_rate", "public_sport_fac_per100k": "public_sports_facilities_per_100k", "village_sport_fac_per100k": "village_sports_facilities_per_100k",
 "dentists_per100k": "dentists_per_100k", "tertiary_educated_share": "tertiary_educated_share", "basic_livelihood_rate": "basic_livelihood_rate", "regular_employee_share": "regular_employee_share",
 "smoking_rate": "current_smoking_rate", "high_risk_drinking": "high_risk_drinking_rate", "living_alone_elderly": "older_single_household_share",
 "obesity_rate": "obesity_rate", "screening_uptake": "screening_uptake", "breakfast_eating_rate": "breakfast_eating_rate", "employment_rate": "employment_rate"}
D = pd.read_sql("select tag, year, fbd_region, sigungu_cd, population, " + ",".join(f'"{v}_raw"' for v in M.values()) + " from disease_panel where year between 2011 and 2024", con); D["fbd_region"] = D.fbd_region.map(NFC)
D["sigungu_cd"] = D.sigungu_cd.astype(str).str.replace(r"\.0$", "", regex=True)
key = D[D.tag == "ALZ"][["year", "fbd_region", "sigungu_cd", "population"]].sort_values(["year", "fbd_region"]).reset_index(drop=True); assert len(key) == 229 * 14 and key.fbd_region.nunique() == 229
P = key.copy(); log = []
for k, v in M.items():
    c = v + "_raw"; ok = D.groupby("tag")[c].apply(lambda s: s.notna().sum() == 3206); tags = [t for t in ok[ok].index if not (k == "public_sport_fac_per100k" and t == "BRCA")]; assert tags, (k, "no tag with complete 229 x 14")
    W = D[D.tag.isin(tags)].pivot_table(index=["year", "fbd_region"], columns="tag", values=c); sp = float((W.max(1) - W.min(1)).abs().max()); assert sp < 1e-9, (k, sp)
    P = P.merge(W.iloc[:, 0].rename(k).reset_index(), on=["year", "fbd_region"], how="left", validate="one_to_one"); log.append((k, c, len(tags), tags[0], sp))
V = pd.read_csv(os.path.join(GT, "tables", "T07b_village_total_corrected.csv"), dtype={"sigungu_cd": str}, encoding="utf-8-sig")
P = P.merge(V, on=["sigungu_cd", "year"], how="left", validate="one_to_one"); assert P.loc[P.year != 2015, "vil_n_sqlite"].notna().all()
chk = (P.vil_n_sqlite / P.population * 1e5 - P.village_sport_fac_per100k).abs().max(); assert chk < 1e-6, chk
P["village_sport_fac_per100k_sqlite"] = P.village_sport_fac_per100k
P["village_sport_fac_per100k"] = P.vil_n_corrected / P.population * 1e5
P["village_sport_fac_per100k"] = P.groupby("fbd_region").village_sport_fac_per100k.transform(lambda s: s.interpolate(method="linear", limit_area="inside")); assert P.village_sport_fac_per100k.notna().all()
ch = P[(P.village_sport_fac_per100k - P.village_sport_fac_per100k_sqlite).abs() > 1e-9]
ch[["year", "fbd_region", "sigungu_cd", "population", "vil_n_sqlite", "vil_n_corrected", "village_sport_fac_per100k_sqlite", "village_sport_fac_per100k"]].to_csv(os.path.join(GT, "tables", "G00_village_changed_cells.csv"), index=False, encoding="utf-8-sig")
print("village facility corrected cells:", len(ch), "| Gunwi 2023 =", round(float(P.loc[P.fbd_region.str.contains("군위") & (P.year == 2023), "village_sport_fac_per100k"].iloc[0]), 1))
B = pd.read_csv(os.path.join(PAN, "BRSH_fh_outcomes.csv"), encoding="utf-8-sig"); B["fbd_region"] = B.fbd_region.map(NFC)
P = P.merge(B[["year", "fbd_region", "SR"]].rename(columns={"SR": "brsh_SR"}), on=["year", "fbd_region"], how="left", validate="one_to_one")
assert P.loc[P.year >= 2014, "brsh_SR"].notna().all() and P.loc[P.year < 2014, "brsh_SR"].isna().all()
ref = P[P.year.isin([2020, 2024])].groupby("fbd_region").basic_livelihood_rate.mean(); yy = P.year.isin([2021, 2022, 2023]); r = P.loc[yy, "basic_livelihood_rate"] / P.loc[yy, "fbd_region"].map(ref)
print(f"recipient rate 2021-23 / mean(2020, 2024): {r.min():.3f}-{r.max():.3f} (outside 0.2-5: {int((~r.between(0.2, 5)).sum())} cells)"); assert r.between(0.2, 5).all()
miss = P.drop(columns=["vil_n_sqlite", "vil_n_corrected", "brsh_SR"]).isna().sum(); assert miss.sum() == 0, miss[miss > 0]
P = P.drop(columns=["vil_n_sqlite", "vil_n_corrected"]); fp = os.path.join(PAN, "EXT_canonical_pool_BRSH_261127.csv"); P.to_csv(fp, index=False, encoding="utf-8-sig")
con.close(); h1 = sha(DB); m1 = os.stat(DB).st_mtime
open(os.path.join(GT, "G00_base_hash.txt"), "w").write(f"reference SQLite\nbefore sha256={h0} mtime={m0}\nafter sha256={h1} mtime={m1}\nunchanged={h0 == h1 and m0 == m1}\n" + "\n".join(f"{a}<-{b} tags {c} (first {d}) max difference {e}" for a, b, c, d, e in log) + "\n")
print("pool", P.shape, fp, "| reference file unchanged:", h0 == h1 and m0 == m1)
