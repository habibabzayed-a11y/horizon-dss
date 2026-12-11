"""
dss_core.py - Calculation engine for the DSS Project
=====================================================
Technique 1: Weighted Decision Matrix
Technique 2: Decision Analysis Under Uncertainty & Risk
             (Maximax, Maximin, Minimax Regret, EMV, EOL, EVPI)

Design rules
------------
* No numbers are hard-coded. Every function works for ANY number of
  alternatives, criteria and states of nature.
* Every input is validated. Invalid input raises DSSInputError with a
  clear message that the Streamlit app can show to the user directly.
* Inputs are matched by NAME, never silently: a criterion name in the
  weights that does not exist in the ratings table is an error, not NaN.
* Ties are reported: if two alternatives share the best value, both are
  returned as "best".
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

TOL = 1e-6  # tolerance for floating-point comparisons


class DSSInputError(ValueError):
    """Invalid user input. The message is written to be shown to the user."""


# ============================================================
#  Validation helpers
# ============================================================

def _clean_labels(labels, what: str) -> list[str]:
    """Strip names, forbid empty and duplicate names."""
    cleaned = ["" if pd.isna(x) else str(x).strip() for x in labels]
    if any(name == "" for name in cleaned):
        raise DSSInputError(f"{what}: every name must be non-empty.")
    duplicates = sorted({n for n in cleaned if cleaned.count(n) > 1})
    if duplicates:
        raise DSSInputError(f"{what}: duplicate names {duplicates}.")
    return cleaned


def _numeric_table(df, what: str, row_label: str, col_label: str,
                   min_rows: int = 2, min_cols: int = 1) -> pd.DataFrame:
    """Return a clean float DataFrame or raise a clear error."""
    if not isinstance(df, pd.DataFrame):
        raise DSSInputError(f"{what} must be a table (pandas DataFrame).")
    if df.shape[0] < min_rows:
        raise DSSInputError(f"{what} needs at least {min_rows} {row_label}.")
    if df.shape[1] < min_cols:
        raise DSSInputError(f"{what} needs at least {min_cols} {col_label}.")

    out = df.copy()
    out.index = _clean_labels(out.index, f"{what} ({row_label})")
    out.columns = _clean_labels(out.columns, f"{what} ({col_label})")
    out = out.apply(pd.to_numeric, errors="coerce").astype(float)

    bad = [f"({r}, {c})" for r in out.index for c in out.columns
           if not np.isfinite(out.at[r, c])]
    if bad:
        raise DSSInputError(f"{what}: missing or non-numeric values at {', '.join(bad)}.")
    return out


def _vector(values, labels: list[str], what: str) -> pd.Series:
    """Accept dict / Series / list and return a float Series ordered like `labels`."""
    if isinstance(values, (dict, pd.Series)):
        s = pd.Series(values, dtype="object")
        s.index = _clean_labels(s.index, what)
        missing = [l for l in labels if l not in s.index]
        extra = [l for l in s.index if l not in labels]
        if missing or extra:
            msg = f"{what} names do not match."
            if missing:
                msg += f" Missing: {missing}."
            if extra:
                msg += f" Unknown: {extra}."
            raise DSSInputError(msg)
        s = s.reindex(labels)
    else:
        values = list(values)
        if len(values) != len(labels):
            raise DSSInputError(
                f"{what}: expected {len(labels)} values, got {len(values)}.")
        s = pd.Series(values, index=labels, dtype="object")

    s = pd.to_numeric(s, errors="coerce").astype(float)
    bad = [l for l in labels if not np.isfinite(s[l])]
    if bad:
        raise DSSInputError(f"{what}: missing or non-numeric values for {bad}.")
    return s


def _sum_to_one(s: pd.Series, what: str, normalize: bool) -> pd.Series:
    """Check non-negative values that sum to 1 (or rescale them if allowed)."""
    negative = list(s[s < 0].index)
    if negative:
        raise DSSInputError(f"{what} cannot be negative: {negative}.")
    total = float(s.sum())
    if total <= 0:
        raise DSSInputError(f"{what} must sum to a positive number.")
    if abs(total - 1.0) > 1e-4:
        if normalize:
            return s / total
        raise DSSInputError(f"{what} must sum to 1.00 (currently {total:.4f}).")
    return s


def _best(s: pd.Series, mode: str) -> list[str]:
    """All labels that reach the best value (handles ties)."""
    target = s.max() if mode == "max" else s.min()
    return [k for k, v in s.items() if abs(v - target) <= TOL]


def _rank(s: pd.Series, ascending: bool) -> pd.Series:
    """Rank 1 = best; tied values share the same rank."""
    return s.round(9).rank(ascending=ascending, method="min").astype(int)


# ============================================================
#  Technique 1: Weighted Decision Matrix
# ============================================================

CRITERION_TYPES = ("benefit", "cost")
NORMALIZATION_METHODS = ("score", "ratio", "minmax")


@dataclass
class DecisionMatrixResult:
    ratings: pd.DataFrame      # input as entered
    normalized: pd.DataFrame   # values actually multiplied by the weights
    weights: pd.Series         # final weights (sum = 1)
    weighted: pd.DataFrame     # Wj x Rij
    table: pd.DataFrame        # Total Score + Rank, sorted best -> worst
    best: list[str]            # winner(s)
    method: str
    criteria_types: pd.Series


def decision_matrix(ratings: pd.DataFrame,
                    weights,
                    criteria_types=None,
                    method: str = "score",
                    scale: tuple[float, float] | None = (1, 10),
                    normalize_weights: bool = False) -> DecisionMatrixResult:
    """
    Weighted Decision Matrix:  S_i = sum_j ( W_j * R_ij ),  best = max S_i

    ratings          rows = alternatives, columns = criteria.
    weights          dict / Series (by criterion name) or list (column order).
    criteria_types   "benefit" (higher is better) or "cost" (lower is better)
                     per criterion. Default: all "benefit".
    method
      "score"  : ratings are already preference scores (higher = better),
                 e.g. a 1-10 scale where cost was scored as 10 = cheapest.
                 Values are used as entered and checked against `scale`.
                 Every criterion must then be "benefit".
      "ratio"  : raw values (e.g. cost in $). Benefit -> x / max,
                 Cost -> min / x. Results in (0, 1]. Values must be > 0.
      "minmax" : raw values. Benefit -> (x - min) / (max - min),
                 Cost -> (max - x) / (max - min). Results in [0, 1].
    scale            allowed range for method="score" (None = no check).
    normalize_weights  if True, weights not summing to 1 are rescaled
                       instead of raising an error.
    """
    if method not in NORMALIZATION_METHODS:
        raise DSSInputError(f"method must be one of {NORMALIZATION_METHODS}.")

    R = _numeric_table(ratings, "Ratings matrix", "alternatives", "criteria")
    criteria = list(R.columns)

    W = _vector(weights, criteria, "Criteria weights")
    W = _sum_to_one(W, "Criteria weights", normalize_weights)

    if criteria_types is None:
        types = pd.Series("benefit", index=criteria)
    else:
        if isinstance(criteria_types, (dict, pd.Series)):
            types = pd.Series(criteria_types, dtype="object")
            types.index = _clean_labels(types.index, "Criteria types")
            unknown = [c for c in types.index if c not in criteria]
            if unknown:
                raise DSSInputError(f"Criteria types: unknown criteria {unknown}.")
            types = types.reindex(criteria).fillna("benefit")
        else:
            values = list(criteria_types)
            if len(values) != len(criteria):
                raise DSSInputError(
                    f"Criteria types: expected {len(criteria)} values, got {len(values)}.")
            types = pd.Series(values, index=criteria, dtype="object")
        types = types.astype(str).str.strip().str.lower()
        invalid = list(types[~types.isin(CRITERION_TYPES)].index)
        if invalid:
            raise DSSInputError(
                f"Criteria types must be 'benefit' or 'cost'. Invalid for {invalid}.")

    if method == "score":
        if (types == "cost").any():
            raise DSSInputError(
                "With method 'score' every criterion must be scored so that "
                "higher = better (score cost as 10 = cheapest). "
                "To enter raw costs, use method 'ratio' or 'minmax'.")
        if scale is not None:
            lo, hi = scale
            outside = [f"({r}, {c})" for r in R.index for c in R.columns
                       if not lo <= R.at[r, c] <= hi]
            if outside:
                raise DSSInputError(
                    f"Ratings must be between {lo} and {hi}. Out of range: {', '.join(outside)}.")
        N = R.copy()

    elif method == "ratio":
        if (R <= 0).any().any():
            raise DSSInputError("Method 'ratio' needs all values > 0.")
        N = pd.DataFrame(index=R.index, columns=criteria, dtype=float)
        for c in criteria:
            col = R[c]
            N[c] = col / col.max() if types[c] == "benefit" else col.min() / col

    else:  # minmax
        N = pd.DataFrame(index=R.index, columns=criteria, dtype=float)
        for c in criteria:
            col = R[c]
            spread = col.max() - col.min()
            if spread <= TOL:
                N[c] = 1.0  # all alternatives equal on this criterion
            elif types[c] == "benefit":
                N[c] = (col - col.min()) / spread
            else:
                N[c] = (col.max() - col) / spread

    weighted = N.mul(W, axis=1)          # names are guaranteed to match
    scores = weighted.sum(axis=1)

    table = pd.DataFrame({"Total Score": scores, "Rank": _rank(scores, ascending=False)})
    table = table.sort_values("Rank", kind="stable")

    return DecisionMatrixResult(
        ratings=R, normalized=N, weights=W, weighted=weighted, table=table,
        best=_best(scores, "max"), method=method, criteria_types=types)


# ============================================================
#  Technique 2: Decision Analysis Under Uncertainty & Risk
# ============================================================

@dataclass
class DecisionAnalysisResult:
    payoff: pd.DataFrame                  # rows = alternatives, columns = states
    regret: pd.DataFrame                  # regret per state + "Max Regret"
    summary: pd.DataFrame                 # one row per alternative, all criteria
    decisions: dict[str, list[str]]       # criterion -> best alternative(s)
    probabilities: pd.Series | None = None
    ev_wpi: float | None = None           # Expected Value WITH Perfect Information
    evpi: float | None = None             # Expected Value OF Perfect Information
    best_in_state: pd.Series = field(default_factory=pd.Series)


def decision_analysis(payoff: pd.DataFrame,
                      probabilities=None,
                      normalize_probabilities: bool = False) -> DecisionAnalysisResult:
    """
    payoff         rows = alternatives, columns = states of nature.
                   Values are profits / gains (higher = better).
    probabilities  optional; dict / Series (by state name) or list
                   (column order). Must sum to 1.

    Under uncertainty (always computed):
      Maximax         max over alternatives of  max_j payoff
      Maximin         max over alternatives of  min_j payoff
      Minimax Regret  regret_ij = max_i(payoff_ij) - payoff_ij,
                      choose min over alternatives of max_j regret
    Under risk (only when probabilities are given):
      EMV_i  = sum_j P_j * payoff_ij          -> choose max
      EOL_i  = sum_j P_j * regret_ij          -> choose min (same choice as EMV)
      EVwPI  = sum_j P_j * max_i payoff_ij
      EVPI   = EVwPI - max EMV                 (= min EOL)
    """
    P_tab = _numeric_table(payoff, "Payoff table", "alternatives", "states of nature")
    states = list(P_tab.columns)

    best_in_state = P_tab.max(axis=0)
    regret = best_in_state - P_tab                 # broadcast per state (column)
    max_regret = regret.max(axis=1)

    summary = pd.DataFrame({
        "Maximax (Best Payoff)": P_tab.max(axis=1),
        "Maximin (Worst Payoff)": P_tab.min(axis=1),
        "Max Regret": max_regret,
    })
    decisions = {
        "Maximax": _best(summary["Maximax (Best Payoff)"], "max"),
        "Maximin": _best(summary["Maximin (Worst Payoff)"], "max"),
        "Minimax Regret": _best(max_regret, "min"),
    }

    regret_table = regret.copy()
    regret_table["Max Regret"] = max_regret

    result = DecisionAnalysisResult(
        payoff=P_tab, regret=regret_table, summary=summary,
        decisions=decisions, best_in_state=best_in_state)

    if probabilities is not None:
        probs = _vector(probabilities, states, "State probabilities")
        probs = _sum_to_one(probs, "State probabilities", normalize_probabilities)

        emv = P_tab.mul(probs, axis=1).sum(axis=1)
        eol = regret.mul(probs, axis=1).sum(axis=1)
        ev_wpi = float((best_in_state * probs).sum())

        summary["EMV"] = emv
        summary["EMV Rank"] = _rank(emv, ascending=False)
        summary["EOL"] = eol
        decisions["EMV"] = _best(emv, "max")
        decisions["EOL"] = _best(eol, "min")

        result.probabilities = probs
        result.ev_wpi = ev_wpi
        result.evpi = ev_wpi - float(emv.max())

    return result