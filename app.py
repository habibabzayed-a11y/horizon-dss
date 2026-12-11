import pandas as pd
import streamlit as st

from dss_core import DSSInputError, decision_analysis, decision_matrix

st.set_page_config(
    page_title="Horizon DSS // Decision Console",
    page_icon="⌘",
    layout="wide",
)

# --- Developer Console Styling ---
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --dss-bg: #070b12;
            --dss-panel: #0d1420;
            --dss-panel-alt: #111b29;
            --dss-border: #233147;
            --dss-text: #dbe7f5;
            --dss-muted: #8292a8;
            --dss-accent: #30d5a8;
            --dss-accent-blue: #58a6ff;
        }

        .stApp {
            background:
                radial-gradient(circle at 85% 5%, rgba(88, 166, 255, 0.10), transparent 24rem),
                radial-gradient(circle at 10% 70%, rgba(48, 213, 168, 0.07), transparent 28rem),
                linear-gradient(rgba(48, 213, 168, 0.018) 1px, transparent 1px),
                linear-gradient(90deg, rgba(48, 213, 168, 0.018) 1px, transparent 1px),
                var(--dss-bg);
            background-size: auto, auto, 28px 28px, 28px 28px;
            color: var(--dss-text);
            font-family: "Inter", sans-serif;
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        [data-testid="stToolbar"] {
            right: 1rem;
        }

        [data-testid="stSidebar"] {
            background: #090f18;
            border-right: 1px solid var(--dss-border);
        }

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            color: var(--dss-muted);
        }

        h1, h2, h3, [data-testid="stMetricLabel"], .part-badge,
        .console-status, .top-company-box {
            font-family: "IBM Plex Mono", monospace;
        }

        h1, h2, h3 {
            color: var(--dss-text) !important;
            letter-spacing: -0.02em;
        }

        h2 {
            font-size: 1.35rem;
        }

        .section-title {
            --section-accent: var(--dss-accent);
            position: relative;
            margin: 0 0 14px;
            padding: 10px 14px 10px 18px;
            border: 1px solid var(--dss-border);
            border-left: 3px solid var(--section-accent);
            border-radius: 6px;
            background: linear-gradient(90deg, color-mix(in srgb, var(--section-accent) 10%, transparent), transparent 55%);
        }

        .section-title h2 {
            color: var(--section-accent) !important;
            margin: 0;
            font-family: "IBM Plex Mono", monospace;
            font-size: 1.25rem;
        }

        .section-title::after {
            content: "";
            position: absolute;
            right: 12px;
            top: 50%;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: var(--section-accent);
            box-shadow: 0 0 12px var(--section-accent);
            transform: translateY(-50%);
        }

        .section-config {
            --section-accent: #30d5a8;
        }

        .section-data {
            --section-accent: #58a6ff;
        }

        .section-run {
            --section-accent: #c084fc;
        }

        .section-output {
            --section-accent: #f59e0b;
        }

        h3 {
            font-size: 1.05rem;
        }

        .block-container {
            max-width: 1480px;
            padding-top: 1.5rem;
        }

        .top-company-box {
            position: relative;
            overflow: hidden;
            background:
                linear-gradient(90deg, rgba(48, 213, 168, 0.08), transparent 45%),
                linear-gradient(120deg, #0d1420 0%, #0b1d26 100%);
            color: var(--dss-text);
            padding: 24px 28px 20px;
            border: 1px solid var(--dss-border);
            border-left: 3px solid var(--dss-accent);
            border-radius: 8px;
            margin-bottom: 18px;
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
        }

        .top-company-box::after {
            content: "HORIZON_DSS // BUILD 2.4";
            position: absolute;
            right: 24px;
            top: 18px;
            color: #4f627a;
            font-size: 0.68rem;
            letter-spacing: 0.12em;
        }

        .top-company-box h1 {
            color: var(--dss-text);
            margin: 0;
            font-size: 1.65rem;
            font-weight: 600;
        }

        .top-company-box p {
            color: var(--dss-muted);
            margin: 7px 0 0;
            font-family: "IBM Plex Mono", monospace;
            font-size: 0.78rem;
        }

        .console-status {
            display: flex;
            align-items: center;
            gap: 8px;
            color: var(--dss-muted);
            font-size: 0.72rem;
            letter-spacing: 0.08em;
            margin: 0 0 18px;
        }

        .console-status::before {
            content: "";
            width: 8px;
            height: 8px;
            background: var(--dss-accent);
            border-radius: 50%;
            box-shadow: 0 0 10px rgba(48, 213, 168, 0.7);
        }

        .part-badge {
            display: inline-block;
            background-color: rgba(48, 213, 168, 0.08);
            color: var(--dss-accent);
            border: 1px solid rgba(48, 213, 168, 0.28);
            font-weight: 600;
            padding: 4px 9px;
            border-radius: 4px;
            font-size: 0.68rem;
            letter-spacing: 0.1em;
            margin-bottom: 8px;
        }

        .module-label {
            color: #58708f;
            font-family: "IBM Plex Mono", monospace;
            font-size: 0.68rem;
            letter-spacing: 0.11em;
            text-transform: uppercase;
            margin: 0 0 6px;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--dss-panel);
            border: 1px solid var(--dss-border);
            border-radius: 8px;
            padding: 18px;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.16);
        }

        [data-testid="stMetric"] {
            background: var(--dss-panel);
            border: 1px solid var(--dss-border);
            border-top: 2px solid var(--dss-accent);
            border-radius: 8px;
            padding: 14px 18px;
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18);
            transition: border-color 180ms ease, transform 180ms ease;
        }

        [data-testid="stMetric"]:hover {
            border-color: #3a4d66;
            transform: translateY(-1px);
        }

        [data-testid="stMetricLabel"], [data-testid="stMetricDelta"] {
            color: var(--dss-muted) !important;
            font-size: 0.75rem;
        }

        [data-testid="stMetricValue"] {
            color: var(--dss-text);
            font-family: "IBM Plex Mono", monospace;
        }

        [data-testid="stDataFrame"], [data-testid="stDataEditor"] {
            border: 1px solid var(--dss-border);
            border-radius: 6px;
            overflow: hidden;
            box-shadow: inset 0 1px rgba(255, 255, 255, 0.02);
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid var(--dss-border);
        }

        .stTabs [data-baseweb="tab"] {
            background: transparent;
            color: var(--dss-muted);
            border-radius: 6px 6px 0 0;
            font-family: "IBM Plex Mono", monospace;
            font-size: 0.78rem;
            padding: 10px 14px;
        }

        .stTabs [aria-selected="true"] {
            color: var(--dss-accent);
            border-bottom: 2px solid var(--dss-accent);
        }

        .stTextInput input, .stNumberInput input, .stTextArea textarea {
            background: #09111c;
            color: var(--dss-text);
            border: 1px solid var(--dss-border);
            border-radius: 6px;
            font-family: "IBM Plex Mono", monospace;
            transition: border-color 160ms ease, box-shadow 160ms ease;
        }

        .stTextInput input:focus, .stNumberInput input:focus,
        .stTextArea textarea:focus {
            border-color: var(--dss-accent);
            box-shadow: 0 0 0 1px rgba(48, 213, 168, 0.35);
        }

        .stButton > button[kind="primary"] {
            background: var(--dss-accent);
            color: #04130f;
            border: 1px solid var(--dss-accent);
            border-radius: 6px;
            padding: 0.6rem 1.8rem;
            font-weight: 600;
            font-family: "IBM Plex Mono", monospace;
            letter-spacing: 0.02em;
            box-shadow: 0 0 22px rgba(48, 213, 168, 0.15);
        }

        .stButton > button[kind="primary"]:hover {
            background: #67e7c5;
            border-color: #67e7c5;
        }

        .stAlert {
            background: var(--dss-panel-alt);
            border: 1px solid var(--dss-border);
            color: var(--dss-text);
            border-radius: 6px;
        }

        [data-testid="stMultiSelect"] [data-baseweb="tag"] {
            background: rgba(48, 213, 168, 0.11);
            border: 1px solid rgba(48, 213, 168, 0.28);
            color: var(--dss-accent);
            font-family: "IBM Plex Mono", monospace;
        }

        ::selection {
            background: rgba(48, 213, 168, 0.28);
            color: #ffffff;
        }

        hr {
            border-color: var(--dss-border);
        }

        .stCaption, [data-testid="stCaptionContainer"] {
            color: var(--dss-muted) !important;
            font-family: "IBM Plex Mono", monospace;
            font-size: 0.75rem;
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
        <p>DECISION SUPPORT SYSTEM // ACTIVE WORKSPACE</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="console-status">RUNTIME ONLINE · ENGINE READY · INTERACTIVE MODE</div>',
    unsafe_allow_html=True,
)

# =====================================================================
# A. Problem Definition
# =====================================================================
st.markdown('<div class="part-badge">01 / CONFIG</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-title section-config"><h2>Problem Configuration</h2></div>',
    unsafe_allow_html=True,
)
st.markdown('<p class="module-label">module: input.workspace</p>', unsafe_allow_html=True)

company_name = st.text_input("Company / Organization", value="Horizon Travels & Resorts")
budget_m = st.number_input("CAPEX Budget ($ Millions)", value=12.0, step=0.5)
num_alternatives = int(
    st.number_input("Number of Alternatives", min_value=2, max_value=10, value=4, step=1)
)
problem_desc = st.text_area(
    "Business Problem",
    value="Select the optimal destination among four competing Egyptian tourism hubs for launching a new flagship resort.",
    height=155,
)

company_placeholder.markdown(
    f"""
    <div class="top-company-box">
        <h1>{company_name.strip() if company_name.strip() else "Company / Organization"}</h1>
        <p>DECISION SUPPORT SYSTEM // ACTIVE WORKSPACE</p>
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

st.subheader("Alternative Registry")
alternatives = []
for i in range(num_alternatives):
    default_val = default_alt_names[i] if i < len(default_alt_names) else f"A{i+1}: Alternative {i+1}"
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
st.markdown('<div class="part-badge">02 / DATA</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-title section-data"><h2>Data Pipeline</h2></div>',
    unsafe_allow_html=True,
)
st.markdown('<p class="module-label">module: decision.datasets</p>', unsafe_allow_html=True)

tab_matrix, tab_risk = st.tabs(
    ["matrix.engine", "risk.engine"]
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
st.markdown('<div class="part-badge">03 / EXECUTE</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-title section-run"><h2>Analysis Runner</h2></div>',
    unsafe_allow_html=True,
)
st.markdown('<p class="module-label">module: decision.compute</p>', unsafe_allow_html=True)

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
    st.markdown('<div class="part-badge">04 / OUTPUT</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-title section-output"><h2>Analysis Output</h2></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<p class="module-label">module: decision.results</p>', unsafe_allow_html=True)

    if matrix_res is not None:
        best_m_str = ", ".join(matrix_res.best)
        top_score = matrix_res.table.loc[matrix_res.best[0], "Total Score"]
        st.metric("Best Alternative (Matrix)", best_m_str, f"Score: {top_score:.4f}")

    if risk_res is not None:
        best_e_str = ", ".join(risk_res.decisions["EMV"])
        top_emv = risk_res.summary.loc[risk_res.decisions["EMV"][0], "EMV"]
        st.metric("Best Alternative (EMV)", best_e_str, f"EMV: ${top_emv:.4f}M")

    st.metric("CAPEX Budget", f"${budget_m:.1f}M", f"{len(alternatives)} Alternatives")

    st.markdown("<br>", unsafe_allow_html=True)

    if matrix_res is not None and risk_res is not None:
        st.subheader("ranking.matrix")
        st.dataframe(matrix_res.table.reset_index(names="Alternative"), width="stretch", hide_index=True)
        st.bar_chart(matrix_res.table["Total Score"], color="#30d5a8")

        st.subheader("ranking.risk")
        st.dataframe(risk_res.summary.reset_index(names="Alternative"), width="stretch", hide_index=True)
        st.bar_chart(risk_res.summary["EMV"], color="#58a6ff")

        st.subheader("matrix.regret")
        st.dataframe(risk_res.regret.reset_index(names="Alternative"), width="stretch", hide_index=True)

    elif matrix_res is not None:
        st.subheader("ranking.matrix")
        st.dataframe(matrix_res.table.reset_index(names="Alternative"), width="stretch", hide_index=True)
        st.bar_chart(matrix_res.table["Total Score"], color="#30d5a8")

    elif risk_res is not None:
        st.subheader("ranking.risk")
        st.dataframe(risk_res.summary.reset_index(names="Alternative"), width="stretch", hide_index=True)
        st.bar_chart(risk_res.summary["EMV"], color="#58a6ff")

        st.subheader("matrix.regret")
        st.dataframe(risk_res.regret.reset_index(names="Alternative"), width="stretch", hide_index=True)

    st.subheader("recommendation.output")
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