# Do Fighters Retire When the Money Arrives?

Evidence from the $375 million *Le v. Zuffa* antitrust settlement.

**Jaslina Bohora, MPH — Independent Researcher, London**
Submitted to the MIT Sloan Sports Analytics Conference (SSAC27) research paper competition.

---

## The question

It is an article of faith in combat sports that fighters compete past their prime because they cannot afford to stop. The UFC operates no pension, classifies fighters as independent contractors, and most US state athletic commissions have withdrawn purse disclosure since 2019 — so the claim has never been tested.

In February 2025 a federal court approved the **$375M *Le v. Zuffa*** antitrust settlement. Distribution to 1,088 fighters began in September 2025 (median ≈ $86,000, with a $15,000 floor). Eligibility was fixed by bouts fought between **16 December 2010 and 30 June 2017** — a window closed nine years earlier, independent of any fighter's current form or marketability.

This repository treats that as a wealth shock and asks whether it changed when fighters stop.

## Preliminary findings

Run `analysis.py` to reproduce all of these.

| | |
|---|---|
| Panel | 17,664 fighter-bouts · 2,739 fighters · Mar 1994 – Aug 2026 |
| Fighters with ≥1 UFC bout in the class window | **1,121** (reported class ~1,100; 1,088 claims filed) |
| Class vs non-class tenure overlap | **zero** — control max 8.15 yrs, treated min 8.19 yrs |
| Within-class settlement proxy → exit | coef **0.035**, SE 0.051, **p = 0.50** |
| Recent form → 12-month exit probability | **9.5%** (won last 3) vs **65.0%** (lost last 3) |
| Careers ending on a loss (n = 2,080) | **90.4%** — 34.9% of those by KO/TKO |

Three things follow:

1. **The obvious design is not identified.** Comparing settlement-class fighters to non-class fighters has no common support, because class eligibility is mechanically a tenure threshold. Estimates from that comparison are age effects.
2. **No detectable effect of the wealth transfer on short-run exit.** The raw exit gradient across class-window bout count (32% → 53%) is explained by age; placebo cut dates in 2021–24 show no consistent sign.
3. **Performance dominates.** Recent form moves the predicted exit probability by 55 points.

## Reproducing

```bash
git clone <this repo>
cd <this repo>
pip install pandas numpy statsmodels
python analysis.py --data ./data
```

Runs in under a minute. No API keys, no credentials, no private data.

## Data

`data/` contains a snapshot of three CSVs scraped from **UFCStats.com**, taken from
[github.com/Greco1899/scrape_ufc_stats](https://github.com/Greco1899/scrape_ufc_stats)
at commit `8e40eb945e1127bf0ef172ab211a34787948f312` (18 August 2026).

| File | Contents |
|---|---|
| `ufc_event_details.csv` | 784 events, dates and locations, 1994–2026 |
| `ufc_fight_results.csv` | 8,859 bouts: fighters, outcome, method, round, weight class |
| `ufc_fighter_tott.csv` | Fighter attributes including date of birth |

The snapshot is committed so results reproduce exactly even as the upstream source updates. Underlying data is UFCStats' own; it is included here for reproducibility of the published analysis only.

Settlement parameters come from the court record in *Le v. Zuffa*, No. 2:15-cv-01045-RFB-BNW (D. Nev.) — in particular the [Plan of Allocation](https://angeion-public.s3.amazonaws.com/www.ufcfighterclassaction.com/docs/1045-5+Exhibit+2+-+Plan+of+Allocation.pdf), which sets payouts at 70% pro-rata on class-period compensation and 30% on class-period bout count, with a $15,000 minimum.

## Known limitations

Stated up front, because they bound what the results can support.

- **Treatment is proxied.** Individual settlement payouts were never published. Class-window bout count captures only the 30% tranche; the 70% compensation tranche is unobserved.
- **The proxy is not ability-blind.** Because 70% of each payout is a function of 2010–17 compensation, a naive dose-response regression partly re-introduces ability. This is why the paper leans on payment timing and the $15,000 floor rather than payout size.
- **Exit ≠ retirement.** Defined as no subsequent UFC bout within 348 days; conflates retirement, release, and departure to another promotion.
- **Short post-treatment window.** 11.5 months. Some 2026 exits are not yet distinguishable from layoffs.
- **Underpowered.** n = 146 active class members; the confidence interval on the settlement proxy (−0.066 to +0.135) does not rule out modest effects.
- 27 of 8,859 bouts (0.3%) dropped on an event-name mismatch.

## In progress

- Regression-kink design around the $15,000 floor, where the payout is administratively disconnected from a fighter's history
- Full-career records (Sherdog) so that retirement means retirement rather than UFC exit
- Boxing comparison panel
- Post-career health and employment outcomes

## Licence

Analysis code: MIT. Data snapshot redistributed for reproducibility; original rights remain with the source.
