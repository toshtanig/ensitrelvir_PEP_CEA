"""Scenario analyses of structural assumptions and of the hospitalization risk of older adults.

The results are reported in Supplementary Table S15 of the article.

All analyses use the archived model version 0.3.3 exactly as released; no model
code or input of the released model is modified. Each case below changes only the inputs
named in its row and re-evaluates the model. Results are written to one CSV.

Run from the repository (python scripts/run_structural_and_older_adult_scenarios.py) or in an editor. Edit only the settings block.
"""

import sys
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Settings (edit here)
# ---------------------------------------------------------------------------
MODEL_DIR = Path(__file__).resolve().parents[1]  # repository root
OUTPUT_DIR = MODEL_DIR / "outputs" / "tables"
OUTPUT_CSV = "structural_and_older_adult_scenarios.csv"
PSA_ITERATIONS = 10_000
PSA_SEED = 20_260_825
RUN_PSA = True

# --- Post-acute QALY loss per surviving symptomatic case -------------------
POSTACUTE_BASE = 0.03225            # base case (Japanese recall survey, months 1-12)
POSTACUTE_THROUGH_6M = 0.01975      # scenario of the main analysis
POSTACUTE_HALF = 0.016125           # scenario of the main analysis
# Independent triangulation: excess prevalence of post-COVID-19 condition in a
# Japanese population-based study (11.8% in cases vs 5.5% in matched controls)
# multiplied by the EQ-5D-5L utility decrement of people with long COVID in a UK
# cohort (from quality-adjusted life-months over 3 months, or from the difference
# in mean utility), applied for the full 12-month horizon.
PCC_EXCESS_PREVALENCE = 0.063
LONG_COVID_DECREMENT_FROM_QALM = 0.37 / 3.0   # 0.37 quality-adjusted life-months over 3 months
LONG_COVID_DECREMENT_FROM_MEAN_UTILITY = 0.71 - 0.49     # crude difference in mean EQ-5D-5L utility
PCC_DURATION_YEARS = 1.0

# --- Infection without the symptomatic endpoint (overall mITT, day 10) -----
ANY_INFECTION = {"pep": 144 / 1030, "no_pep": 217 / 1011}
SYMPTOMATIC_OVERALL = {"pep": 30 / 1030, "no_pep": 91 / 1011}
RELATIVE_BURDEN_NON_ENDPOINT = 0.20   # odds ratio for any persisting symptom, asymptomatic vs symptomatic

# --- Delay rather than prevention ------------------------------------------
DELAYED_FRACTIONS = [0.25, 0.50]

# --- Additional implementation cost (drug-interaction review), JPY ---------
EXTRA_ACCESS_COSTS = [1_000, 3_000, 5_000]

# --- Comorbidity-adjusted QALYs lost per death -----------------------------
COMORBIDITY_SMR = 2.0                 # mortality hazard ratio applied to the life table
COMORBIDITY_UTILITY_MULTIPLIER = 0.8  # multiplier on age- and sex-specific utility norms

# --- Hospitalization risk ---------------------------------------------------
HOSP_BASE = 0.00785
HOSP_TREATED_ENSITRELVIR = 0.00494    # ensitrelvir-treated outpatients, same claims study
HOSP_IMMUNOCOMPROMISED = 0.02041
IMMUNOCOMPROMISED_MULTIPLIER = 2.60
HOSP_OLDER_ADULTS = 415 / 9565        # untreated outpatients aged >=65 years, matched cohort
HOSP_OLDER_ADULTS_TREATED = 272 / 9565   # ensitrelvir-treated outpatients, same matched cohort
# Share of all-cause admissions that antiviral treatment was associated with
# preventing; used as a lower value for the attribution fraction.
ATTRIBUTION_ANTIVIRAL_BASE = (HOSP_BASE - HOSP_TREATED_ENSITRELVIR) / HOSP_BASE
ATTRIBUTION_ANTIVIRAL_OLDER = (HOSP_OLDER_ADULTS - HOSP_OLDER_ADULTS_TREATED) / HOSP_OLDER_ADULTS

# --- Antiviral treatment of breakthrough cases -----------------------------
COST_OUTPATIENT_BASE = 26_927
COURSE_COST_ENSITRELVIR = 49_630
COURSE_COST_NIRMATRELVIR_RITONAVIR = 99_028
COURSE_COST_MOLNUPIRAVIR = 86_596
OBSERVED_UPTAKE_AT_RISK = 0.29

# --- Productivity loss (exploratory, outside the payer perspective) --------
MONTHLY_EARNINGS = 340_600            # general workers, 2025 wage survey
ABSENCE_DAYS = 7                      # equal to the modeled symptom duration
# ---------------------------------------------------------------------------

sys.path.insert(0, str(MODEL_DIR / "src"))
from ensitrelvir_pep_cea.io import (  # noqa: E402
    base_parameters, load_acute_death_cohort, load_life_table, load_parameter_frame,
    load_scenario, load_utility_norms, trial_probabilities,
)
from ensitrelvir_pep_cea.life_table import calculate_discounted_remaining_qaly  # noqa: E402
from ensitrelvir_pep_cea.model import evaluate_model  # noqa: E402
from ensitrelvir_pep_cea.sampling import run_psa  # noqa: E402

frame = load_parameter_frame()
base = base_parameters(frame)
WTP = float(base["wtp_per_qaly"])
OUTCOME = "symptomatic_covid_day10"
P_HIGH_RISK = trial_probabilities(population="high_risk", outcome=OUTCOME)
P_HIGH_RISK_OVERALL_RR = trial_probabilities(population="high_risk_overall_rr", outcome=OUTCOME)
P_JAPAN = trial_probabilities(population="japan_region", outcome=OUTCOME)
P_JAPAN_HR_RR = trial_probabilities(population="japan_region_high_risk_rr", outcome=OUTCOME)
P_JAPAN_OVERALL_RR = trial_probabilities(population="japan_region_overall_rr", outcome=OUTCOME)

assert abs(base["postacute_qaly_loss_per_surviving_symptomatic_case"] - POSTACUTE_BASE) < 1e-9
assert abs(base["p_hospital_given_symptomatic"] - HOSP_BASE) < 1e-9
assert abs(base["cost_outpatient"] - COST_OUTPATIENT_BASE) < 1e-6
assert abs(base["drug_cost_pep"] - COURSE_COST_ENSITRELVIR) < 1e-6

PA = "postacute_qaly_loss_per_surviving_symptomatic_case"
HOSP = "p_hospital_given_symptomatic"
AF = "hospitalization_attribution_fraction"
QDEATH = "remaining_qaly_if_acute_death"

postacute_tri_lower = PCC_EXCESS_PREVALENCE * LONG_COVID_DECREMENT_FROM_QALM * PCC_DURATION_YEARS
postacute_tri_higher = PCC_EXCESS_PREVALENCE * LONG_COVID_DECREMENT_FROM_MEAN_UTILITY * PCC_DURATION_YEARS

# Comorbidity-adjusted remaining QALYs per death (life-table method with a
# standardized mortality ratio and a utility multiplier).
cohort = load_acute_death_cohort().copy()
cohort["mortality_hazard_ratio"] = COMORBIDITY_SMR
_, qaly_death_smr = calculate_discounted_remaining_qaly(
    cohort=cohort, life_table=load_life_table(), utility_norms=load_utility_norms(),
    discount_rate=float(base["discount_rate_qaly"]),
)
qaly_death_adjusted = qaly_death_smr * COMORBIDITY_UTILITY_MULTIPLIER


def delayed(p, fraction):
    """A fraction of the cases prevented through day 10 occurs later."""
    return {"pep": p["pep"] + fraction * (p["no_pep"] - p["pep"]), "no_pep": p["no_pep"]}


def treated(uptake, course_cost):
    """Breakthrough-treatment inputs, built as in the 50% breakthrough-treatment scenario of the main analysis."""
    return {
        HOSP: (1 - uptake) * HOSP_BASE + uptake * HOSP_TREATED_ENSITRELVIR,
        "cost_outpatient": COST_OUTPATIENT_BASE + uptake * course_cost,
    }


productivity_loss = MONTHLY_EARNINGS * 12 / 365 * ABSENCE_DAYS

CASES = [
    # group, label, symptomatic risks, parameter overrides
    ("0 Reference", "Base case", P_HIGH_RISK, {}),
    # 1. Post-acute QALY loss
    ("1 Post-acute", "Post-acute loss through 6 months only (main-analysis scenario)", P_HIGH_RISK, {PA: POSTACUTE_THROUGH_6M}),
    ("1 Post-acute", "Post-acute loss halved (main-analysis scenario)", P_HIGH_RISK, {PA: POSTACUTE_HALF}),
    ("1 Post-acute", "Triangulated post-acute loss, higher value", P_HIGH_RISK, {PA: postacute_tri_higher}),
    ("1 Post-acute", "Triangulated post-acute loss, lower value", P_HIGH_RISK, {PA: postacute_tri_lower}),
    ("1 Post-acute", "No post-acute loss (main-analysis scenario)", P_HIGH_RISK, {PA: 0.0}),
    ("1 Post-acute", "Japan-region observed risks, higher triangulated post-acute loss", P_JAPAN, {PA: postacute_tri_higher}),
    ("1 Post-acute", "Japan-region observed risks, lower triangulated post-acute loss", P_JAPAN, {PA: postacute_tri_lower}),
    ("1 Post-acute", "Japan-region observed risks, no post-acute loss", P_JAPAN, {PA: 0.0}),
    # 2. Residual burden after infection without the symptomatic endpoint (bound)
    ("2 Non-endpoint infection", "Bound: every prevented case becomes a non-endpoint infection with 20% of the loss",
     P_HIGH_RISK, {PA: POSTACUTE_BASE * (1 - RELATIVE_BURDEN_NON_ENDPOINT)}),
    # 3. Delay rather than prevention
    *[("3 Delay", f"{int(f * 100)}% of prevented cases delayed beyond day 10", delayed(P_HIGH_RISK, f), {}) for f in DELAYED_FRACTIONS],
    # 4. Implementation cost
    *[("4 Implementation cost", f"Additional implementation cost JPY {c:,} per contact", P_HIGH_RISK,
       {"additional_pep_access_cost": float(c)}) for c in EXTRA_ACCESS_COSTS],
    # 5. Comorbidity-adjusted QALYs lost per death
    ("5 Life expectancy", "Comorbidity-adjusted QALYs per death (SMR 2.0, utility x0.8)", P_HIGH_RISK, {QDEATH: qaly_death_adjusted}),
    ("5 Life expectancy", "Immunocompromised risk with comorbidity-adjusted QALYs per death", P_HIGH_RISK,
     {HOSP: HOSP_IMMUNOCOMPROMISED, QDEATH: qaly_death_adjusted}),
    ("5 Life expectancy", "Joint (Japan region, RR 0.24, immunocompromised) with comorbidity-adjusted QALYs per death", P_JAPAN_HR_RR,
     {HOSP: HOSP_IMMUNOCOMPROMISED, QDEATH: qaly_death_adjusted}),
    # 5b. Attribution fraction set to the antiviral-associated share of admissions
    ("5b Attribution", f"Attribution fraction {ATTRIBUTION_ANTIVIRAL_BASE:.3f} (antiviral-associated share, base-case source)", P_HIGH_RISK, {AF: ATTRIBUTION_ANTIVIRAL_BASE}),
    ("5b Attribution", "Attribution fraction 0.5 (main-analysis scenario)", P_HIGH_RISK, {AF: 0.5}),
    ("5b Attribution", "Attribution fraction 0 (main-analysis scenario)", P_HIGH_RISK, {AF: 0.0}),
    # 6. Contemporary older-adult cohort (untreated outpatients aged >=65 years)
    ("6 Older adults", f"Older-adult risk, attribution {ATTRIBUTION_ANTIVIRAL_OLDER:.3f} (antiviral-associated share)", P_HIGH_RISK, {HOSP: HOSP_OLDER_ADULTS, AF: ATTRIBUTION_ANTIVIRAL_OLDER}),
    ("6 Older adults", f"Japan-region observed + older-adult risk, attribution {ATTRIBUTION_ANTIVIRAL_OLDER:.3f} (antiviral-associated share)", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS, AF: ATTRIBUTION_ANTIVIRAL_OLDER}),
    ("6 Older adults", "Japan-region RR 0.33 + older-adult risk, 50% attribution", P_JAPAN_OVERALL_RR, {HOSP: HOSP_OLDER_ADULTS, AF: 0.5}),
    ("6 Older adults", "Japan-region observed + older-adult risk, 50% attribution, no post-acute loss", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS, AF: 0.5, PA: 0.0}),
    ("6 Older adults", "Older-adult hospitalization risk 4.34%", P_HIGH_RISK, {HOSP: HOSP_OLDER_ADULTS}),
    ("6 Older adults", "Older-adult risk, 50% attribution", P_HIGH_RISK, {HOSP: HOSP_OLDER_ADULTS, AF: 0.5}),
    ("6 Older adults", "Older-adult risk, comorbidity-adjusted QALYs per death", P_HIGH_RISK, {HOSP: HOSP_OLDER_ADULTS, QDEATH: qaly_death_adjusted}),
    ("6 Older adults", "Older-adult risk, overall RR 0.33", P_HIGH_RISK_OVERALL_RR, {HOSP: HOSP_OLDER_ADULTS}),
    ("6 Older adults", "Older-adult risk, lower triangulated post-acute loss", P_HIGH_RISK, {HOSP: HOSP_OLDER_ADULTS, PA: postacute_tri_lower}),
    ("6 Older adults", "Older-adult risk, 50% attribution, no post-acute loss", P_HIGH_RISK, {HOSP: HOSP_OLDER_ADULTS, AF: 0.5, PA: 0.0}),
    ("6 Older adults", "Japan-region observed risks + older-adult risk", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS}),
    ("6 Older adults", "Japan-region RR 0.24 + older-adult risk", P_JAPAN_HR_RR, {HOSP: HOSP_OLDER_ADULTS}),
    ("6 Older adults", "Japan-region RR 0.33 + older-adult risk", P_JAPAN_OVERALL_RR, {HOSP: HOSP_OLDER_ADULTS}),
    ("6 Older adults", "Japan-region observed + older-adult risk, 50% attribution", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS, AF: 0.5}),
    ("6 Older adults", "Japan-region observed + older-adult risk, comorbidity-adjusted QALYs per death", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS, QDEATH: qaly_death_adjusted}),
    ("6 Older adults", "Japan-region observed + older-adult risk, lower triangulated post-acute loss", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS, PA: postacute_tri_lower}),
    ("6 Older adults", "Japan-region observed + older-adult risk, no post-acute loss", P_JAPAN, {HOSP: HOSP_OLDER_ADULTS, PA: 0.0}),
    ("6 Older adults", "Japan-region RR 0.33 + older-adult risk, 50% attribution, lower triangulated post-acute loss, comorbidity-adjusted QALYs",
     P_JAPAN_OVERALL_RR, {HOSP: HOSP_OLDER_ADULTS, AF: 0.5, PA: postacute_tri_lower, QDEATH: qaly_death_adjusted}),
    # 7. Antiviral treatment of breakthrough cases
    ("7 Treatment", "29% of breakthrough cases treated with ensitrelvir (observed uptake)", P_HIGH_RISK, treated(OBSERVED_UPTAKE_AT_RISK, COURSE_COST_ENSITRELVIR)),
    ("7 Treatment", "50% treated with ensitrelvir (main-analysis scenario)", P_HIGH_RISK, treated(0.50, COURSE_COST_ENSITRELVIR)),
    ("7 Treatment", "50% treated with molnupiravir", P_HIGH_RISK, treated(0.50, COURSE_COST_MOLNUPIRAVIR)),
    ("7 Treatment", "50% treated with nirmatrelvir/ritonavir", P_HIGH_RISK, treated(0.50, COURSE_COST_NIRMATRELVIR_RITONAVIR)),
    ("7 Treatment", "100% treated with nirmatrelvir/ritonavir (bound)", P_HIGH_RISK, treated(1.00, COURSE_COST_NIRMATRELVIR_RITONAVIR)),
    # 8. Productivity loss (outside the payer perspective)
    ("8 Societal", f"Productivity loss JPY {productivity_loss:,.0f} per symptomatic case", P_HIGH_RISK,
     {"cost_outpatient": COST_OUTPATIENT_BASE + productivity_loss}),
]


def evaluate(label, p_sym, overrides):
    params = dict(base)
    params.update(overrides)
    result = evaluate_model(params=params, symptomatic_probabilities=p_sym,
                            structural_mode="symptomatic_mediation_profile", scenario_id=label)
    return params, result.incremental_results.iloc[0]


rows = []
for group, label, p_sym, overrides in CASES:
    params, res = evaluate(label, p_sym, overrides)
    rows.append({
        "group": group,
        "case": label,
        "risk_pep": p_sym["pep"],
        "risk_no_pep": p_sym["no_pep"],
        "postacute_qaly_loss": params[PA],
        "p_hospital": params[HOSP],
        "attribution_fraction": params[AF],
        "qaly_per_death": params[QDEATH],
        "incremental_cost_jpy": res["incremental_cost_jpy"],
        "incremental_qaly": res["incremental_qaly"],
        "icer_jpy_per_qaly": res["icer_jpy_per_qaly"],
        "inmb_jpy": res["incremental_net_monetary_benefit_jpy"],
        "drug_cost_threshold_jpy": res["threshold_drug_cost_jpy_holding_other_pep_costs_fixed"],
        "symptomatic_cases_prevented_per_1000": 1000 * res["symptomatic_cases_prevented"],
        "hospitalizations_prevented_per_1000": 1000 * res["hospitalizations_prevented"],
        "deaths_prevented_per_1000": 1000 * res["deaths_prevented"],
    })

# 2a. Trial-based residual burden after infection without the symptomatic endpoint.
# The risk of such infections in each arm (overall mITT population) is assigned
# 20% of the post-acute loss of a symptomatic case and added to the base case.
_, base_res = evaluate("base", P_HIGH_RISK, {})
non_endpoint = {arm: ANY_INFECTION[arm] - SYMPTOMATIC_OVERALL[arm] for arm in ("pep", "no_pep")}
extra_qaly_gain = (non_endpoint["no_pep"] - non_endpoint["pep"]) * RELATIVE_BURDEN_NON_ENDPOINT * POSTACUTE_BASE
inc_qaly = base_res["incremental_qaly"] + extra_qaly_gain
inc_cost = base_res["incremental_cost_jpy"]
inmb = WTP * inc_qaly - inc_cost
rows.append({
    "group": "2 Non-endpoint infection",
    "case": "Trial-based: arm-specific non-endpoint infections carry 20% of the loss",
    "risk_pep": P_HIGH_RISK["pep"], "risk_no_pep": P_HIGH_RISK["no_pep"],
    "postacute_qaly_loss": POSTACUTE_BASE, "p_hospital": HOSP_BASE, "attribution_fraction": 1.0,
    "qaly_per_death": base[QDEATH],
    "incremental_cost_jpy": inc_cost, "incremental_qaly": inc_qaly,
    "icer_jpy_per_qaly": inc_cost / inc_qaly, "inmb_jpy": inmb,
    "drug_cost_threshold_jpy": COURSE_COST_ENSITRELVIR + inmb,
    "note": f"non-endpoint infection risk {non_endpoint['pep']:.4f} with PEP vs {non_endpoint['no_pep']:.4f} without",
})

# 8. Societal threshold: averted non-healthcare cost per prevented symptomatic
# case at which the base-case INMB becomes zero.
societal_threshold = -base_res["incremental_net_monetary_benefit_jpy"] / base_res["symptomatic_cases_prevented"]
rows.append({
    "group": "8 Societal",
    "case": "Threshold: averted societal cost per prevented symptomatic case for zero INMB",
    "note": f"JPY {societal_threshold:,.0f} per case; {societal_threshold / (MONTHLY_EARNINGS * 12 / 365):.1f} days of average earnings",
})

# Probabilistic analysis of the exploratory older-adult joint scenario. All
# three PERT values of the hospitalization risk are scaled by the same ratio,
# so the scenario value lies inside the sampled range.
if RUN_PSA:
    for label, scenario_id in [
        ("PSA: older-adult risk, high-risk trial risks", "base_high_risk"),
        ("PSA: Japan-region observed risks + older-adult risk", "japan_region_observed"),
    ]:
        scenario = load_scenario(scenario_id)
        params = dict(base)
        params[HOSP] = HOSP_OLDER_ADULTS
        psa_frame = frame.copy()
        row = psa_frame["parameter_id"] == HOSP
        ratio = HOSP_OLDER_ADULTS / HOSP_BASE
        for col in ("base_value", "lower_value", "upper_value"):
            psa_frame.loc[row, col] = psa_frame.loc[row, col].astype(float) * ratio
        for _, r in psa_frame.iterrows():
            if str(r["include_in_psa"]).strip().lower() == "yes" and str(r["distribution"]).strip().lower() == "pert":
                v = float(params[str(r["parameter_id"])])
                assert float(r["lower_value"]) - 1e-12 <= v <= float(r["upper_value"]) + 1e-12, (r["parameter_id"], v)
        psa = run_psa(psa_frame, params, scenario, n_simulations=PSA_ITERATIONS, seed=PSA_SEED)
        nmb = psa["incremental_net_monetary_benefit_jpy"]
        note = "; ".join(
            f"P(CE) at JPY {w / 1e6:g}M = {float(((w * psa['incremental_qaly'] - psa['incremental_cost_jpy']) > 0).mean()):.4f}"
            for w in (5_000_000, 7_500_000, 10_000_000)
        )
        rows.append({"group": "6 Older adults", "case": label, "p_hospital": HOSP_OLDER_ADULTS,
                     "incremental_cost_jpy": float(psa["incremental_cost_jpy"].mean()),
                     "incremental_qaly": float(psa["incremental_qaly"].mean()),
                     "inmb_jpy": float(nmb.mean()), "note": note})

out = pd.DataFrame(rows)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(OUTPUT_DIR / OUTPUT_CSV, index=False, encoding="utf-8-sig")

pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 95)
print(f"Triangulated post-acute loss: higher {postacute_tri_higher:.5f}, lower {postacute_tri_lower:.5f}")
print(f"QALYs per death: base {base[QDEATH]:.3f}; SMR {COMORBIDITY_SMR} = {qaly_death_smr:.3f}; with utility multiplier = {qaly_death_adjusted:.3f}")
print(out[["group", "case", "incremental_cost_jpy", "incremental_qaly", "icer_jpy_per_qaly", "inmb_jpy", "drug_cost_threshold_jpy"]].to_string(index=False))
print(out.loc[out["note"].notna(), ["case", "note"]].to_string(index=False)) if "note" in out else None
