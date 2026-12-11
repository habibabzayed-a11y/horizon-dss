import pandas as pd
import streamlit as st

from dss_core import DSSInputError, decision_analysis, decision_matrix

st.set_page_config(
    page_title="DSS — Horizon Travels & Resorts",
    page_icon="📊",
    layout="wide",
)

# --- UI Styling ---
st.markdown(
    """
    <style>
        .stApp {
            background-color: #f4f7fb;
        }
        .top-company-box {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #0369a1 100%);
            color: #ffffff;
            padding: 22px 28px;
            border-radius: 14px;
            margin-bottom: 22px;
            box-shadow: 0 8px 20px rgba(15, 23, 42, 0.14);
        }
        .top-company-box h1 {
            color: #ffffff;
            margin: 0;
            font-size: 2rem;
            font-weight: 700;
        }
        .part-badge {
            display: inline-block;
            background-color: #e0f2fe;
            color: #0369a1;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.8rem;
            margin-bottom: 6px;
        }
        [data-testid="stMetric"] {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #1d4ed8;
            border-radius: 12px;
            padding: 14px 18px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #1d4ed8 0%, #0369a1 100%);
            color: #ffffff;
            border: none;
            border-radius: 10px;
            padding: 0.6rem 1.8rem;
            font-weight: 600;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Default Case Study Data ---
default_criteria = [
    "C1: Expected ROI & Profitability",
    "C2: Initial Investment Cost",
    "C3: Infrastructure & Accessibility",
    "C4: Demand & Seasonality Stability",
    "C5: Regulatory & Operational Risk",
]
default_weights = [0.30, 0.25, 0.20, 0.15, 0.10]

default_ratings = {
    "A1: North Coast": [9.0, 4.0, 8.0, 5.0, 7.0],
    "A2: Hurghada": [8.0, 6.0, 9.0, 9.0, 8.0],
    "A3: Siwa Oasis": [6.0, 9.0, 4.0, 6.0, 6.0],
    "A4: Luxor": [6.0, 7.0, 7.0, 8.0, 7.0],
}

default_states = ["S1: Tourism Boom", "S2: Moderate Demand", "S3: Economic Slowdown"]
default_probs = [0.35, 0.45, 0.20]
default_payoffs = {
    "A1: North Coast": [9.50, 4.20, -1.50],
    "A2: Hurghada": [7.80, 5.40, 1.80],
    "A3: Siwa Oasis": [5.20, 3.60, 1.20],
    "A4: Luxor": [6.00, 4.50, 0.90],
}

# --- Top Blue Box (Company Name Only) ---
company_placeholder = st.empty()
company_name = "Horizon Travels & Resorts"
company_placeholder.markdown(
    f"""
    <div class="top-company-box">
        <h1>{company_name}</h1>
    </div>
    """,
    unsafe_allow_html=True,
)

# =====================================================================
# A. Problem Definition
# =====================================================================
st.markdown('<div class="part-badge">PART A</div>', unsafe_allow_html=True)
st.header("A. Problem Definition")

col_a1, col_a2 = st.columns([1, 1.3])
with col_a1:
    company_name = st.text_input("Company / Organization", value="Horizon Travels & Resorts")
    budget_m = st.number_input("CAPEX Budget ($ Millions)", value=12.0, step=0.5)
    num_alternatives = int(
        st.number_input("Number of Alternatives", min_value=2, max_value=10, value=4, step=1)
    )
with col_a2:
    problem_desc = st.text_area(
        "Business Problem",
        value="Select the optimal destination among four competing Egyptian tourism hubs for launching a new flagship resort.",
        height=155,
    )

company_placeholder.markdown(
    f"""
    <div class="top-company-box">
        <h1>{company_name.strip() if company_name.strip() else "Company / Organization"}</h1>
    </div>
    """,
    unsafe_allow_html=True,
)

default_alt_names = [
    "A1: North Coast",
    "A2: Hurghada",
    "A3: Siwa Oasis",
    "A4: Luxor",
]

st.subheader("Alternatives Names")
alt_cols = st.columns(min(num_alternatives, 4))
alternatives = []
for i in range(num_alternatives):
    default_val = default_alt_names[i] if i < len(default_alt_names) else f"A{i+1}: Alternative {i+1}"
    with alt_cols[i % len(alt_cols)]:
        alt_name = st.text_input(f"Alternative {i+1}", value=default_val, key=f"alt_name_{i}")
        if alt_name.strip():
            alternatives.append(alt_name.strip())

if len(alternatives) < 2:
    st.warning("Please enter at least two alternatives.")
    st.stop()

st.divider()

# =====================================================================
# B. Data Input
# =====================================================================
st.markdown('<div class="part-badge">PART B</div>', unsafe_allow_html=True)
st.header("B. Data Input")

tab_matrix, tab_risk = st.tabs(
    ["Technique 1: Weighted Decision Matrix", "Technique 2: Uncertainty & Risk (EMV)"]
)

with tab_matrix:
    st.caption("Rate each alternative on a 1–10 preference scale and set criteria weights.")
    st.subheader("Criteria Weights")
    weights_df = pd.DataFrame({"Criterion": default_criteria, "Weight": default_weights})
    edited_weights_df = st.data_editor(
        weights_df, width="stretch", num_rows="fixed", key="weights_editor"
    )

    st.subheader("Alternative Ratings")
    rating_rows = []
    for alt in alternatives:
        vals = default_ratings.get(alt, [7.0] * len(default_criteria))[: len(default_criteria)]
        row = {"Alternative": alt}
        for crit, val in zip(default_criteria, vals):
            row[crit] = float(val)
        rating_rows.append(row)
    edited_ratings_df = st.data_editor(
        pd.DataFrame(rating_rows), width="stretch", num_rows="fixed", key="ratings_editor"
    )

with tab_risk:
    st.caption("Enter probabilities for each state of nature and payoff values ($ Millions).")
    st.subheader("State Probabilities")
    probs_df = pd.DataFrame({"State of Nature": default_states, "Probability": default_probs})
    edited_probs_df = st.data_editor(
        probs_df, width="stretch", num_rows="fixed", key="probs_editor"
    )

    st.subheader("Payoff Matrix ($ Millions)")
    payoff_rows = []
    for alt in alternatives:
        p_vals = default_payoffs.get(alt, [4.0, 3.0, 1.0])[: len(default_states)]
        row = {"Alternative": alt}
        for st_name, p_val in zip(default_states, p_vals):
            row[st_name] = float(p_val)
        payoff_rows.append(row)
    edited_payoffs_df = st.data_editor(
        pd.DataFrame(payoff_rows), width="stretch", num_rows="fixed", key="payoffs_editor"
    )

st.divider()

# =====================================================================
# C. Apply Decision Techniques
# =====================================================================
st.markdown('<div class="part-badge">PART C</div>', unsafe_allow_html=True)
st.header("C. Apply Decision Techniques")

selected_techniques = st.multiselect(
    "Select Decision Techniques to Apply",
    options=[
        "Weighted Decision Matrix",
        "Uncertainty & Risk Analysis (EMV / Maximin / Maximax / Regret)",
    ],
    default=[
        "Weighted Decision Matrix",
        "Uncertainty & Risk Analysis (EMV / Maximin / Maximax / Regret)",
    ],
)

calculate_clicked = st.button("Calculate", type="primary")

if calculate_clicked:
    if not selected_techniques:
        st.warning("Please select at least one decision technique before clicking Calculate.")
        st.stop()

    run_matrix = "Weighted Decision Matrix" in selected_techniques
    run_risk = "Uncertainty & Risk Analysis (EMV / Maximin / Maximax / Regret)" in selected_techniques

    matrix_res = None
    risk_res = None

    try:
        if run_matrix:
            ratings_input = edited_ratings_df.set_index("Alternative")
            weights_input = dict(
                zip(edited_weights_df["Criterion"], edited_weights_df["Weight"])
            )
            matrix_res = decision_matrix(
                ratings=ratings_input,
                weights=weights_input,
                method="score",
                scale=(1, 10),
                normalize_weights=False,
            )

        if run_risk:
            payoff_input = edited_payoffs_df.set_index("Alternative")
            probs_input = dict(
                zip(edited_probs_df["State of Nature"], edited_probs_df["Probability"])
            )
            risk_res = decision_analysis(
                payoff=payoff_input,
                probabilities=probs_input,
                normalize_probabilities=False,
            )
    except DSSInputError as err:
        st.error(f"Input Error: {err}")
        st.stop()

    st.divider()

    # =====================================================================
    # D. Results & Recommendation
    # =====================================================================
    st.markdown('<div class="part-badge">PART D</div>', unsafe_allow_html=True)
    st.header("D. Results & Recommendation")

    m_cols = st.columns(3)
    col_idx = 0
    if matrix_res is not None:
        best_m_str = ", ".join(matrix_res.best)
        top_score = matrix_res.table.loc[matrix_res.best[0], "Total Score"]
        m_cols[col_idx].metric("Best Alternative (Matrix)", best_m_str, f"Score: {top_score:.4f}")
        col_idx += 1

    if risk_res is not None:
        best_e_str = ", ".join(risk_res.decisions["EMV"])
        top_emv = risk_res.summary.loc[risk_res.decisions["EMV"][0], "EMV"]
        m_cols[col_idx].metric("Best Alternative (EMV)", best_e_str, f"EMV: ${top_emv:.4f}M")
        col_idx += 1

    m_cols[col_idx].metric("CAPEX Budget", f"${budget_m:.1f}M", f"{len(alternatives)} Alternatives")

    st.markdown("<br>", unsafe_allow_html=True)

    if matrix_res is not None and risk_res is not None:
        d_col1, d_col2 = st.columns(2)
        with d_col1:
            st.subheader("Ranking of Alternatives (Decision Matrix)")
            st.dataframe(matrix_res.table.reset_index(names="Alternative"), width="stretch", hide_index=True)
            st.bar_chart(matrix_res.table["Total Score"], color="#1d4ed8")
        with d_col2:
            st.subheader("Ranking of Alternatives (Uncertainty & Risk)")
            st.dataframe(risk_res.summary.reset_index(names="Alternative"), width="stretch", hide_index=True)
            st.bar_chart(risk_res.summary["EMV"], color="#0369a1")

        st.subheader("Regret Matrix")
        st.dataframe(risk_res.regret.reset_index(names="Alternative"), width="stretch", hide_index=True)

    elif matrix_res is not None:
        st.subheader("Ranking of Alternatives (Decision Matrix)")
        st.dataframe(matrix_res.table.reset_index(names="Alternative"), width="stretch", hide_index=True)
        st.bar_chart(matrix_res.table["Total Score"], color="#1d4ed8")

    elif risk_res is not None:
        st.subheader("Ranking of Alternatives (Uncertainty & Risk)")
        st.dataframe(risk_res.summary.reset_index(names="Alternative"), width="stretch", hide_index=True)
        st.bar_chart(risk_res.summary["EMV"], color="#0369a1")

        st.subheader("Regret Matrix")
        st.dataframe(risk_res.regret.reset_index(names="Alternative"), width="stretch", hide_index=True)

    st.subheader("Explanation of the Recommended Decision")
    if matrix_res is not None and risk_res is not None:
        best_m_str = ", ".join(matrix_res.best)
        best_e_str = ", ".join(risk_res.decisions["EMV"])
        if set(matrix_res.best) == set(risk_res.decisions["EMV"]):
            st.success(
                f"**Recommended Option:** **{best_m_str}** ranks #1 in both the Weighted Decision Matrix "
                f"and Expected Monetary Value (EMV) for **{company_name}** (${budget_m:.1f}M CAPEX), "
                f"with EVwPI = **${risk_res.ev_wpi:.4f}M** and EVPI = **${risk_res.evpi:.4f}M**."
            )
        else:
            st.info(
                f"**Recommended Option & Trade-off:** Weighted Decision Matrix favors **{best_m_str}**, "
                f"whereas EMV favors **{best_e_str}** (EVwPI = **${risk_res.ev_wpi:.4f}M**, EVPI = **${risk_res.evpi:.4f}M**). "
                f"Compare multi-criteria weights against probabilistic expected payoffs before finalizing."
            )
    elif matrix_res is not None:
        st.success(
            f"**Recommended Option:** **{', '.join(matrix_res.best)}** achieves the top weighted score "
            f"for **{company_name}** (${budget_m:.1f}M CAPEX)."
        )
    elif risk_res is not None:
        st.success(
            f"**Recommended Option:** **{', '.join(risk_res.decisions['EMV'])}** achieves the highest EMV "
            f"for **{company_name}** (${budget_m:.1f}M CAPEX), with EVwPI = **${risk_res.ev_wpi:.4f}M** "
            f"and EVPI = **${risk_res.evpi:.4f}M**."
        )