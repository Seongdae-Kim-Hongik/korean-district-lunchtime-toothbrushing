# Writes the prespecified covariate sets, expected directions and robustness rule (fixed before fitting).
import os, json, hashlib
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); POOL = "EXT_canonical_pool_BRSH_261127.csv"
X = lambda v: "ext__" + v
FORCED = ["urban_population_share", "physicians_per_1000", "sex_ratio", "fiscal_independence", "pop80_share"]
NEG = ["hit_and_run_rate", "traffic_culture_index", "fires_per_10000"]
HYP = {
 "walking_rate": ("+ (behaviour clustering: walking)", "Walking practice rate (SR %)", "Walking practice rate"),
 "moderate_pa_rate": ("+ (behaviour clustering: moderate activity)", "Moderate-or-higher physical activity rate (SR %)", "Moderate-or-higher physical activity rate"),
 "public_sport_fac_per100k": ("+ (health-promoting environment; weak prior evidence)", "Public sports facilities per 100k", "Public sports facilities per 100k"),
 "village_sport_fac_per100k": ("+/- (sports environment or rural marker)", "Village sports facilities per 100k", "Village sports facilities per 100k"),
 "dentists_per100k": ("+ (dental resources; already log scale)", "Dentists per 100k (log)", "Dentists per 100k (log)"),
 "tertiary_educated_share": ("+ (education gradient)", "Tertiary-educated share (%)", "Tertiary-educated share"),
 "basic_livelihood_rate": ("- (deprivation)", "Basic-livelihood security recipient rate (%)", "Basic-livelihood recipient rate"),
 "regular_employee_share": ("+ (regular employment: lunch break and workplace facilities)", "Regular-employee share of wage workers (%)", "Regular-employee share"),
 "smoking_rate": ("- (risk behaviour: smoking)", "Current smoking rate (SR %)", "Current smoking rate"),
 "high_risk_drinking": ("- (risk behaviour: high-risk drinking)", "High-risk drinking rate (SR %)", "High-risk drinking rate"),
 "living_alone_elderly": ("- (older single-person households)", "Older single-person households (%)", "Older single-person households"),
}
SENS = {"breakfast_eating_rate": ("+ (regular meals; sensitivity only)", "Breakfast-eating rate (%)", "Breakfast-eating rate"),
        "employment_rate": ("+ (employment rate; sensitivity only)", "Employment rate (%)", "Employment rate"),
        "screening_uptake": ("+ (preventive service use; sensitivity only)", "Health screening uptake (%)", "Health screening uptake")}
PA = ["walking_rate", "moderate_pa_rate", "public_sport_fac_per100k", "village_sport_fac_per100k"]
sets = {
 "S1_narrative_full": [X(v) for v in HYP],
 "S2_sport_activity": [X(v) for v in PA],
 "S3_oral_access_ses": [X(v) for v in ["dentists_per100k", "tertiary_educated_share", "basic_livelihood_rate", "regular_employee_share", "living_alone_elderly"]],
 "S4_behaviour_cluster": [X(v) for v in ["walking_rate", "moderate_pa_rate", "smoking_rate", "high_risk_drinking"]],
 "S5_core": [X(v) for v in ["dentists_per100k", "tertiary_educated_share", "regular_employee_share", "smoking_rate", "walking_rate", "public_sport_fac_per100k"]],
 "REF_forced_only": []}
allv = FORCED + list(HYP) + list(SENS) + NEG
S = {"tag": "BRSH", "outcome_column": X("brsh_SR"),
 "outcome_label_en": "Toothbrushing after lunch, adults (KCHS; brushed teeth after lunch the previous day among those who ate lunch; age-sex standardised to the 2005 projected population)",
 "disease_en": "Toothbrushing after lunch (self-reported)", "disease_ko": "Toothbrushing after lunch",
 "fixed_on": "Fixed on 2026-11-27 before any model was fitted",
 "likelihood_design": "Fay-Herriot gaussian on logit(SR/100) with known sampling variance (81fh_brsh_68.R); covariate standardisation and VIF from 80; cases column = SR; 2014-2024",
 "forced": [X(v) for v in FORCED], "negative_controls": [X(v) for v in NEG], "sets": sets,
 "sensitivity_only_extra": [X(v) for v in SENS],
 "expected_direction": {X(k): v[0] for k, v in {**HYP, **SENS}.items()},
 "extra_columns": {X(v): [POOL, v] for v in allv + ["brsh_SR"]},
 "rules": {"credible": "95% CrI excludes 1", "vif_drop": 10, "multiverse_specs": 200, "effect_scale": "per 1 SD (OR of lunchtime toothbrushing prevalence)",
   "main_set": "S1_narrative_full", "vif_action": "drop", "main_set_note": "Main model = S1_narrative_full + forced; candidates with VIF > 10 removed iteratively before fitting; stop if a forced control keeps VIF > 10",
   "windows": {"W1_2014-16": [2014, 2016], "W2_2017-19": [2017, 2019], "W3_2020-24": [2020, 2024]}, "covid_post_from": 2020,
   "robust": "multiverse credible >=75% and same sign >=95%, retained under KH II/IV, negative controls", "years": [2011, 2024]},
 "population_override": [],
 "graph": "593-edge contact graph, ST_GRAPH=04_analysis/BRSH/graph_593.graph",
 "note": "Adult toothbrushing after lunch (KCHS DT_H_OR_BRUSH, 2014-2024). National level break in 2020 (questionnaire simplified), absorbed by the RW1 year term; S19 period splits. Sejong restored and Jeju/Seogwipo replaced from the original table."}
json.dump(S, open(os.path.join(HERE, "sets_BRSH_std3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
rows = [dict(variable_key=X(k), label_en=v[1], label_ko=v[2], expected_direction=v[0], role=("hypothesis" if k in HYP else "sensitivity_only")) for k, v in {**HYP, **SENS}.items()]
pd.DataFrame(rows).to_csv(os.path.join(HERE, "hypothesis_table_BRSH.csv"), index=False, encoding="utf-8-sig")
h = {f: hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest() for f in ["sets_BRSH_std3.json", "hypothesis_table_BRSH.csv"]}
open(os.path.join(HERE, "00_BRSH_sets_sha256_prefit.txt"), "w").write("\n".join(f"{k} {v}" for k, v in h.items()) + "\n"); print(h)
