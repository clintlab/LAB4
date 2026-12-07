import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# =============================================================================
# 1. PAGE CONFIG & INSTRUMENT-PANEL STYLING
# =============================================================================
st.set_page_config(
    page_title="BSEE Transformer Laboratory - Lab 4: Autotransformer",
    layout="wide",
    initial_sidebar_state="collapsed"
)

THEME_CSS = """
<style>
    /* Main Background */
    .stApp {
        background-color: #08111f;
        color: #e5f2ff;
        font-family: 'Segoe UI', sans-serif;
    }

    /* Tighten layout & hide Streamlit chrome */
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 100% !important;
    }
    header[data-testid="stHeader"] {
        background: transparent;
        height: 0px;
    }
    footer {
        visibility: hidden;
    }

    /* Header Banner */
    .lab-header {
        text-align: center;
        border-bottom: 2px solid #ffc857;
        padding-bottom: 8px;
        margin-bottom: 14px;
    }
    .lab-title {
        color: #35a9ff;
        font-size: 1.55rem;
        font-weight: bold;
        letter-spacing: 0.5px;
    }
    .lab-subtitle {
        color: #e5f2ff;
        font-family: 'Consolas', monospace;
        font-size: 0.9rem;
        font-weight: bold;
        margin-top: 2px;
    }

    /* Panel Containers (st.container(border=True)) */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #0f1d31 !important;
        border: 1px solid #203b5c !important;
        border-radius: 0px !important;
        padding: 0px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        padding: 12px !important;
    }

    /* Amber Section Header Bars */
    .section-bar {
        background-color: #ffc857;
        color: #050b14;
        font-family: 'Consolas', monospace;
        font-size: 0.85rem;
        font-weight: bold;
        padding: 4px 10px;
        margin: -12px -12px 12px -12px;
        letter-spacing: 0.5px;
    }

    /* Input Fields */
    div[data-baseweb="input"] {
        background-color: #050b14 !important;
        border: 1px solid #203b5c !important;
        border-radius: 0px !important;
    }
    div[data-baseweb="input"]:focus-within {
        border-color: #35a9ff !important;
    }
    input {
        color: #35a9ff !important;
        font-family: 'Consolas', monospace !important;
        font-weight: bold !important;
    }
    label p {
        color: #e5f2ff !important;
        font-size: 0.85rem !important;
    }

    /* Buttons */
    div.stButton > button {
        background-color: #17649b !important;
        color: #e5f2ff !important;
        border: 1px solid #203b5c !important;
        border-radius: 0px !important;
        font-family: 'Segoe UI', sans-serif !important;
        font-weight: bold !important;
        width: 100%;
        padding: 0.45rem !important;
    }
    div.stButton > button:hover {
        background-color: #ffc857 !important;
        color: #050b14 !important;
        border-color: #ffc857 !important;
    }

    /* Muted Note Box */
    .muted-note {
        color: #8da7c4;
        font-family: 'Consolas', monospace;
        font-size: 0.8rem;
        line-height: 1.4;
        margin-top: 12px;
    }

    /* Readout Screen */
    .readout-box {
        background-color: #050b14;
        border: 1px solid #203b5c;
        color: #e5f2ff;
        padding: 12px 14px;
        font-family: 'Segoe UI', sans-serif;
        font-size: 0.92rem;
        line-height: 1.5;
        white-space: pre-line;
    }
    .readout-heading {
        color: #63e6ff;
        font-family: 'Consolas', monospace;
        font-weight: bold;
    }
</style>
"""
st.markdown(THEME_CSS, unsafe_allow_html=True)

# Theme Constants
SCREEN = "#050b14"
PANEL = "#0f1d31"
BORDER = "#203b5c"
BLUE = "#35a9ff"
CYAN = "#63e6ff"
AMBER = "#ffc857"
TEXT = "#e5f2ff"
MUTED = "#8da7c4"

COMPARISON_PAIRS = [(240, 220), (240, 208), (480, 240), (480, 120)]


# =============================================================================
# 2. ENGINEERING CALCULATIONS
# =============================================================================
def autotransformer_ratio(V1, V2):
    """Return the step-down ratio and theoretical copper-saving percentage."""
    if V1 <= V2 or V2 <= 0:
        raise ValueError("A step-down autotransformer requires V1 > V2 > 0.")
    ratio = V1 / V2
    copper_saving = (1 - 1 / ratio) * 100
    return ratio, copper_saving


def autotransformer_capacity(two_winding_kva, V1, V2):
    """Return same-copper autotransformer kVA capacity and ideal currents."""
    ratio, _ = autotransformer_ratio(V1, V2)
    capacity_kva = two_winding_kva / (1 - 1 / ratio)
    primary_current = capacity_kva * 1000 / V1
    secondary_current = capacity_kva * 1000 / V2
    return capacity_kva, primary_current, secondary_current


# =============================================================================
# 3. SESSION STATE INITIALIZATION
# =============================================================================
if "v1_val" not in st.session_state:
    st.session_state.v1_val = "240"
if "v2_val" not in st.session_state:
    st.session_state.v2_val = "208"
if "kva_val" not in st.session_state:
    st.session_state.kva_val = "10.0"

if "active_inputs" not in st.session_state:
    st.session_state.active_inputs = (240.0, 208.0, 10.0)


# =============================================================================
# 4. HEADER & LAYOUT
# =============================================================================
st.markdown("""
<div class="lab-header">
    <div class="lab-title">BSEE TRANSFORMER DIAGNOSTICS</div>
    <div class="lab-subtitle">LAB 4, GROUP 5 - AUTOTRANSFORMER ANALYSIS & DESIGN TRADE-OFFS</div>
</div>
""", unsafe_allow_html=True)

col_left, col_right = st.columns([2.3, 7.7], gap="medium")

# -----------------------------------------------------------------------------
# LEFT PANEL: DESIGN INPUTS
# -----------------------------------------------------------------------------
with col_left:
    with st.container(border=True):
        st.markdown('<div class="section-bar">DESIGN INPUTS</div>', unsafe_allow_html=True)

        v1_str = st.text_input("Primary voltage V1 (V)", key="v1_val")
        v2_str = st.text_input("Secondary voltage V2 (V)", key="v2_val")
        kva_str = st.text_input("Equivalent two-winding (kVA)", key="kva_val")

        update_clicked = st.button("UPDATE ANALYSIS")
        example_clicked = st.button("LOAD 240/208 V EXAMPLE")

        st.markdown("""
        <div class="muted-note">
            Step-down model assumes ideal voltage/current relationships. The same-copper comparison uses the specified two-winding kVA as the transformed-power rating.
        </div>
        """, unsafe_allow_html=True)

# Handle Button Actions
if example_clicked:
    st.session_state.v1_val = "240"
    st.session_state.v2_val = "208"
    st.session_state.kva_val = "10.0"
    st.session_state.active_inputs = (240.0, 208.0, 10.0)
    st.rerun()

if update_clicked:
    try:
        v1_parsed = float(v1_str)
        v2_parsed = float(v2_str)
        kva_parsed = float(kva_str)
        if v1_parsed <= v2_parsed or v2_parsed <= 0:
            st.error("For this step-down model, voltages must satisfy V1 > V2 > 0.")
        elif kva_parsed <= 0:
            st.error("The equivalent two-winding rating must be greater than zero.")
        else:
            st.session_state.active_inputs = (v1_parsed, v2_parsed, kva_parsed)
    except ValueError:
        st.error("Every input must contain a valid number.")

# Run calculations on active valid inputs
v1, v2, two_winding_kva = st.session_state.active_inputs
ratio, saving = autotransformer_ratio(v1, v2)
capacity_kva, primary_current, secondary_current = autotransformer_capacity(two_winding_kva, v1, v2)
common_current = secondary_current - primary_current
advantage = 1 / (1 - 1 / ratio)
transformed_kva = capacity_kva / advantage
conducted_kva = capacity_kva - transformed_kva

# -----------------------------------------------------------------------------
# RIGHT PANEL: CHART, COMPARISON TABLE, AND READOUT
# -----------------------------------------------------------------------------
with col_right:
    # 1. Chart Section
    with st.container(border=True):
        st.markdown('<div class="section-bar">COPPER SAVING  /  SAME-COPPER COMPARISON</div>', unsafe_allow_html=True)

        fig, ax = plt.subplots(figsize=(9, 3.0), dpi=110)
        fig.patch.set_facecolor(SCREEN)
        ax.set_facecolor(SCREEN)

        ratio_max = max(4.0, ratio * 1.05, max(vin / vout for vin, vout in COMPARISON_PAIRS) * 1.05)
        ratio_plot = np.linspace(1.001, ratio_max, 300)
        ax.plot(ratio_plot, (1 - 1 / ratio_plot) * 100, color=CYAN, linewidth=2, label="Theoretical copper saving")
        ax.scatter([ratio], [saving], color=AMBER, edgecolor=SCREEN, linewidth=1, s=75, zorder=4, label=f"Selected: a = {ratio:.3f}")

        for vin, vout in COMPARISON_PAIRS:
            pair_ratio, pair_saving = autotransformer_ratio(vin, vout)
            ax.scatter([pair_ratio], [pair_saving], color=BLUE, s=38, zorder=3)

        ax.set_xlabel("Turns ratio, a = V1/V2", color=TEXT, fontsize=9)
        ax.set_ylabel("Copper saving (%)", color=TEXT, fontsize=9)
        ax.set_xlim(1, ratio_max)
        ax.set_ylim(0, 100)
        ax.grid(color=BORDER, alpha=0.65)
        ax.tick_params(colors=MUTED, labelsize=8)
        for spine in ax.spines.values():
            spine.set_color(BORDER)
        ax.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8, prop={"family": "Consolas", "size": 8})
        fig.tight_layout()

        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    # 2. Voltage Pair Comparison Table
    with st.container(border=True):
        st.markdown('<div class="section-bar">VOLTAGE PAIR COMPARISON</div>', unsafe_allow_html=True)

        comparison_rows = [(v1, v2, "USER INPUT"), *[(vin, vout, "REFERENCE") for vin, vout in COMPARISON_PAIRS]]
        table_records = []
        for vin, vout, tag in comparison_rows:
            pair_ratio, pair_saving = autotransformer_ratio(vin, vout)
            pair_capacity, _, _ = autotransformer_capacity(two_winding_kva, vin, vout)
            table_records.append({
                "Source": tag,
                "V1 / V2 (V)": f"{vin:g} / {vout:g}",
                "Ratio a": f"{pair_ratio:.3f}",
                "Copper saved": f"{pair_saving:.1f}%",
                "AT capacity (kVA)": f"{pair_capacity:.2f}",
            })

        st.dataframe(pd.DataFrame(table_records), use_container_width=True, hide_index=True)

    # 3. Design Readout & Lab Interpretation
    with st.container(border=True):
        st.markdown('<div class="section-bar">DESIGN READOUT & LAB INTERPRETATION</div>', unsafe_allow_html=True)

        readout_html = f"""
        <div class="readout-box"><span class="readout-heading">SELECTED DESIGN: {v1:g} V TO {v2:g} V</span>
Turns ratio a = V1/V2 = {ratio:.3f}; theoretical copper saving = {saving:.1f}%.
For the same copper as a {two_winding_kva:.2f} kVA two-winding unit, ideal autotransformer capacity = {capacity_kva:.2f} kVA ({advantage:.2f}x).
At this capacity: I1 = {primary_current:.2f} A, I2 = {secondary_current:.2f} A; common-winding current = {common_current:.2f} A.
Power transfer is approximately {transformed_kva:.2f} kVA electromagnetically and {conducted_kva:.2f} kVA conductively.

<span class="readout-heading">GUIDE QUESTION INTERPRETATION</span>
As a approaches 1, the voltage difference becomes small and the theoretical copper-saving fraction 1 - 1/a approaches 0. In the same-copper comparison, however, the kVA multiplier grows sharply because a larger share of the load is transferred conductively. This makes autotransformers useful for modest buck/boost duties.

An autotransformer is not suitable where galvanic isolation is required, including reducing 240 V to safety extra-low voltage such as 24 V: input and output remain electrically connected, so a fault can place hazardous voltage on the load.

A practical sustainable use is voltage adjustment on interconnected distribution feeders or industrial systems with closely matched voltage levels. Reduced winding material can lower equipment mass and resource use, provided protection, fault levels, and isolation requirements are addressed.</div>
        """
        st.markdown(readout_html, unsafe_allow_html=True)
