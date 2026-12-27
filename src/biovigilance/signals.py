"""Regulatory Pharmacovigilance disproportionality signal detection (ROR, PRR, Chi-Square, IC)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class DisproportionalitySignal:
    """Full 2x2 contingency table and disproportionality metrics for a single Drug-Event pair."""

    reaction_pt: str
    a_drug_event: int  # Reports with target drug AND target event
    b_drug_other: int  # Reports with target drug WITHOUT target event
    c_other_event: int  # Reports with other drugs AND target event
    d_other_other: int  # Reports with other drugs WITHOUT target event
    pct_of_drug_reports: float
    ror: float
    ror_ci95_low: float
    ror_ci95_high: float
    prr: float
    chi2_yates: float
    ic_score: float  # WHO-UMC BCPNN Information Component estimate
    ema_ror_signal: bool  # a >= 3 and ROR 95% CI lower bound > 1.0
    evans_prr_signal: bool  # a >= 3 and PRR >= 2.0 and Chi2 >= 4.0
    signal_tier: str  # "Strong Disproportionate Signal", "Moderate Signal", "Background / No Signal"
    known_label_match: bool


def compute_disproportionality(
    reaction_pt: str,
    a: int,
    n_drug: int,
    n_event_total: int,
    n_total_faers: int,
    expected_label_signals: Optional[List[str]] = None,
) -> Optional[DisproportionalitySignal]:
    """Compute exact 2x2 disproportionality metrics (ROR, 95% CI, PRR, Yates Chi2, IC).

    Standard regulatory definitions:
      - EMA EudraVigilance ROR signal: a >= 3 and lower bound of 95% CI of ROR > 1.0
      - Evans et al. (2001) PRR criteria: a >= 3, PRR >= 2.0, and Chi-square >= 4.0
      - WHO-UMC Information Component (IC): log2((a + 0.5) / (E + 0.5))
    """
    b = max(n_drug - a, 0)
    c = max(n_event_total - a, 0)
    d = max(n_total_faers - a - b - c, 0)

    if a <= 0 or b <= 0 or c <= 0 or d <= 0:
        return None

    # 1. Reporting Odds Ratio (ROR) + Woolf 95% CI
    ror = (a * d) / (b * c)
    se_ln_ror = math.sqrt((1.0 / a) + (1.0 / b) + (1.0 / c) + (1.0 / d))
    ln_ror = math.log(ror)
    ror_low = math.exp(ln_ror - 1.96 * se_ln_ror)
    ror_high = math.exp(ln_ror + 1.96 * se_ln_ror)

    # 2. Proportional Reporting Ratio (PRR)
    rate_drug = a / (a + b)
    rate_other = c / (c + d)
    prr = rate_drug / rate_other if rate_other > 0 else 0.0

    # 3. Yates continuity-corrected Pearson Chi-Square (1 df)
    n_all = a + b + c + d
    num = abs(a * d - b * c) - (n_all / 2.0)
    denom = (a + b) * (c + d) * (a + c) * (b + d)
    chi2 = (n_all * (max(num, 0.0) ** 2)) / denom if denom > 0 else 0.0

    # 4. Information Component (IC, shrinkage Bayesian log2 observed/expected)
    expected_count = ((a + b) * (a + c)) / n_all
    ic = math.log2((a + 0.5) / (expected_count + 0.5))

    # 5. Regulatory Signal Criteria
    ema_flag = (a >= 3) and (ror_low > 1.0)
    evans_flag = (a >= 3) and (prr >= 2.0) and (chi2 >= 4.0)

    if ema_flag and evans_flag and ror_low >= 2.0:
        tier = "Strong Signal (EMA + Evans)"
    elif ema_flag and evans_flag:
        tier = "Confirmed Signal (EMA + Evans)"
    elif ema_flag:
        tier = "Elevated Reporting (EMA ROR > 1)"
    else:
        tier = "Background / No Disproportionate Signal"

    expected_set = {s.upper() for s in (expected_label_signals or [])}
    is_known = reaction_pt.upper() in expected_set

    return DisproportionalitySignal(
        reaction_pt=reaction_pt,
        a_drug_event=a,
        b_drug_other=b,
        c_other_event=c,
        d_other_other=d,
        pct_of_drug_reports=round((a / n_drug) * 100.0, 2) if n_drug > 0 else 0.0,
        ror=round(ror, 2),
        ror_ci95_low=round(ror_low, 2),
        ror_ci95_high=round(ror_high, 2),
        prr=round(prr, 2),
        chi2_yates=round(chi2, 1),
        ic_score=round(ic, 2),
        ema_ror_signal=ema_flag,
        evans_prr_signal=evans_flag,
        signal_tier=tier,
        known_label_match=is_known,
    )
