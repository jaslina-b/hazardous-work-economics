"""
Do Fighters Retire When the Money Arrives?
Preliminary analysis for MIT Sloan Sports Analytics Conference (SSAC27).

Data: UFCStats.com via github.com/Greco1899/scrape_ufc_stats
      (ufc_event_details.csv, ufc_fight_results.csv, ufc_fighter_tott.csv)

Reproduce:
    git clone --depth 1 https://github.com/Greco1899/scrape_ufc_stats.git
    python analysis.py --data ./scrape_ufc_stats
"""
import argparse
import numpy as np
import pandas as pd
import statsmodels.api as sm

# --- Settlement parameters (Le v. Zuffa, 2:15-cv-01045, D. Nev.) -------------
CLASS_LO = pd.Timestamp("2010-12-16")   # Bout Class opens
CLASS_HI = pd.Timestamp("2017-06-30")   # Bout Class closes
PAYOUT   = pd.Timestamp("2025-09-01")   # distribution begins
DATA_END = pd.Timestamp("2026-08-15")   # last event in data
WINDOW   = (DATA_END - PAYOUT).days      # 348 days of post-treatment observation
ACTIVE_LOOKBACK = 730                    # "active" = >=1 bout in prior 2 years


def build_panel(data_dir):
    """One row per fighter per bout."""
    ev = pd.read_csv(f"{data_dir}/ufc_event_details.csv")
    fr = pd.read_csv(f"{data_dir}/ufc_fight_results.csv")
    for df in (ev, fr):
        df["EVENT"] = df["EVENT"].str.strip()
    ev["DATE"] = pd.to_datetime(ev["DATE"], errors="coerce")

    d = fr.merge(ev[["EVENT", "DATE"]], on="EVENT", how="left")
    sp = d["BOUT"].str.split(r"\s+vs\.\s+", regex=True, n=1, expand=True)
    d["fA"], d["fB"] = sp[0].str.strip(), sp[1].str.strip()

    cols = ["DATE", "OUTCOME", "EVENT", "METHOD"]
    a = d[["fA"] + cols].rename(columns={"fA": "fighter"}).assign(side="A")
    b = d[["fB"] + cols].rename(columns={"fB": "fighter"}).assign(side="B")
    p = pd.concat([a, b]).dropna(subset=["fighter", "DATE"])

    # OUTCOME is "W/L" (fighter A won) or "L/W" (fighter B won)
    p["result"] = np.where((p.OUTCOME == "W/L") & (p.side == "A"), "W",
                  np.where((p.OUTCOME == "L/W") & (p.side == "B"), "W",
                  np.where(p.OUTCOME.isin(["W/L", "L/W"]), "L",
                           p.OUTCOME.astype(str).str[0])))
    return p.sort_values(["fighter", "DATE"]).reset_index(drop=True)


def bouts(p, lo, hi):
    return p[(p.DATE >= lo) & (p.DATE < hi)].groupby("fighter").size()


def dob_map(data_dir):
    t = pd.read_csv(f"{data_dir}/ufc_fighter_tott.csv")
    t["FIGHTER"] = t["FIGHTER"].str.strip()
    t["DOB"] = pd.to_datetime(t["DOB"], errors="coerce")
    return t.set_index("FIGHTER")["DOB"].to_dict()


def cohort(p, dob, cut, within_class_only):
    """Fighters active going into `cut`, with outcome and covariates."""
    cls = p[(p.DATE >= CLASS_LO) & (p.DATE <= CLASS_HI)].groupby("fighter").size()
    act = bouts(p, cut - pd.Timedelta(days=ACTIVE_LOOKBACK), cut)

    d = pd.DataFrame({"fighter": act.index})
    d["treated"] = d.fighter.isin(cls.index).astype(int)
    if within_class_only:
        d = d[d.treated == 1].copy()
    d["class_bouts"] = d.fighter.map(cls).fillna(0)          # 30% tranche input
    d["pre"] = d.fighter.map(bouts(p, cut - pd.Timedelta(days=WINDOW), cut)).fillna(0)
    d["post"] = d.fighter.map(bouts(p, cut, cut + pd.Timedelta(days=WINDOW))).fillna(0)
    d["exit"] = (d["post"] == 0).astype(int)

    debut = p.groupby("fighter").DATE.min()
    d["tenure"] = (cut - d.fighter.map(debut)).dt.days / 365.25
    d["age"] = [(cut - dob[f]).days / 365.25 if pd.notna(dob.get(f, pd.NaT)) else np.nan
                for f in d.fighter]
    last3 = p[p.DATE < cut].sort_values("DATE").groupby("fighter").tail(3)
    d["winrate3"] = d.fighter.map(
        last3.assign(w=(last3.result == "W").astype(int)).groupby("fighter")["w"].mean())
    return d


def main(data_dir):
    p = build_panel(data_dir)
    dob = dob_map(data_dir)
    print(f"panel: {len(p):,} fighter-bouts, {p.fighter.nunique():,} fighters, "
          f"{p.DATE.min().date()} to {p.DATE.max().date()}\n")

    # --- 1. Class membership proxy vs reported class size --------------------
    n_class = p[(p.DATE >= CLASS_LO) & (p.DATE <= CLASS_HI)].fighter.nunique()
    print(f"[1] fighters with >=1 UFC bout in class window: {n_class}  "
          f"(reported class ~1,100; claims filed 1,088)\n")

    # --- 2. Common-support check on the class/non-class design ---------------
    d = cohort(p, dob, PAYOUT, within_class_only=False)
    t, c = d[d.treated == 1].tenure, d[d.treated == 0].tenure
    print("[2] UFC tenure at treatment (years)")
    print(f"    control  n={len(c):4d}  min {c.min():.2f}  max {c.max():.2f}")
    print(f"    treated  n={len(t):4d}  min {t.min():.2f}  max {t.max():.2f}")
    print(f"    overlap: {max(0, c.max() - t.min()):.2f} years -> NOT IDENTIFIED\n")

    # --- 3. Within-class dose-response, with placebo cut dates --------------
    print("[3] logit(exit) ~ class_bouts + age + winrate3 + pre, within class")
    print(f"    {'cut':<12}{'n':>5}{'coef':>10}{'se':>9}{'p':>8}")
    for years_back in range(5):
        cut = PAYOUT - pd.DateOffset(years=years_back)
        dd = cohort(p, dob, cut, within_class_only=True).dropna(subset=["age", "winrate3"])
        X = sm.add_constant(dd[["class_bouts", "age", "winrate3", "pre"]])
        m = sm.Logit(dd["exit"], X).fit(disp=0)
        tag = "   <-- treatment" if years_back == 0 else ""
        print(f"    {str(cut.date()):<12}{len(dd):>5}{m.params.class_bouts:>10.4f}"
              f"{m.bse.class_bouts:>9.4f}{m.pvalues.class_bouts:>8.3f}{tag}")

    dd = cohort(p, dob, PAYOUT, within_class_only=True).dropna(subset=["age", "winrate3"])
    X = sm.add_constant(dd[["class_bouts", "age", "winrate3", "pre"]])
    m = sm.Logit(dd["exit"], X).fit(disp=0)
    print("\n[4] full model, treatment period")
    print(m.summary2().tables[1].round(4).to_string())

    print("\n[5] predicted 12-month exit probability at sample means")
    base = dd[["class_bouts", "age", "winrate3", "pre"]].mean()
    for wr, lab in [(0, "lost last 3"), (1/3, "won 1 of 3"), (2/3, "won 2 of 3"), (1, "won last 3")]:
        r = base.copy(); r["winrate3"] = wr
        pr = m.predict(sm.add_constant(pd.DataFrame([r]), has_constant="add"))[0]
        print(f"    {lab:<14}{pr:>7.1%}")
    for q, lab in [(.1, "settlement proxy p10"), (.9, "settlement proxy p90")]:
        r = base.copy(); r["class_bouts"] = dd.class_bouts.quantile(q)
        pr = m.predict(sm.add_constant(pd.DataFrame([r]), has_constant="add"))[0]
        print(f"    {lab:<22}{pr:>7.1%}")

    # --- 6. How careers actually end ---------------------------------------
    last = p.sort_values("DATE").groupby("fighter").tail(1)
    ended = last[(last.DATE < DATA_END - pd.Timedelta(days=365)) & last.result.isin(["W", "L"])]
    share_loss = (ended.result == "L").mean()
    ko = ended[ended.result == "L"].METHOD.str.contains("KO/TKO", na=False).mean()
    print(f"\n[6] careers ended (n={len(ended):,}, >=12 months since last bout)")
    print(f"    ended on a loss: {share_loss:.1%}   of those by KO/TKO: {ko:.1%}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=".", help="directory containing the UFCStats CSVs")
    main(ap.parse_args().data)
