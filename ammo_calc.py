import streamlit as st
import math

# --- 0. PAGE CONFIG & CUSTOM "RED LEG" CSS ---
st.set_page_config(page_title="FA Multi-Echelon Sync", layout="wide", page_icon="💥")

st.markdown("""
<style>
    /* Dark Tactical Backgrounds */
    [data-testid="stAppViewContainer"] {
        background-color: #1a1e1c; 
    }
    [data-testid="stSidebar"] {
        background-color: #111312;
        border-right: 4px solid #b31942; /* The Red Leg Stripe */
    }
    
    /* Typography & Colors */
    h1 {
        color: #fbd872 !important; /* Artillery Brass */
        border-bottom: 2px solid #b31942;
        padding-bottom: 10px;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    h2, h3 {
        color: #e6e6e6 !important;
    }
    
    /* Bolder standard text and labels */
    p, label, div[data-testid="stWidgetLabel"] p {
        font-weight: 600 !important;
        color: #d3d7d4 !important;
        letter-spacing: 0.3px;
    }
    
    /* Darker fillable blocks (Input Fields & Dropdowns) */
    [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] {
        background-color: #2a2f2c !important;
        border-color: #4a534d !important;
    }
    
    /* ---> FIXED: Selectbox Selected Value Text Force Override <--- */
    [data-testid="stSelectbox"] div[data-baseweb="select"] div, 
    [data-testid="stSelectbox"] div[data-baseweb="select"] span {
        color: #fbd872 !important; /* Forces the active selection to Brass */
        font-weight: 700 !important;
    }
    
    input {
        color: #fbd872 !important; 
        font-weight: 700 !important;
    }
    
    /* Dropdown Menu List Items */
    ul[role="listbox"] {
        background-color: #2a2f2c !important;
    }
    ul[role="listbox"] li {
        color: #fbd872 !important; 
        font-weight: 600 !important;
    }

    /* Metric HUD Styling */
    [data-testid="stMetricValue"] {
        color: #fbd872 !important; 
    }
    [data-testid="stMetricLabel"] {
        color: #b31942 !important; 
        font-weight: bold;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    [data-testid="metric-container"] {
        background-color: #242926;
        border-left: 4px solid #b31942;
        padding: 15px;
        border-radius: 4px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.3);
    }
    
    /* Tab Styling */
    .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
        font-size: 1.1rem;
        font-weight: bold;
        color: #d3d7d4 !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    /* Progress Bar Override */
    .stProgress > div > div > div > div {
        background-color: #b31942 !important;
    }
</style>
""", unsafe_allow_html=True)

# --- 1. TECHNICAL DATA ---
MUNITION_SPECS = {
    "155mm": {
        "D529 M795 (HE)": 108.1, "DA12 M1122 (HE TRNG)": 108.1,
        "D579 M549A1 (RAP)": 102.5, "DA54 M1113 (RAP ER)": 105.0,
        "D563 M483A1 (DPICM)": 110.0, "D864 M864 (BBDPICM)": 112.5, 
        "D550 M110 (WP)": 104.2, "D528 M825 (SMK)": 104.2, 
        "DA45 M982 (EXCAL)": 156.0, "D503 M718 (RAAM-L)": 110.8, 
        "D509 M741 (RAAM-S)": 110.8, "D505 M485 (ILLUM)": 98.3, 
        "DA49 M1066 (IR ILLUM)": 96.0, "DA51 M1123 (IR ER)": 101.0, "DA52 M1124 (VIS ER)": 101.0
    },
    "Rockets": {
        "M26 DPICM": 5111.0, "M26A2 ER": 5111.0, "M28 Practice": 5015.0, "M30 GMLRS": 5111.0, 
        "M30A1 GMLRS": 5111.0, "M31 GMLRS": 5111.0, "M31A1 GMLRS": 5111.0, 
        "M39 ATACMS (Blk I)": 4800.0, "M39A1 ATACMS": 4800.0, 
        "M40 ATACMS (Blk IA)": 4800.0, "M41 ATACMS (Unitary)": 4800.0,
        "M57 ATACMS (Unitary)": 4800.0, "PrSM": 5300.0
    }
}

VEH_SPECS = {
    "M1075A1 PLS": {"lbs": 32250, "flatracks": 1},
    "M1076 Trailer": {"lbs": 32250, "flatracks": 1},
    "M1120 HEMTT LHS": {"lbs": 22000, "flatracks": 1},
    "M992A3 CAT": {"lbs": 12000, "rounds": 95}
}

# --- 2. INTERFACE & SIDEBAR ---
st.title("💥 King of Battle: Logistics & Strike Matrix")

with st.sidebar:
    st.header("1. Echelon & Unit Config")
    echelon = st.selectbox("Select Echelon:", ["Battalion", "Battery", "Platoon"])
    unit_choice = st.selectbox("Unit Type:", ["M109A7", "M777A2", "HIMARS", "MLRS"])
    is_cannon = "M109" in unit_choice or "M777" in unit_choice
    
    if echelon == "Battalion":
        t_def, c_def, tr_def, tl_def = (18, 18, 24, 24) if is_cannon else (27, 0, 27, 27)
    elif echelon == "Battery":
        t_def = 6 if is_cannon else 9
        c_def = 6 if "M109" in unit_choice else 0
        tr_def, tl_def = (6, 6) if is_cannon else (9, 9)
    else: 
        t_def = 3
        c_def = 3 if "M109" in unit_choice else 0
        tr_def, tl_def = (3, 3)

    p_name = "M1075A1 PLS" if is_cannon or "MLRS" in unit_choice else "M1120 HEMTT LHS"
    t_name = "M1076 Trailer"

    tubes = st.number_input("Operational Tubes/Launchers:", value=t_def, key=f"tube_{echelon}_{unit_choice}")
    truck_qty = st.number_input(f"{p_name} Trucks:", value=tr_def, key=f"truck_{echelon}_{unit_choice}")
    trail_qty = st.number_input(f"{t_name}s:", value=tl_def, key=f"trail_{echelon}_{unit_choice}")
    cat_qty = st.number_input("M992A3 CATs (FAASVs):", value=c_def, key=f"cat_{echelon}_{unit_choice}") if "M109" in unit_choice else 0
    
    ccl_mode = False
    if is_cannon:
        st.divider()
        st.header("2. Load Configuration")
        ccl_mode = st.toggle("Enable Combat Configured Loads (CCL)", value=False, key=f"ccl_{echelon}_{unit_choice}")
        if ccl_mode:
            st.caption("Active: 144 Rounds per Flatrack")
        else:
            st.caption("Active: 160 Rounds per Flatrack (Loose)")

    st.divider()
    st.header("3. Planning Mode" if is_cannon else "2. Planning Mode")
    planning_mode = st.radio("Select Mode:", ["Manual (Detailed RSR)", "Daily Load % (Excel Mode)"], key="mode_sel")
    load_percent = 0
    if planning_mode == "Daily Load % (Excel Mode)": 
        load_percent = st.slider("Daily Load % Fired:", 0, 100, 25)

    st.divider()
    st.header("4. CSR Management" if is_cannon else "3. CSR Management")
    csr_mode = st.radio("CSR Mode:", ["General Limit", "By Round Type"], key="csr_sel")
    csr_dict, general_csr = {}, 1000
    if csr_mode == "General Limit":
        general_csr = st.number_input(f"General CSR ({echelon}):", value=60)
    else:
        active_list = list(MUNITION_SPECS["155mm"].keys()) if is_cannon else list(MUNITION_SPECS["Rockets"].keys())
        for ammo in active_list:
            csr_dict[ammo] = st.number_input(f"{ammo} CSR:", value=100)

    st.divider()
    st.header("5. Sustainment Variables" if is_cannon else "4. Sustainment Variables")
    dist_to_athp = st.slider("Distance to Supply Point (km):", 5, 150, 25, key="dist_in")
    avg_speed = st.slider("Avg Speed (km/h):", 10, 60, 30, key="speed_in")
    load_time = st.number_input("Draw/Loading Time (Hrs):", value=2.0, key="load_in")

# --- 3. LOGIC ENGINE ---
haul_lbs = (truck_qty * VEH_SPECS[p_name]["lbs"]) + (trail_qty * VEH_SPECS[t_name]["lbs"]) + (cat_qty * 12000)
haul_stons = haul_lbs / 2000
total_flatracks = truck_qty + trail_qty

if is_cannon:
    rounds_per_flatrack = 144 if ccl_mode else 160
    truck_trail_rounds = total_flatracks * rounds_per_flatrack
    cat_rounds = cat_qty * 95
    total_rounds_cap = truck_trail_rounds + cat_rounds
    capacity_val = total_rounds_cap / 8
    capacity_label = "Total Lift (Pallet Equivalents)"
else:
    pods_per_flatrack = 4
    flatrack_pods = total_flatracks * pods_per_flatrack
    pods_per_launcher = 2 if "MLRS" in unit_choice else 1
    launcher_pods = tubes * pods_per_launcher
    total_rounds_cap = flatrack_pods + launcher_pods
    capacity_val = total_rounds_cap
    capacity_label = "Total Capacity (Pods)"

req_weight, total_items, current_total_rsr = 0, 0, 0
rsr_inputs = {}

if planning_mode == "Manual (Detailed RSR)":
    if is_cannon:
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("HE & RAP")
            for ammo in list(MUNITION_SPECS["155mm"].keys())[:4]: rsr_inputs[ammo] = st.number_input(ammo, value=10)
        with c2:
            st.subheader("Specialty")
            for ammo in list(MUNITION_SPECS["155mm"].keys())[4:11]: rsr_inputs[ammo] = st.number_input(ammo, value=2)
        with c3:
            st.subheader("Support Items")
            for ammo in list(MUNITION_SPECS["155mm"].keys())[11:]: rsr_inputs[ammo] = st.number_input(ammo, value=2)
            auto = st.checkbox("Auto-Sync Support", value=True)
            sum_rds = sum(rsr_inputs.values())
            m231 = st.number_input("M231 L Charges:", value=int(sum_rds*0.5) if auto else 0)
            m232 = st.number_input("M232 H Charges:", value=int(sum_rds*2.5) if auto else 0)
            pgk = st.number_input("NA10 M1156 (PGK):", value=int(rsr_inputs["D529 M795 (HE)"]*0.3) if auto else 0)
            mofa = st.number_input("D564 M782 (MOFA):", value=int(sum_rds*0.1) if auto else 0)
            et_fuze = st.number_input("M762/M767 (ET):", value=int(sum_rds*0.2) if auto else 0)
            
            proj_weight = sum([qty * MUNITION_SPECS["155mm"][name] for name, qty in rsr_inputs.items()])
            req_weight = proj_weight + (m231*43.2) + (m232*61.2) + (pgk*9.7) + (mofa*1.2) + (et_fuze*1.1)
            total_items = math.ceil(sum_rds / 8)
            current_total_rsr = sum_rds / (tubes if tubes > 0 else 1)
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            for ammo in list(MUNITION_SPECS["Rockets"].keys())[:7]: rsr_inputs[ammo] = st.number_input(ammo, value=2)
        with c2:
            for ammo in list(MUNITION_SPECS["Rockets"].keys())[7:12]: rsr_inputs[ammo] = st.number_input(ammo, value=0)
        with c3:
            rsr_inputs["PrSM"] = st.number_input("PrSM Pods:", value=1)
        sum_pods = sum(rsr_inputs.values())
        req_weight, total_items = sum_pods * 5111, sum_pods
        current_total_rsr = sum_pods / (tubes if tubes > 0 else 1)
else:
    req_weight = haul_lbs * (load_percent / 100)
    avg_unit_wt = 108 if is_cannon else 5111
    total_items = math.ceil(req_weight / avg_unit_wt)
    current_total_rsr = total_items / (tubes if tubes > 0 else 1)

# --- 4. TABS & DASHBOARD ---
st.divider()
tab1, tab2 = st.tabs(["📊 Logistics & CSR Sync", "🎯 Estimated Fire Mission Capability"])

with tab1:
    st.subheader(f"{echelon} Organic Haul Capacity (Modernized)")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Weight (Lbs)", f"{haul_lbs:,.0f}")
    m2.metric("Total Weight (STONS)", f"{haul_stons:,.1f}")
    m3.metric("Total Round Capacity", f"{total_rounds_cap:,}")
    m4.metric(f"{capacity_label}", f"{capacity_val:.1f}")

    st.divider()
    st.subheader(f"{echelon} Mission Requirements (RSR)")
    total_turnaround = ((dist_to_athp * 2) / (avg_speed if avg_speed > 0 else 1)) + load_time
    spatial_util_pct = (sum(rsr_inputs.values()) / total_rounds_cap * 100) if (total_rounds_cap > 0 and planning_mode == "Manual (Detailed RSR)" and is_cannon) else (req_weight / haul_lbs * 100 if haul_lbs > 0 else 0)
    if not is_cannon and planning_mode == "Manual (Detailed RSR)":
        spatial_util_pct = (sum_pods / total_rounds_cap * 100) if total_rounds_cap > 0 else 0

    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Required Weight", f"{req_weight:,.0f} lbs")
    d2.metric(f"Requested {'Pallets' if is_cannon else 'Pods'}", f"{total_items:,}")
    d3.metric("Turnaround Time", f"{total_turnaround:.1f} Hours")
    d4.metric("Capacity Utilization", f"{spatial_util_pct:.1f}%")

    with st.expander(f"🔍 {echelon} Load Configuration Breakdown"):
        st.write("**Spatial Capacity Breakdown (Motorpool Parameters):**")
        if is_cannon:
            st.write(f"- Total Flatracks: {total_flatracks} ({rounds_per_flatrack} rds/flatrack) = {truck_trail_rounds:,} Rounds")
            if cat_qty > 0:
                st.write(f"- M992A3 CATs: {cat_qty} (95 rds/CAT) = {cat_rounds:,} Rounds")
            st.write(f"- Load Configuration: **{'CCL (Combat Configured Load)' if ccl_mode else 'Loose Projectiles'}**")
        else:
            st.write(f"- Loaded on Launchers: {tubes} systems x {pods_per_launcher} pods = {launcher_pods:,} Pods")
            st.write(f"- Transport Lift: {total_flatracks} flatracks x 4 pods = {flatrack_pods:,} Pods")
            st.write(f"- **Total System Pods: {total_rounds_cap:,}**")

    st.progress(min(spatial_util_pct/100, 1.0), text=f"Total Haul Utilization: {spatial_util_pct:.1f}%")

    if current_total_rsr > general_csr and csr_mode == "General Limit":
        st.error(f"⚠️ CSR VIOLATION: {echelon} RSR ({current_total_rsr:.1f}) exceeds General CSR ({general_csr})")
    elif planning_mode == "Manual (Detailed RSR)":
        for ammo, qty in rsr_inputs.items():
            limit = csr_dict.get(ammo, 1000)
            if (qty / (tubes if tubes > 0 else 1)) > limit:
                st.error(f"⚠️ CSR VIOLATION: {ammo} exceeds authorized limit.")
    else:
        st.success(f"✅ {echelon} RSR ({current_total_rsr:.1f}) is within authorized limits.")

with tab2:
    st.subheader(f"🎯 {echelon} Fire Mission Sustainability")
    st.markdown("Calculate how many specific fire missions the current echelon can support before running Winchester, based on available lift and operational tubes.")
    
    f1, f2 = st.columns(2)
    
    if is_cannon:
        with f1:
            st.info(f"**Operational Guns Available:** {tubes}")
            st.info(f"**Total Ammunition Capacity:** {total_rounds_cap:,} Rounds")
        with f2:
            volleys = st.number_input("Rounds per Target per Gun (Volley Size):", min_value=1, value=6)
            rds_per_mission = volleys * (tubes if tubes > 0 else 1)
            st.write(f"**Total Rounds Expended per Mission:** {rds_per_mission}")
        total_avail = total_rounds_cap
    else:
        with f1:
            st.info(f"**Operational Launchers Available:** {tubes}")
            st.info(f"**Total Ammunition Capacity:** {total_rounds_cap:,} Pods")
        with f2:
            fire_mode = st.radio("Munition Expenditure Rate:", ["Full Pods (ATACMS / Massed Fires)", "Individual Rockets (GMLRS 6-Packs)"])
            if fire_mode == "Individual Rockets (GMLRS 6-Packs)":
                volleys = st.number_input("Rockets per Target per Launcher:", min_value=1, value=1)
                rds_per_mission = volleys * (tubes if tubes > 0 else 1)
                st.write(f"**Total Rockets Expended per Mission:** {rds_per_mission}")
                total_avail = total_rounds_cap * 6
                st.caption(f"*(Converted {total_rounds_cap} Pods to {total_avail:,} individual rockets)*")
            else:
                volleys = st.number_input("Pods per Target per Launcher:", min_value=1, value=1)
                rds_per_mission = volleys * (tubes if tubes > 0 else 1)
                st.write(f"**Total Pods Expended per Mission:** {rds_per_mission}")
                total_avail = total_rounds_cap

    st.divider()
    
    if rds_per_mission > 0:
        max_missions = math.floor(total_avail / rds_per_mission)
        st.metric(f"Maximum '{echelon} {volleys}' Missions Possible", max_missions)
        
        if max_missions == 0:
            st.error("🚨 WINCHESTER: Insufficient ammunition capacity to execute a single mission of this size.")
        elif max_missions <= 3:
            st.warning(f"⚠️ CRITICAL SUPPLY: The formation can only sustain {max_missions} missions before Winchester.")
        else:
            st.success(f"✅ COMBAT EFFECTIVE: The formation can sustain {max_missions} missions before requiring resupply.")