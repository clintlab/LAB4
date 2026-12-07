import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

# =============================================================================
# 1. PAGE CONFIG & HUD THEME STYLING
# =============================================================================
st.set_page_config(
    page_title="BSEE Transformer Laboratory - Nameplate Analysis HUD",
    layout="wide",
    initial_sidebar_state="collapsed"
)

HUD_CSS = """
<style>
    /* Main App Background */
    .stApp {
        background-color: #030508;
        color: #E2E8F0;
        font-family: 'Consolas', 'Courier New', monospace;
    }

    /* Tighten top padding and hide Streamlit chrome */
    .block-container {
        padding-top: 1.5rem !important;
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

    /* Style native st.container(border=True) as HUD Panels */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #090E17 !important;
        border: 1px solid #1A2B4C !important;
        border-radius: 0px !important;
        padding: 0px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        padding: 12px !important;
    }

    /* HUD Panel Title Bars */
    .hud-title-bar {
        background-color: #1A2B4C;
        color: #E2E8F0;
        font-family: 'Consolas', monospace;
        font-size: 0.85rem;
        font-weight: bold;
        padding: 5px 10px;
        margin: -12px -12px 10px -12px;
        letter-spacing: 0.5px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    /* Top Header Banner */
    .main-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 2px solid #1A2B4C;
        padding-bottom: 8px;
        margin-bottom: 14px;
    }
    .main-title {
        color: #00F0FF;
        font-size: 1.45rem;
        font-weight: bold;
        letter-spacing: 1px;
    }
    .sys-status {
        color: #00FF41;
        font-size: 0.85rem;
    }

    /* Input Fields Styling */
    div[data-baseweb="input"] {
        background-color: #030508 !important;
        border: 1px solid #004455 !important;
        border-radius: 0px !important;
    }
    div[data-baseweb="input"]:focus-within {
        border-color: #00F0FF !important;
    }
    input {
        color: #00F0FF !important;
        font-family: 'Consolas', monospace !important;
        font-size: 0.9rem !important;
    }
    label p, .stCaption p {
        color: #64748B !important;
        font-family: 'Consolas', monospace !important;
        font-size: 0.78rem !important;
    }

    /* Primary & Secondary Buttons */
    div.stButton > button {
        background-color: #030508 !important;
        color: #00F0FF !important;
        border: 1px solid #00F0FF !important;
        border-radius: 0px !important;
        font-family: 'Consolas', monospace !important;
        font-weight: bold !important;
        width: 100%;
        padding: 0.55rem !important;
        margin-top: 6px;
    }
    div.stButton > button:hover {
        background-color: #00F0FF !important;
        color: #030508 !important;
    }
    div.stButton > button[kind="secondary"] {
        color: #FF003C !important;
        border-color: #FF003C !important;
    }
    div.stButton > button[kind="secondary"]:hover {
        background-color: #FF003C !important;
        color: #030508 !important;
    }

    /* Status Rows */
    .status-row {
        display: flex;
        justify-content: space-between;
        padding: 6px 0;
        border-bottom: 1px solid #111B2C;
        font-size: 0.85rem;
    }
    .status-label {
        color: #64748B;
    }
    .status-val {
        color: #00F0FF;
        font-weight: bold;
    }

    /* Blinking Live Dot */
    @keyframes blink {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.15; }
    }
    .live-dot {
        color: #00FF41;
        animation: blink 1s infinite;
    }
</style>
"""
st.markdown(HUD_CSS, unsafe_allow_html=True)

TEST_VOLTAGE_DEFAULT = 120.0

# =============================================================================
# 2. SESSION STATE INITIALIZATION
# =============================================================================
if "results" not in st.session_state:
    st.session_state.results = []
if "current" not in st.session_state:
    st.session_state.current = None


# =============================================================================
# 3. CALCULATION FUNCTIONS
# =============================================================================
def validate_positive(value_str, field_name):
    if value_str is None or str(value_str).strip() == "":
        raise ValueError(f"{field_name} is empty.")
    try:
        value = float(value_str)
    except ValueError:
        raise ValueError(f"{field_name} must be numeric.")
    if value <= 0:
        raise ValueError(f"{field_name} must be a positive, non-zero value.")
    return value


def calculate_nameplate(kva, v1, v2, frequency, test_voltage):
    if kva <= 0 or v1 <= 0 or v2 <= 0 or frequency <= 0 or test_voltage <= 0:
        raise ValueError("All nameplate values must be positive and non-zero.")

    a = v1 / v2
    i1 = (kva * 1000.0) / v1
    i2 = (kva * 1000.0) / v2
    v2_test = test_voltage / a
    vm_add = test_voltage + v2_test
    vm_sub = test_voltage - v2_test

    return {
        "a": a,
        "i1": i1,
        "i2": i2,
        "v2_test": v2_test,
        "vm_add": vm_add,
        "vm_sub": vm_sub,
    }


def calculate_reflected_impedance(z2, a):
    return (a ** 2) * z2


# =============================================================================
# 4. ISOLATED HTML/SVG TRANSFORMER VISUALIZATION
# =============================================================================
def get_transformer_html(current_record):
    w, h = 760, 390
    cx, cy = w / 2, h / 2
    core_w, core_h = 330, 230
    thick = 42

    if current_record:
        v1_txt = f"{current_record['v1']:.1f} V"
        i1_txt = f"{current_record['i1']:.3f} A"
        v2_txt = f"{current_record['v2']:.1f} V"
        i2_txt = f"{current_record['i2']:.3f} A"
        a_txt = f"a = {current_record['a']:.2f}"
        sub_txt = f"{current_record['kva']:.2f} kVA  |  {current_record['freq']:.1f} Hz"
    else:
        v1_txt, i1_txt, v2_txt, i2_txt = "-- V", "-- A", "-- V", "-- A"
        a_txt = "a = --"
        sub_txt = "AWAITING INPUT"

    laminations = ""
    for i in range(8, -1, -1):
        off = i * 1.5
        fill = "#2A3B52" if i == 0 else ("#121A26" if i % 2 == 0 else "#1F2D40")
        laminations += f'''
        <rect x="{cx - core_w/2 - off}" y="{cy - core_h/2 - off}"
              width="{core_w}" height="{core_h}"
              fill="{fill}" stroke="#080C14" stroke-width="1"/>
        '''

    windings = ""
    left_x = cx - core_w / 2
    right_x = cx + core_w / 2
    loops = 10
    for side_x in [left_x, right_x]:
        for i in range(loops):
            y = cy - core_h / 2 + thick + (i * (core_h - 2 * thick) / loops)
            windings += f'''
            <ellipse cx="{side_x}" cy="{y + 7}" rx="22" ry="6" fill="#662200"/>
            <ellipse cx="{side_x}" cy="{y + 5}" rx="22" ry="6" fill="#FF5500" stroke="#AA3300" stroke-width="1"/>
            <ellipse cx="{side_x}" cy="{y + 3}" rx="17" ry="2" fill="#FFB380"/>
            '''

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            margin: 0;
            padding: 0;
            background-color: #090E17;
            overflow: hidden;
        }}
        @keyframes fluxFlow {{
            to {{ stroke-dashoffset: -28; }}
        }}
        .flux-path {{
            animation: fluxFlow 1.1s linear infinite;
        }}
    </style>
    </head>
    <body>
    <svg viewBox="0 0 {w} {h}" width="100%" height="390" preserveAspectRatio="xMidYMid meet">
        <defs>
            <pattern id="microGrid" width="15" height="15" patternUnits="userSpaceOnUse">
                <path d="M 15 0 L 0 0 0 15" fill="none" stroke="#111B2C" stroke-width="1" stroke-dasharray="1,2"/>
            </pattern>
        </defs>

        <rect width="{w}" height="{h}" fill="url(#microGrid)"/>

        <!-- HUD Targeting Corners -->
        <path d="M 4 24 L 4 4 L 24 4" fill="none" stroke="#00F0FF" stroke-width="2"/>
        <path d="M {w-24} 4 L {w-4} 4 L {w-4} 24" fill="none" stroke="#00F0FF" stroke-width="2"/>
        <path d="M 4 {h-24} L 4 {h-4} L 24 {h-4}" fill="none" stroke="#00F0FF" stroke-width="2"/>
        <path d="M {w-24} {h-4} L {w-4} {h-4} L {w-4} {h-24}" fill="none" stroke="#00F0FF" stroke-width="2"/>

        <!-- Laminated Core -->
        {laminations}
        <rect x="{cx - core_w/2 + thick}" y="{cy - core_h/2 + thick}"
              width="{core_w - 2*thick}" height="{core_h - 2*thick}"
              fill="#090E17" stroke="#080C14" stroke-width="2"/>
        <rect x="{cx - core_w/2 + thick}" y="{cy - core_h/2 + thick}"
              width="{core_w - 2*thick}" height="{core_h - 2*thick}"
              fill="url(#microGrid)"/>

        <!-- Animated Magnetic Flux Path -->
        <rect class="flux-path"
              x="{cx - core_w/2 + thick/2}" y="{cy - core_h/2 + thick/2}"
              width="{core_w - thick}" height="{core_h - thick}"
              fill="none" stroke="#00F0FF" stroke-width="2" stroke-dasharray="6,8"/>

        <!-- Terminals -->
        <line x1="{left_x}" y1="{cy - core_h/4}" x2="{left_x - 55}" y2="{cy - core_h/4}" stroke="#00F0FF" stroke-width="2"/>
        <circle cx="{left_x - 55}" cy="{cy - core_h/4}" r="4" fill="#030508" stroke="#00F0FF" stroke-width="2"/>
        <line x1="{left_x}" y1="{cy + core_h/4}" x2="{left_x - 55}" y2="{cy + core_h/4}" stroke="#00F0FF" stroke-width="2"/>
        <circle cx="{left_x - 55}" cy="{cy + core_h/4}" r="4" fill="#030508" stroke="#00F0FF" stroke-width="2"/>

        <line x1="{right_x}" y1="{cy - core_h/4}" x2="{right_x + 55}" y2="{cy - core_h/4}" stroke="#00F0FF" stroke-width="2"/>
        <circle cx="{right_x + 55}" cy="{cy - core_h/4}" r="4" fill="#030508" stroke="#00F0FF" stroke-width="2"/>
        <line x1="{right_x}" y1="{cy + core_h/4}" x2="{right_x + 55}" y2="{cy + core_h/4}" stroke="#00F0FF" stroke-width="2"/>
        <circle cx="{right_x + 55}" cy="{cy + core_h/4}" r="4" fill="#030508" stroke="#00F0FF" stroke-width="2"/>

        <!-- Copper Windings -->
        {windings}

        <!-- Primary Labels -->
        <text x="{left_x - 68}" y="{cy - 22}" fill="#E2E8F0" font-family="Consolas, monospace" font-size="12" text-anchor="end">PRIMARY COIL</text>
        <text x="{left_x - 68}" y="{cy - 2}" fill="#00F0FF" font-family="Consolas, monospace" font-size="13" font-weight="bold" text-anchor="end">V1: {v1_txt}</text>
        <text x="{left_x - 68}" y="{cy + 18}" fill="#64748B" font-family="Consolas, monospace" font-size="12" text-anchor="end">RATED I1: {i1_txt}</text>

        <!-- Secondary Labels -->
        <text x="{right_x + 68}" y="{cy - 22}" fill="#E2E8F0" font-family="Consolas, monospace" font-size="12" text-anchor="start">SECONDARY COIL</text>
        <text x="{right_x + 68}" y="{cy - 2}" fill="#00F0FF" font-family="Consolas, monospace" font-size="13" font-weight="bold" text-anchor="start">V2: {v2_txt}</text>
        <text x="{right_x + 68}" y="{cy + 18}" fill="#64748B" font-family="Consolas, monospace" font-size="12" text-anchor="start">RATED I2: {i2_txt}</text>

        <!-- Flux Center Badge -->
        <rect x="{cx - 42}" y="{cy - 12}" width="84" height="24" fill="#090E17" stroke="#004455"/>
        <text x="{cx}" y="{cy + 4}" fill="#00F0FF" font-family="Consolas, monospace" font-size="12" text-anchor="middle">Φ FLUX</text>

        <!-- Turns Ratio Footer -->
        <text x="{cx}" y="{cy + core_h/2 + 28}" fill="#00FF41" font-family="Consolas, monospace" font-size="16" font-weight="bold" text-anchor="middle">{a_txt}</text>
        <text x="{cx}" y="{cy + core_h/2 + 46}" fill="#64748B" font-family="Consolas, monospace" font-size="11" text-anchor="middle">{sub_txt}</text>
        <text x="15" y="{h - 12}" fill="#475569" font-family="Consolas, monospace" font-size="10">SYS.ID: BSEE-TR-NP // NAMEPLATE ANALYSIS: ACTIVE</text>
    </svg>
    </body>
    </html>
    """


# =============================================================================
# 5. MAIN LAYOUT RENDERING
# =============================================================================
st.markdown("""
<div class="main-header">
    <div class="main-title">/// BSEE TRANSFORMER LABORATORY</div>
    <div class="sys-status">SYSTEM: ONLINE | MODE: NAMEPLATE ANALYSIS | STATUS: NOMINAL</div>
</div>
""", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# TOP TIER: Visualization (Left) & Nameplate Input Panel (Right)
# -----------------------------------------------------------------------------
col_vis, col_inp = st.columns([6, 4], gap="medium")

with col_vis:
    with st.container(border=True):
        st.markdown('<div class="hud-title-bar"><span>[ TRANSFORMER VISUALIZATION ]</span></div>', unsafe_allow_html=True)
        components.html(get_transformer_html(st.session_state.current), height=395)

with col_inp:
    with st.container(border=True):
        st.markdown('<div class="hud-title-bar"><span>[ NAMEPLATE INPUT PANEL ]</span></div>', unsafe_allow_html=True)

        name_in = st.text_input("NAMEPLATE IDENTIFIER", value="10 kVA 2400/240")

        c1, c2, c3 = st.columns(3)
        with c1:
            kva_in = st.text_input("RATED POWER (kVA)", value="10")
        with c2:
            v1_in = st.text_input("PRIMARY V1 (V)", value="2400")
        with c3:
            v2_in = st.text_input("SECONDARY V2 (V)", value="240")

        c4, c5 = st.columns([1, 2])
        with c4:
            freq_in = st.text_input("FREQUENCY (Hz)", value="60")
        with c5:
            test_v_in = st.text_input("TEST VOLTAGE (V)", value=str(int(TEST_VOLTAGE_DEFAULT)))

        st.caption("[ SECONDARY IMPEDANCE - OPTIONAL ]")
        c6, c7 = st.columns([1, 2])
        with c6:
            r2_in = st.text_input("R2 (Ω)", value="")
        with c7:
            x2_in = st.text_input("X2 (Ω)", value="")

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            calc_clicked = st.button("[ CALCULATE & STORE ]", type="primary")
        with btn_col2:
            clear_clicked = st.button("[ CLEAR HISTORY ]", type="secondary")

# Handle Button Actions
if calc_clicked:
    try:
        name = name_in.strip() or "UNNAMED NAMEPLATE"
        kva = validate_positive(kva_in, "Rated Power (kVA)")
        v1 = validate_positive(v1_in, "Primary Voltage (V1)")
        v2 = validate_positive(v2_in, "Secondary Voltage (V2)")
        freq = validate_positive(freq_in, "Frequency")
        test_v = validate_positive(test_v_in, "Test Voltage")

        calc = calculate_nameplate(kva, v1, v2, freq, test_v)

        z_ref = None
        if r2_in.strip() or x2_in.strip():
            r2 = float(r2_in) if r2_in.strip() else 0.0
            x2 = float(x2_in) if x2_in.strip() else 0.0
            z2 = complex(r2, x2)
            z_ref = calculate_reflected_impedance(z2, calc["a"])

        record = {
            "name": name,
            "kva": kva,
            "v1": v1,
            "v2": v2,
            "freq": freq,
            "test_v": test_v,
            "a": calc["a"],
            "i1": calc["i1"],
            "i2": calc["i2"],
            "v2_test": calc["v2_test"],
            "vm_add": calc["vm_add"],
            "vm_sub": calc["vm_sub"],
            "z_ref": z_ref,
        }
        st.session_state.results.append(record)
        st.session_state.current = record
        st.rerun()

    except ValueError as exc:
        st.error(f"[ SYSTEM ERROR ] INVALID NAMEPLATE DATA: {exc}")
    except Exception:
        st.error("[ SYSTEM ERROR ] INVALID NAMEPLATE DATA: Numerical positive values are required.")

if clear_clicked:
    st.session_state.results = []
    st.session_state.current = None
    st.rerun()

# -----------------------------------------------------------------------------
# BOTTOM TIER: Analysis Status (Left) & Calculated Nameplate Results (Right)
# -----------------------------------------------------------------------------
col_stat, col_res = st.columns([4, 6], gap="medium")

with col_stat:
    with st.container(border=True):
        cur = st.session_state.current
        last_val = cur["name"][:24] if cur else "NONE"
        ratio_val = f"{cur['a']:.2f}" if cur else "--"
        i1_val = f"{cur['i1']:.3f} A" if cur else "--"
        i2_val = f"{cur['i2']:.3f} A" if cur else "--"
        v2t_val = f"{cur['v2_test']:.2f} V" if cur else "--"
        add_val = f"{cur['vm_add']:.2f} V" if cur else "--"
        sub_val = f"{cur['vm_sub']:.2f} V" if cur else "--"

        if cur and cur["z_ref"] is not None:
            zr = cur["z_ref"]
            zref_val = f"{zr.real:.2f}+{zr.imag:.2f}j Ω" if zr.imag >= 0 else f"{zr.real:.2f}{zr.imag:.2f}j Ω"
        elif cur:
            zref_val = "N/A"
        else:
            zref_val = "--"

        count_val = str(len(st.session_state.results))

        st.markdown(f"""
        <div class="hud-title-bar">
            <span>[ ANALYSIS STATUS ]</span>
            <span class="live-dot">● READY</span>
        </div>
        <div class="status-row"><span class="status-label">LAST CALCULATED</span><span class="status-val">{last_val}</span></div>
        <div class="status-row"><span class="status-label">TURNS RATIO (a)</span><span class="status-val">{ratio_val}</span></div>
        <div class="status-row"><span class="status-label">RATED PRIMARY CURRENT</span><span class="status-val">{i1_val}</span></div>
        <div class="status-row"><span class="status-label">RATED SECONDARY CURRENT</span><span class="status-val">{i2_val}</span></div>
        <div class="status-row"><span class="status-label">TEST SECONDARY VOLTAGE</span><span class="status-val">{v2t_val}</span></div>
        <div class="status-row"><span class="status-label">ADDITIVE POLARITY Vm</span><span class="status-val">{add_val}</span></div>
        <div class="status-row"><span class="status-label">SUBTRACTIVE POLARITY Vm</span><span class="status-val">{sub_val}</span></div>
        <div class="status-row"><span class="status-label">REFLECTED IMPEDANCE (Z1)</span><span class="status-val">{zref_val}</span></div>
        <div class="status-row" style="border-bottom:none;"><span class="status-label">STORED NAMEPLATES</span><span class="status-val">{count_val}</span></div>
        """, unsafe_allow_html=True)

with col_res:
    with st.container(border=True):
        st.markdown('<div class="hud-title-bar"><span>[ CALCULATED NAMEPLATE RESULTS ]</span></div>', unsafe_allow_html=True)

        if st.session_state.results:
            table_data = [
                {
                    "Nameplate": r["name"],
                    "Turns Ratio (a)": f"{r['a']:.2f}",
                    "Rated I1 (A)": f"{r['i1']:.3f}",
                    "Rated I2 (A)": f"{r['i2']:.3f}",
                    "Additive Vm (V)": f"{r['vm_add']:.2f}",
                    "Subtractive Vm (V)": f"{r['vm_sub']:.2f}",
                }
                for r in st.session_state.results
            ]
            df = pd.DataFrame(table_data)
            st.dataframe(df, use_container_width=True, hide_index=True, height=270)
        else:
            st.markdown(
                '<div style="text-align:center; color:#475569; padding: 112px 0; font-size:0.9rem;">AWAITING NAMEPLATE ANALYSIS...</div>',
                unsafe_allow_html=True
            )
