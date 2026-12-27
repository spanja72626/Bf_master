# engine.py — Part 1 of 4 (Core Config, Android Storage, Burden & Flux Solver)
"""
Blast Furnace RML#6 - Unified Master Engineering Suite v3.0 (Android APK Engine)
Pure Python + NumPy + Matplotlib (Agg) backend with zero Tkinter dependencies.
"""
import copy
import datetime
import io
import json
import math
import os
import re
import zlib

import numpy as np
import matplotlib
matplotlib.use("Agg")  # Mandatory headless backend for Android APK
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import TwoSlopeNorm
import matplotlib.gridspec as gridspec

# ==============================================================================
# PART 1: CORE CONFIGURATION, THEME, UNIFIED SCHEMA & ANDROID STORAGE HELPERS
# ==============================================================================
APP_VERSION = "3.0"
G = 9.81  # Gravity (m/s^2)
DEFAULT_CONFIG_FILENAME = "bf_rml6_unified_defaults.json"

# Runtime app-private writable directory set by Kivy main.py on startup
_ANDROID_DATA_DIR = None

MULTI_CATS = ("Sinter", "Iron Ore", "Pellet", "Met Coke")
OTHER_IDS = ("limestone", "dolomite", "quartzite", "nut_coke", "pci_1", "mn_ore", "dri_1")

BUNKER_ORDERS = [
    "Custom Layers",
    "Blended",
    "Sinter-Ore-Pel",
    "Pel-Sinter-Ore",
    "Ore-Sinter-Pel",
]

CHART_NAMES = [
    "1. BLT Trajectories",
    "2. Drop & SL Drift",
    "3. Hopper & Ring Mass",
    "4. Burden Heap",
    "5. Pellet & Mix %",
    "6. Radial O/C",
    "7. Radial Gas Flow",
    "8. Polar O/C Map",
    "9. Rist Diagram",
    "10. ABP Thermal Profile",
    "11. Slag Window & Flux",
    "12. Fuel & Carbon Split",
]

CHART_SHORT = [
    "Traj", "DropR", "Mass", "Heap",
    "Mix%", "O/C", "Gas", "Polar",
    "Rist", "ABP", "Slag", "Carb",
]

PLOT_COLORS = {
    "coke": "#36454F",
    "ferrous": "#C2410C",
    "sinter": "#D95F02",
    "pellet": "#1D4ED8",
    "iron_ore": "#991B1B",
    "blended": "#94A3B8",
}

# Standard physical particle properties for BLT discrete-layer mechanics
MATERIAL_SPECS = {
    "coke": {
        "name": "Coke",
        "particle_diameter": 0.045,
        "particle_density": 1050.0,
        "bulk_density": 500.0,
        "chute_friction": 0.45,
        "angle_of_repose": 36.0,
        "impact_retention": 0.60,
        "drag_cd": 0.72,
        "wall_restitution": 0.20,
        "voidage": 0.48,
    },
    "sinter": {
        "name": "Sinter",
        "particle_diameter": 0.020,
        "particle_density": 3300.0,
        "bulk_density": 1750.0,
        "chute_friction": 0.40,
        "angle_of_repose": 34.0,
        "impact_retention": 0.65,
        "drag_cd": 0.70,
        "wall_restitution": 0.18,
        "voidage": 0.38,
    },
    "pellet": {
        "name": "Pellet",
        "particle_diameter": 0.012,
        "particle_density": 3700.0,
        "bulk_density": 2100.0,
        "chute_friction": 0.27,
        "angle_of_repose": 25.0,
        "impact_retention": 0.76,
        "drag_cd": 0.48,
        "wall_restitution": 0.30,
        "voidage": 0.34,
    },
    "iron_ore": {
        "name": "Iron Ore",
        "particle_diameter": 0.018,
        "particle_density": 4200.0,
        "bulk_density": 2200.0,
        "chute_friction": 0.36,
        "angle_of_repose": 32.0,
        "impact_retention": 0.68,
        "drag_cd": 0.65,
        "wall_restitution": 0.22,
        "voidage": 0.36,
    },
}

# Shared Color Palette (High-contrast daylight/control-room friendly)
C_NAVY    = "#162B49"
C_SLATE   = "#2B5468"
C_DARK    = "#1E293B"
C_BG      = "#EDF2F7"
C_CARD    = "#FFFFFF"
C_ZEBRA   = "#F7FAFC"
C_INPUT   = "#FFF9E0"
C_INP_FG  = "#0B3D91"
C_TEXT    = "#1A202C"
C_MUTED   = "#52606D"
C_GREEN   = "#1E7E34"
C_BLUE    = "#1565C0"
C_PURPLE  = "#6D28D9"
C_AMBER   = "#B45309"
C_RED     = "#C5221F"
C_ACCENT  = "#DAE8F6"
C_OK_BG   = "#E6F4EA"
C_OK_FG   = "#137333"
C_WARN_BG = "#FEF7E0"
C_WARN_FG = "#B06000"
C_ERR_BG  = "#FCE8E6"
C_ERR_FG  = "#C5221F"

# ==============================================================================
# UNIFIED SINGLE-SOURCE-OF-TRUTH FACTORY DEFAULTS (RML#6 581 m3 BF)
# ==============================================================================
DEFAULT_DATA = {
    "version": 3,
    "meta": {
        "plant_name": "RASHMI GROUP - BLAST FURNACE RML#6",
        "charge_no": "A/22",
        "total_metallic_kg": 26000.0,
        "charge_rate_hr": 7.0,
        "pci_rate_kg_thm": 155.0,
        "coke_mode": "By kg",
        "total_met_coke_kg": 5950.0,
    },
    "hm_targets": {
        "si_pct": 0.60,
        "s_pct": 0.034,
        "c_pct": 4.50,
        "temp_c": 1490.0,
    },
    "metallic_mix": {
        "Sinter": 74.0,
        "Iron Ore": 8.0,
        "Pellet": 18.0,
        "Manganese": 0.0,
        "DRI": 0.0,
    },
    "flux_advisor": {
        "target_b2": 1.15,
        "target_mgo": 8.05,
    },
    "blast": {
        "cold_blast_nm3hr": 130000.0,
        "steam_tph": 2.0,
        "atm_hum_gnm3": 17.2,
        "hbt_c": 1050.0,
        "o2_flow_nm3hr": 4500.0,
        "hbp_bar": 2.60,
        "tgp_bar": 1.20,
        "top_temp_c": 160.0,
        "bfg_ratio": 1.35,
        "tg_co": 24.0,
        "tg_co2": 22.5,
        "tg_h2": 4.0,
    },
    "abp": {
        "p1": "150", "p2": "160", "c1": "480",
        "m1": "240", "m2": "250", "m3": "245", "m4": "255",
        "m5": "", "m6": "", "m7": "", "m8": "",
        "m9": "", "m10": "", "m11": "", "m12": "",
    },
    "assays": {
        "coke_vm": 0.80,
        "coke_h2": 0.25,
        "coal_h2": 4.50,
        "sinter_feo_pct": 9.00,
        "burden_fe3o4": 15.0,
        "burden_fe2o3": 70.0,
        "burden_feo": 0.0,
    },
    "blt": {
        "chute_len": 2.0,
        "chute_min": 5.0,
        "chute_max": 40.0,
        "chute_rpm": 8.0,
        "pivot_zero": 2.3,
        "op_stockline": 1.2,
        "hold_delay_min": 8.0,
        "coke_chart": "38:2, 36:2, 34:1, 32:1, 28:1, 25:2, 12:2",
        "fer_chart": "36:1, 34:2, 32:2, 28:2, 26:1",
        "bunker_order": "Custom Layers",
        "hopper_layers": "S:4854, P:2210, O:1280, S:5006, P:2210, S:4746, O:800, S:4894",
        "sync_with_burden": True,
    },
    "params": {
        "working_vol_m3": 581.0,
        "working_ht_m": 17.50,
        "throat_dia_m": 5.20,
        "belly_dia_m": 7.60,
        "num_tuyeres": 18.0,
        "tuyere_dia_mm": 120.0,
        "semi_ch_batch": 2.0,
        "pi_val": 3.141593,
        "fe_yield_pct": 98.48,
        "mn_rec_pct": 78.00,
        "p_rec_pct": 92.50,
        "s_gas_loss_pct": 5.00,
        "minor_slag_pct": 0.00,
        "cas_adj": True,
        "belly_dens_mode": "Density 1",
        "b2_min": 1.08,
        "b2_max": 1.20,
        "al2o3_max": 20.00,
        "mgo_min": 6.50,
        "mgo_max": 9.50,
        "s_slag_max": 0.90,
        "alk_max": 5.50,
        "raft_min_c": 1950.0,
        "raft_max_c": 2250.0,
        "air_o2_pct": 21.0,
        "molar_vol": 22.4,
        "p_atm_kgcm2": 1.0332,
        "t0_k": 273.15,
        "bar_to_gcm2": 1019.72,
        "atm_gcm2": 1033.0,
        "bar_to_tm2": 10.197,
        "raft_base_c": 1470.0,
        "raft_k_hbt": 0.85,
        "raft_k_hum": 5.5,
        "raft_k_coal": 2.3,
        "raft_k_o2": 50.0,
        "perm_exp": 1.7,
        "mc_div1": 6.1,
        "mc_div2": 10.0,
        "mc_mult": 8.99,
        "nf_base_sn": 60.0,
        "nf_k_sn": 2.0,
        "nf_base_hbt": 1025.0,
        "nf_k_hbt": 0.14,
        "nf_base_ash": 18.5,
        "nf_k_ash": 10.0,
        "hm_diss_c": 43.0,
        "rho_coke": 0.60,
        "rho_ore": 2.10,
        "cp_coke": 0.31,
        "cp_ore": 0.20,
        "cp_gas": 0.36,
        "cp_h2": 0.31,
        "cp_co": 0.325,
        "cp_co2": 0.493,
        "cp_n2": 0.321,
        "csat_base": 1.31,
        "csat_k_t": 2.57,
        "csat_k_si": 0.31,
        "csat_k_p": 0.33,
        "csat_k_s": 0.40,
        "csat_k_mn": 0.028,
        "dci_base_liq": 1430.0,
        "dci_k_b2": 190.0,
        "dci_base_b2": 1.23,
        "ore_ofe_ratio": 1.5,
        "aw_si": 28.0855,
        "aw_o": 15.9994,
        "aw_mn": 54.9380,
        "aw_s": 32.0650,
        "aw_c": 12.011,
        "aw_fe": 55.845,
        "aw_p": 30.974,
        "mw_h2o": 18.015,
        "mw_h2": 2.016,
        "mw_feo": 71.844,
        "mw_fe2o3": 159.69,
        "mw_fe3o4": 231.53,
    },
    "materials": [
        {"id": "sinter_1", "name": "Sinter-1 (SP-1)", "cat": "Sinter", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 0.05, "ash": 0.00, "fc": 0.00, "fe": 53.50, "cao": 11.10, "mgo": 2.21, "sio2": 5.40, "al2o3": 3.29, "mn": 0.15, "p": 0.18, "s": 0.01, "alk": 0.24, "d1": 1.85, "d2": 1.82, "in_burden": 1},
        {"id": "sinter_2", "name": "Sinter-2 (SP-2)", "cat": "Sinter", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 0.10, "ash": 0.00, "fc": 0.00, "fe": 54.00, "cao": 10.80, "mgo": 2.10, "sio2": 5.20, "al2o3": 3.15, "mn": 0.14, "p": 0.17, "s": 0.01, "alk": 0.22, "d1": 1.85, "d2": 1.82, "in_burden": 1},
        {"id": "sinter_3", "name": "Sinter-3 (Ext)",  "cat": "Sinter", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 0.15, "ash": 0.00, "fc": 0.00, "fe": 52.80, "cao": 11.40, "mgo": 2.30, "sio2": 5.60, "al2o3": 3.40, "mn": 0.15, "p": 0.18, "s": 0.01, "alk": 0.25, "d1": 1.85, "d2": 1.82, "in_burden": 1},
        {"id": "ore_1", "name": "Iron Ore-1 (Main)", "cat": "Iron Ore", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 5.30, "ash": 0.00, "fc": 0.00, "fe": 63.06, "cao": 0.00, "mgo": 0.00, "sio2": 2.44, "al2o3": 2.88, "mn": 0.15, "p": 0.17, "s": 0.01, "alk": 0.17, "d1": 2.20, "d2": 2.20, "in_burden": 1},
        {"id": "ore_2", "name": "Iron Ore-2 (Alt)",  "cat": "Iron Ore", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 4.50, "ash": 0.00, "fc": 0.00, "fe": 62.50, "cao": 0.00, "mgo": 0.00, "sio2": 2.80, "al2o3": 3.10, "mn": 0.12, "p": 0.15, "s": 0.01, "alk": 0.16, "d1": 2.20, "d2": 2.20, "in_burden": 1},
        {"id": "ore_3", "name": "Iron Ore-3 (High)", "cat": "Iron Ore", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 4.00, "ash": 0.00, "fc": 0.00, "fe": 64.00, "cao": 0.00, "mgo": 0.00, "sio2": 2.10, "al2o3": 2.40, "mn": 0.10, "p": 0.12, "s": 0.01, "alk": 0.15, "d1": 2.25, "d2": 2.25, "in_burden": 1},
        {"id": "pellet_1", "name": "Pellet-1 (Main)", "cat": "Pellet", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 0.84, "ash": 0.00, "fc": 0.00, "fe": 62.94, "cao": 1.18, "mgo": 0.22, "sio2": 4.39, "al2o3": 3.69, "mn": 0.12, "p": 0.07, "s": 0.01, "alk": 0.18, "d1": 2.00, "d2": 2.15, "in_burden": 1},
        {"id": "pellet_2", "name": "Pellet-2 (Alt)",  "cat": "Pellet", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 1.00, "ash": 0.00, "fc": 0.00, "fe": 63.50, "cao": 0.80, "mgo": 0.20, "sio2": 4.00, "al2o3": 3.20, "mn": 0.10, "p": 0.06, "s": 0.01, "alk": 0.16, "d1": 2.00, "d2": 2.15, "in_burden": 1},
        {"id": "pellet_3", "name": "Pellet-3 (Flux)", "cat": "Pellet", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 1.00, "ash": 0.00, "fc": 0.00, "fe": 62.00, "cao": 2.50, "mgo": 0.50, "sio2": 4.20, "al2o3": 3.10, "mn": 0.10, "p": 0.06, "s": 0.01, "alk": 0.17, "d1": 2.00, "d2": 2.15, "in_burden": 1},
        {"id": "coke_1", "name": "Coke-1 (RML)",    "cat": "Met Coke", "group": "Met Coke", "sub_pct": 69.75, "wet_kg": 4150.0, "moist": 3.00, "ash": 14.00, "fc": 84.95, "fe": 1.29, "cao": 0.45, "mgo": 0.22, "sio2": 7.06, "al2o3": 3.84, "mn": 0.00, "p": 0.05, "s": 0.57, "alk": 0.23, "d1": 0.60, "d2": 0.55, "in_burden": 1},
        {"id": "coke_2", "name": "Coke-2 (Haldia)", "cat": "Met Coke", "group": "Met Coke", "sub_pct": 30.25, "wet_kg": 1800.0, "moist": 4.00, "ash": 12.50, "fc": 87.00, "fe": 1.40, "cao": 0.45, "mgo": 0.22, "sio2": 6.02, "al2o3": 3.32, "mn": 0.00, "p": 0.07, "s": 0.62, "alk": 0.24, "d1": 0.60, "d2": 0.55, "in_burden": 1},
        {"id": "coke_3", "name": "Coke-3 (Extra)",  "cat": "Met Coke", "group": "Met Coke", "sub_pct": 0.00,  "wet_kg": 0.0,    "moist": 3.50, "ash": 13.00, "fc": 86.00, "fe": 1.35, "cao": 0.45, "mgo": 0.22, "sio2": 6.50, "al2o3": 3.50, "mn": 0.00, "p": 0.06, "s": 0.60, "alk": 0.23, "d1": 0.60, "d2": 0.55, "in_burden": 1},
        {"id": "mn_ore", "name": "Manganese Ore", "cat": "Manganese", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 3.00, "ash": 0.00, "fc": 0.00, "fe": 0.00,  "cao": 0.00,  "mgo": 0.00, "sio2": 10.96, "al2o3": 0.70, "mn": 28.98, "p": 0.00, "s": 0.03, "alk": 0.14, "d1": 2.00, "d2": 2.00, "in_burden": 1},
        {"id": "dri_1",  "name": "DRI",           "cat": "DRI",       "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 1.18, "ash": 0.00, "fc": 7.25, "fe": 49.83, "cao": 10.37, "mgo": 1.36, "sio2": 9.04,  "al2o3": 2.92, "mn": 0.00,  "p": 0.09, "s": 0.30, "alk": 0.81, "d1": 1.80, "d2": 1.80, "in_burden": 1},
        {"id": "limestone", "name": "Limestone", "cat": "Flux", "group": "Flux", "sub_pct": 100.0, "wet_kg": 0.0,   "moist": 2.33, "ash": 0.00, "fc": 0.00, "fe": 0.00, "cao": 52.50, "mgo": 1.60,  "sio2": 1.30,  "al2o3": 0.70, "mn": 0.00, "p": 0.03, "s": 0.01, "alk": 0.30, "d1": 1.70, "d2": 1.50, "in_burden": 1},
        {"id": "dolomite",  "name": "Dolomite",  "cat": "Flux", "group": "Flux", "sub_pct": 100.0, "wet_kg": 100.0, "moist": 2.00, "ash": 0.00, "fc": 0.00, "fe": 0.41, "cao": 31.57, "mgo": 20.17, "sio2": 0.90,  "al2o3": 0.56, "mn": 0.00, "p": 0.03, "s": 0.01, "alk": 0.34, "d1": 1.70, "d2": 1.60, "in_burden": 1},
        {"id": "quartzite", "name": "Quartzite", "cat": "Flux", "group": "Flux", "sub_pct": 100.0, "wet_kg": 350.0, "moist": 4.00, "ash": 0.00, "fc": 0.00, "fe": 0.44, "cao": 0.00,  "mgo": 0.00,  "sio2": 95.00, "al2o3": 0.67, "mn": 0.00, "p": 0.00, "s": 0.01, "alk": 0.09, "d1": 1.77, "d2": 1.60, "in_burden": 1},
        {"id": "nut_coke", "name": "Coke (Nut)", "cat": "Nut Coke", "group": "Nut Coke", "sub_pct": 100.0, "wet_kg": 250.0,  "moist": 6.30, "ash": 13.00, "fc": 84.00, "fe": 1.33, "cao": 0.45, "mgo": 0.25, "sio2": 6.38, "al2o3": 3.52, "mn": 0.00, "p": 0.06, "s": 0.60, "alk": 0.20, "d1": 0.60, "d2": 0.60, "in_burden": 1},
        {"id": "pci_1",    "name": "PCI",        "cat": "PCI",      "group": "PCI",      "sub_pct": 100.0, "wet_kg": 2371.4, "moist": 1.00, "ash": 10.39, "fc": 68.17, "fe": 0.07, "cao": 0.10, "mgo": 0.10, "sio2": 6.03, "al2o3": 3.12, "mn": 0.00, "p": 0.07, "s": 0.60, "alk": 0.24, "d1": 0.60, "d2": 0.70, "in_burden": 0},
    ],
}


# ==============================================================================
# SAFE MATH, STRING & ANDROID-READY UNIFIED STORAGE UTILITIES
# ==============================================================================
def set_android_data_dir(path):
    """Called by Kivy main.py on startup with App.user_data_dir for guaranteed writes."""
    global _ANDROID_DATA_DIR
    if path:
        try:
            os.makedirs(path, exist_ok=True)
            _ANDROID_DATA_DIR = path
        except Exception:
            pass


def safe_float(val, default=0.0):
    try:
        s = str(val).strip()
        if s in ("", "-", ".", "-.", "+", "None"):
            return default
        v = float(s)
        return v if math.isfinite(v) else default
    except (ValueError, TypeError):
        return default


def safe_opt_float(val):
    try:
        s = str(val).strip()
        if s in ("", "-", ".", "-.", "+", "None"):
            return None
        v = float(s)
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None


def safe_div(num, den):
    if num is None or den is None or abs(den) < 1e-12:
        return None
    res = num / den
    return res if math.isfinite(res) else None


def all_ok(*vals):
    return all(v is not None and math.isfinite(v) for v in vals)


def fmt_num(val, dec=2, fallback="--"):
    if val is None or not math.isfinite(val):
        return fallback
    return f"{val:.{dec}f}"


def ascii_clean(text):
    return str(text).encode("ascii", "replace").decode("ascii")


def sanitize_name(raw_name):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(raw_name).strip()).strip("._-")
    if cleaned.lower().endswith(".json"):
        cleaned = cleaned[:-5]
    if cleaned.lower() == DEFAULT_CONFIG_FILENAME[:-5].lower():
        return ""
    return cleaned


def _probe_writable_dir(d):
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write_ok")
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("1")
        os.remove(probe)
        return True
    except Exception:
        return False


def _get_android_external_dir():
    """Return Android app-external files dir when running inside a compiled APK."""
    try:
        from android.storage import primary_external_storage_path
        ext = primary_external_storage_path()
        if ext:
            return os.path.join(ext, "Download")
    except Exception:
        pass
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        ctx = PythonActivity.mActivity
        f_obj = ctx.getExternalFilesDir(None)
        if f_obj is not None:
            return f_obj.getAbsolutePath()
    except Exception:
        pass
    return None


def get_storage_dir(subfolder="BF_Master_Suite", prefer_external=True):
    """
    Resolve a guaranteed writable directory across Android APK (scoped storage),
    Pydroid 3, and desktop systems without crashing on permission denial.
    """
    candidates = []
    if prefer_external:
        ext_root = _get_android_external_dir()
        if ext_root:
            candidates.append(os.path.join(ext_root, subfolder))
        candidates.append(f"/storage/emulated/0/Download/{subfolder}")
        candidates.append(f"/sdcard/Download/{subfolder}")
    if _ANDROID_DATA_DIR:
        candidates.append(os.path.join(_ANDROID_DATA_DIR, subfolder))
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        if base:
            candidates.append(os.path.join(base, subfolder))
    except Exception:
        pass
    candidates.append(os.path.join(os.path.expanduser("~"), subfolder))

    for d in candidates:
        if _probe_writable_dir(d):
            return d
    return _ANDROID_DATA_DIR or os.getcwd()


def get_default_config_path():
    """
    Single canonical JSON storing ALL unified app defaults.
    On Android APK, uses persistent app data dir so Save/Auto-Load never fails.
    """
    if _ANDROID_DATA_DIR and _probe_writable_dir(_ANDROID_DATA_DIR):
        return os.path.join(_ANDROID_DATA_DIR, DEFAULT_CONFIG_FILENAME)
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir and _probe_writable_dir(script_dir):
            return os.path.join(script_dir, DEFAULT_CONFIG_FILENAME)
    except Exception:
        pass
    return os.path.join(
        get_storage_dir("BF_Master_Suite", prefer_external=False),
        DEFAULT_CONFIG_FILENAME,
    )


def get_presets_dir():
    return get_storage_dir("BF_Master_Suite/Presets", prefer_external=False)


def get_export_dir():
    return get_storage_dir("BF_Master_Suite/Exports", prefer_external=True)


def merge_with_defaults(saved):
    """Safely merge any saved JSON dict into a fresh copy of DEFAULT_DATA."""
    data = copy.deepcopy(DEFAULT_DATA)
    if not isinstance(saved, dict):
        return data
    dict_sections = (
        "meta", "hm_targets", "metallic_mix", "flux_advisor",
        "blast", "abp", "assays", "blt", "params",
    )
    for sec in dict_sections:
        if isinstance(saved.get(sec), dict):
            for k, v in saved[sec].items():
                if k in data[sec]:
                    data[sec][k] = v
    if isinstance(saved.get("materials"), list):
        by_id = {
            m["id"]: m for m in saved["materials"]
            if isinstance(m, dict) and "id" in m
        }
        for item in data["materials"]:
            if item["id"] in by_id:
                for mk, mv in by_id[item["id"]].items():
                    if mk in item:
                        item[mk] = mv
    if data["blt"].get("bunker_order") not in BUNKER_ORDERS:
        data["blt"]["bunker_order"] = "Custom Layers"
    return data


def load_unified_data(path=None):
    """Auto-load unified defaults JSON on startup; falls back cleanly to factory defaults."""
    cfg_path = path or get_default_config_path()
    if not os.path.exists(cfg_path):
        return copy.deepcopy(DEFAULT_DATA), False, cfg_path
    try:
        with open(cfg_path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        return merge_with_defaults(raw), True, cfg_path
    except Exception:
        return copy.deepcopy(DEFAULT_DATA), False, cfg_path


def save_unified_data(cfg, path=None):
    """Persist entire unified app state (Burden + RM 3x + BF52 + ABP + BLT + Params) in one file."""
    cfg_path = path or get_default_config_path()
    os.makedirs(os.path.dirname(cfg_path) or ".", exist_ok=True)
    tmp_path = cfg_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2)
    os.replace(tmp_path, cfg_path)
    return cfg_path


# ==============================================================================
# PART 2: LIVE BURDEN, 3-GRADE BLEND, PCI (kg/hr), SLAG & 2x2 FLUX SOLVER ENGINE
# ==============================================================================
def _solve_2x2(a11, a12, b1, a21, a22, b2):
    """Exact Cramer's rule solver for 2x2 linear flux system."""
    det = a11 * a22 - a12 * a21
    if abs(det) < 1e-12:
        return None, None
    x1 = (b1 * a22 - b2 * a12) / det
    x2 = (a11 * b2 - a21 * b1) / det
    if not (math.isfinite(x1) and math.isfinite(x2)):
        return None, None
    return x1, x2


def solve_flux_advisor(
    target_b2, target_mgo_pct, tot, per_mat, mats_by_id,
    sio2_red_kg, mno_slag_kg, cas_kg, minor_denom
):
    """
    Exact 2x2 simultaneous flux solver for Target Slag Basicity (B2) & MgO%.
    Tries Dolomite + Quartzite, then Limestone + Dolomite, with single-flux fallback.
    """
    if target_b2 <= 0.0 or minor_denom <= 0.0:
        return {"ls": 0.0, "dol": 0.0, "qtz": 0.0, "note": "Invalid B2 or minor-slag target"}

    ml = mats_by_id.get("limestone")
    md = mats_by_id.get("dolomite")
    mq = mats_by_id.get("quartzite")
    if not (ml and md and mq):
        return {"ls": 0.0, "dol": 0.0, "qtz": 0.0, "note": "Missing flux material assays"}

    def dry_coef(mat, key):
        return (1.0 - safe_float(mat.get("moist")) / 100.0) * (safe_float(mat.get(key)) / 100.0)

    f_ids = ("limestone", "dolomite", "quartzite")
    cao0 = tot["cao"] - sum(per_mat[i]["cao_kg"] for i in f_ids)
    mgo0 = tot["mgo"] - sum(per_mat[i]["mgo_kg"] for i in f_ids)
    sio2_0 = (tot["sio2"] - sum(per_mat[i]["sio2_kg"] for i in f_ids)) - sio2_red_kg
    al2o3_0 = tot["al2o3"] - sum(per_mat[i]["al2o3_kg"] for i in f_ids)
    slag0 = (cao0 + mgo0 + sio2_0 + al2o3_0 + mno_slag_kg + cas_kg) / minor_denom

    c_d, m_d, s_d, a_d = (dry_coef(md, k) for k in ("cao", "mgo", "sio2", "al2o3"))
    c_l, m_l, s_l, a_l = (dry_coef(ml, k) for k in ("cao", "mgo", "sio2", "al2o3"))
    c_q, m_q, s_q, a_q = (dry_coef(mq, k) for k in ("cao", "mgo", "sio2", "al2o3"))

    k_d = (c_d + m_d + s_d + a_d) / minor_denom
    k_l = (c_l + m_l + s_l + a_l) / minor_denom
    k_q = (c_q + m_q + s_q + a_q) / minor_denom
    mt = target_mgo_pct / 100.0

    wd, wq = _solve_2x2(
        c_d - target_b2 * s_d, c_q - target_b2 * s_q, target_b2 * sio2_0 - cao0,
        m_d - mt * k_d,        m_q - mt * k_q,        mt * slag0 - mgo0,
    )
    if wd is not None and wq is not None and wd >= -1e-4 and wq >= -1e-4:
        return {
            "ls": 0.0,
            "dol": max(0.0, wd),
            "qtz": max(0.0, wq),
            "note": "Exact B2 & MgO (Dolomite + Quartzite)",
        }

    wd, wl = _solve_2x2(
        c_d - target_b2 * s_d, c_l - target_b2 * s_l, target_b2 * sio2_0 - cao0,
        m_d - mt * k_d,        m_l - mt * k_l,        mt * slag0 - mgo0,
    )
    if wd is not None and wl is not None and wd >= -1e-4 and wl >= -1e-4:
        return {
            "ls": max(0.0, wl),
            "dol": max(0.0, wd),
            "qtz": 0.0,
            "note": "Exact B2 & MgO (Limestone + Dolomite)",
        }

    dl = c_l - target_b2 * s_l
    dq = c_q - target_b2 * s_q
    if abs(dl) > 1e-9 and (target_b2 * sio2_0 - cao0) / dl >= 0.0:
        return {
            "ls": max(0.0, (target_b2 * sio2_0 - cao0) / dl),
            "dol": 0.0,
            "qtz": 0.0,
            "note": "Base MgO >= target (Limestone only)",
        }
    if abs(dq) > 1e-9 and (target_b2 * sio2_0 - cao0) / dq >= 0.0:
        return {
            "ls": 0.0,
            "dol": 0.0,
            "qtz": max(0.0, (target_b2 * sio2_0 - cao0) / dq),
            "note": "Base MgO >= target (Quartzite only)",
        }
    return {"ls": 0.0, "dol": 0.0, "qtz": 0.0, "note": "Target outside linear flux range"}


def compute_burden(cfg):
    """
    Master Burden, 3x Blend Chemistry, PCI (kg/hr), Hot Metal, Slag,
    Sulphur Partition, Layer Geometry & Flux Advisor calculation engine.
    """
    p = cfg["params"]
    m = cfg["meta"]
    hm_t = cfg["hm_targets"]
    mmix = cfg["metallic_mix"]
    bl = cfg["blast"]

    pi_val = safe_float(p.get("pi_val", 3.141593), 3.141593)
    ch_hr = safe_float(m.get("charge_rate_hr", 7.0), 0.0)
    pci_rate_in = max(0.0, safe_float(m.get("pci_rate_kg_thm", 155.0), 0.0))
    tot_met_input = safe_float(m.get("total_metallic_kg", 26000.0), 0.0)
    tot_ck_input = safe_float(m.get("total_met_coke_kg", 5950.0), 0.0)
    coke_mode = m.get("coke_mode", "By kg")

    throat_d = safe_float(p.get("throat_dia_m", 5.20), 5.20)
    belly_d = safe_float(p.get("belly_dia_m", 7.60), 7.60)
    work_vol = safe_float(p.get("working_vol_m3", 581.0), 581.0)

    a_thr = pi_val * (throat_d / 2.0) ** 2
    a_bel = pi_val * (belly_d / 2.0) ** 2

    aw_si = safe_float(p.get("aw_si", 28.0855), 28.0855)
    aw_o = safe_float(p.get("aw_o", 15.9994), 15.9994)
    aw_mn = safe_float(p.get("aw_mn", 54.9380), 54.9380)
    aw_s = safe_float(p.get("aw_s", 32.0650), 32.0650)

    f_sio2 = (aw_si + 2.0 * aw_o) / aw_si if aw_si > 0.0 else 0.0
    f_mno = (aw_mn + aw_o) / aw_mn if aw_mn > 0.0 else 0.0
    f_cas = ((aw_s - aw_o) / aw_s) if (bool(p.get("cas_adj", True)) and aw_s > 0.0) else 0.0

    mix_sum = sum(safe_float(mmix.get(k, 0.0)) for k in ("Sinter", "Iron Ore", "Pellet", "Manganese", "DRI"))
    sub_sums = {c: 0.0 for c in MULTI_CATS}
    for item in cfg["materials"]:
        if item["cat"] in sub_sums:
            sub_sums[item["cat"]] += safe_float(item.get("sub_pct", 0.0))

    tkeys = (
        "wet", "dry", "moist", "c", "fe", "cao", "mgo", "sio2",
        "al2o3", "mn", "p", "s", "alk", "vol", "thr_mm", "bel_mm",
    )
    tot = {k: 0.0 for k in tkeys}
    gkeys = ("Metallic", "Flux", "Met Coke", "Nut Coke", "PCI")
    grp_wet = {k: 0.0 for k in gkeys}
    grp_dry = {k: 0.0 for k in gkeys}
    grp_vol = {k: 0.0 for k in gkeys}
    grp_bel = {k: 0.0 for k in gkeys}

    blend_keys = ("wet", "dry", "moist", "ash", "fc", "fe", "cao", "mgo", "sio2", "al2o3", "s", "mn", "p", "alk")
    blend_acc = {c: {k: 0.0 for k in blend_keys} for c in MULTI_CATS}
    per_mat = {}
    mats_by_id = {}
    metallic_fe_kg = 0.0

    ordered_mats = (
        [it for it in cfg["materials"] if it["group"] != "PCI"]
        + [it for it in cfg["materials"] if it["group"] == "PCI"]
    )
    fe_y = safe_float(p.get("fe_yield_pct", 98.48)) / 100.0
    mn_r = safe_float(p.get("mn_rec_pct", 78.0)) / 100.0
    p_r = safe_float(p.get("p_rec_pct", 92.5)) / 100.0
    si_t_pre = safe_float(hm_t.get("si_pct", 0.60))
    s_t_pre = safe_float(hm_t.get("s_pct", 0.034))
    c_t_pre = safe_float(hm_t.get("c_pct", 4.50))
    hm_denom_pre = 1.0 - (si_t_pre + s_t_pre + c_t_pre) / 100.0

    for item in ordered_mats:
        mid, grp, cat = item["id"], item["group"], item["cat"]
        mats_by_id[mid] = item

        if grp == "Metallic":
            cat_wet = tot_met_input * safe_float(mmix.get(cat, 0.0)) / 100.0
            if cat in ("Sinter", "Iron Ore", "Pellet"):
                wet = cat_wet * safe_float(item.get("sub_pct", 0.0)) / 100.0
            else:
                wet = cat_wet
        elif grp == "Met Coke":
            if coke_mode == "By %":
                wet = tot_ck_input * safe_float(item.get("sub_pct", 0.0)) / 100.0
            else:
                wet = safe_float(item.get("wet_kg", 0.0))
        elif grp == "PCI":
            m0 = tot["fe"] * fe_y + tot["mn"] * mn_r + tot["p"] * p_r
            k_pci = (
                (safe_float(item.get("fe", 0.0)) / 100.0) * fe_y
                + (safe_float(item.get("mn", 0.0)) / 100.0) * mn_r
                + (safe_float(item.get("p", 0.0)) / 100.0) * p_r
            )
            eff_denom = hm_denom_pre - (pci_rate_in * k_pci / 1000.0)
            hm_ton_est = (m0 / eff_denom) / 1000.0 if eff_denom > 1e-6 else 0.0
            dry_pci_chg = pci_rate_in * hm_ton_est
            dry_frac = max(1e-6, 1.0 - safe_float(item.get("moist", 0.0)) / 100.0)
            wet = dry_pci_chg / dry_frac
        else:
            wet = safe_float(item.get("wet_kg", 0.0))

        wet = max(0.0, wet)
        moist_pct = safe_float(item.get("moist", 0.0))
        dry = wet * (1.0 - moist_pct / 100.0)
        moist_kg = wet * moist_pct / 100.0

        c_kg = dry * safe_float(item.get("fc", 0.0)) / 100.0
        ash_kg = dry * safe_float(item.get("ash", 0.0)) / 100.0
        fe_kg = dry * safe_float(item.get("fe", 0.0)) / 100.0
        cao_kg = dry * safe_float(item.get("cao", 0.0)) / 100.0
        mgo_kg = dry * safe_float(item.get("mgo", 0.0)) / 100.0
        sio2_kg = dry * safe_float(item.get("sio2", 0.0)) / 100.0
        al2o3_kg = dry * safe_float(item.get("al2o3", 0.0)) / 100.0
        mn_kg = dry * safe_float(item.get("mn", 0.0)) / 100.0
        p_kg = dry * safe_float(item.get("p", 0.0)) / 100.0
        s_kg = dry * safe_float(item.get("s", 0.0)) / 100.0
        alk_kg = dry * safe_float(item.get("alk", 0.0)) / 100.0

        in_b = 1 if safe_float(item.get("in_burden", 1)) >= 0.5 else 0
        d1 = safe_float(item.get("d1", 0.0))
        d2 = safe_float(item.get("d2", 0.0))
        vol = (wet / (d1 * 1000.0)) if (in_b == 1 and d1 > 0.0) else 0.0
        thr_mm = (vol / a_thr * 1000.0) if a_thr > 0.0 else 0.0

        dens_b = d1 if p.get("belly_dens_mode", "Density 1") == "Density 1" else d2
        vol_b = (wet / (dens_b * 1000.0)) if (in_b == 1 and dens_b > 0.0) else 0.0
        bel_mm = (vol_b / a_bel * 1000.0) if a_bel > 0.0 else 0.0

        for k, v in (
            ("wet", wet), ("dry", dry), ("moist", moist_kg), ("c", c_kg), ("fe", fe_kg),
            ("cao", cao_kg), ("mgo", mgo_kg), ("sio2", sio2_kg), ("al2o3", al2o3_kg),
            ("mn", mn_kg), ("p", p_kg), ("s", s_kg), ("alk", alk_kg),
            ("vol", vol), ("thr_mm", thr_mm), ("bel_mm", bel_mm),
        ):
            tot[k] += v

        grp_wet[grp] += wet
        grp_dry[grp] += dry
        grp_vol[grp] += vol
        grp_bel[grp] += bel_mm
        if grp == "Metallic":
            metallic_fe_kg += fe_kg

        if cat in blend_acc:
            ba = blend_acc[cat]
            for k, v in (
                ("wet", wet), ("dry", dry), ("moist", moist_kg), ("ash", ash_kg),
                ("fc", c_kg), ("fe", fe_kg), ("cao", cao_kg), ("mgo", mgo_kg),
                ("sio2", sio2_kg), ("al2o3", al2o3_kg), ("s", s_kg),
                ("mn", mn_kg), ("p", p_kg), ("alk", alk_kg),
            ):
                ba[k] += v

        per_mat[mid] = {
            "id": mid, "name": item["name"], "cat": cat, "group": grp,
            "sub_pct": safe_float(item.get("sub_pct", 0.0)),
            "wet": wet, "dry": dry, "moist_kg": moist_kg, "ash_kg": ash_kg,
            "c_kg": c_kg, "fe_kg": fe_kg, "cao_kg": cao_kg, "mgo_kg": mgo_kg,
            "sio2_kg": sio2_kg, "al2o3_kg": al2o3_kg, "mn_kg": mn_kg,
            "p_kg": p_kg, "s_kg": s_kg, "alk_kg": alk_kg,
            "vol": vol, "thr_mm": thr_mm, "bel_mm": bel_mm,
        }

    met_coke_wet = grp_wet["Met Coke"]
    for cid in ("coke_1", "coke_2", "coke_3"):
        if cid in per_mat:
            per_mat[cid]["eff_coke_pct"] = (per_mat[cid]["wet"] / met_coke_wet * 100.0) if met_coke_wet > 0.0 else 0.0

    blends = {}
    for c, ba in blend_acc.items():
        dw, ww = ba["dry"], ba["wet"]
        if dw > 0.0 and ww > 0.0:
            cp = ba["cao"] / dw * 100.0
            sp = ba["sio2"] / dw * 100.0
            blends[c] = {
                "wet": ww, "dry": dw, "moist": ba["moist"] / ww * 100.0,
                "ash": ba["ash"] / dw * 100.0, "fc": ba["fc"] / dw * 100.0,
                "fe": ba["fe"] / dw * 100.0, "cao": cp, "mgo": ba["mgo"] / dw * 100.0,
                "sio2": sp, "al2o3": ba["al2o3"] / dw * 100.0,
                "s": ba["s"] / dw * 100.0, "mn": ba["mn"] / dw * 100.0,
                "p": ba["p"] / dw * 100.0, "alk": ba["alk"] / dw * 100.0,
                "b2": (cp / sp) if sp > 0.0 else 0.0,
            }
        else:
            blends[c] = {k: 0.0 for k in ("wet", "dry", "moist", "ash", "fc", "fe", "cao", "mgo", "sio2", "al2o3", "s", "mn", "p", "alk", "b2")}

    fe_hm_kg = tot["fe"] * (safe_float(p.get("fe_yield_pct", 98.48)) / 100.0)
    mn_hm_kg = tot["mn"] * (safe_float(p.get("mn_rec_pct", 78.0)) / 100.0)
    p_hm_kg = tot["p"] * (safe_float(p.get("p_rec_pct", 92.5)) / 100.0)

    si_t = safe_float(hm_t.get("si_pct", 0.60))
    s_t = safe_float(hm_t.get("s_pct", 0.034))
    c_t = safe_float(hm_t.get("c_pct", 4.50))
    hm_denom = 1.0 - (si_t + s_t + c_t) / 100.0
    hm_kg = (fe_hm_kg + mn_hm_kg + p_hm_kg) / hm_denom if hm_denom > 0.0 else 0.0
    hm_ton = hm_kg / 1000.0

    si_hm_kg = hm_kg * si_t / 100.0
    s_hm_kg = hm_kg * s_t / 100.0
    fe_hm_pct = (fe_hm_kg / hm_kg * 100.0) if hm_kg > 0.0 else 0.0
    mn_hm_pct = (mn_hm_kg / hm_kg * 100.0) if hm_kg > 0.0 else 0.0
    p_hm_pct = (p_hm_kg / hm_kg * 100.0) if hm_kg > 0.0 else 0.0
    net_yield = (hm_kg / grp_wet["Metallic"] * 100.0) if grp_wet["Metallic"] > 0.0 else 0.0

    sio2_red_kg = si_hm_kg * f_sio2
    sio2_slag_kg = tot["sio2"] - sio2_red_kg
    mno_slag_kg = (tot["mn"] - mn_hm_kg) * f_mno
    s_slag_kg = tot["s"] * (1.0 - safe_float(p.get("s_gas_loss_pct", 5.0)) / 100.0) - s_hm_kg
    minor_denom = 1.0 - safe_float(p.get("minor_slag_pct", 0.0)) / 100.0

    slag_kg = (
        (tot["cao"] + tot["mgo"] + sio2_slag_kg + tot["al2o3"] + mno_slag_kg + s_slag_kg * f_cas) / minor_denom
        if minor_denom > 0.0 else 0.0
    )
    slag_vol = (slag_kg / hm_ton) if hm_ton > 0.0 else 0.0
    cao_pct = (tot["cao"] / slag_kg * 100.0) if slag_kg > 0.0 else 0.0
    mgo_pct = (tot["mgo"] / slag_kg * 100.0) if slag_kg > 0.0 else 0.0
    sio2_pct = (sio2_slag_kg / slag_kg * 100.0) if slag_kg > 0.0 else 0.0
    al2o3_pct = (tot["al2o3"] / slag_kg * 100.0) if slag_kg > 0.0 else 0.0
    mno_pct = (mno_slag_kg / slag_kg * 100.0) if slag_kg > 0.0 else 0.0
    s_slag_pct = (s_slag_kg / slag_kg * 100.0) if slag_kg > 0.0 else 0.0

    b2 = (cao_pct / sio2_pct) if sio2_pct > 0.0 else 0.0
    b3 = ((cao_pct + mgo_pct) / sio2_pct) if sio2_pct > 0.0 else 0.0
    b4 = ((cao_pct + mgo_pct) / (sio2_pct + al2o3_pct)) if (sio2_pct + al2o3_pct) > 0.0 else 0.0
    al_si = (al2o3_pct / sio2_pct) if sio2_pct > 0.0 else 0.0
    mgo_al2o3 = (mgo_pct / al2o3_pct) if al2o3_pct > 0.0 else 0.0
    ls = (s_slag_pct / s_t) if s_t > 0.0 else 0.0

    only_coke = (grp_dry["Met Coke"] / hm_ton) if hm_ton > 0.0 else 0.0
    nut_coke = (grp_dry["Nut Coke"] / hm_ton) if hm_ton > 0.0 else 0.0
    tot_coke = only_coke + nut_coke
    pci_rate = (grp_dry["PCI"] / hm_ton) if hm_ton > 0.0 else 0.0
    pci_rate_wet = (grp_wet["PCI"] / hm_ton) if hm_ton > 0.0 else 0.0
    fuel_rate = tot_coke + pci_rate
    carbon_rate = (tot["c"] / hm_ton) if hm_ton > 0.0 else 0.0

    ck_dry_all = grp_dry["Met Coke"] + grp_dry["Nut Coke"]
    ck_wet_all = grp_wet["Met Coke"] + grp_wet["Nut Coke"]
    ore_coke = (grp_dry["Metallic"] / ck_dry_all) if ck_dry_all > 0.0 else 0.0
    fe_c = (tot["fe"] / tot["c"]) if tot["c"] > 0.0 else 0.0
    avg_coke_moist = ((ck_wet_all - ck_dry_all) / ck_wet_all * 100.0) if ck_wet_all > 0.0 else 0.0
    flux_rate = (grp_wet["Flux"] / hm_ton) if hm_ton > 0.0 else 0.0
    moist_load = (tot["moist"] / hm_ton) if hm_ton > 0.0 else 0.0
    alk_load = (tot["alk"] / hm_ton) if hm_ton > 0.0 else 0.0
    s_load = (tot["s"] / hm_ton) if hm_ton > 0.0 else 0.0
    wet_cons = (tot["wet"] / hm_ton) if hm_ton > 0.0 else 0.0
    ore_rate_dry_thm = (grp_dry["Metallic"] / hm_ton) if hm_ton > 0.0 else 0.0
    ore_rate_wet_thm = (grp_wet["Metallic"] / hm_ton) if hm_ton > 0.0 else 0.0
    dri_rate_thm = (per_mat["dri_1"]["dry"] / hm_ton) if hm_ton > 0.0 else 0.0
    burden_tfe_pct = (metallic_fe_kg / grp_dry["Metallic"] * 100.0) if grp_dry["Metallic"] > 0.0 else 0.0

    met_vol = grp_vol["Metallic"] + grp_vol["Flux"] + grp_vol["Nut Coke"]
    coke_vol = grp_vol["Met Coke"]
    thr_met_mm = (met_vol / a_thr * 1000.0) if a_thr > 0.0 else 0.0
    thr_coke_mm = (coke_vol / a_thr * 1000.0) if a_thr > 0.0 else 0.0
    bel_met_mm = grp_bel["Metallic"] + grp_bel["Flux"] + grp_bel["Nut Coke"]
    bel_coke_mm = grp_bel["Met Coke"]
    burden_tuy = (work_vol / tot["vol"]) if tot["vol"] > 0.0 else 0.0
    res_hr = (burden_tuy / ch_hr) if ch_hr > 0.0 else 0.0
    hm_hr = hm_ton * ch_hr
    hm_day = hm_hr * 24.0
    slag_day = (slag_kg / 1000.0) * ch_hr * 24.0

    pci_m = mats_by_id["pci_1"]
    pm_pci = per_mat["pci_1"]
    n_tuy = safe_float(p.get("num_tuyeres", 18.0), 0.0)
    pci_inj_kg_hr = pm_pci["wet"] * ch_hr
    pci_dry_kg_hr = pci_inj_kg_hr * (1.0 - safe_float(pci_m["moist"]) / 100.0)
    pci_moist_kg_hr = pci_inj_kg_hr * (safe_float(pci_m["moist"]) / 100.0)
    pci_c_kg_hr = pci_dry_kg_hr * (safe_float(pci_m["fc"]) / 100.0)
    pci_ash_kg_hr = pci_dry_kg_hr * (safe_float(pci_m["ash"]) / 100.0)
    pci_s_kg_hr = pci_dry_kg_hr * (safe_float(pci_m["s"]) / 100.0)
    pci_alk_kg_hr = pci_dry_kg_hr * (safe_float(pci_m["alk"]) / 100.0)

    pci_calc = {
        "wet_kg_hr": pci_inj_kg_hr,
        "wet_t_hr": pci_inj_kg_hr / 1000.0,
        "dry_kg_hr": pci_dry_kg_hr,
        "dry_t_hr": pci_dry_kg_hr / 1000.0,
        "wet_t_day": (pci_inj_kg_hr * 24.0) / 1000.0,
        "dry_t_day": (pci_dry_kg_hr * 24.0) / 1000.0,
        "wet_kg_ch": pm_pci["wet"],
        "dry_kg_ch": pm_pci["dry"],
        "moist_kg_hr": pci_moist_kg_hr,
        "moist_kg_ch": pm_pci["moist_kg"],
        "c_kg_hr": pci_c_kg_hr,
        "c_kg_ch": pm_pci["c_kg"],
        "ash_kg_hr": pci_ash_kg_hr,
        "ash_kg_ch": pm_pci["ash_kg"],
        "s_kg_hr": pci_s_kg_hr,
        "s_kg_ch": pm_pci["s_kg"],
        "alk_kg_hr": pci_alk_kg_hr,
        "alk_kg_ch": pm_pci["alk_kg"],
        "sio2_kg_ch": pm_pci["sio2_kg"],
        "al2o3_kg_ch": pm_pci["al2o3_kg"],
        "cao_kg_ch": pm_pci["cao_kg"],
        "mgo_kg_ch": pm_pci["mgo_kg"],
        "rate_wet_thm": pci_rate_wet,
        "rate_dry_thm": pci_rate,
        "fuel_share_pct": (pci_rate / fuel_rate * 100.0) if fuel_rate > 0.0 else 0.0,
        "c_share_pct": (pm_pci["c_kg"] / tot["c"] * 100.0) if tot["c"] > 0.0 else 0.0,
        "s_share_pct": (pm_pci["s_kg"] / tot["s"] * 100.0) if tot["s"] > 0.0 else 0.0,
        "per_tuy_kg_hr": (pci_inj_kg_hr / n_tuy) if n_tuy > 0.0 else None,
        "per_tuy_kg_min": (pci_inj_kg_hr / (n_tuy * 60.0)) if n_tuy > 0.0 else None,
    }

    flow = safe_float(bl.get("cold_blast_nm3hr", 0.0), 0.0)
    spec_blast = (flow / hm_hr) if (flow > 0.0 and hm_hr > 0.0) else None

    fa = cfg.get("flux_advisor", {"target_b2": 1.15, "target_mgo": 8.05})
    flux_rec = solve_flux_advisor(
        safe_float(fa.get("target_b2", 1.15), 1.15),
        safe_float(fa.get("target_mgo", 8.05), 8.05),
        tot, per_mat, mats_by_id, sio2_red_kg, mno_slag_kg, s_slag_kg * f_cas, minor_denom,
    )

    lump_dry_fac = (grp_dry["Met Coke"] / grp_wet["Met Coke"]) if grp_wet["Met Coke"] > 0.0 else 0.96
    nut_dry_fac = (grp_dry["Nut Coke"] / grp_wet["Nut Coke"]) if grp_wet["Nut Coke"] > 0.0 else 0.94
    s_w = blends["Sinter"]["wet"]
    o_w = blends["Iron Ore"]["wet"]
    p_w = blends["Pellet"]["wet"]
    spo_sum = s_w + o_w + p_w
    blt_shares = {
        "sinter_pct": (s_w / spo_sum * 100.0) if spo_sum > 0.0 else 74.0,
        "pellet_pct": (p_w / spo_sum * 100.0) if spo_sum > 0.0 else 18.0,
        "ore_pct": (o_w / spo_sum * 100.0) if spo_sum > 0.0 else 8.0,
    }

    return {
        "mix_sum": mix_sum,
        "sub_sums": sub_sums,
        "per_mat": per_mat,
        "mats_by_id": mats_by_id,
        "blends": blends,
        "tot": tot,
        "grp_wet": grp_wet,
        "grp_dry": grp_dry,
        "pci": pci_calc,
        "hm_kg": hm_kg,
        "hm_ton": hm_ton,
        "net_yield": net_yield,
        "fe_hm_pct": fe_hm_pct,
        "mn_hm_pct": mn_hm_pct,
        "p_hm_pct": p_hm_pct,
        "si_hm_kg": si_hm_kg,
        "mn_hm_kg": mn_hm_kg,
        "p_hm_kg": p_hm_kg,
        "s_hm_kg": s_hm_kg,
        "slag_kg": slag_kg,
        "slag_vol": slag_vol,
        "sio2_red_kg": sio2_red_kg,
        "cao_pct": cao_pct,
        "mgo_pct": mgo_pct,
        "sio2_pct": sio2_pct,
        "al2o3_pct": al2o3_pct,
        "mno_pct": mno_pct,
        "s_slag_pct": s_slag_pct,
        "b2": b2,
        "b3": b3,
        "b4": b4,
        "al_si": al_si,
        "mgo_al2o3": mgo_al2o3,
        "ls": ls,
        "only_coke": only_coke,
        "nut_coke": nut_coke,
        "tot_coke": tot_coke,
        "pci_rate": pci_rate,
        "pci_rate_wet": pci_rate_wet,
        "fuel_rate": fuel_rate,
        "carbon_rate": carbon_rate,
        "ore_coke": ore_coke,
        "fe_c": fe_c,
        "avg_coke_moist": avg_coke_moist,
        "flux_rate": flux_rate,
        "moist_load": moist_load,
        "alk_load": alk_load,
        "s_load": s_load,
        "wet_cons": wet_cons,
        "ore_rate_dry_thm": ore_rate_dry_thm,
        "ore_rate_wet_thm": ore_rate_wet_thm,
        "dri_rate_thm": dri_rate_thm,
        "burden_tfe_pct": burden_tfe_pct,
        "met_vol": met_vol,
        "coke_vol": coke_vol,
        "thr_met_mm": thr_met_mm,
        "thr_coke_mm": thr_coke_mm,
        "thr_tot_mm": tot["thr_mm"],
        "bel_met_mm": bel_met_mm,
        "bel_coke_mm": bel_coke_mm,
        "bel_tot_mm": tot["bel_mm"],
        "burden_tuy": burden_tuy,
        "res_hr": res_hr,
        "hm_hr": hm_hr,
        "hm_day": hm_day,
        "slag_day": slag_day,
        "spec_blast": spec_blast,
        "flux_rec": flux_rec,
        "bridge": {
            "lump_dry_fac": lump_dry_fac,
            "nut_dry_fac": nut_dry_fac,
            "sinter_pct_eff": (s_w / grp_wet["Metallic"] * 100.0) if grp_wet["Metallic"] > 0.0 else 0.0,
            "sinter_wet_t": s_w / 1000.0,
            "ore_pellet_wet_t": (o_w + p_w) / 1000.0,
            "ore_pellet_fe_pct": (
                (blends["Iron Ore"]["dry"] * blends["Iron Ore"]["fe"] + blends["Pellet"]["dry"] * blends["Pellet"]["fe"])
                / max(blends["Iron Ore"]["dry"] + blends["Pellet"]["dry"], 1e-9)
                if (blends["Iron Ore"]["dry"] + blends["Pellet"]["dry"]) > 0.0 else 63.0
            ),
            "coke_batch_t": (grp_wet["Met Coke"] + grp_wet["Nut Coke"]) / 1000.0,
            "fer_batch_t": grp_wet["Metallic"] / 1000.0,
            "blt_shares": blt_shares,
        },
    }

# engine.py — Part 2 of 4 (52-Formula Process Engine & 3-Cycle BLT Physics Engine)

# ==============================================================================
# PART 3: 52-FORMULA PROCESS, HEARTH, ABP & RIST BALANCE ENGINE
# ==============================================================================

# Result display schema for Tab 3 (Operations 52) & Master Shift Reports
BF52_RESULT_SECTIONS = [
    (
        "1. Blast, Bosh Gas & RAFT",
        [
            ("r01", "1. RAFT (Flame Temp)", "deg C", 1),
            ("r02", "2. Dry Wind Volume", "Th Nm3/hr", 2),
            ("r03", "3. Bosh Gas Vol (BGV)", "Th Nm3/min", 2),
            ("r04", "4. Bosh Vol of CO", "Th Nm3/hr", 2),
            ("r05", "5. Bosh Vol of H2", "Th Nm3/hr", 2),
            ("r06", "6. Bosh Vol of N2", "Th Nm3/hr", 2),
            ("r07", "7. O2 Enrichment", "%", 2),
            ("r_hum", "Total Blast Humidity", "g/Nm3", 2),
        ],
    ),
    (
        "2. Permeability & ABP Thermal Indices",
        [
            ("r08", "8. Permeability-K", "Index", 2),
            ("r09", "9. Melting Capacity", "Index", 1),
            ("r10", "10. MWI (Middle)", "Ratio", 3),
            ("r11", "11. PWI (Periphery)", "Ratio", 3),
            ("r12", "12. CWI (Center)", "Ratio", 3),
        ],
    ),
    (
        "3. Fuel, Rist Balance & Hanging (F)",
        [
            ("r13", "13. Normalised Fuel", "kg/tHM", 1),
            ("r14", "14. Active C / Fe", "mol/mol Fe", 3),
            ("r15", "15. Blast O / Fe", "mol/mol Fe", 3),
            ("r16", "16. Top H2 / Fe", "mol/mol Fe", 3),
            ("r17", "17. Top Gas Mol/Fe", "kmol/kmolFe", 3),
            ("r18", "18. Top Gas Vol/Fe", "Nm3/kmolFe", 2),
            ("r19", "19. Coke Rate / Fe", "kg/kmolFe", 2),
            ("r20", "20. Ore Rate / Fe", "kg/kmolFe", 2),
            ("r21", "21. Thermal Ratio", "Ratio", 3),
            ("r22", "22. F Value (Hanging)", "Index", 2),
        ],
    ),
    (
        "4. Top Gas, BLT Alpha/Beta & H2",
        [
            ("r23", "23. Eta CO (Gas Util)", "%", 2),
            ("r24", "24. Top Gas Volume", "Nm3/hr", 0),
            ("r_n2", "Top Gas N2 (by diff)", "%", 2),
            ("r25", "25. BLT Alpha / Beta", "Ratio", 3),
            ("r26", "26. H2 Input Rate", "kg/hr", 1),
            ("r27", "27. H2 Output Rate", "kg/hr", 1),
            ("r28", "28. Eta H2 (H2 Util)", "%", 2),
        ],
    ),
    (
        "5. Hearth Thermal State & Deadman",
        [
            ("r29", "29. Carbon Sat (Csat)", "%", 3),
            ("r30", "30. Delta Carbon", "%", 3),
            ("r31", "31. Deadman Clean DCI", "deg C", 1),
        ],
    ),
    (
        "6. Oxygen Balance & Solution Loss",
        [
            ("r32", "32. Top Gas / tHM", "Nm3/tHM", 1),
            ("r33", "33. Gas Factor (Vt)", "Nm3/Nm3-b", 3),
            ("r34", "34. Gasif. Carbon (Cg)", "kg/Nm3-b", 4),
            ("r35", "35. O2 Top Gas (Ot)", "kg/Nm3-b", 4),
            ("r36", "36. Top Gas H2O", "%", 2),
            ("r37", "37. O2 Tuyere (Ob)", "kg/Nm3-b", 4),
            ("r38", "38. Rem. O2 Burden(Or)", "kg/Nm3-b", 4),
            ("r39", "39. O2 Ferrous/kg HM", "kg O/kg HM", 4),
            ("r40", "40. HM Prod Factor (P)", "kg/Nm3-b", 4),
            ("r41", "41. C for Si,Mn,P (Cm)", "kg/Nm3-b", 4),
            ("r42", "42. Sol Loss (Cs)", "kg/Nm3-b", 4),
            ("r43", "43. Sol Loss / tHM", "kg/tHM", 1),
        ],
    ),
    (
        "7. Heat Flux, Tuyere & Charging",
        [
            ("r44", "44. Heat Flux Ratio 1", "Ratio", 3),
            ("r45", "45. Heat Flux Ratio 2", "Ratio", 3),
            ("r46", "46. O/Fe in Sinter", "atomic", 3),
            ("r47", "47. O/Fe at Top", "atomic", 3),
            ("r48", "48. Carbon Rate (52)", "kg/tHM", 1),
            ("r49", "49. Tuyere Velocity", "m/s", 1),
            ("r50", "50. Spec Wind (SPWR)", "Nm3/tHM", 1),
            ("r51", "51. Prod / Semi-Chrg", "t", 2),
            ("r52", "52. Chrg Coke Rate", "kg/tHM", 1),
        ],
    ),
]


def _parse_blt_ring_moment(chart_text):
    """
    Compute sum(angle * rotations) from a BLT ring string (e.g. '38:2, 36:2, ...')
    to automatically derive BLT Alpha/Beta without duplicate notch/rotation inputs.
    """
    total = 0.0
    for token in str(chart_text).replace("\n", ",").split(","):
        token = token.strip()
        if not token:
            continue
        sep = ":" if ":" in token else ("-" if "-" in token else None)
        if sep is None:
            continue
        a_s, r_s = token.split(sep, 1)
        a_v = safe_opt_float(a_s)
        r_v = safe_opt_float(r_s)
        if a_v is not None and r_v is not None and r_v > 0.0:
            total += a_v * r_v
    return total if total > 0.0 else None


def compute_bf52(cfg, burden_res):
    """
    Compute all 52 blast furnace process, hearth, gas utilization, oxygen balance,
    solution loss, ABP thermal distribution & Rist diagram coordinates using the
    Single-Source-of-Truth config and live Burden outputs (Zero Duplicate Entries).
    """
    p = cfg["params"]
    bl = cfg["blast"]
    abp = cfg["abp"]
    asys = cfg["assays"]
    hm_t = cfg["hm_targets"]
    meta = cfg["meta"]
    blt_cfg = cfg["blt"]
    br = burden_res["bridge"]

    # ------------------------------------------------------------------
    # Unified Input Mapping (No Duplicate Entries)
    # ------------------------------------------------------------------
    cb_wet_nm3 = safe_opt_float(bl.get("cold_blast_nm3hr"))
    cb_wet_th = (cb_wet_nm3 / 1000.0) if cb_wet_nm3 is not None else None
    steam_tph = safe_opt_float(bl.get("steam_tph"))
    atm_hum = safe_opt_float(bl.get("atm_hum_gnm3"))
    hbt = safe_opt_float(bl.get("hbt_c"))
    o2_flow = safe_opt_float(bl.get("o2_flow_nm3hr"))
    hbp_bar = safe_opt_float(bl.get("hbp_bar"))
    tgp_bar = safe_opt_float(bl.get("tgp_bar"))
    tg_co = safe_opt_float(bl.get("tg_co"))
    tg_co2 = safe_opt_float(bl.get("tg_co2"))
    tg_h2 = safe_opt_float(bl.get("tg_h2"))

    # Auto-fed from Burden Engine
    coal_tph = burden_res["pci"]["dry_t_hr"]
    ore_thk = burden_res["thr_met_mm"] / 1000.0 if burden_res["thr_met_mm"] > 0.0 else None
    daily_prod = burden_res["hm_day"] if burden_res["hm_day"] > 0.0 else None
    coke_rate = burden_res["tot_coke"]
    coal_rate = burden_res["pci_rate"]
    ore_rate = burden_res["ore_rate_dry_thm"]
    sinter_pct = br["sinter_pct_eff"]
    dri_rate = burden_res["dri_rate_thm"]
    dri_fe = safe_float(burden_res["mats_by_id"]["dri_1"]["fe"])

    semi_ch_batch = safe_opt_float(p.get("semi_ch_batch"))
    ch_hr = safe_opt_float(meta.get("charge_rate_hr"))
    semi_ch_hr = (ch_hr * semi_ch_batch) if all_ok(ch_hr, semi_ch_batch) else None
    lump_coke_batch = burden_res["grp_wet"]["Met Coke"]
    nut_coke_batch = burden_res["grp_wet"]["Nut Coke"]
    lump_dry = br["lump_dry_fac"]
    nut_dry = br["nut_dry_fac"]

    # Hot Metal & Slag (auto-synced with Burden)
    hm_temp = safe_opt_float(hm_t.get("temp_c"))
    hm_c = safe_opt_float(hm_t.get("c_pct"))
    hm_si = safe_opt_float(hm_t.get("si_pct"))
    hm_s = safe_opt_float(hm_t.get("s_pct"))
    hm_mn = burden_res["mn_hm_pct"]
    hm_p = burden_res["p_hm_pct"]
    hm_fe = burden_res["fe_hm_pct"] if burden_res["fe_hm_pct"] > 0.0 else None
    slag_b2 = burden_res["b2"] if burden_res["b2"] > 0.0 else None

    # Blended Raw Material Assays (auto-synced from 3x RM + supplementary assays)
    coke_ash = burden_res["blends"]["Met Coke"]["ash"]
    coke_vm = safe_opt_float(asys.get("coke_vm"))
    coke_h2 = safe_opt_float(asys.get("coke_h2"))
    coal_c = safe_float(burden_res["mats_by_id"]["pci_1"]["fc"])
    coal_h2 = safe_opt_float(asys.get("coal_h2"))
    sinter_fe = burden_res["blends"]["Sinter"]["fe"]
    sinter_feo = safe_opt_float(asys.get("sinter_feo_pct"))
    b_fe3o4 = safe_opt_float(asys.get("burden_fe3o4"))
    b_fe2o3 = safe_opt_float(asys.get("burden_fe2o3"))
    b_feo = safe_opt_float(asys.get("burden_feo"))
    b_tfe = burden_res["burden_tfe_pct"] if burden_res["burden_tfe_pct"] > 0.0 else None

    # Shared Furnace Geometry & Editable Model Constants
    working_vol = safe_opt_float(p.get("working_vol_m3"))
    working_ht = safe_opt_float(p.get("working_ht_m"))
    num_tuyeres = safe_opt_float(p.get("num_tuyeres"))
    tuyere_dia_mm = safe_opt_float(p.get("tuyere_dia_mm"))
    tuyere_dia = (tuyere_dia_mm / 1000.0) if tuyere_dia_mm is not None else None
    pi_val = safe_float(p.get("pi_val", 3.141593), 3.141593)
    t0_k = safe_float(p.get("t0_k", 273.15), 273.15)

    air_o2 = safe_opt_float(p.get("air_o2_pct"))
    molar_vol = safe_opt_float(p.get("molar_vol"))
    raft_base = safe_opt_float(p.get("raft_base_c"))
    raft_k_hbt = safe_opt_float(p.get("raft_k_hbt"))
    raft_k_hum = safe_opt_float(p.get("raft_k_hum"))
    raft_k_coal = safe_opt_float(p.get("raft_k_coal"))
    raft_k_o2 = safe_opt_float(p.get("raft_k_o2"))
    bar_to_gcm2 = safe_opt_float(p.get("bar_to_gcm2"))
    atm_gcm2 = safe_opt_float(p.get("atm_gcm2"))
    perm_exp = safe_opt_float(p.get("perm_exp"))
    mc_div1 = safe_opt_float(p.get("mc_div1"))
    mc_div2 = safe_opt_float(p.get("mc_div2"))
    mc_mult = safe_opt_float(p.get("mc_mult"))
    nf_base_sn = safe_opt_float(p.get("nf_base_sn"))
    nf_k_sn = safe_opt_float(p.get("nf_k_sn"))
    nf_base_hbt = safe_opt_float(p.get("nf_base_hbt"))
    nf_k_hbt = safe_opt_float(p.get("nf_k_hbt"))
    nf_base_ash = safe_opt_float(p.get("nf_base_ash"))
    nf_k_ash = safe_opt_float(p.get("nf_k_ash"))
    hm_diss_c = safe_opt_float(p.get("hm_diss_c"))
    rho_coke = safe_opt_float(p.get("rho_coke"))
    rho_ore = safe_opt_float(p.get("rho_ore"))
    bar_to_tm2 = safe_opt_float(p.get("bar_to_tm2"))
    cp_coke = safe_opt_float(p.get("cp_coke"))
    cp_ore = safe_opt_float(p.get("cp_ore"))
    cp_gas = safe_opt_float(p.get("cp_gas"))
    cp_h2 = safe_opt_float(p.get("cp_h2"))
    cp_co = safe_opt_float(p.get("cp_co"))
    cp_co2 = safe_opt_float(p.get("cp_co2"))
    cp_n2 = safe_opt_float(p.get("cp_n2"))
    csat_base = safe_opt_float(p.get("csat_base"))
    csat_k_t = safe_opt_float(p.get("csat_k_t"))
    csat_k_si = safe_opt_float(p.get("csat_k_si"))
    csat_k_p = safe_opt_float(p.get("csat_k_p"))
    csat_k_s = safe_opt_float(p.get("csat_k_s"))
    csat_k_mn = safe_opt_float(p.get("csat_k_mn"))
    dci_base_liq = safe_opt_float(p.get("dci_base_liq"))
    dci_k_b2 = safe_opt_float(p.get("dci_k_b2"))
    dci_base_b2 = safe_opt_float(p.get("dci_base_b2"))
    ore_ofe = safe_opt_float(p.get("ore_ofe_ratio"))

    # Atomic & Molecular Weights (Unified)
    mw_h2o = safe_opt_float(p.get("mw_h2o"))
    mw_h2 = safe_opt_float(p.get("mw_h2"))
    mw_c = safe_opt_float(p.get("aw_c"))
    mw_o = safe_opt_float(p.get("aw_o"))
    mw_fe = safe_opt_float(p.get("aw_fe"))
    mw_feo = safe_opt_float(p.get("mw_feo"))
    mw_fe2o3 = safe_opt_float(p.get("mw_fe2o3"))
    mw_fe3o4 = safe_opt_float(p.get("mw_fe3o4"))
    mw_si = safe_opt_float(p.get("aw_si"))
    mw_mn = safe_opt_float(p.get("aw_mn"))
    mw_p = safe_opt_float(p.get("aw_p"))

    # ------------------------------------------------------------------
    # 1-7: Blast, Enrichment, Bosh Gas & RAFT
    # ------------------------------------------------------------------
    dry_wind_nm3 = None
    dry_wind_th = None
    if all_ok(cb_wet_th, steam_tph, atm_hum, molar_vol, mw_h2o) and mw_h2o > 0.0:
        steam_nm3 = steam_tph * 1000.0 * molar_vol / mw_h2o
        dry_wind_nm3 = max(
            0.0,
            (cb_wet_th * 1000.0 - steam_nm3) * (1.0 - atm_hum / mw_h2o * molar_vol / 1000.0),
        )
        dry_wind_th = dry_wind_nm3 / 1000.0

    total_hum = None
    if all_ok(atm_hum, steam_tph, dry_wind_nm3) and dry_wind_nm3 > 0.0:
        total_hum = atm_hum + (steam_tph * 1e6 / dry_wind_nm3)

    enr_blast_nm3 = None
    o2_enr = None
    if all_ok(dry_wind_nm3, o2_flow, air_o2) and (dry_wind_nm3 + o2_flow) > 0.0:
        enr_blast_nm3 = dry_wind_nm3 + o2_flow
        air_o2_f = air_o2 / 100.0
        o2_enr = ((air_o2_f * dry_wind_nm3 + o2_flow) / enr_blast_nm3 - air_o2_f) * 100.0

    raft = None
    if all_ok(
        raft_base, raft_k_hbt, hbt, raft_k_hum, total_hum,
        raft_k_coal, coal_tph, dry_wind_nm3, raft_k_o2, o2_enr,
    ) and dry_wind_nm3 > 0.0:
        raft = (
            raft_base
            + raft_k_hbt * hbt
            - raft_k_hum * total_hum
            - raft_k_coal * (coal_tph * 1e6 / dry_wind_nm3)
            + raft_k_o2 * o2_enr
        )

    vol_co_th = None
    if all_ok(air_o2, dry_wind_nm3, o2_flow, total_hum, molar_vol, mw_h2o) and mw_h2o > 0.0:
        o2_air_and_enr = (air_o2 / 100.0) * dry_wind_nm3 + o2_flow
        o2_hum_equiv = total_hum * dry_wind_nm3 * molar_vol / (2.0 * mw_h2o * 1000.0)
        vol_co_th = 2.0 * (o2_air_and_enr + o2_hum_equiv) / 1000.0

    vol_h2_th = None
    if all_ok(total_hum, dry_wind_nm3, molar_vol, mw_h2o, coal_tph, coal_h2, mw_h2):
        if mw_h2o > 0.0 and mw_h2 > 0.0:
            h2_hum = total_hum * dry_wind_nm3 * molar_vol / (mw_h2o * 1000.0)
            h2_coal = coal_tph * 1000.0 * (coal_h2 / 100.0) * molar_vol / mw_h2
            vol_h2_th = (h2_hum + h2_coal) / 1000.0

    vol_n2_th = None
    if all_ok(air_o2, dry_wind_nm3):
        vol_n2_th = ((100.0 - air_o2) / 100.0) * dry_wind_nm3 / 1000.0

    bgv_th_min = None
    bgv_nm3_min = None
    if all_ok(vol_co_th, vol_h2_th, vol_n2_th):
        bgv_th_min = (vol_co_th + vol_h2_th + vol_n2_th) / 60.0
        bgv_nm3_min = bgv_th_min * 1000.0

    # ------------------------------------------------------------------
    # 8-12: Permeability-K, Melting Capacity & ABP (2P + 1C + 12M)
    # ------------------------------------------------------------------
    perm_k = None
    if all_ok(hbp_bar, tgp_bar, bar_to_gcm2, atm_gcm2, bgv_nm3_min, perm_exp):
        if bgv_nm3_min > 0.0:
            p_b = hbp_bar * bar_to_gcm2 + atm_gcm2
            p_t = tgp_bar * bar_to_gcm2 + atm_gcm2
            perm_k = (p_b ** 2 - p_t ** 2) / (bgv_nm3_min ** perm_exp)

    melt_cap = None
    if all_ok(raft, bgv_nm3_min, working_vol, ore_thk, mc_div1, mc_div2, mc_mult):
        denom = working_vol * ore_thk * mc_div1 * mc_div2
        if denom > 0.0:
            melt_cap = (raft * bgv_nm3_min / denom) * mc_mult

    # ABP: blank slots are automatically ignored
    p_vals = [v for k in ("p1", "p2") if (v := safe_opt_float(abp.get(k))) is not None]
    c_vals = [v for k in ("c1",) if (v := safe_opt_float(abp.get(k))) is not None]
    m_vals = [v for i in range(1, 13) if (v := safe_opt_float(abp.get(f"m{i}"))) is not None]
    all_abp = p_vals + c_vals + m_vals
    avg_abp = (sum(all_abp) / len(all_abp)) if all_abp else None

    mwi = safe_div(sum(m_vals) / len(m_vals), avg_abp) if m_vals else None
    pwi = safe_div(sum(p_vals) / len(p_vals), avg_abp) if p_vals else None
    cwi = safe_div(sum(c_vals) / len(c_vals), avg_abp) if c_vals else None

    # ------------------------------------------------------------------
    # 13-22: Normalised Fuel, Rist Balance, Thermal Flow & F Value
    # ------------------------------------------------------------------
    norm_fuel = None
    if all_ok(
        coke_rate, coal_rate, nf_k_sn, nf_base_sn, sinter_pct,
        nf_k_hbt, nf_base_hbt, hbt, nf_k_ash, nf_base_ash, coke_ash,
    ):
        corr_fuel = coke_rate + coal_rate
        norm_fuel = (
            corr_fuel
            - nf_k_sn * (nf_base_sn - sinter_pct)
            - nf_k_hbt * (nf_base_hbt - hbt)
            + nf_k_ash * (nf_base_ash - coke_ash)
        )

    hm_fe_kg = (hm_fe * 10.0) if hm_fe is not None else None
    fe_kmol_day = None
    if all_ok(daily_prod, hm_fe_kg, mw_fe) and mw_fe > 0.0:
        fe_kmol_day = daily_prod * hm_fe_kg / mw_fe

    active_c_mol_fe = None
    if all_ok(coke_ash, coke_vm, coke_rate, coal_c, coal_rate, hm_diss_c, mw_c, hm_fe_kg, mw_fe):
        if mw_c > 0.0 and hm_fe_kg > 0.0:
            c_input = (
                (100.0 - coke_ash - coke_vm) * 0.01 * coke_rate
                + coal_c * 0.01 * coal_rate
                - hm_diss_c
            )
            active_c_mol_fe = (c_input / mw_c) / hm_fe_kg * mw_fe

    moles_o_blast_fe = None
    if all_ok(air_o2, dry_wind_nm3, o2_flow, molar_vol, total_hum, mw_h2o, fe_kmol_day):
        if molar_vol > 0.0 and mw_h2o > 0.0 and fe_kmol_day > 0.0:
            o_air_o2_hr = 2.0 * ((air_o2 / 100.0) * dry_wind_nm3 + o2_flow) / molar_vol
            o_hum_hr = (total_hum * dry_wind_nm3 / 1000.0) / mw_h2o
            moles_o_blast_fe = ((o_air_o2_hr + o_hum_hr) * 24.0) / fe_kmol_day

    tg_n2 = None
    if all_ok(tg_co, tg_co2, tg_h2):
        tg_n2 = 100.0 - tg_co - tg_co2 - tg_h2

    tg_vol_hr = None
    if all_ok(vol_n2_th, tg_n2) and tg_n2 > 0.0:
        tg_vol_hr = (vol_n2_th * 1000.0) / (tg_n2 / 100.0)

    h2_tg_mol_fe = None
    if all_ok(tg_vol_hr, tg_h2, molar_vol, fe_kmol_day) and molar_vol > 0.0 and fe_kmol_day > 0.0:
        h2_tg_kmol_day = tg_vol_hr * (tg_h2 / 100.0) * 24.0 / molar_vol
        h2_tg_mol_fe = h2_tg_kmol_day / fe_kmol_day

    tg_kmol_mol_fe = None
    if all_ok(active_c_mol_fe, vol_n2_th, molar_vol, fe_kmol_day, h2_tg_mol_fe):
        if molar_vol > 0.0 and fe_kmol_day > 0.0:
            n2_mol_fe = (vol_n2_th * 1000.0 * 24.0 / molar_vol) / fe_kmol_day
            tg_kmol_mol_fe = active_c_mol_fe + n2_mol_fe + h2_tg_mol_fe

    tg_nm3_mol_fe = (tg_kmol_mol_fe * molar_vol) if all_ok(tg_kmol_mol_fe, molar_vol) else None

    coke_kmol_fe = (coke_rate / hm_fe_kg * mw_fe) if all_ok(coke_rate, hm_fe_kg, mw_fe) and hm_fe_kg > 0.0 else None
    ore_kmol_fe = (ore_rate / hm_fe_kg * mw_fe) if all_ok(ore_rate, hm_fe_kg, mw_fe) and hm_fe_kg > 0.0 else None

    tfr = None
    if all_ok(cp_coke, coke_kmol_fe, cp_ore, ore_kmol_fe, cp_gas, tg_nm3_mol_fe):
        tfr = safe_div(cp_coke * coke_kmol_fe + cp_ore * ore_kmol_fe, cp_gas * tg_nm3_mol_fe)

    f_val = None
    if all_ok(ore_rate, coke_rate, rho_coke, rho_ore, working_ht, hbp_bar, tgp_bar, bar_to_tm2):
        dp_bar = hbp_bar - tgp_bar
        if coke_rate > 0.0 and rho_coke > 0.0 and rho_ore > 0.0 and dp_bar > 0.0 and bar_to_tm2 > 0.0:
            oc = ore_rate / coke_rate
            rho_mix = (1.0 + oc) / (1.0 / rho_coke + oc / rho_ore)
            f_val = (rho_mix * working_ht) / (dp_bar * bar_to_tm2)

    # ------------------------------------------------------------------
    # 23-28: Gas Utilization, BLT Alpha/Beta & H2 Balance
    # ------------------------------------------------------------------
    eta_co = None
    if all_ok(tg_co, tg_co2) and (tg_co + tg_co2) > 0.0:
        eta_co = (tg_co2 / (tg_co + tg_co2)) * 100.0

    # Auto-computed directly from BLT Coke & Ferrous ring charts (zero duplicate entry)
    coke_mom = _parse_blt_ring_moment(blt_cfg.get("coke_chart", ""))
    fer_mom = _parse_blt_ring_moment(blt_cfg.get("fer_chart", ""))
    alpha_beta = safe_div(coke_mom, fer_mom)

    h2_input = None
    if all_ok(
        coal_rate, coal_h2, coke_rate, coke_h2, daily_prod,
        total_hum, dry_wind_nm3, mw_h2, mw_h2o,
    ) and mw_h2o > 0.0:
        h2_burden = (
            coal_rate * (coal_h2 / 100.0) + coke_rate * (coke_h2 / 100.0)
        ) * daily_prod / 24.0
        h2_moisture = total_hum * dry_wind_nm3 / 1000.0 * (mw_h2 / mw_h2o)
        h2_input = h2_burden + h2_moisture

    h2_output = None
    if all_ok(tg_vol_hr, tg_h2, mw_h2, molar_vol) and molar_vol > 0.0:
        h2_output = tg_vol_hr * (tg_h2 / 100.0) * mw_h2 / molar_vol

    eta_h2 = None
    if all_ok(h2_input, h2_output) and h2_input > 0.0:
        eta_h2 = ((h2_input - h2_output) / h2_input) * 100.0

    # ------------------------------------------------------------------
    # 29-31: Carbon Saturation, Delta C & Deadman Cleanliness (DCI)
    # ------------------------------------------------------------------
    c_sat = None
    if all_ok(
        csat_base, csat_k_t, hm_temp, csat_k_si, hm_si,
        csat_k_p, hm_p, csat_k_s, hm_s, csat_k_mn, hm_mn,
    ):
        c_sat = (
            csat_base
            + (csat_k_t * hm_temp) / 1000.0
            - csat_k_si * hm_si
            - csat_k_p * hm_p
            - csat_k_s * hm_s
            + csat_k_mn * hm_mn
        )

    delta_c = (c_sat - hm_c) if all_ok(c_sat, hm_c) else None

    dci = None
    if all_ok(hm_temp, delta_c, csat_k_t, dci_base_liq, dci_k_b2, dci_base_b2, slag_b2):
        if csat_k_t != 0.0:
            dci = (
                hm_temp
                - (delta_c * 1000.0 / csat_k_t)
                - dci_base_liq
                + dci_k_b2 * (dci_base_b2 - slag_b2)
            )

    # ------------------------------------------------------------------
    # 32-43: Top Gas Mass Balance, Oxygen Balance & Solution Loss
    # ------------------------------------------------------------------
    tg_nm3_thm = (tg_vol_hr * 24.0 / daily_prod) if all_ok(tg_vol_hr, daily_prod) and daily_prod > 0.0 else None

    vt = None
    if all_ok(air_o2, dry_wind_nm3, enr_blast_nm3, tg_n2) and enr_blast_nm3 > 0.0 and tg_n2 > 0.0:
        n2_enr_pct = (100.0 - air_o2) * (dry_wind_nm3 / enr_blast_nm3)
        vt = n2_enr_pct / tg_n2

    cg = None
    if all_ok(vt, tg_co, tg_co2, mw_c, molar_vol) and molar_vol > 0.0:
        cg = vt * ((tg_co + tg_co2) / 100.0) * mw_c / molar_vol

    tg_h2o_pct = None
    if all_ok(tg_h2, eta_h2) and (100.0 - eta_h2) > 0.0:
        tg_h2o_pct = tg_h2 * eta_h2 / (100.0 - eta_h2)

    ot = None
    if all_ok(vt, tg_co, tg_co2, tg_h2o_pct, mw_o, molar_vol) and molar_vol > 0.0:
        ot = vt * ((tg_co + 2.0 * tg_co2 + tg_h2o_pct) / 100.0) * mw_o / molar_vol

    ob = None
    if all_ok(air_o2, o2_enr, mw_o, molar_vol, total_hum, dry_wind_nm3, enr_blast_nm3, mw_h2o):
        if molar_vol > 0.0 and mw_h2o > 0.0 and enr_blast_nm3 > 0.0:
            hb_enr = total_hum * (dry_wind_nm3 / enr_blast_nm3)
            ob = (
                ((air_o2 + o2_enr) / 100.0) * 2.0 * mw_o / molar_vol
                + (hb_enr / 1000.0) * mw_o / mw_h2o
            )

    or_val = (ot - ob) if all_ok(ot, ob) else None

    o_ferrous = None
    if all_ok(b_fe3o4, b_fe2o3, b_feo, b_tfe, hm_fe, mw_o, mw_fe3o4, mw_fe2o3, mw_feo):
        if b_tfe > 0.0 and mw_fe3o4 > 0.0 and mw_fe2o3 > 0.0 and mw_feo > 0.0:
            o_per_fe = (
                b_fe3o4 * (4.0 * mw_o / mw_fe3o4)
                + b_fe2o3 * (3.0 * mw_o / mw_fe2o3)
                + b_feo * (mw_o / mw_feo)
            ) / b_tfe
            o_ferrous = o_per_fe * (hm_fe / 100.0)

    p_hm = safe_div(or_val, o_ferrous)

    cm = None
    if all_ok(p_hm, hm_si, hm_mn, hm_p, mw_c, mw_si, mw_mn, mw_p):
        if mw_si > 0.0 and mw_mn > 0.0 and mw_p > 0.0:
            cm = p_hm * (
                hm_si * 2.0 * mw_c / mw_si
                + hm_mn * mw_c / mw_mn
                + hm_p * 5.0 * mw_c / (2.0 * mw_p)
            ) / 100.0

    cs = None
    if all_ok(cg, ob, mw_c, mw_o, cm) and mw_o > 0.0:
        cs = cg - ob * (mw_c / mw_o) - cm

    csl = (cs / p_hm * 1000.0) if all_ok(cs, p_hm) and abs(p_hm) > 1e-9 else None

    # ------------------------------------------------------------------
    # 44-52: Heat Flux Ratios, O/Fe, Carbon Rate, Tuyere Vel & Charging
    # ------------------------------------------------------------------
    hfr1 = None
    if all_ok(
        cp_coke, coke_rate, cp_ore, ore_rate,
        cp_h2, tg_h2, cp_co, tg_co, cp_co2, tg_co2, cp_n2, tg_n2, tg_nm3_thm,
    ):
        cp_gas_det = (
            cp_h2 * (tg_h2 / 100.0)
            + cp_co * (tg_co / 100.0)
            + cp_co2 * (tg_co2 / 100.0)
            + cp_n2 * (tg_n2 / 100.0)
        )
        hfr1 = safe_div(cp_coke * coke_rate + cp_ore * ore_rate, cp_gas_det * tg_nm3_thm)

    hfr2 = None
    if all_ok(cp_coke, coke_rate, cp_ore, ore_rate, cp_gas, tg_nm3_thm):
        hfr2 = safe_div(cp_coke * coke_rate + cp_ore * ore_rate, cp_gas * tg_nm3_thm)

    ofe_sinter = None
    if all_ok(sinter_fe, sinter_feo, mw_fe, mw_feo) and sinter_fe > 0.0 and mw_feo > 0.0:
        fe_from_feo = sinter_feo * (mw_fe / mw_feo)
        ofe_sinter = ((sinter_fe - fe_from_feo) * 1.5 + fe_from_feo) / sinter_fe

    ofe_top = None
    if all_ok(ofe_sinter, sinter_pct, ore_ofe, hm_fe_kg, dri_rate, dri_fe) and hm_fe_kg > 0.0:
        sn_f = sinter_pct / 100.0
        ofe_top = (
            (ofe_sinter * sn_f + ore_ofe * (1.0 - sn_f))
            * (hm_fe_kg - dri_rate * (dri_fe / 100.0))
            / hm_fe_kg
        )

    carbon_rate_52 = None
    if all_ok(coke_rate, coke_ash, coke_vm, coal_rate, coal_c):
        carbon_rate_52 = (
            coke_rate * ((100.0 - coke_ash - coke_vm) / 100.0)
            + coal_rate * (coal_c / 100.0)
        )

    tuyere_vel = None
    if all_ok(cb_wet_th, o2_flow, hbt, hbp_bar, num_tuyeres, tuyere_dia):
        if num_tuyeres > 0.0 and tuyere_dia > 0.0 and (1.0 + hbp_bar) > 0.0:
            total_blast_hr = cb_wet_th * 1000.0 + o2_flow
            total_area = num_tuyeres * (pi_val * (tuyere_dia ** 2) / 4.0)
            tuyere_vel = (
                (total_blast_hr / 3600.0)
                * ((hbt + t0_k) / t0_k)
                / (1.0 + hbp_bar)
                / total_area
            )

    prod_semi = None
    if all_ok(burden_res["hm_ton"], semi_ch_batch) and semi_ch_batch > 0.0:
        prod_semi = burden_res["hm_ton"] / semi_ch_batch

    spwr = None
    if all_ok(dry_wind_nm3, semi_ch_hr, prod_semi):
        spwr = safe_div(dry_wind_nm3, semi_ch_hr * prod_semi)

    ch_coke_rate = None
    if all_ok(lump_coke_batch, lump_dry, nut_coke_batch, nut_dry, prod_semi, semi_ch_batch):
        ch_coke_rate = safe_div(
            lump_coke_batch * lump_dry + nut_coke_batch * nut_dry,
            prod_semi * semi_ch_batch,
        )

    # ------------------------------------------------------------------
    # Live Rist Operating Line Coordinates (Feeds Bonus Chart 9)
    # ------------------------------------------------------------------
    rist = {}
    if all_ok(ofe_top, eta_co, active_c_mol_fe, moles_o_blast_fe):
        x_top = 1.0 + (eta_co / 100.0)
        y_top = ofe_top
        y_blast = -moles_o_blast_fe
        slope_act = active_c_mol_fe if active_c_mol_fe > 0.0 else safe_div(y_top - y_blast, x_top)
        y_at_x1 = y_top - slope_act * (x_top - 1.0) if slope_act is not None else 0.35
        rist = {
            "x_a": 0.0,
            "y_a": y_blast,
            "x_top": x_top,
            "y_top": y_top,
            "y_x1": y_at_x1,
            "slope": slope_act,
            "x_w": 1.295,
            "y_w": 1.05,
            "direct_red_o_fe": max(0.0, y_at_x1) if y_at_x1 is not None else None,
        }

    # Structured ABP data (Feeds Bonus Chart 10 & Shift Advisor)
    abp_profile = {
        "p_vals": p_vals,
        "c_vals": c_vals,
        "m_vals": m_vals,
        "avg": avg_abp,
        "p_avg": (sum(p_vals) / len(p_vals)) if p_vals else None,
        "c_avg": (sum(c_vals) / len(c_vals)) if c_vals else None,
        "m_avg": (sum(m_vals) / len(m_vals)) if m_vals else None,
        "p1": safe_opt_float(abp.get("p1")),
        "p2": safe_opt_float(abp.get("p2")),
        "c1": safe_opt_float(abp.get("c1")),
        "m_slots": [(f"M{i}", safe_opt_float(abp.get(f"m{i}"))) for i in range(1, 13)],
    }

    vals = {
        "r01": raft, "r02": dry_wind_th, "r03": bgv_th_min,
        "r04": vol_co_th, "r05": vol_h2_th, "r06": vol_n2_th,
        "r07": o2_enr, "r_hum": total_hum,
        "r08": perm_k, "r09": melt_cap, "r10": mwi, "r11": pwi, "r12": cwi,
        "r13": norm_fuel, "r14": active_c_mol_fe, "r15": moles_o_blast_fe,
        "r16": h2_tg_mol_fe, "r17": tg_kmol_mol_fe, "r18": tg_nm3_mol_fe,
        "r19": coke_kmol_fe, "r20": ore_kmol_fe, "r21": tfr, "r22": f_val,
        "r23": eta_co, "r24": tg_vol_hr, "r_n2": tg_n2, "r25": alpha_beta,
        "r26": h2_input, "r27": h2_output, "r28": eta_h2,
        "r29": c_sat, "r30": delta_c, "r31": dci,
        "r32": tg_nm3_thm, "r33": vt, "r34": cg, "r35": ot, "r36": tg_h2o_pct,
        "r37": ob, "r38": or_val, "r39": o_ferrous, "r40": p_hm,
        "r41": cm, "r42": cs, "r43": csl,
        "r44": hfr1, "r45": hfr2, "r46": ofe_sinter, "r47": ofe_top,
        "r48": carbon_rate_52, "r49": tuyere_vel, "r50": spwr,
        "r51": prod_semi, "r52": ch_coke_rate,
    }

    return {
        "vals": vals,
        "abp_profile": abp_profile,
        "abp_counts": {"m": len(m_vals), "p": len(p_vals), "c": len(c_vals)},
        "rist": rist,
        "dry_wind_nm3": dry_wind_nm3,
    }


# ==============================================================================
# PART 4: 3-CYCLE BLT PHYSICS, 8-LAYER HOPPER DISCHARGE, ERGUN GAS & DRIFT ENGINE
# ==============================================================================
def parse_hopper_layers(raw_text):
    """
    Parse bottom-to-top receiving hopper layers: e.g. 'S:4854, P:2210, O:1280, ...'
    Accepts S/Sinter, P/Pellet, O/Ore/I/Iron (case-insensitive) with weight in kg.
    """
    alias_map = {
        "s": "sinter", "sin": "sinter", "sinter": "sinter",
        "p": "pellet", "pel": "pellet", "pellet": "pellet", "pellets": "pellet",
        "o": "iron_ore", "ore": "iron_ore", "i": "iron_ore", "iron": "iron_ore",
        "ironore": "iron_ore", "iron_ore": "iron_ore", "io": "iron_ore", "lump": "iron_ore",
    }
    layers = []
    for token in str(raw_text).replace("\n", ",").split(","):
        token = token.strip()
        if not token:
            continue
        sep = ":" if ":" in token else ("=" if "=" in token else ("-" if "-" in token else None))
        if sep is None:
            raise ValueError(f"Invalid hopper layer '{token}'. Use format S:4854, P:2210, O:1280.")
        m_str, w_str = token.split(sep, 1)
        m_key = alias_map.get(m_str.strip().lower().replace(" ", ""))
        if m_key is None:
            raise ValueError(f"Unknown material '{m_str.strip()}'. Use S (Sinter), P (Pellet), or O (Ore).")
        kg = float(w_str.strip())
        if not math.isfinite(kg) or kg <= 0.0:
            raise ValueError(f"Layer weight in '{token}' must be > 0 kg.")
        layers.append((m_key, kg))
    if not layers:
        raise ValueError("Hopper Layers cannot be empty in Custom Layers mode.")
    return layers


def summarize_hopper_layers(layers):
    """Return total mass (kg), per-component totals (kg), and component mass shares."""
    totals = {"sinter": 0.0, "pellet": 0.0, "iron_ore": 0.0}
    for k, kg in layers:
        totals[k] += kg
    total_kg = sum(totals.values())
    shares = {k: (totals[k] / total_kg if total_kg > 0.0 else 0.0) for k in totals}
    return total_kg, totals, shares


def parse_blt_chart(raw_text, mat_name, min_ang, max_ang):
    """Parse BLT distribution chart string like '38:2, 36:2, 34:1' into (angle, rotations) pairs."""
    pairs = []
    for token in str(raw_text).replace("\n", ",").split(","):
        token = token.strip()
        if not token:
            continue
        sep = ":" if ":" in token else ("-" if "-" in token else None)
        if sep is None:
            raise ValueError(f"Invalid {mat_name} entry '{token}'. Use angle:rotations (e.g. 38:2).")
        a_str, r_str = token.split(sep, 1)
        ang, rot = float(a_str.strip()), float(r_str.strip())
        if not (math.isfinite(ang) and math.isfinite(rot)):
            raise ValueError(f"Non-numeric {mat_name} ring entry '{token}'.")
        if not (min_ang <= ang <= max_ang):
            raise ValueError(f"{mat_name} angle {ang:.1f} deg outside {min_ang:.0f}-{max_ang:.0f} deg.")
        if rot <= 0.0:
            raise ValueError(f"{mat_name} rotations in '{token}' must be > 0.")
        pairs.append((ang, rot))
    if not pairs:
        raise ValueError(f"{mat_name} ring chart cannot be empty.")
    return pairs


def auto_pellet_roll_index(sinter_pct, pellet_pct, ore_pct):
    """Automated Pellet Rolling Index (0-1) from Sinter/Pellet/Ore interlocking."""
    total = sinter_pct + pellet_pct + ore_pct
    if total <= 0.0 or pellet_pct <= 0.0:
        return 0.0
    f_s = sinter_pct / total
    f_o = ore_pct / total
    est = 0.92 - 0.72 * f_s - 0.48 * f_o
    return round(float(np.clip(est, 0.15, 0.95)), 2)


def auto_percolation_factor(sinter_pct, pellet_pct, ore_pct):
    """Automated coke-void percolation compaction factor (~0.92 to 0.96)."""
    total = sinter_pct + pellet_pct + ore_pct
    if total <= 0.0:
        return 0.94
    f_p = pellet_pct / total
    f_o = ore_pct / total
    return float(np.clip(0.955 - 0.035 * f_p - 0.015 * f_o, 0.915, 0.960))


def auto_bfg_viscosity(top_temp_c):
    """Automated BFG dynamic viscosity (Pa*s) via Sutherland scaling."""
    t_k = max(200.0, top_temp_c + 273.15)
    return 1.66e-5 * ((t_k / 273.15) ** 1.5) * ((273.15 + 115.0) / (t_k + 115.0))


def estimate_charge_height_m(throat_dia, coke_t, fer_t, s_pct, p_pct, o_pct):
    """Automated percolation-adjusted height (m) of one complete Coke + Ferrous charge."""
    pct_sum = s_pct + p_pct + o_pct
    if throat_dia <= 0.0 or pct_sum <= 0.0 or coke_t <= 0.0 or fer_t <= 0.0:
        return 0.0
    area = np.pi * (throat_dia ** 2) / 4.0
    v_coke = (coke_t * 1000.0) / MATERIAL_SPECS["coke"]["bulk_density"]
    fs, fp, fo = s_pct / pct_sum, p_pct / pct_sum, o_pct / pct_sum
    v_fer = (fer_t * 1000.0) * (
        fs / MATERIAL_SPECS["sinter"]["bulk_density"]
        + fp / MATERIAL_SPECS["pellet"]["bulk_density"]
        + fo / MATERIAL_SPECS["iron_ore"]["bulk_density"]
    )
    return auto_percolation_factor(s_pct, p_pct, o_pct) * (v_coke + v_fer) / area


def find_compensated_angle(target_r, sweep_angles, drift_radii):
    """Find chute angle under drifted stockline that reproduces target_r before wall hit."""
    ang_m = [float(sweep_angles[0])]
    rad_m = [float(drift_radii[0])]
    for a, r in zip(sweep_angles[1:], drift_radii[1:]):
        if r >= rad_m[-1] + 1e-5:
            ang_m.append(float(a))
            rad_m.append(float(r))
        elif r < rad_m[-1] - 0.02:
            break
    if len(ang_m) < 2 or target_r <= rad_m[0]:
        return ang_m[0]
    if target_r >= rad_m[-1]:
        return ang_m[-1]
    return float(np.interp(target_r, rad_m, ang_m))


def calculate_bfg_properties(f_cfg):
    """Auto-compute BFG flow, superficial velocity (m/s), density, viscosity & throat area."""
    bfg_flow = f_cfg["blast_volume"] * f_cfg["bfg_blast_ratio"]
    t_k = max(200.0, f_cfg["top_temp"] + 273.15)
    p_abs_kpa = 101.325 + max(0.0, f_cfg["top_pressure"]) * 100.0

    rho_g_actual = 1.32 * (273.15 / t_k) * (p_abs_kpa / 101.325)
    mu_g = auto_bfg_viscosity(f_cfg["top_temp"])
    q_actual = (bfg_flow / 3600.0) * (t_k / 273.15) * (101.325 / p_abs_kpa)
    throat_area = np.pi * (f_cfg["furnace_throat_dia"] ** 2) / 4.0
    v_gas_mean = q_actual / max(throat_area, 1e-9)
    return v_gas_mean, rho_g_actual, mu_g, bfg_flow, q_actual, throat_area


def build_coupled_material(shares, mats, d_throat):
    """Auto-blend chute friction, drag, size, density, and stream spread for a ferrous ring."""
    keys = ("sinter", "pellet", "iron_ore")
    mu_eff = sum(shares[k] * mats[k]["chute_friction"] for k in keys)
    ret_eff = sum(shares[k] * mats[k]["impact_retention"] for k in keys)
    cd_eff = sum(shares[k] * mats[k]["drag_cd"] for k in keys)
    ew_eff = sum(shares[k] * mats[k]["wall_restitution"] for k in keys)
    dp_eff = sum(shares[k] * mats[k]["particle_diameter"] for k in keys)
    denom_rho = sum(shares[k] / mats[k]["particle_density"] for k in keys if shares[k] > 0.0)
    rho_p_eff = (1.0 / denom_rho) if denom_rho > 0.0 else 3500.0
    sig_eff = max(
        0.08,
        (0.026 * shares["sinter"] + 0.029 * shares["pellet"] + 0.025 * shares["iron_ore"]) * d_throat,
    )
    return {
        "name": "Mixed Ferrous",
        "particle_diameter": max(dp_eff, 0.005),
        "particle_density": rho_p_eff,
        "chute_friction": mu_eff,
        "impact_retention": ret_eff,
        "drag_cd": cd_eff,
        "wall_restitution": ew_eff,
        "stream_spread_sigma": sig_eff,
    }


def compute_ring_discharge_plan(ring_rotations, mix_cfg, mats):
    """
    Map bottom-to-top Receiving Hopper -> Top Bunker layers onto chute rings by
    volumetric MFG discharge with funnel-flow boundary mixing (~5.5% vol sigma),
    strictly conserving exact Sinter, Pellet, and Iron Ore masses via IPF.
    """
    keys = ("sinter", "pellet", "iron_ore")
    n_rings = len(ring_rotations)
    rot_arr = np.array(ring_rotations, dtype=float)
    ring_v_fracs = rot_arr / max(float(np.sum(rot_arr)), 1e-12)

    order_name = mix_cfg["bunker_order"]
    total_mass_kg = mix_cfg["total_mass_kg"]
    tot_shares = mix_cfg["shares"]

    if order_name == "Custom Layers" and mix_cfg.get("hopper_layers"):
        layer_stack = mix_cfg["hopper_layers"]
    elif order_name == "Blended":
        layer_stack = None
    else:
        seq_map = {
            "Sinter-Ore-Pel": ("sinter", "iron_ore", "pellet"),
            "Pel-Sinter-Ore": ("pellet", "sinter", "iron_ore"),
            "Ore-Sinter-Pel": ("iron_ore", "sinter", "pellet"),
        }
        seq = seq_map.get(order_name, ("sinter", "iron_ore", "pellet"))
        layer_stack = [(k, total_mass_kg * tot_shares[k]) for k in seq if tot_shares[k] > 0.0]

    # Case A: Perfectly Uniform Blended Charge
    if layer_stack is None:
        tot_vols = {k: (total_mass_kg * tot_shares[k]) / mats[k]["bulk_density"] for k in keys}
        tot_v = sum(tot_vols.values())
        ring_plans = []
        for rf in ring_v_fracs:
            c_m = {k: total_mass_kg * tot_shares[k] * rf for k in keys}
            c_v = {k: tot_vols[k] * rf for k in keys}
            m_ring = sum(c_m.values())
            ring_plans.append({
                "comp_masses": c_m,
                "comp_vols": c_v,
                "mass_kg": m_ring,
                "vol_m3": tot_v * rf,
                "ring_shares": {k: c_m[k] / max(m_ring, 1e-9) for k in keys},
            })
        hopper_bars = [(1, "blended", 1.0, total_mass_kg)]
        return ring_plans, hopper_bars

    # Case B: Layered Discharge (Custom 1..N Receiving Hopper Stack or Preset Sequence)
    layer_vols = [(k, kg, kg / mats[k]["bulk_density"]) for k, kg in layer_stack]
    total_v = max(sum(v for _, _, v in layer_vols), 1e-12)
    target_v = np.array([sum(v for k, _, v in layer_vols if k == key) for key in keys], dtype=float)
    target_v_fracs = target_v / total_v

    hopper_bars = [(idx, k, v / total_v, kg) for idx, (k, kg, v) in enumerate(layer_vols, start=1)]

    n_grid = 400
    raw = {k: np.zeros(n_grid) for k in keys}
    v_cum = 0.0
    for idx_l, (k, _, v) in enumerate(layer_vols):
        i0 = int(round((v_cum / total_v) * n_grid))
        v_cum += v
        i1 = n_grid if idx_l == len(layer_vols) - 1 else min(n_grid, int(round((v_cum / total_v) * n_grid)))
        if i1 > i0:
            raw[k][i0:i1] = 1.0

    # Two-stage funnel-flow mixing kernel (Receiving Hopper -> Top Bunker -> MFG)
    half_w = 44
    kx = np.arange(-half_w, half_w + 1)
    kern = np.exp(-0.5 * (kx / 22.0) ** 2)
    kern /= np.sum(kern)

    smooth = {}
    for j, k in enumerate(keys):
        if target_v_fracs[j] > 1e-9:
            padded = np.pad(raw[k], half_w, mode="edge")
            smooth[k] = np.convolve(padded, kern, mode="valid") + 1e-5
        else:
            smooth[k] = np.zeros(n_grid)

    w_mat = np.zeros((n_rings, 3))
    cum_r = 0.0
    for i, rf in enumerate(ring_v_fracs):
        i0 = int(round(cum_r * n_grid))
        cum_r += rf
        i1 = n_grid if i == n_rings - 1 else max(i0 + 1, int(round(cum_r * n_grid)))
        row = np.array([float(np.mean(smooth[k][i0:i1])) for k in keys])
        r_sum = float(np.sum(row))
        if r_sum > 0.0:
            row /= r_sum
        w_mat[i, :] = rf * row

    # Exact Iterative Proportional Fitting on volumes
    active = target_v_fracs > 1e-9
    for _ in range(25):
        col_sums = np.sum(w_mat, axis=0)
        for j in range(3):
            if active[j] and col_sums[j] > 1e-12:
                w_mat[:, j] *= target_v_fracs[j] / col_sums[j]
            else:
                w_mat[:, j] = 0.0
        row_sums = np.sum(w_mat, axis=1)
        for i in range(n_rings):
            if row_sums[i] > 1e-12:
                w_mat[i, :] *= ring_v_fracs[i] / row_sums[i]

    ring_plans = []
    for i in range(n_rings):
        c_v = {keys[j]: float(w_mat[i, j] * total_v) for j in range(3)}
        c_m = {k: c_v[k] * mats[k]["bulk_density"] for k in keys}
        m_ring = sum(c_m.values())
        v_ring = sum(c_v.values())
        ring_plans.append({
            "comp_masses": c_m,
            "comp_vols": c_v,
            "mass_kg": m_ring,
            "vol_m3": v_ring,
            "ring_shares": {k: c_m[k] / max(m_ring, 1e-9) for k in keys},
        })
    return ring_plans, hopper_bars


def simulate_chute_exit(angle_deg, f_cfg, m_cfg):
    """RK4 solver for material sliding velocity along the rotating BLT chute."""
    alpha = np.radians(angle_deg)
    sin_a, cos_a = np.sin(alpha), np.cos(alpha)
    ch_len = f_cfg["chute_length"]
    omega = 2.0 * np.pi * f_cfg["chute_rpm"] / 60.0
    mu = m_cfg["chute_friction"]

    v_in = np.sqrt(2.0 * G * f_cfg["initial_drop_height"])
    s = 0.0
    v = max(0.2, m_cfg["impact_retention"] * v_in * cos_a)

    def accel(s_val, v_val):
        a_drive = G * cos_a + (omega ** 2) * s_val * (sin_a ** 2)
        a_norm = max(0.0, G * sin_a - (omega ** 2) * s_val * sin_a * cos_a)
        a_coriolis = 2.0 * omega * abs(v_val) * sin_a
        return a_drive - mu * (a_norm + a_coriolis)

    dt = 0.006
    for _ in range(1500):
        k1_s, k1_v = v, accel(s, v)
        k2_s, k2_v = v + 0.5 * dt * k1_v, accel(s + 0.5 * dt * k1_s, v + 0.5 * dt * k1_v)
        k3_s, k3_v = v + 0.5 * dt * k2_v, accel(s + 0.5 * dt * k2_s, v + 0.5 * dt * k2_v)
        k4_s, k4_v = v + dt * k3_v, accel(s + dt * k3_s, v + dt * k3_v)

        s_next = s + (dt / 6.0) * (k1_s + 2.0 * k2_s + 2.0 * k3_s + k4_s)
        v_next = v + (dt / 6.0) * (k1_v + 2.0 * k2_v + 2.0 * k3_v + k4_v)

        if s_next >= ch_len:
            frac = (ch_len - s) / max(s_next - s, 1e-9)
            return max(0.5, v + frac * (v_next - v))
        if v_next <= 1e-3:
            return max(0.5, v)

        s, v = s_next, v_next

    return max(0.5, v)


def simulate_free_fall(
    angle_deg, f_cfg, m_cfg,
    r_grid=None, base_h=None, v_gas_radial=None,
    h_stock_override=None, include_bfg_drag=True
):
    """Pure-NumPy 3D RK4 free-fall trajectory with radial BFG velocity profile & wall rebound."""
    alpha = np.radians(angle_deg)
    sin_a, cos_a = np.sin(alpha), np.cos(alpha)
    ch_len = f_cfg["chute_length"]
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    h_stock = h_stock_override if h_stock_override is not None else f_cfg["pivot_to_stockline"]
    omega = 2.0 * np.pi * f_cfg["chute_rpm"] / 60.0

    v_gas_mean, rho_g, _, _, _, _ = calculate_bfg_properties(f_cfg)
    if not include_bfg_drag:
        v_gas_mean, rho_g = 0.0, 0.0
        v_gas_radial = None

    d_p = m_cfg["particle_diameter"]
    rho_p = m_cfg["particle_density"]
    cd = m_cfg.get("drag_cd", 0.65)
    drag_coeff = 0.75 * cd * rho_g / max(rho_p * d_p, 1e-9)
    g_eff = G * (1.0 - rho_g / max(rho_p, 1e-9))

    v_exit = simulate_chute_exit(angle_deg, f_cfg, m_cfg)
    x0 = min(ch_len * sin_a, r_throat - 1e-3)
    z0 = ch_len * cos_a

    n_grid = len(r_grid) if r_grid is not None else 0
    inv_dr = (n_grid / r_throat) if (n_grid > 0 and r_throat > 0.0) else 0.0

    def lookup_bin(r_val):
        idx = int(r_val * inv_dr)
        if idx < 0:
            return 0
        if idx >= n_grid:
            return n_grid - 1
        return idx

    def surface_z(r_val):
        if base_h is None or n_grid == 0:
            return h_stock
        return h_stock - float(base_h[lookup_bin(r_val)])

    def gas_vel(r_val):
        if v_gas_radial is None or n_grid == 0:
            return v_gas_mean
        return float(v_gas_radial[lookup_bin(r_val)])

    if z0 >= surface_z(x0):
        raise ValueError(
            f"{m_cfg['name']} chute tip hits burden surface at {angle_deg:.1f} deg. "
            "Increase Pivot-Zero SL or Operating SL."
        )

    state = np.array([
        x0, 0.0, z0,
        v_exit * sin_a, omega * ch_len * sin_a, v_exit * cos_a,
    ], dtype=float)

    def deriv(st):
        r_curr = float(np.hypot(st[0], st[1]))
        vg = gas_vel(r_curr)
        vx, vy, vz = st[3], st[4], st[5]
        vrz = vz + vg
        vmag = np.sqrt(vx * vx + vy * vy + vrz * vrz)
        return np.array([
            vx, vy, vz,
            -drag_coeff * vmag * vx,
            -drag_coeff * vmag * vy,
            g_eff - drag_coeff * vmag * vrz,
        ], dtype=float)

    r_pts = [x0]
    z_pts = [h_stock - z0]
    wall_hit = False
    v_impact = v_exit
    dt = 0.008

    for step in range(600):
        r_prev = float(np.hypot(state[0], state[1]))
        d_prev = state[2] - surface_z(r_prev)

        k1 = deriv(state)
        k2 = deriv(state + 0.5 * dt * k1)
        k3 = deriv(state + 0.5 * dt * k2)
        k4 = deriv(state + dt * k3)
        st_next = state + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

        r_next = float(np.hypot(st_next[0], st_next[1]))
        d_next = st_next[2] - surface_z(r_next)

        hit_w = (r_next >= r_throat) and (r_prev < r_throat)
        hit_s = (d_next >= 0.0)

        f_w = (r_throat - r_prev) / max(r_next - r_prev, 1e-9) if hit_w else 2.0
        f_s = (-d_prev) / max(d_next - d_prev, 1e-9) if hit_s else 2.0

        if hit_w and f_w < f_s:
            wall_hit = True
            st_w = state + f_w * (st_next - state)
            rw = max(float(np.hypot(st_w[0], st_w[1])), 1e-9)
            ur_x, ur_y = st_w[0] / rw, st_w[1] / rw

            vxw, vyw, vzw = st_w[3], st_w[4], st_w[5]
            v_rad = vxw * ur_x + vyw * ur_y
            vt_x = vxw - v_rad * ur_x
            vt_y = vyw - v_rad * ur_y

            e_w = m_cfg.get("wall_restitution", 0.20)
            v_rad_new = -e_w * abs(v_rad)
            state = np.array([
                (r_throat - 1e-4) * ur_x,
                (r_throat - 1e-4) * ur_y,
                st_w[2],
                v_rad_new * ur_x + 0.7 * vt_x,
                v_rad_new * ur_y + 0.7 * vt_y,
                0.85 * vzw,
            ], dtype=float)
            r_pts.append(r_throat)
            z_pts.append(h_stock - st_w[2])
            continue

        if hit_s:
            st_s = state + np.clip(f_s, 0.0, 1.0) * (st_next - state)
            r_hit = min(float(np.hypot(st_s[0], st_s[1])), r_throat)
            v_impact = float(np.sqrt(st_s[3] ** 2 + st_s[4] ** 2 + st_s[5] ** 2))
            r_pts.append(r_hit)
            z_pts.append(h_stock - st_s[2])
            break

        state = st_next
        if step % 2 == 0:
            r_pts.append(min(r_next, r_throat))
            z_pts.append(h_stock - state[2])

    return {
        "angle": angle_deg,
        "v_exit": v_exit,
        "v_impact": v_impact,
        "r_tip": x0,
        "z_tip_elev": h_stock - z0,
        "r_path": np.array(r_pts),
        "z_elev": np.array(z_pts),
        "drop_radius": min(float(r_pts[-1]), r_throat),
        "wall_hit": wall_hit,
    }


def relax_single_layer(layer_vol, base_h, bin_areas, dr, repose_deg, iterations=240):
    """Volume-conserving repose-angle relaxation for Coke layer over arbitrary base contour."""
    vol = layer_vol.copy()
    max_dh = dr * np.tan(np.radians(repose_deg))
    n = len(vol)
    inv_area_sum = (1.0 / bin_areas[:-1]) + (1.0 / bin_areas[1:])
    h_arr = base_h + (vol / bin_areas)

    for it in range(iterations):
        max_shift = 0.0
        indices = range(n - 1) if (it % 2 == 0) else range(n - 2, -1, -1)
        for k in indices:
            diff = h_arr[k] - h_arr[k + 1]
            if diff > max_dh and vol[k] > 1e-12:
                dv = min((diff - max_dh) / inv_area_sum[k], vol[k])
                vol[k] -= dv
                vol[k + 1] += dv
                h_arr[k] -= dv / bin_areas[k]
                h_arr[k + 1] += dv / bin_areas[k + 1]
                if dv > max_shift:
                    max_shift = dv
            elif -diff > max_dh and vol[k + 1] > 1e-12:
                dv = min((-diff - max_dh) / inv_area_sum[k], vol[k + 1])
                vol[k + 1] -= dv
                vol[k] += dv
                h_arr[k + 1] -= dv / bin_areas[k + 1]
                h_arr[k] += dv / bin_areas[k]
                if dv > max_shift:
                    max_shift = dv
        if max_shift < 1e-7:
            break

    return vol, vol / bin_areas


def relax_mixed_ferrous_layer(
    vol_sinter, vol_pellet, vol_ore, base_h, bin_areas, dr,
    sinter_repose, pellet_repose, ore_repose,
    sinter_frac, ore_frac, pellet_roll_idx, iterations=180
):
    """Volume-conserving relaxation of a ferrous ring with spherical pellet rolling."""
    vs = vol_sinter.copy()
    vo = vol_ore.copy()

    if (sinter_frac + ore_frac) <= 1e-6:
        lock_frac = 0.0 if pellet_roll_idx > 0.0 else 1.0
    else:
        lock_frac = (1.0 - pellet_roll_idx) + pellet_roll_idx * 0.25 * (sinter_frac + 0.5 * ore_frac)
        lock_frac = float(np.clip(lock_frac, 0.0, 1.0))

    vp_mob = vol_pellet * (1.0 - lock_frac)
    vp_lock = vol_pellet * lock_frac

    theta_p_dyn = max(12.0, pellet_repose - 6.0 * pellet_roll_idx)
    max_dh_p = dr * np.tan(np.radians(theta_p_dyn))
    max_dh_o = dr * np.tan(np.radians(ore_repose))

    n = len(vs)
    inv_area_sum = (1.0 / bin_areas[:-1]) + (1.0 / bin_areas[1:])
    h_arr = base_h + (vs + vo + vp_mob + vp_lock) / bin_areas

    for it in range(iterations):
        max_shift = 0.0
        indices = range(n - 1) if (it % 2 == 0) else range(n - 2, -1, -1)
        for k in indices:
            diff = h_arr[k] - h_arr[k + 1]
            if abs(diff) <= min(max_dh_p, max_dh_o, 1e-5):
                continue

            if diff > 0.0:
                hi, lo = k, k + 1
            else:
                hi, lo = k + 1, k
                diff = -diff

            ias = inv_area_sum[k]

            if diff > max_dh_p and vp_mob[hi] > 1e-12:
                dv = min(0.75 * (diff - max_dh_p) / ias, vp_mob[hi])
                vp_mob[hi] -= dv
                vp_mob[lo] += dv
                h_arr[hi] -= dv / bin_areas[hi]
                h_arr[lo] += dv / bin_areas[lo]
                diff = h_arr[hi] - h_arr[lo]
                if dv > max_shift:
                    max_shift = dv

            if diff > max_dh_o and vo[hi] > 1e-12:
                dv = min(0.65 * (diff - max_dh_o) / ias, vo[hi])
                vo[hi] -= dv
                vo[lo] += dv
                h_arr[hi] -= dv / bin_areas[hi]
                h_arr[lo] += dv / bin_areas[lo]
                diff = h_arr[hi] - h_arr[lo]
                if dv > max_shift:
                    max_shift = dv

            v_bulk = vs[hi] + vp_lock[hi]
            if v_bulk > 1e-12:
                theta_lock = (vs[hi] * sinter_repose + vp_lock[hi] * pellet_repose) / v_bulk
                max_dh_lock = dr * np.tan(np.radians(theta_lock))
                if diff > max_dh_lock:
                    dv_tot = min(0.65 * (diff - max_dh_lock) / ias, v_bulk)
                    fs = vs[hi] / v_bulk
                    dvs = dv_tot * fs
                    dvpl = dv_tot - dvs
                    vs[hi] -= dvs
                    vs[lo] += dvs
                    vp_lock[hi] -= dvpl
                    vp_lock[lo] += dvpl
                    h_arr[hi] -= dv_tot / bin_areas[hi]
                    h_arr[lo] += dv_tot / bin_areas[lo]
                    if dv_tot > max_shift:
                        max_shift = dv_tot

        if max_shift < 1e-7:
            break

    return vs, vp_mob + vp_lock, vo


def apply_coke_push(coke_vol, fer_impact_mom_areal, r_centers, base_h, bin_areas, dr, r_throat, coke_repose):
    """Momentum-driven inward Coke-Push (volume-conserving displacement)."""
    n = len(coke_vol)
    orig = coke_vol.copy()
    pushed = orig.copy()
    push_reach_m = float(np.clip(0.17 * r_throat, 0.30, 0.70))
    n_shift = max(2, int(round(push_reach_m / max(dr, 1e-6))))

    for k in range(1, n):
        if orig[k] <= 1e-12:
            continue
        frac = float(np.clip(0.18 * (fer_impact_mom_areal[k] / 4500.0) * (r_centers[k] / r_throat), 0.0, 0.28))
        dv = orig[k] * frac
        if dv <= 1e-12:
            continue
        pushed[k] -= dv
        j_start = max(0, k - n_shift)
        targets = np.arange(j_start, k)
        wts = np.linspace(0.5, 1.5, len(targets))
        wts /= np.sum(wts)
        pushed[targets] += dv * wts

    return relax_single_layer(pushed, base_h, bin_areas, dr, coke_repose, iterations=180)


def compute_ergun_gas_profile(vc, vs, vp, vo, bin_areas, q_actual, rho_g, mu_g, v_gas_mean, mats):
    """Radial bed voidage, harmonic particle size, and Ergun BFG velocity profile."""
    n = len(bin_areas)
    v_tot = vc + vs + vp + vo
    tot_sum = float(np.sum(v_tot))
    throat_area = float(np.sum(bin_areas))
    h_mean = max(tot_sum / max(throat_area, 1e-9), 0.1)

    avg_fc = float(np.sum(vc)) / max(tot_sum, 1e-9)
    avg_fs = float(np.sum(vs)) / max(tot_sum, 1e-9)
    avg_fp = float(np.sum(vp)) / max(tot_sum, 1e-9)
    avg_fo = float(np.sum(vo)) / max(tot_sum, 1e-9)

    valid = v_tot > 1e-6
    fc = np.where(valid, vc / np.maximum(v_tot, 1e-9), avg_fc)
    fs = np.where(valid, vs / np.maximum(v_tot, 1e-9), avg_fs)
    fp = np.where(valid, vp / np.maximum(v_tot, 1e-9), avg_fp)
    fo = np.where(valid, vo / np.maximum(v_tot, 1e-9), avg_fo)

    eps = (
        fc * mats["coke"]["voidage"]
        + fs * mats["sinter"]["voidage"]
        + fp * mats["pellet"]["voidage"]
        + fo * mats["iron_ore"]["voidage"]
        - 0.05 * fp * (fs + fo)
    )
    eps = np.clip(eps, 0.26, 0.50)

    inv_dp = (
        fc / mats["coke"]["particle_diameter"]
        + fs / mats["sinter"]["particle_diameter"]
        + fp / mats["pellet"]["particle_diameter"]
        + fo / mats["iron_ore"]["particle_diameter"]
    )
    dp = 1.0 / np.maximum(inv_dp, 1e-6)

    if q_actual <= 1e-6 or v_gas_mean <= 1e-6:
        return np.zeros(n), eps, dp

    a_erg = 150.0 * mu_g * ((1.0 - eps) ** 2) / ((eps ** 3) * (dp ** 2))
    b_erg = 1.75 * rho_g * (1.0 - eps) / ((eps ** 3) * dp)

    h_cyc = v_tot / bin_areas
    h_eff = np.maximum(0.65 * h_mean + 0.35 * h_cyc, 0.25 * h_mean)

    def flow_for_dp(dp_val):
        grad = dp_val / h_eff
        u = (-a_erg + np.sqrt(a_erg * a_erg + 4.0 * b_erg * grad)) / (2.0 * np.maximum(b_erg, 1e-12))
        return u, float(np.sum(u * bin_areas))

    dp_lo = 0.0
    dp_hi = max(float(np.max((a_erg * v_gas_mean + b_erg * (v_gas_mean ** 2)) * h_eff)) * 4.0, 10.0)
    while flow_for_dp(dp_hi)[1] < q_actual:
        dp_hi *= 2.0

    for _ in range(28):
        dp_mid = 0.5 * (dp_lo + dp_hi)
        if flow_for_dp(dp_mid)[1] < q_actual:
            dp_lo = dp_mid
        else:
            dp_hi = dp_mid

    u_raw, _ = flow_for_dp(0.5 * (dp_lo + dp_hi))
    u_sm = u_raw.copy()
    for _ in range(2):
        u_pad = np.pad(u_sm, 1, mode="edge")
        u_sm = 0.25 * u_pad[:-2] + 0.50 * u_pad[1:-1] + 0.25 * u_pad[2:]
    u_sm = np.clip(u_sm, 0.35 * v_gas_mean, 2.50 * v_gas_mean)
    q_curr = float(np.sum(u_sm * bin_areas))
    if q_curr > 1e-9:
        u_sm *= q_actual / q_curr

    return u_sm, eps, dp


def deposit_ferrous_sequentially(ring_deposits, surface_after_coke, bin_areas, dr, mats, allow_roll=True):
    """Deposit and relax each ferrous ring in discharge order (Ring 1 -> Ring N)."""
    n_bins = len(bin_areas)
    vs_tot = np.zeros(n_bins)
    vp_tot = np.zeros(n_bins)
    vo_tot = np.zeros(n_bins)
    curr_h = surface_after_coke.copy()

    for dep in ring_deposits:
        r_sh = dep["ring_shares"]
        roll_r = (
            auto_pellet_roll_index(r_sh["sinter"], r_sh["pellet"], r_sh["iron_ore"])
            if allow_roll else 0.0
        )
        vs_r, vp_r, vo_r = relax_mixed_ferrous_layer(
            dep["vol_s"], dep["vol_p"], dep["vol_o"],
            curr_h, bin_areas, dr,
            mats["sinter"]["angle_of_repose"],
            mats["pellet"]["angle_of_repose"],
            mats["iron_ore"]["angle_of_repose"],
            r_sh["sinter"], r_sh["iron_ore"],
            roll_r, iterations=140,
        )
        vs_tot += vs_r
        vp_tot += vp_r
        vo_tot += vo_r
        curr_h = curr_h + (vs_r + vp_r + vo_r) / bin_areas

    return vs_tot, vp_tot, vo_tot


def run_single_cycle(f_cfg, coke_cfg, mix_cfg, r_centers, bin_areas, dr, base_h, v_gas_radial, calc_refs=False):
    """Execute one complete Coke -> Coke-Push -> Sequential Layered Ferrous cycle."""
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    d_throat = f_cfg["furnace_throat_dia"]
    n_bins = len(r_centers)
    mats = mix_cfg["materials"]

    # 1. Charge Coke onto previous cycle's burden contour
    coke_rings = []
    coke_total_mass = 0.0
    coke_dump_s = 0.0
    coke_dep_vol = np.zeros(n_bins)
    sig_coke = coke_cfg["stream_spread_sigma"]
    rho_coke = coke_cfg["bulk_density"]

    for idx, (angle, rotations) in enumerate(coke_cfg["distribution_chart"], start=1):
        tr = simulate_free_fall(
            angle, f_cfg, coke_cfg,
            r_grid=r_centers, base_h=base_h, v_gas_radial=v_gas_radial, include_bfg_drag=True,
        )
        t_s = (rotations / f_cfg["chute_rpm"]) * 60.0
        m_kg = coke_cfg["material_flow_rate"] * t_s
        coke_total_mass += m_kg
        coke_dump_s += t_s

        r_d = tr["drop_radius"]
        w = (
            np.exp(-0.5 * ((r_centers - r_d) / sig_coke) ** 2)
            + np.exp(-0.5 * ((r_centers + r_d) / sig_coke) ** 2)
            + np.exp(-0.5 * ((2.0 * r_throat - r_centers - r_d) / sig_coke) ** 2)
        )
        w /= np.sum(w)
        coke_dep_vol += (m_kg * w) / rho_coke

        tr.update({"ring_no": idx, "rotations": rotations, "time_s": t_s, "mass_kg": m_kg})
        coke_rings.append(tr)

    for r in coke_rings:
        r["mass_pct"] = 100.0 * r["mass_kg"] / max(coke_total_mass, 1e-9)

    coke_vol_pre, h_coke_pre = relax_single_layer(
        coke_dep_vol, base_h, bin_areas, dr, coke_cfg["angle_of_repose"]
    )
    surface_after_coke_pre = base_h + h_coke_pre

    # 2. Map Receiving Hopper / Top Bunker layers onto Ferrous chute rings
    tot_shares = mix_cfg["shares"]
    ring_rots = [rot for _, rot in mix_cfg["distribution_chart"]]
    ring_plans, hopper_bars = compute_ring_discharge_plan(ring_rots, mix_cfg, mats)

    fer_rings = []
    ring_deposits = []
    fer_total_mass = 0.0
    fer_dump_s = 0.0
    fer_impact_mom_areal = np.zeros(n_bins)

    for idx, ((angle, rotations), plan) in enumerate(zip(mix_cfg["distribution_chart"], ring_plans), start=1):
        t_s = (rotations / f_cfg["chute_rpm"]) * 60.0
        m_kg = plan["mass_kg"]
        r_sh = plan["ring_shares"]
        fer_total_mass += m_kg
        fer_dump_s += t_s

        ring_mat = build_coupled_material(r_sh, mats, d_throat)
        tr = simulate_free_fall(
            angle, f_cfg, ring_mat,
            r_grid=r_centers, base_h=surface_after_coke_pre, v_gas_radial=v_gas_radial, include_bfg_drag=True,
        )
        r_d = tr["drop_radius"]
        sig_eff = ring_mat["stream_spread_sigma"]
        w = (
            np.exp(-0.5 * ((r_centers - r_d) / sig_eff) ** 2)
            + np.exp(-0.5 * ((r_centers + r_d) / sig_eff) ** 2)
            + np.exp(-0.5 * ((2.0 * r_throat - r_centers - r_d) / sig_eff) ** 2)
        )
        w /= np.sum(w)

        fer_impact_mom_areal += (m_kg * w * tr["v_impact"]) / bin_areas
        ring_deposits.append({
            "vol_s": plan["comp_vols"]["sinter"] * w,
            "vol_p": plan["comp_vols"]["pellet"] * w,
            "vol_o": plan["comp_vols"]["iron_ore"] * w,
            "ring_shares": r_sh,
        })

        tr.update({
            "ring_no": idx,
            "rotations": rotations,
            "time_s": t_s,
            "mass_kg": m_kg,
            "vol_m3": plan["vol_m3"],
            "comp_masses": plan["comp_masses"],
            "ring_shares": r_sh,
            "mu_ring": ring_mat["chute_friction"],
        })
        fer_rings.append(tr)

    for r in fer_rings:
        r["mass_pct"] = 100.0 * r["mass_kg"] / max(fer_total_mass, 1e-9)

    # 3. Apply Coke-Push under ferrous impact momentum
    coke_vol_post, h_coke_post = apply_coke_push(
        coke_vol_pre, fer_impact_mom_areal, r_centers, base_h, bin_areas, dr,
        r_throat, coke_cfg["angle_of_repose"],
    )
    surface_after_coke = base_h + h_coke_post

    # 4. Sequential Ring-by-Ring Ferrous Deposition & Rolling Relaxation
    vs, vp, vo = deposit_ferrous_sequentially(
        ring_deposits, surface_after_coke, bin_areas, dr, mats, allow_roll=True
    )

    mass_fer_nr = None
    blended_pellet_pct_ref = None
    if calc_refs:
        vs_nr, vp_nr, vo_nr = deposit_ferrous_sequentially(
            ring_deposits, surface_after_coke, bin_areas, dr, mats, allow_roll=False
        )
        mass_fer_nr = (
            vs_nr * mats["sinter"]["bulk_density"]
            + vp_nr * mats["pellet"]["bulk_density"]
            + vo_nr * mats["iron_ore"]["bulk_density"]
        )

        if mix_cfg["bunker_order"] != "Blended" and tot_shares["pellet"] > 0.0:
            blend_cfg = dict(mix_cfg)
            blend_cfg["bunker_order"] = "Blended"
            b_plans, _ = compute_ring_discharge_plan(ring_rots, blend_cfg, mats)
            b_mat = build_coupled_material(tot_shares, mats, d_throat)
            b_sig = b_mat["stream_spread_sigma"]
            b_deps = []
            for (ang, _), bp in zip(mix_cfg["distribution_chart"], b_plans):
                b_tr = simulate_free_fall(
                    ang, f_cfg, b_mat,
                    r_grid=r_centers, base_h=surface_after_coke_pre,
                    v_gas_radial=v_gas_radial, include_bfg_drag=True,
                )
                r_d = b_tr["drop_radius"]
                wb = (
                    np.exp(-0.5 * ((r_centers - r_d) / b_sig) ** 2)
                    + np.exp(-0.5 * ((r_centers + r_d) / b_sig) ** 2)
                    + np.exp(-0.5 * ((2.0 * r_throat - r_centers - r_d) / b_sig) ** 2)
                )
                wb /= np.sum(wb)
                b_deps.append({
                    "vol_s": bp["comp_vols"]["sinter"] * wb,
                    "vol_p": bp["comp_vols"]["pellet"] * wb,
                    "vol_o": bp["comp_vols"]["iron_ore"] * wb,
                    "ring_shares": bp["ring_shares"],
                })
            bvs, bvp, bvo = deposit_ferrous_sequentially(
                b_deps, surface_after_coke, bin_areas, dr, mats, allow_roll=True
            )
            bm_p = bvp * mats["pellet"]["bulk_density"]
            bm_tot = (
                bvs * mats["sinter"]["bulk_density"]
                + bm_p
                + bvo * mats["iron_ore"]["bulk_density"]
            )
            blended_pellet_pct_ref = np.where(
                (bm_tot / bin_areas) > 5.0,
                100.0 * bm_p / np.maximum(bm_tot, 1e-9),
                np.nan,
            )

    coke_mass_bin = coke_vol_post * rho_coke
    coke_push_center_t = float(
        np.sum((coke_vol_post - coke_vol_pre)[r_centers < 0.33 * r_throat]) * rho_coke / 1000.0
    )

    mass_s = vs * mats["sinter"]["bulk_density"]
    mass_p = vp * mats["pellet"]["bulk_density"]
    mass_o = vo * mats["iron_ore"]["bulk_density"]
    mass_fer = mass_s + mass_p + mass_o
    if mass_fer_nr is None:
        mass_fer_nr = mass_fer

    coke_res = {
        "name": "Coke",
        "rings": coke_rings,
        "total_mass_kg": coke_total_mass,
        "total_vol_m3": float(np.sum(coke_vol_post)),
        "dump_time_s": coke_dump_s,
        "flow_rate_kgs": coke_cfg["material_flow_rate"],
        "vol_bin": coke_vol_post,
        "h_layer": h_coke_post,
        "coke_push_center_t": coke_push_center_t,
        "bin_mass_kg": coke_mass_bin,
        "areal_mass_kg_m2": coke_mass_bin / bin_areas,
    }
    fer_res = {
        "name": "Mixed Ferrous",
        "coupled_mat": build_coupled_material(tot_shares, mats, d_throat),
        "shares": tot_shares,
        "bunker_order": mix_cfg["bunker_order"],
        "hopper_bars": hopper_bars,
        "pellet_roll_idx": mix_cfg["pellet_roll_idx"],
        "rings": fer_rings,
        "total_mass_kg": fer_total_mass,
        "total_vol_m3": float(np.sum(vs + vp + vo)),
        "dump_time_s": fer_dump_s,
        "flow_rate_kgs": fer_total_mass / max(fer_dump_s, 1e-6),
        "vol_sinter": vs,
        "vol_pellet": vp,
        "vol_iron_ore": vo,
        "h_sinter": vs / bin_areas,
        "h_pellet": vp / bin_areas,
        "h_iron_ore": vo / bin_areas,
        "h_layer": (vs + vp + vo) / bin_areas,
        "bin_mass_sinter": mass_s,
        "bin_mass_pellet": mass_p,
        "bin_mass_iron_ore": mass_o,
        "bin_mass_kg": mass_fer,
        "areal_mass_kg_m2": mass_fer / bin_areas,
        "areal_mass_noroll_kg_m2": mass_fer_nr / bin_areas,
        "blended_pellet_pct_ref": blended_pellet_pct_ref,
    }
    return coke_res, fer_res


def run_full_blt_simulation(f_cfg, coke_cfg, mix_cfg, n_bins=70, n_cycles=3):
    """Run 3-cycle steady-state BLT simulation with layered hopper discharge & Ergun gas feedback."""
    v_gas_mean, rho_g, mu_g, bfg_flow, q_actual, throat_area = calculate_bfg_properties(f_cfg)
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    wv = f_cfg["working_volume"]
    c_min = f_cfg["chute_min_angle"]
    c_max = f_cfg["chute_max_angle"]

    r_edges = np.linspace(0.0, r_throat, n_bins + 1)
    r_centers = 0.5 * (r_edges[:-1] + r_edges[1:])
    r_norm = r_centers / max(r_throat, 1e-9)
    dr = r_edges[1] - r_edges[0]
    bin_areas = np.pi * (r_edges[1:] ** 2 - r_edges[:-1] ** 2)

    base_h = np.zeros(n_bins)
    v_gas_radial = np.full(n_bins, v_gas_mean)
    eps_radial = np.full(n_bins, 0.40)
    dp_radial = np.full(n_bins, 0.025)
    coke_res = None
    fer_res = None

    for cyc in range(n_cycles):
        is_last = (cyc == n_cycles - 1)
        coke_res, fer_res = run_single_cycle(
            f_cfg, coke_cfg, mix_cfg, r_centers, bin_areas, dr, base_h, v_gas_radial, calc_refs=is_last
        )
        v_gas_radial, eps_radial, dp_radial = compute_ergun_gas_profile(
            coke_res["vol_bin"],
            fer_res["vol_sinter"],
            fer_res["vol_pellet"],
            fer_res["vol_iron_ore"],
            bin_areas, q_actual, rho_g, mu_g, v_gas_mean, mix_cfg["materials"],
        )
        if not is_last:
            top_surface = base_h + coke_res["h_layer"] + fer_res["h_layer"]
            mean_elev = float(np.sum(top_surface * bin_areas) / max(throat_area, 1e-9))
            base_h = top_surface - mean_elev

    coupled_mat = fer_res["coupled_mat"]

    # Automated Descent Rate & Dynamic Stockline Drift
    sh = mix_cfg["shares"]
    comp_factor = auto_percolation_factor(sh["sinter"], sh["pellet"], sh["iron_ore"])
    batch_vol_m3 = coke_res["total_vol_m3"] + fer_res["total_vol_m3"]
    eff_batch_vol_m3 = comp_factor * batch_vol_m3
    charge_h_eff = eff_batch_vol_m3 / max(throat_area, 1e-9)
    charges_per_hr = f_cfg["charges_per_hr"]
    hold_delay_min = f_cfg["hold_delay_min"]

    descent_m_hr = charges_per_hr * charge_h_eff
    descent_cm_min = (descent_m_hr * 100.0) / 60.0
    charges_in_wv = wv / max(eff_batch_vol_m3, 1e-6)
    retention_hr = charges_in_wv / max(charges_per_hr, 1e-6)

    total_dump_s = coke_res["dump_time_s"] + fer_res["dump_time_s"]
    dump_drop_m = descent_m_hr * (total_dump_s / 3600.0)
    hold_drift_m = descent_m_hr * (hold_delay_min / 60.0)

    if hold_delay_min > 0.0:
        active_drift_m = hold_drift_m
        drift_label = f"{hold_delay_min:.0f}m Hold"
    else:
        active_drift_m = dump_drop_m
        drift_label = f"{total_dump_s / 60.0:.1f}m Dump"

    h_drift = f_cfg["pivot_to_stockline"] + active_drift_m
    op_sl_drift = f_cfg["operating_sl"] + active_drift_m

    sweep_angles = np.linspace(c_min, c_max, 22)
    sweeps = {
        "coke": [
            simulate_free_fall(a, f_cfg, coke_cfg, r_grid=r_centers, v_gas_radial=v_gas_radial)["drop_radius"]
            for a in sweep_angles
        ],
        "ferrous": [
            simulate_free_fall(a, f_cfg, coupled_mat, r_grid=r_centers, v_gas_radial=v_gas_radial)["drop_radius"]
            for a in sweep_angles
        ],
        "ferrous_drift": [
            simulate_free_fall(
                a, f_cfg, coupled_mat, r_grid=r_centers, v_gas_radial=v_gas_radial, h_stock_override=h_drift
            )["drop_radius"]
            for a in sweep_angles
        ],
    }

    outer_ring = max(fer_res["rings"], key=lambda r: r["angle"])
    norm_outer_r = simulate_free_fall(
        outer_ring["angle"], f_cfg, coupled_mat, r_grid=r_centers, v_gas_radial=v_gas_radial
    )["drop_radius"]
    drift_outer_tr = simulate_free_fall(
        outer_ring["angle"], f_cfg, coupled_mat,
        r_grid=r_centers, v_gas_radial=v_gas_radial, h_stock_override=h_drift,
    )
    asc_angle = find_compensated_angle(norm_outer_r, sweep_angles, sweeps["ferrous_drift"])
    asc_trim = asc_angle - outer_ring["angle"]

    drift_info = {
        "charges_per_hr": charges_per_hr,
        "hold_delay_min": hold_delay_min,
        "comp_factor": comp_factor,
        "charge_h_eff": charge_h_eff,
        "descent_m_hr": descent_m_hr,
        "descent_cm_min": descent_cm_min,
        "retention_hr": retention_hr,
        "total_dump_min": total_dump_s / 60.0,
        "dump_drop_m": dump_drop_m,
        "hold_drift_m": hold_drift_m,
        "active_drift_m": active_drift_m,
        "drift_label": drift_label,
        "op_sl_drift": op_sl_drift,
        "angle": outer_ring["angle"],
        "r_normal": norm_outer_r,
        "r_drift": drift_outer_tr["drop_radius"],
        "wall_hit": drift_outer_tr["wall_hit"],
        "asc_angle": asc_angle,
        "asc_trim": asc_trim,
    }

    mean_oc = fer_res["total_mass_kg"] / max(coke_res["total_mass_kg"], 1e-9)
    coke_areal = coke_res["areal_mass_kg_m2"]
    fer_areal = fer_res["areal_mass_kg_m2"]

    oc_radial = np.where(coke_areal > 5.0, fer_areal / np.maximum(coke_areal, 1e-9), np.nan)
    oc_noroll = np.where(coke_areal > 5.0, fer_res["areal_mass_noroll_kg_m2"] / np.maximum(coke_areal, 1e-9), np.nan)

    fer_bin = fer_res["bin_mass_kg"]
    valid_fer = fer_areal > 5.0
    radial_pct = {
        "sinter": np.where(valid_fer, 100.0 * fer_res["bin_mass_sinter"] / np.maximum(fer_bin, 1e-9), np.nan),
        "pellet": np.where(valid_fer, 100.0 * fer_res["bin_mass_pellet"] / np.maximum(fer_bin, 1e-9), np.nan),
        "iron_ore": np.where(valid_fer, 100.0 * fer_res["bin_mass_iron_ore"] / np.maximum(fer_bin, 1e-9), np.nan),
    }

    zones = [
        ("Center", (r_norm >= 0.0) & (r_norm < 0.33)),
        ("Middle", (r_norm >= 0.33) & (r_norm < 0.67)),
        ("Wall", (r_norm >= 0.67) & (r_norm <= 1.0)),
    ]
    zone_stats = []
    for label, mask in zones:
        m_f = float(np.sum(fer_res["bin_mass_kg"][mask]))
        m_c = float(np.sum(coke_res["bin_mass_kg"][mask]))
        m_s = float(np.sum(fer_res["bin_mass_sinter"][mask]))
        m_p = float(np.sum(fer_res["bin_mass_pellet"][mask]))
        m_o = float(np.sum(fer_res["bin_mass_iron_ore"][mask]))
        z_area = float(np.sum(bin_areas[mask]))
        z_q = float(np.sum(v_gas_radial[mask] * bin_areas[mask]))
        zone_stats.append({
            "label": label,
            "fer_t": m_f / 1000.0,
            "coke_t": m_c / 1000.0,
            "oc": (m_f / m_c) if m_c > 1e-3 else np.nan,
            "sinter_pct": (100.0 * m_s / m_f) if m_f > 1e-3 else 0.0,
            "pellet_pct": (100.0 * m_p / m_f) if m_f > 1e-3 else 0.0,
            "ore_pct": (100.0 * m_o / m_f) if m_f > 1e-3 else 0.0,
            "gas_vel": z_q / max(z_area, 1e-9),
            "gas_share_pct": (100.0 * z_q / q_actual) if q_actual > 1e-6 else 0.0,
            "voidage_pct": 100.0 * float(np.sum(eps_radial[mask] * bin_areas[mask]) / max(z_area, 1e-9)),
        })

    blast_intensity = f_cfg["blast_volume"] / max(60.0 * wv, 1e-9)

    return {
        "f_cfg": f_cfg,
        "mix_cfg": mix_cfg,
        "bfg_flow": bfg_flow,
        "throat_area": throat_area,
        "v_gas_mean": v_gas_mean,
        "v_gas_radial": v_gas_radial,
        "eps_radial": eps_radial,
        "dp_radial": dp_radial,
        "rho_g": rho_g,
        "mu_g": mu_g,
        "blast_intensity": blast_intensity,
        "batch_vol_m3": batch_vol_m3,
        "charges_in_wv": charges_in_wv,
        "R_throat": r_throat,
        "r_centers": r_centers,
        "base_h": base_h,
        "coke_res": coke_res,
        "fer_res": fer_res,
        "sweep_angles": sweep_angles,
        "sweeps": sweeps,
        "drift_info": drift_info,
        "mean_oc": mean_oc,
        "oc_radial": oc_radial,
        "oc_noroll": oc_noroll,
        "radial_pct": radial_pct,
        "zone_stats": zone_stats,
    }


def build_blt_configs_from_unified(cfg, burden_res):
    """
    Build validated (f_cfg, coke_cfg, mix_cfg) directly from the unified app state
    and live Burden bridge — guaranteeing zero duplicate entry of Geometry, Blast,
    Charge Rate, Coke Batch, or Metallic Mix.
    """
    p = cfg["params"]
    bl = cfg["blast"]
    meta = cfg["meta"]
    blt = cfg["blt"]
    br = burden_res["bridge"]

    wv = safe_float(p.get("working_vol_m3", 581.0))
    d_throat = safe_float(p.get("throat_dia_m", 5.20))
    ch_len = safe_float(blt.get("chute_len", 2.0))
    c_min = safe_float(blt.get("chute_min", 5.0))
    c_max = safe_float(blt.get("chute_max", 40.0))
    rpm = safe_float(blt.get("chute_rpm", 8.0))
    pivot_zero = safe_float(blt.get("pivot_zero", 2.3))
    op_sl = safe_float(blt.get("op_stockline", 1.2))
    hold_min = safe_float(blt.get("hold_delay_min", 8.0))
    chg_hr = safe_float(meta.get("charge_rate_hr", 7.0))

    blast_vol = safe_float(bl.get("cold_blast_nm3hr", 130000.0))
    bfg_ratio = safe_float(bl.get("bfg_ratio", 1.35))
    top_temp = safe_float(bl.get("top_temp_c", 160.0))
    top_press = safe_float(bl.get("tgp_bar", 1.20))

    for name, val in (
        ("Working Vol", wv), ("Throat Dia", d_throat), ("Chute Length", ch_len),
        ("Chute RPM", rpm), ("Pivot-Zero SL", pivot_zero),
        ("Charge Rate", chg_hr), ("BFG Ratio", bfg_ratio),
    ):
        if val <= 0.0:
            raise ValueError(f"{name} must be > 0.")

    if not (0.0 <= c_min < c_max <= 80.0):
        raise ValueError("Chute Min/Max angles must satisfy 0 <= min < max <= 80 deg.")
    if op_sl < 0.0:
        raise ValueError("Operating SL (m) cannot be negative.")
    if not (0.0 <= hold_min <= 180.0):
        raise ValueError("Hold / Delay (min) must be between 0 and 180 min.")
    if blast_vol < 0.0 or top_press < 0.0 or top_temp <= -270.0:
        raise ValueError("Blast volume / Top pressure / Top temp out of physical range.")

    coke_batch_t = br["coke_batch_t"]
    if coke_batch_t <= 0.0:
        raise ValueError("Total Coke Batch from Burden must be > 0 t.")

    bunker_order = str(blt.get("bunker_order", "Custom Layers")).strip()
    if bunker_order not in BUNKER_ORDERS:
        bunker_order = "Custom Layers"

    hopper_layers = None
    if bunker_order == "Custom Layers":
        hopper_layers = parse_hopper_layers(blt.get("hopper_layers", ""))
        fer_total_kg, _, shares = summarize_hopper_layers(hopper_layers)
        if bool(blt.get("sync_with_burden", True)) and br["fer_batch_t"] > 0.0:
            scale = (br["fer_batch_t"] * 1000.0) / max(fer_total_kg, 1e-9)
            if abs(scale - 1.0) > 1e-4:
                hopper_layers = [(k, kg * scale) for k, kg in hopper_layers]
                fer_total_kg, _, shares = summarize_hopper_layers(hopper_layers)
        s_pct = shares["sinter"] * 100.0
        p_pct = shares["pellet"] * 100.0
        o_pct = shares["iron_ore"] * 100.0
    else:
        fer_total_kg = br["fer_batch_t"] * 1000.0
        if fer_total_kg <= 0.0:
            raise ValueError("Total Metallic Batch from Burden must be > 0 kg.")
        bs = br["blt_shares"]
        s_pct, p_pct, o_pct = bs["sinter_pct"], bs["pellet_pct"], bs["ore_pct"]
        pct_sum = s_pct + p_pct + o_pct
        if pct_sum <= 0.0:
            raise ValueError("Sinter + Pellet + Iron Ore mix must be > 0%.")
        shares = {"sinter": s_pct / pct_sum, "pellet": p_pct / pct_sum, "iron_ore": o_pct / pct_sum}

    coke_chart = parse_blt_chart(blt.get("coke_chart", ""), "Coke", c_min, c_max)
    fer_chart = parse_blt_chart(blt.get("fer_chart", ""), "Ferrous", c_min, c_max)

    coke_dump_s = (sum(r for _, r in coke_chart) / rpm) * 60.0
    coke_flow = (coke_batch_t * 1000.0) / max(coke_dump_s, 1e-6)

    f_cfg = {
        "working_volume": wv,
        "furnace_throat_dia": d_throat,
        "chute_length": ch_len,
        "chute_min_angle": c_min,
        "chute_max_angle": c_max,
        "chute_rpm": rpm,
        "pivot_to_zero_sl": pivot_zero,
        "operating_sl": op_sl,
        "pivot_to_stockline": pivot_zero + op_sl,
        "charges_per_hr": chg_hr,
        "hold_delay_min": hold_min,
        "blast_volume": blast_vol,
        "bfg_blast_ratio": bfg_ratio,
        "top_temp": top_temp,
        "top_pressure": top_press,
        "initial_drop_height": float(np.clip(0.45 * ch_len, 0.65, 1.40)),
    }

    coke_cfg = dict(MATERIAL_SPECS["coke"])
    coke_cfg.update({
        "distribution_chart": coke_chart,
        "material_flow_rate": coke_flow,
        "stream_spread_sigma": max(0.10, 0.032 * d_throat),
    })

    mix_cfg = {
        "distribution_chart": fer_chart,
        "total_mass_kg": fer_total_kg,
        "bunker_order": bunker_order,
        "hopper_layers": hopper_layers,
        "pellet_roll_idx": auto_pellet_roll_index(s_pct, p_pct, o_pct),
        "shares": shares,
        "materials": MATERIAL_SPECS,
    }
    return f_cfg, coke_cfg, mix_cfg


def run_blt_from_unified(cfg, burden_res):
    """Safe wrapper that returns (sim_data, None) or (None, error_message)."""
    try:
        f_cfg, coke_cfg, mix_cfg = build_blt_configs_from_unified(cfg, burden_res)
        return run_full_blt_simulation(f_cfg, coke_cfg, mix_cfg), None
    except Exception as exc:
        return None, str(exc)

# engine.py — Part 3 of 4 (Furnace Health Advisor, What-If Engine & BLT Charts 1-8)

# ==============================================================================
# PART 5: 0-100 FURNACE HEALTH SCORE, 14-RULE SHIFT ADVISOR & WHAT-IF ENGINE
# ==============================================================================
def _make_check(cid, group, name, value_str, target_str, status, weight, action=""):
    """Build a normalized rule-check dictionary for the Furnace Health Engine."""
    penalty_map = {"OK": 0.0, "WARN": 0.45 * weight, "CRIT": float(weight), "NA": 0.0}
    return {
        "id": cid,
        "group": group,
        "name": name,
        "value_str": value_str,
        "target_str": target_str,
        "status": status,          # "OK" | "WARN" | "CRIT" | "NA"
        "weight": float(weight),
        "penalty": penalty_map.get(status, 0.0),
        "action": action,
    }


def _status_from_band(val, low, high, warn_pad=0.0):
    """Evaluate a numeric value against [low, high] with optional inner warning margin."""
    if val is None or not math.isfinite(val):
        return "NA"
    if val < low or val > high:
        return "CRIT"
    if warn_pad > 0.0 and (val < low + warn_pad or val > high - warn_pad):
        return "WARN"
    return "OK"


def compute_furnace_health(cfg, burden_res, bf52_res, blt_data=None):
    """
    Evaluate 14 cross-engine rules spanning Burden, Slag, Hearth, Blast, ABP & BLT.
    Returns a 0-100 weighted Furnace Health Score, status grade, full audit table,
    and prioritized actionable shift recommendations.
    """
    p = cfg["params"]
    v = bf52_res.get("vals", {})
    abp = bf52_res.get("abp_profile", {})
    fr = burden_res.get("flux_rec", {})
    cl = burden_res["per_mat"]["limestone"]["wet"]
    cd = burden_res["per_mat"]["dolomite"]["wet"]
    cq = burden_res["per_mat"]["quartzite"]["wet"]

    b2_min = safe_float(p.get("b2_min", 1.08), 1.08)
    b2_max = safe_float(p.get("b2_max", 1.20), 1.20)
    mgo_min = safe_float(p.get("mgo_min", 6.50), 6.50)
    mgo_max = safe_float(p.get("mgo_max", 9.50), 9.50)
    al_max = safe_float(p.get("al2o3_max", 20.0), 20.0)
    s_max = safe_float(p.get("s_slag_max", 0.90), 0.90)
    alk_max = safe_float(p.get("alk_max", 5.50), 5.50)
    raft_min = safe_float(p.get("raft_min_c", 1950.0), 1950.0)
    raft_max = safe_float(p.get("raft_max_c", 2250.0), 2250.0)

    checks = []

    # 1. Burden Mass-Balance Integrity (Metallic Mix & 3x Sub-Blends == 100%)
    mix_err = abs(burden_res["mix_sum"] - 100.0)
    sub_errs = {
        c: abs(s - 100.0)
        for c, s in burden_res["sub_sums"].items()
        if c != "Met Coke" or cfg["meta"].get("coke_mode") == "By %"
    }
    bad_subs = [f"{c}:{burden_res['sub_sums'][c]:.1f}%" for c, e in sub_errs.items() if e > 0.1]
    if mix_err <= 0.1 and not bad_subs:
        st, act = "OK", ""
    elif mix_err <= 0.5 and len(bad_subs) <= 1 and all(e <= 0.5 for e in sub_errs.values()):
        st = "WARN"
        act = "Minor blend rounding drift; normalize metallic/sub-blend % to 100.0%."
    else:
        st = "CRIT"
        detail = f"Mix={burden_res['mix_sum']:.1f}%" + (f", {', '.join(bad_subs)}" if bad_subs else "")
        act = f"Fix batch share sums to exactly 100.0% ({detail})."
    checks.append(_make_check(
        1, "Burden", "Mix & Sub-Blend Sum",
        f"{burden_res['mix_sum']:.1f}%", "100.0%", st, 6, act,
    ))

    # 2. Slag Basicity B2 Window
    b2 = burden_res["b2"]
    b2_pad = 0.02 if (b2_max - b2_min) >= 0.08 else 0.0
    st = _status_from_band(b2, b2_min, b2_max, warn_pad=b2_pad)
    flux_hint = (
        f"Advisor trim: LS {fr.get('ls', 0)-cl:+.0f}, Dol {fr.get('dol', 0)-cd:+.0f}, "
        f"Qtz {fr.get('qtz', 0)-cq:+.0f} kg/ch."
    )
    if st == "CRIT":
        act = f"B2 {'below' if b2 < b2_min else 'above'} window ({b2:.3f}). {flux_hint}"
    elif st == "WARN":
        act = f"B2 near edge ({b2:.3f}). Monitor hot-metal [S] & [Si]. {flux_hint}"
    else:
        act = ""
    checks.append(_make_check(
        2, "Slag", "Basicity B2 (CaO/SiO2)",
        f"{b2:.3f}", f"{b2_min:.2f}-{b2_max:.2f}", st, 12, act,
    ))

    # 3. Slag MgO% Fluidity Window
    mgo = burden_res["mgo_pct"]
    st = _status_from_band(mgo, mgo_min, mgo_max, warn_pad=0.35 if (mgo_max - mgo_min) >= 1.5 else 0.0)
    if st != "OK":
        dir_txt = (
            "low (high viscosity/Al2O3 sensitivity)"
            if mgo < (mgo_min + mgo_max) * 0.5
            else "high (raised liquidus)"
        )
        act = f"Slag MgO% {dir_txt} ({mgo:.2f}%). Adjust Dolomite ({fr.get('dol', 0)-cd:+.0f} kg/ch)."
    else:
        act = ""
    checks.append(_make_check(
        3, "Slag", "Slag MgO %",
        f"{mgo:.2f}%", f"{mgo_min:.1f}-{mgo_max:.1f}%", st, 8, act,
    ))

    # 4. Slag Al2O3% & MgO/Al2O3 Fluidity Ratio
    al = burden_res["al2o3_pct"]
    mgo_al = burden_res["mgo_al2o3"]
    if al > al_max:
        st = "CRIT"
        act = f"High Al2O3 ({al:.2f}% > {al_max:.1f}%). Raise MgO/Al2O3 >0.42 (now {mgo_al:.2f}) or trim high-Al ore/pellet."
    elif al > al_max - 1.2 or (al > 16.0 and mgo_al < 0.38):
        st = "WARN"
        act = f"Elevated Al2O3 ({al:.2f}%) with MgO/Al2O3={mgo_al:.2f}; keep hearth hot & check Dolomite."
    else:
        st, act = "OK", ""
    checks.append(_make_check(
        4, "Slag", "Al2O3 % (MgO/Al)",
        f"{al:.1f}% ({mgo_al:.2f})", f"<={al_max:.1f}%", st, 8, act,
    ))

    # 5. Slag Sulphur % & Partition Ratio Ls
    s_sl = burden_res["s_slag_pct"]
    ls = burden_res["ls"]
    if s_sl > s_max:
        st = "CRIT"
        act = f"Slag S overload ({s_sl:.2f}% > {s_max:.2f}%). Increase slag vol/B2 or cut high-S coke/PCI."
    elif s_sl > s_max * 0.90 or ls < 20.0:
        st = "WARN"
        act = f"S approaching cap ({s_sl:.2f}%, Ls={ls:.1f}); watch HM [S] during casts."
    else:
        st, act = "OK", ""
    checks.append(_make_check(
        5, "Slag", "S in Slag (Ls)",
        f"{s_sl:.2f}% (Ls {ls:.0f})", f"<={s_max:.2f}%", st, 9, act,
    ))

    # 6. Alkali Load (K2O+Na2O kg/tHM)
    alk = burden_res["alk_load"]
    if alk > alk_max:
        st = "CRIT"
        act = f"High alkali load ({alk:.2f} > {alk_max:.1f} kg/t). Consider lower B2 (~1.08-1.12) & periodic alkali flush."
    elif alk > alk_max * 0.85:
        st = "WARN"
        act = f"Alkali load trending high ({alk:.2f} kg/t). Track wall temp & scaffold signs."
    else:
        st, act = "OK", ""
    checks.append(_make_check(
        6, "Burden", "Alkali Load",
        f"{alk:.2f} kg/t", f"<={alk_max:.1f} kg/t", st, 6, act,
    ))

    # 7. Slag Volume Window
    sv = burden_res["slag_vol"]
    if sv <= 0.0:
        st, act = "NA", ""
    elif sv < 220.0 or sv > 390.0:
        st = "CRIT"
        act = (
            f"Slag vol too low ({sv:.0f} kg/t) for S/alkali flushing."
            if sv < 220.0 else
            f"Slag vol excessive ({sv:.0f} kg/t); raises fuel rate & stack dP."
        )
    elif sv < 250.0 or sv > 350.0:
        st = "WARN"
        act = f"Slag vol ({sv:.0f} kg/t) slightly outside 250-350 kg/t sweet spot."
    else:
        st, act = "OK", ""
    checks.append(_make_check(
        7, "Slag", "Slag Volume",
        f"{sv:.0f} kg/t", "250-350 kg/t", st, 5, act,
    ))

    # 8. RAFT Thermal Window
    raft = v.get("r01")
    if raft is None:
        st, act, val_s = "NA", "", "--"
    else:
        val_s = f"{raft:,.0f} C"
        pad = 40.0 if (raft_max - raft_min) >= 160.0 else 0.0
        st = _status_from_band(raft, raft_min, raft_max, warn_pad=pad)
        if st == "CRIT":
            act = (
                f"Low RAFT ({raft:.0f} C): raise O2/HBT or trim PCI/steam."
                if raft < raft_min else
                f"High RAFT ({raft:.0f} C): add steam/PCI or trim O2 to avoid hanging."
            )
        elif st == "WARN":
            act = f"RAFT ({raft:.0f} C) nearing limit; fine-tune O2 or steam."
        else:
            act = ""
    checks.append(_make_check(
        8, "Blast", "RAFT (Flame Temp)",
        val_s, f"{raft_min:.0f}-{raft_max:.0f} C", st, 10, act,
    ))

    # 9. Hearth Thermal State & Deadman Cleanliness (DCI & Delta C)
    dci = v.get("r31")
    dc = v.get("r30")
    if dci is None:
        st, act, val_s = "NA", "", "--"
    else:
        dc_s = f" | dC {dc:+.2f}" if dc is not None else ""
        val_s = f"{dci:.1f} C{dc_s}"
        if dci < 10.0:
            st = "CRIT"
            act = f"Cold/sluggish deadman (DCI {dci:.1f} C). Boost hearth heat / check coke CSR & slag B2."
        elif dci < 30.0 or (dc is not None and dc > 0.65):
            st = "WARN"
            act = f"Deadman margin narrowing (DCI {dci:.1f} C). Monitor cast temperature & tapping flow."
        else:
            st, act = "OK", ""
    checks.append(_make_check(
        9, "Hearth", "Deadman DCI (dC)",
        val_s, ">=30 C", st, 8, act,
    ))

    # 10. Hanging / Flooding Risk (F Value & Tuyere Velocity)
    fval = v.get("r22")
    tvel = v.get("r49")
    if fval is None and tvel is None:
        st, act, val_s = "NA", "", "--"
    else:
        f_s = f"{fval:.2f}" if fval is not None else "--"
        tv_s = f"{tvel:.0f} m/s" if tvel is not None else "--"
        val_s = f"F {f_s} | {tv_s}"
        f_bad = fval is not None and fval < 1.35
        f_warn = fval is not None and 1.35 <= fval < 1.60
        tv_bad = tvel is not None and (tvel < 160.0 or tvel > 275.0)
        tv_warn = tvel is not None and (160.0 <= tvel < 185.0 or 250.0 < tvel <= 275.0)
        if f_bad or tv_bad:
            st = "CRIT"
            parts = []
            if f_bad:
                parts.append(f"Low F-value ({fval:.2f}) signals hanging/fluidization risk")
            if tv_bad:
                parts.append(f"Tuyere velocity {tvel:.0f} m/s outside 160-275 m/s")
            act = "; ".join(parts) + ". Review wind/dP & burden voidage."
        elif f_warn or tv_warn:
            st = "WARN"
            act = f"F={f_s}, TuyVel={tv_s} near operating limit; watch blast dP trend."
        else:
            st, act = "OK", ""
    checks.append(_make_check(
        10, "Blast", "Hanging F & Tuyere Vel",
        val_s, "F>=1.6 | 185-250", st, 7, act,
    ))

    # 11. Top Gas Utilization (Eta CO) & Solution Loss
    eta_co = v.get("r23")
    csl = v.get("r43")
    if eta_co is None:
        st, act, val_s = "NA", "", "--"
    else:
        csl_s = f" | Sol {csl:.0f}" if csl is not None else ""
        val_s = f"{eta_co:.1f}%{csl_s}"
        if eta_co < 42.0 or (csl is not None and csl > 115.0):
            st = "CRIT"
            act = f"Poor gas efficiency (EtaCO {eta_co:.1f}%). Trim center gas channeling / check BLT chute angles."
        elif eta_co < 46.0 or (csl is not None and csl > 95.0):
            st = "WARN"
            act = f"Moderate EtaCO ({eta_co:.1f}%). Small burden distribution or O/C tuning may cut fuel rate."
        else:
            st, act = "OK", ""
    checks.append(_make_check(
        11, "Process", "Eta CO & Sol. Loss",
        val_s, "Eta>=46%", st, 6, act,
    ))

    # 12. Heat Flux Ratio (HFR1) & Blast Humidity
    hfr1 = v.get("r44")
    hum = v.get("r_hum")
    if hfr1 is None:
        st, act, val_s = "NA", "", "--"
    else:
        hum_s = f" | H {hum:.0f}g" if hum is not None else ""
        val_s = f"{hfr1:.3f}{hum_s}"
        if hfr1 < 0.68 or hfr1 > 0.92:
            st = "CRIT"
            act = f"HFR1 ({hfr1:.3f}) out of balance (0.68-0.92); risk of hot-top or cold-shaft."
        elif hfr1 < 0.72 or hfr1 > 0.88 or (hum is not None and hum > 55.0):
            st = "WARN"
            act = f"HFR1={hfr1:.3f}, Hum={hum:.1f} g/Nm3; check O2/steam ratio for thermal stability."
        else:
            st, act = "OK", ""
    checks.append(_make_check(
        12, "Process", "Heat Flux Ratio (HFR1)",
        val_s, "0.72-0.88", st, 5, act,
    ))

    # 13. ABP Thermal Symmetry & Center-Working Gas Alignment
    cwi = v.get("r12")
    pwi = v.get("r11")
    p1, p2 = abp.get("p1"), abp.get("p2")
    if cwi is None or pwi is None:
        st, act, val_s = "NA", "", "--"
    else:
        p_asym = abs(p1 - p2) if (p1 is not None and p2 is not None) else 0.0
        val_s = f"CWI {cwi:.2f} | PWI {pwi:.2f}"
        if cwi < 1.15 or pwi > 1.25 or p_asym > 80.0:
            st = "CRIT"
            reasons = []
            if cwi < 1.15:
                reasons.append("suppressed center gas flow")
            if pwi > 1.25:
                reasons.append("excessive wall working (lining wear risk)")
            if p_asym > 80.0:
                reasons.append(f"P1-P2 asymmetry ({p_asym:.0f} C)")
            act = f"ABP alert: {', '.join(reasons)}. Move coke inward / ferrous toward wall."
        elif cwi < 1.40 or pwi > 1.00 or p_asym > 45.0:
            st = "WARN"
            act = f"ABP watch: CWI={cwi:.2f}, PWI={pwi:.2f}, dP={p_asym:.0f} C."
        else:
            st, act = "OK", ""
    checks.append(_make_check(
        13, "ABP", "Center/Wall Thermal",
        val_s, "CWI>=1.4 | PWI<=1.0", st, 5, act,
    ))

    # 14. BLT Stockline Drift, Wall-Hit & Zone O/C Alignment
    if blt_data is None:
        st, act, val_s = "NA", "", "No BLT"
    else:
        di = blt_data["drift_info"]
        zs = {z["label"]: z for z in blt_data["zone_stats"]}
        ctr_oc = zs.get("Center", {}).get("oc", float("nan"))
        wal_oc = zs.get("Wall", {}).get("oc", float("nan"))
        ctr_gas = zs.get("Center", {}).get("gas_share_pct", 0.0)
        wall_hit = bool(di.get("wall_hit", False))
        asc_trim = abs(di.get("asc_trim", 0.0))
        val_s = f"Trim {di.get('asc_trim', 0.0):+.1f}d | CtrG {ctr_gas:.0f}%"

        if wall_hit or (math.isfinite(ctr_oc) and math.isfinite(wal_oc) and ctr_oc > wal_oc * 1.15):
            st = "CRIT"
            if wall_hit:
                act = (
                    f"BLT drift (+{di['active_drift_m']:.2f}m) pushes outer {di['angle']:.0f}d ring into wall! "
                    f"Apply ASC trim to {di['asc_angle']:.1f}d ({di['asc_trim']:+.1f}d)."
                )
            else:
                act = (
                    f"Inverted BLT O/C (Ctr {ctr_oc:.2f} > Wall {wal_oc:.2f}); risk of choked center. "
                    "Push coke inward / open outer ferrous ring."
                )
        elif asc_trim >= 1.5 or (math.isfinite(ctr_oc) and ctr_oc > 3.2):
            st = "WARN"
            act = f"BLT drift needs ASC trim {di['asc_trim']:+.1f}d ({di['angle']:.0f}->{di['asc_angle']:.1f}d) during {di['drift_label']}."
        else:
            st, act = "OK", ""
    checks.append(_make_check(
        14, "BLT", "Drift, Wall-Hit & O/C",
        val_s, "No Hit | Ctr Open", st, 5, act,
    ))

    # Weighted 0-100 Score (renormalized over active non-NA rules)
    active_weight = sum(c["weight"] for c in checks if c["status"] != "NA")
    total_penalty = sum(c["penalty"] for c in checks if c["status"] != "NA")
    if active_weight > 0.0:
        score = int(round(max(0.0, min(100.0, 100.0 * (1.0 - total_penalty / active_weight)))))
    else:
        score = 100

    counts = {
        "ok": sum(1 for c in checks if c["status"] == "OK"),
        "warn": sum(1 for c in checks if c["status"] == "WARN"),
        "crit": sum(1 for c in checks if c["status"] == "CRIT"),
        "na": sum(1 for c in checks if c["status"] == "NA"),
    }

    if score >= 88 and counts["crit"] == 0:
        grade, color_state = "OPTIMAL", "ok"
    elif score >= 72 and counts["crit"] <= 1:
        grade, color_state = "STABLE", "ok"
    elif score >= 55:
        grade, color_state = "WATCH", "warn"
    elif score >= 35:
        grade, color_state = "ACTION NEEDED", "warn"
    else:
        grade, color_state = "CRITICAL", "err"

    ordered = sorted(
        [c for c in checks if c["status"] in ("CRIT", "WARN") and c["action"]],
        key=lambda x: (0 if x["status"] == "CRIT" else 1, -x["weight"]),
    )
    top_actions = [f"[{c['status']}] {c['name']}: {c['action']}" for c in ordered]
    if not top_actions:
        top_actions = ["[OK] All active cross-engine checks are inside target windows."]

    summary_line = (
        f"Health: {score}/100 ({grade}) | "
        f"OK:{counts['ok']}  WARN:{counts['warn']}  CRIT:{counts['crit']}"
    )

    return {
        "score": score,
        "grade": grade,
        "color_state": color_state,
        "checks": checks,
        "counts": counts,
        "top_actions": top_actions,
        "summary_line": summary_line,
    }


def apply_what_if_to_cfg(cfg, deltas):
    """
    Return a deep-copied config with What-If sensitivity deltas applied cleanly:
      - pci_kg_hr_delta  : Wet PCI injection shift (kg/hr)
      - hbt_c_delta      : Hot Blast Temp shift (deg C)
      - o2_flow_delta    : O2 Flow shift (Nm3/hr)
      - steam_tph_delta  : Steam injection shift (t/hr)
      - sinter_pct_delta : Sinter % shift (rebalanced proportionally against Ore & Pellet)
      - coke_kg_delta    : Total Met Coke batch shift (kg/charge, proportional across grades)
    """
    sim_cfg = copy.deepcopy(cfg)
    d_pci_rate = safe_float(deltas.get("pci_rate_delta", 0.0))
    d_pci_hr = safe_float(deltas.get("pci_kg_hr_delta", 0.0))
    d_hbt = safe_float(deltas.get("hbt_c_delta", 0.0))
    d_o2 = safe_float(deltas.get("o2_flow_delta", 0.0))
    d_stm = safe_float(deltas.get("steam_tph_delta", 0.0))
    d_sin = safe_float(deltas.get("sinter_pct_delta", 0.0))
    d_ck = safe_float(deltas.get("coke_kg_delta", 0.0))

    base_pci_rate = safe_float(sim_cfg["meta"].get("pci_rate_kg_thm", 155.0))
    if abs(d_pci_rate) > 1e-6:
        sim_cfg["meta"]["pci_rate_kg_thm"] = max(0.0, base_pci_rate + d_pci_rate)
    elif abs(d_pci_hr) > 1e-6:
        base_b = compute_burden(cfg)
        hm_hr = base_b.get("hm_hr", 0.0)
        pci_m = base_b["mats_by_id"].get("pci_1", {})
        dry_f = 1.0 - safe_float(pci_m.get("moist", 1.0)) / 100.0
        d_rate = (d_pci_hr * dry_f / hm_hr) if hm_hr > 1e-6 else 0.0
        sim_cfg["meta"]["pci_rate_kg_thm"] = max(0.0, base_pci_rate + d_rate)
    sim_cfg["blast"]["hbt_c"] = max(400.0, min(1350.0, safe_float(sim_cfg["blast"].get("hbt_c", 1050.0)) + d_hbt))
    sim_cfg["blast"]["o2_flow_nm3hr"] = max(0.0, safe_float(sim_cfg["blast"].get("o2_flow_nm3hr", 0.0)) + d_o2)
    sim_cfg["blast"]["steam_tph"] = max(0.0, safe_float(sim_cfg["blast"].get("steam_tph", 0.0)) + d_stm)

    if abs(d_sin) > 1e-6:
        mm = sim_cfg["metallic_mix"]
        s0 = max(0.0, safe_float(mm.get("Sinter", 0.0)))
        o0 = max(0.0, safe_float(mm.get("Iron Ore", 0.0)))
        p0 = max(0.0, safe_float(mm.get("Pellet", 0.0)))
        spo = s0 + o0 + p0
        if spo > 0.0:
            s_new = max(0.0, min(spo, s0 + d_sin))
            rem = spo - s_new
            op0 = o0 + p0
            if op0 > 1e-6:
                o_new = rem * (o0 / op0)
                p_new = rem * (p0 / op0)
            else:
                o_new = rem * 0.5
                p_new = rem * 0.5
            mm["Sinter"] = round(s_new, 2)
            mm["Iron Ore"] = round(o_new, 2)
            mm["Pellet"] = round(p_new, 2)

    if abs(d_ck) > 1e-6:
        if sim_cfg["meta"].get("coke_mode", "By kg") == "By %":
            old_ck = max(0.0, safe_float(sim_cfg["meta"].get("total_met_coke_kg", 0.0)))
            sim_cfg["meta"]["total_met_coke_kg"] = max(0.0, old_ck + d_ck)
        else:
            cokes = [m for m in sim_cfg["materials"] if m["cat"] == "Met Coke"]
            tot_w = sum(max(0.0, safe_float(m.get("wet_kg", 0.0))) for m in cokes)
            if tot_w > 1e-6:
                new_tot = max(0.0, tot_w + d_ck)
                scale = new_tot / tot_w
                for m in cokes:
                    m["wet_kg"] = round(max(0.0, safe_float(m.get("wet_kg", 0.0))) * scale, 1)

    return sim_cfg


def compute_what_if_scenario(cfg, base_burden, base_bf52, deltas):
    """
    Fast What-If sensitivity solver comparing live baseline vs. slider perturbations.
    Zero BLT re-simulation so Android sliders stay instantaneous.
    """
    sim_cfg = apply_what_if_to_cfg(cfg, deltas)
    new_burden = compute_burden(sim_cfg)
    new_bf52 = compute_bf52(sim_cfg, new_burden)

    bv = base_bf52["vals"]
    nv = new_bf52["vals"]

    def pack(label, old_v, new_v, unit="", dec=1):
        if old_v is None or new_v is None or not (math.isfinite(old_v) and math.isfinite(new_v)):
            return {"label": label, "base": None, "new": None, "delta": None, "unit": unit, "dec": dec}
        return {"label": label, "base": old_v, "new": new_v, "delta": new_v - old_v, "unit": unit, "dec": dec}

    metrics = {
        "raft":        pack("RAFT",         bv.get("r01"), nv.get("r01"), "C", 0),
        "hm_day":      pack("Daily HM",     base_burden["hm_day"], new_burden["hm_day"], "t/d", 0),
        "fuel_rate":   pack("Fuel Rate",    base_burden["fuel_rate"], new_burden["fuel_rate"], "kg/t", 1),
        "coke_rate":   pack("Total Coke",   base_burden["tot_coke"], new_burden["tot_coke"], "kg/t", 1),
        "pci_rate":    pack("PCI Dry",      base_burden["pci_rate"], new_burden["pci_rate"], "kg/t", 1),
        "carbon_rate": pack("Carbon Rate",  base_burden["carbon_rate"], new_burden["carbon_rate"], "kg/t", 1),
        "norm_fuel":   pack("Norm. Fuel",   bv.get("r13"), nv.get("r13"), "kg/t", 1),
        "b2":          pack("Slag B2",      base_burden["b2"], new_burden["b2"], "", 3),
        "mgo_pct":     pack("Slag MgO",     base_burden["mgo_pct"], new_burden["mgo_pct"], "%", 2),
        "al2o3_pct":   pack("Slag Al2O3",   base_burden["al2o3_pct"], new_burden["al2o3_pct"], "%", 2),
        "s_slag_pct":  pack("S in Slag",    base_burden["s_slag_pct"], new_burden["s_slag_pct"], "%", 2),
        "slag_vol":    pack("Slag Vol",     base_burden["slag_vol"], new_burden["slag_vol"], "kg/t", 0),
        "dci":         pack("Deadman DCI",  bv.get("r31"), nv.get("r31"), "C", 1),
        "o2_enr":      pack("O2 Enrich",    bv.get("r07"), nv.get("r07"), "%", 2),
        "total_hum":   pack("Blast Hum",    bv.get("r_hum"), nv.get("r_hum"), "g/Nm3", 1),
        "tuy_vel":     pack("Tuyere Vel",   bv.get("r49"), nv.get("r49"), "m/s", 1),
        "f_val":       pack("Hanging F",    bv.get("r22"), nv.get("r22"), "", 2),
    }

    notes = []
    rm = metrics["raft"]
    bm = metrics["b2"]
    r_min = safe_float(cfg["params"].get("raft_min_c", 1950.0))
    r_max = safe_float(cfg["params"].get("raft_max_c", 2250.0))
    if rm["new"] is not None:
        if rm["new"] < r_min:
            notes.append(f"RAFT drops to {rm['new']:.0f}C (<{r_min:.0f}C). Add O2/HBT or cut steam.")
        elif rm["new"] > r_max:
            notes.append(f"RAFT jumps to {rm['new']:.0f}C (>{r_max:.0f}C). Add steam/PCI to avoid hanging.")
    if bm["delta"] is not None and abs(bm["delta"]) >= 0.03:
        notes.append(f"B2 shifts {bm['delta']:+.03f} -> re-check Flux Advisor after applying.")
    if not notes:
        if all(abs(safe_float(deltas.get(k, 0.0))) < 1e-6 for k in deltas):
            notes.append("Move sliders to preview live RAFT, Fuel, B2, DCI & HM/day shifts.")
        else:
            notes.append("All checked thermal & basicity margins stay balanced.")

    return {
        "sim_cfg": sim_cfg,
        "burden": new_burden,
        "bf52": new_bf52,
        "metrics": metrics,
        "note": " ".join(notes),
    }


def format_health_report_text(health):
    """Build compact monospace health audit block for Tab 5 & Shift Handover exports."""
    lines = [
        "=== FURNACE HEALTH & ADVISOR ===",
        f"Score  : {health['score']}/100  [{health['grade']}]",
        f"Counts : OK={health['counts']['ok']} WARN={health['counts']['warn']} "
        f"CRIT={health['counts']['crit']} NA={health['counts']['na']}",
        "-" * 34,
    ]
    for c in health["checks"]:
        tag = {"OK": "[OK]", "WARN": "[WN]", "CRIT": "[CR]", "NA": "[--]"}.get(c["status"], "[--]")
        lines.append(f"{tag} {c['name'][:20]:<20} {c['value_str']}")
    lines.append("-" * 34)
    lines.append("PRIORITY SHIFT ACTIONS:")
    for idx, act in enumerate(health["top_actions"][:6], start=1):
        lines.append(f"{idx}. {act}")
    return "\n".join(lines)


# ==============================================================================
# PART 6: MATPLOTLIB RENDERER FOR BLT CHARTS 1 TO 8 (WITH A/B BASELINE OVERLAY)
# ==============================================================================
def _draw_chart_placeholder(fig, title, message):
    """Render a clean non-crashing placeholder panel when data is missing or invalid."""
    fig.clear()
    ax = fig.add_subplot(111)
    ax.set_facecolor("#F8FAFC")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#CBD5E1")
    ax.set_title(title, fontsize=9.5, fontweight="bold", color=C_NAVY, pad=8)
    ax.text(
        0.5, 0.5, message,
        ha="center", va="center", fontsize=8.8, color=C_MUTED,
        transform=ax.transAxes, wrap=True,
        bbox=dict(boxstyle="round,pad=0.45", fc="white", ec="#CBD5E1", alpha=0.95),
    )
    try:
        fig.tight_layout(pad=0.8)
    except Exception:
        pass


def _finite_max(arrays, default=0.5):
    """Return the maximum finite value across a sequence of NumPy arrays."""
    peaks = []
    for arr in arrays:
        if arr is None:
            continue
        try:
            a = np.asarray(arr, dtype=float)
            fin = a[np.isfinite(a)]
            if fin.size > 0:
                peaks.append(float(np.max(fin)))
        except Exception:
            continue
    return max(peaks) if peaks else default


def _draw_blt_trajectories(fig, data):
    """Chart 1: 3-cycle steady-state chute free-fall trajectories & burden contour."""
    f_cfg = data["f_cfg"]
    r_throat = data["R_throat"]
    h_stock = f_cfg["pivot_to_stockline"]
    op_sl = f_cfg["operating_sl"]
    r_centers = data["r_centers"]
    base_h = data["base_h"]
    coke_res = data["coke_res"]
    fer_res = data["fer_res"]
    h_coke = coke_res["h_layer"]

    ax = fig.add_subplot(111)
    ax.axvline(0.0, color="black", linestyle="-.", linewidth=1.0)
    ax.axvline(r_throat, color="firebrick", linewidth=2.4, label=f"Wall ({r_throat:.2f}m)")
    ax.axhline(0.0, color="saddlebrown", linewidth=1.2, linestyle="--", label=f"Op SL ({op_sl:.2f}m)")
    if op_sl > 0.05:
        ax.axhline(op_sl, color="#64748B", linewidth=1.0, linestyle=":", label="Zero SL")
    ax.scatter([0.0], [h_stock], color="black", s=34, zorder=6)

    min_bh = float(np.min(base_h)) if len(base_h) else 0.0
    y_floor = min(min_bh - 0.15, -0.20)
    ax.fill_between(r_centers, y_floor, base_h, color="#CBD5E1", alpha=0.55, label="Prev Burden")
    ax.fill_between(r_centers, base_h, base_h + h_coke, color=PLOT_COLORS["coke"], alpha=0.35, label="Coke Base")

    for i, res in enumerate(coke_res["rings"]):
        ax.plot(
            res["r_path"], res["z_elev"],
            color=PLOT_COLORS["coke"], ls="--", lw=1.2, alpha=0.85,
            label="Coke" if i == 0 else None,
        )
        ax.scatter([res["drop_radius"]], [res["z_elev"][-1]], color=PLOT_COLORS["coke"], s=16, zorder=5)

    for i, res in enumerate(fer_res["rings"]):
        ax.plot(
            res["r_path"], res["z_elev"],
            color=PLOT_COLORS["ferrous"], ls="-", lw=1.7, alpha=0.92,
            label="Ferrous" if i == 0 else None,
        )
        ax.scatter([res["drop_radius"]], [res["z_elev"][-1]], color=PLOT_COLORS["ferrous"], s=22, zorder=6)

    ax.set_title(
        f"3-Cycle Trajectories (BFG {data['v_gas_mean']:.2f} m/s)",
        fontsize=9.2, fontweight="bold",
    )
    ax.set_xlabel("Radius from Center (m)", fontsize=8.4)
    ax.set_ylabel("Height Above Op. SL (m)", fontsize=8.4)
    ax.set_xlim(-0.1, max(r_throat, 0.5) + 0.22)
    ax.set_ylim(y_floor, max(h_stock + 0.25, y_floor + 0.5))
    ax.tick_params(labelsize=7.8)
    ax.grid(True, ls=":", alpha=0.6)
    ax.legend(loc="upper right", fontsize=6.4, ncol=2)


def _draw_blt_drop_drift(fig, data):
    """Chart 2: Chute angle vs. impact radius with hold/dump stockline drift & ASC trim."""
    f_cfg = data["f_cfg"]
    r_throat = data["R_throat"]
    op_sl = f_cfg["operating_sl"]
    c_min = f_cfg["chute_min_angle"]
    c_max = f_cfg["chute_max_angle"]
    coke_res = data["coke_res"]
    fer_res = data["fer_res"]
    di = data["drift_info"]

    ax = fig.add_subplot(111)
    sw_ang = data["sweep_angles"]
    ax.plot(sw_ang, data["sweeps"]["ferrous"], color=PLOT_COLORS["ferrous"], lw=2.2, label=f"Normal ({op_sl:.2f}m SL)")
    ax.plot(
        sw_ang, data["sweeps"]["ferrous_drift"], color="#7C3AED", lw=1.9, ls="-.",
        label=f"Drift +{di['active_drift_m']:.2f}m ({di['op_sl_drift']:.2f}m)",
    )
    ax.plot(sw_ang, data["sweeps"]["coke"], color=PLOT_COLORS["coke"], lw=1.8, ls="--", label="Coke")
    ax.axhline(r_throat, color="firebrick", ls=":", lw=1.6, label=f"Wall ({r_throat:.2f}m)")

    if coke_res["rings"]:
        ax.scatter(
            [r["angle"] for r in coke_res["rings"]],
            [r["drop_radius"] for r in coke_res["rings"]],
            color=PLOT_COLORS["coke"], s=32, marker="s", edgecolor="white", zorder=5,
        )
    if fer_res["rings"]:
        ax.scatter(
            [r["angle"] for r in fer_res["rings"]],
            [r["drop_radius"] for r in fer_res["rings"]],
            color=PLOT_COLORS["ferrous"], s=38, marker="o", edgecolor="black", zorder=6,
        )

    wall_tag = " | WALL HIT!" if di.get("wall_hit") else ""
    box_fc = "#FEE2E2" if di.get("wall_hit") else "#F5F3FF"
    box_ec = "#EF4444" if di.get("wall_hit") else "#C4B5FD"
    box_fg = "#991B1B" if di.get("wall_hit") else "#4C1D95"
    ax.text(
        c_min + 0.8, r_throat + 0.19,
        f"{di['charges_per_hr']:.1f} ch/h ({di['descent_cm_min']:.1f} cm/m) | "
        f"ASC: {di['asc_trim']:+.1f}d{wall_tag}",
        fontsize=7.2, fontweight="bold", color=box_fg, va="top",
        bbox=dict(boxstyle="round,pad=0.22", fc=box_fc, ec=box_ec, alpha=0.95),
    )

    ax.set_title(f"Drop Radius & {di['drift_label']} Drift", fontsize=9.4, fontweight="bold")
    ax.set_xlabel(f"Chute Angle ({c_min:.0f}-{c_max:.0f} deg)", fontsize=8.4)
    ax.set_ylabel("Impact Radius (m)", fontsize=8.4)
    ax.set_xlim(c_min - 1.0, c_max + 1.0)
    ax.set_ylim(0.0, max(r_throat, 0.5) + 0.34)
    ax.tick_params(labelsize=7.8)
    ax.grid(True, ls=":", alpha=0.6)
    ax.legend(loc="lower right", fontsize=6.7)


def _draw_blt_hopper_and_ring_mass(fig, data):
    """Chart 3: Dual panel mapping bottom->top hopper layers onto stacked chute ring masses."""
    f_cfg = data["f_cfg"]
    c_min = f_cfg["chute_min_angle"]
    c_max = f_cfg["chute_max_angle"]
    coke_res = data["coke_res"]
    fer_res = data["fer_res"]

    gs = gridspec.GridSpec(2, 1, figure=fig, height_ratios=[1.05, 3.2], hspace=0.52)

    ax_top = fig.add_subplot(gs[0])
    left = 0.0
    tag_map = {"sinter": "S", "pellet": "P", "iron_ore": "O", "blended": "Mix"}
    for l_idx, mat_k, v_frac, _ in fer_res["hopper_bars"]:
        w_pct = max(0.0, float(v_frac) * 100.0)
        color = PLOT_COLORS.get(mat_k, PLOT_COLORS["blended"])
        ax_top.barh([0], [w_pct], left=left, height=0.62, color=color, edgecolor="white", lw=0.8)
        if w_pct >= 6.5:
            lbl = f"{l_idx}{tag_map.get(mat_k, '?')}" if mat_k != "blended" else "Uniform Blend"
            ax_top.text(
                left + w_pct / 2.0, 0.0, lbl, ha="center", va="center",
                fontsize=6.5, color="white", fontweight="bold",
            )
        left += w_pct

    tot_rot = sum(r["rotations"] for r in fer_res["rings"])
    cum_pct = 0.0
    for r in fer_res["rings"]:
        r_pct = (100.0 * r["rotations"] / tot_rot) if tot_rot > 1e-9 else 0.0
        mid_pct = cum_pct + r_pct / 2.0
        if cum_pct > 0.1:
            ax_top.axvline(cum_pct, color="black", ls="--", lw=1.1)
        ax_top.text(
            mid_pct, 0.42, f"R{r['ring_no']}({r['angle']:.0f}d)",
            ha="center", va="bottom", fontsize=6.4, fontweight="bold", color="#0F172A",
        )
        cum_pct += r_pct

    ax_top.set_xlim(0.0, 100.0)
    ax_top.set_ylim(-0.42, 0.74)
    ax_top.set_yticks([])
    ax_top.set_xlabel("Hopper Discharge: Bottom (0%) -> Top (100% Vol)", fontsize=7.2)
    ax_top.tick_params(axis="x", labelsize=7.0)
    ax_top.set_title(
        f"Hopper Layers -> Rings ({fer_res['bunker_order']})",
        fontsize=8.8, fontweight="bold",
    )

    ax = fig.add_subplot(gs[1])
    c_ang = np.array([r["angle"] for r in coke_res["rings"]], dtype=float)
    c_m = np.array([r["mass_kg"] / 1000.0 for r in coke_res["rings"]], dtype=float)

    f_ang = np.array([r["angle"] for r in fer_res["rings"]], dtype=float)
    s_m = np.array([r["comp_masses"]["sinter"] / 1000.0 for r in fer_res["rings"]], dtype=float)
    o_m = np.array([r["comp_masses"]["iron_ore"] / 1000.0 for r in fer_res["rings"]], dtype=float)
    p_m = np.array([r["comp_masses"]["pellet"] / 1000.0 for r in fer_res["rings"]], dtype=float)
    f_tot = s_m + o_m + p_m

    span = max(c_max - c_min, 10.0)
    bw = max(0.75, min(1.15, span / 32.0))
    if c_ang.size:
        ax.bar(c_ang - bw / 2.0, c_m, width=bw, color=PLOT_COLORS["coke"], edgecolor="black", alpha=0.88, label="Coke")
    if f_ang.size:
        ax.bar(f_ang + bw / 2.0, s_m, width=bw, color=PLOT_COLORS["sinter"], edgecolor="black", alpha=0.88, label="Sinter")
        ax.bar(f_ang + bw / 2.0, o_m, width=bw, bottom=s_m, color=PLOT_COLORS["iron_ore"], edgecolor="black", alpha=0.88, label="Ore")
        ax.bar(f_ang + bw / 2.0, p_m, width=bw, bottom=s_m + o_m, color=PLOT_COLORS["pellet"], edgecolor="black", alpha=0.88, label="Pellet")

    ymax_bar = max(_finite_max([f_tot, c_m], default=0.2), 0.2)
    for a, m in zip(c_ang, c_m):
        ax.text(
            a - bw / 2.0, m + 0.02 * ymax_bar, f"{m:.1f}",
            ha="center", va="bottom", fontsize=6.4, color=PLOT_COLORS["coke"], fontweight="bold",
        )
    for a, m in zip(f_ang, f_tot):
        ax.text(
            a + bw / 2.0, m + 0.02 * ymax_bar, f"{m:.1f}",
            ha="center", va="bottom", fontsize=6.4, color="#7C2D12", fontweight="bold",
        )

    ax.set_xlabel("Chute Angle (deg)", fontsize=8.2)
    ax.set_ylabel("Ring Mass (t)", fontsize=8.2)
    ax.set_ylim(0.0, ymax_bar * 1.30)
    ax.tick_params(labelsize=7.7)
    ax.grid(True, axis="y", ls=":", alpha=0.6)
    ax.legend(loc="upper left", fontsize=6.6, ncol=2)


def _draw_blt_burden_heap(fig, data, base_data=None, cmp_tag="Baseline"):
    """Chart 4: Full-diameter (-R to +R) multi-cycle burden contour with optional A/B overlay."""
    r_throat = data["R_throat"]
    r_centers = data["r_centers"]
    base_h = data["base_h"]
    coke_res = data["coke_res"]
    fer_res = data["fer_res"]
    shares = fer_res["shares"]
    r_max_plot = max(r_throat, base_data["R_throat"]) if base_data is not None else r_throat

    ax = fig.add_subplot(111)
    r_full = np.concatenate([-r_centers[::-1], r_centers])

    shift = -float(np.min(base_h)) if len(base_h) else 0.0
    h0 = base_h + shift
    h1 = h0 + coke_res["h_layer"]
    h2 = h1 + fer_res["h_sinter"]
    h3 = h2 + fer_res["h_iron_ore"]
    h4 = h3 + fer_res["h_pellet"]

    f0 = np.concatenate([h0[::-1], h0])
    f1 = np.concatenate([h1[::-1], h1])
    f2 = np.concatenate([h2[::-1], h2])
    f3 = np.concatenate([h3[::-1], h3])
    f4 = np.concatenate([h4[::-1], h4])

    ax.fill_between(r_full, 0.0, f0, color="#CBD5E1", alpha=0.75, label="Prev Cycle")
    ax.fill_between(r_full, f0, f1, color=PLOT_COLORS["coke"], alpha=0.85, label="Coke (Pushed)")
    if shares["sinter"] > 0.0:
        ax.fill_between(r_full, f1, f2, color=PLOT_COLORS["sinter"], alpha=0.85, label="Sinter")
    if shares["iron_ore"] > 0.0:
        ax.fill_between(r_full, f2, f3, color=PLOT_COLORS["iron_ore"], alpha=0.85, label="Ore")
    if shares["pellet"] > 0.0:
        ax.fill_between(r_full, f3, f4, color=PLOT_COLORS["pellet"], alpha=0.85, label="Pellet")

    ax.plot(r_full, f4, color="black", lw=1.7, label="Top Contour")

    ymax_h = float(np.max(h4)) if len(h4) else 0.5
    if base_data is not None:
        br = base_data["r_centers"]
        br_full = np.concatenate([-br[::-1], br])
        bh_base = base_data["base_h"]
        bh0 = bh_base - (float(np.min(bh_base)) if len(bh_base) else 0.0)
        bh_top = bh0 + base_data["coke_res"]["h_layer"] + base_data["fer_res"]["h_layer"]
        bf_top = np.concatenate([bh_top[::-1], bh_top])
        ax.plot(br_full, bf_top, color="#0D9488", lw=1.8, ls="--", label=cmp_tag)
        if len(bh_top):
            ymax_h = max(ymax_h, float(np.max(bh_top)))

    ax.axvline(-r_throat, color="firebrick", lw=2.2)
    ax.axvline(r_throat, color="firebrick", lw=2.2)
    ax.axvline(0.0, color="white", ls="-.", lw=0.8, alpha=0.85)

    cp_t = coke_res.get("coke_push_center_t", 0.0)
    ax.set_title(
        f"Furnace Heap ({fer_res['bunker_order']} | Push +{cp_t:.2f}t)",
        fontsize=9.1, fontweight="bold",
    )
    ax.set_xlabel("Wall (-R) to Center (0) to Wall (+R) [m]", fontsize=8.2)
    ax.set_ylabel("Relative Elevation (m)", fontsize=8.4)
    ax.set_xlim(-r_max_plot - 0.15, r_max_plot + 0.15)
    ax.set_ylim(0.0, max(ymax_h, 0.1) * 1.32)
    ax.tick_params(labelsize=7.8)
    ax.grid(True, ls=":", alpha=0.5)
    ax.legend(loc="upper right", fontsize=6.4, ncol=2)


def _draw_blt_mix_segregation(fig, data, base_data=None, cmp_tag="Baseline"):
    """Chart 5: Radial Sinter / Pellet / Ore % vs. uniform-blended reference & A/B baseline."""
    r_throat = data["R_throat"]
    r_centers = data["r_centers"]
    fer_res = data["fer_res"]
    shares = fer_res["shares"]
    r_max_plot = max(r_throat, base_data["R_throat"]) if base_data is not None else r_throat

    ax = fig.add_subplot(111)
    ax.axvspan(0.0, 0.33 * r_throat, color="#EFF6FF", alpha=0.70)
    ax.axvspan(0.33 * r_throat, 0.67 * r_throat, color="#FEFCE8", alpha=0.60)
    ax.axvspan(0.67 * r_throat, r_throat, color="#FEF2F2", alpha=0.60)

    rp = data["radial_pct"]
    if shares["sinter"] > 0.0:
        ax.plot(r_centers, rp["sinter"], color=PLOT_COLORS["sinter"], lw=2.0, label=f"Sin ({shares['sinter']*100:.0f}%)")
    if shares["pellet"] > 0.0:
        ax.plot(r_centers, rp["pellet"], color=PLOT_COLORS["pellet"], lw=2.3, label=f"Pel ({shares['pellet']*100:.0f}%)")
    if shares["iron_ore"] > 0.0:
        ax.plot(r_centers, rp["iron_ore"], color=PLOT_COLORS["iron_ore"], lw=1.8, label=f"Ore ({shares['iron_ore']*100:.0f}%)")

    b_ref = fer_res.get("blended_pellet_pct_ref")
    if b_ref is not None and np.any(np.isfinite(b_ref)):
        ax.plot(r_centers, b_ref, color="#0EA5E9", lw=1.5, ls=":", label="If Blended (Pel%)")

    if base_data is not None and base_data["fer_res"]["shares"]["pellet"] > 0.0:
        ax.plot(
            base_data["r_centers"], base_data["radial_pct"]["pellet"],
            color="#1E293B", lw=1.5, ls="--", alpha=0.80, label=f"{cmp_tag} Pel%",
        )

    for xm, zs in zip([0.165 * r_throat, 0.50 * r_throat, 0.835 * r_throat], data["zone_stats"]):
        ax.text(
            xm, 97.0, f"{zs['label']}\nP:{zs['pellet_pct']:.0f}%",
            ha="center", va="top", fontsize=7.4, fontweight="bold", color=PLOT_COLORS["pellet"],
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#93C5FD", alpha=0.92),
        )

    ax.set_title(f"Radial Mix % ({fer_res['bunker_order']})", fontsize=9.2, fontweight="bold")
    ax.set_xlabel("Radius from Center (m)", fontsize=8.4)
    ax.set_ylabel("Ferrous Share (%)", fontsize=8.4)
    ax.set_xlim(0.0, max(r_max_plot, 0.5))
    ax.set_ylim(0.0, 105.0)
    ax.tick_params(labelsize=7.8)
    ax.grid(True, ls=":", alpha=0.6)
    ax.legend(loc="center right", fontsize=6.5)


def _draw_blt_radial_oc(fig, data, base_data=None, cmp_tag="Baseline"):
    """Chart 6: Radial Ore-to-Coke (O/C) distribution vs. No-Roll reference & A/B baseline."""
    r_throat = data["R_throat"]
    r_centers = data["r_centers"]
    fer_res = data["fer_res"]
    shares = fer_res["shares"]
    mean_oc = data["mean_oc"]
    oc_radial = data["oc_radial"]
    r_max_plot = max(r_throat, base_data["R_throat"]) if base_data is not None else r_throat

    ax = fig.add_subplot(111)
    ax.axvspan(0.0, 0.33 * r_throat, color="#E8F5E9", alpha=0.70)
    ax.axvspan(0.33 * r_throat, 0.67 * r_throat, color="#FFF8E1", alpha=0.70)
    ax.axvspan(0.67 * r_throat, r_throat, color="#FFEBEE", alpha=0.70)

    ax.plot(r_centers, oc_radial, color="#8B0000", lw=2.3, label="O/C (Current)")
    if shares["pellet"] > 0.0 and fer_res["pellet_roll_idx"] > 0.0:
        ax.plot(r_centers, data["oc_noroll"], color="#0F766E", lw=1.4, ls=":", label="No Roll Ref")
    if base_data is not None:
        ax.plot(
            base_data["r_centers"], base_data["oc_radial"],
            color="#1E293B", lw=1.8, ls="--", label=cmp_tag,
        )
    ax.axhline(mean_oc, color="navy", ls="-.", lw=1.2, label=f"Mean ({mean_oc:.2f})")

    peak_list = [oc_radial, data["oc_noroll"]]
    if base_data is not None:
        peak_list.append(base_data["oc_radial"])
    ymax = max(max(_finite_max(peak_list, default=mean_oc), mean_oc) * 1.28, 0.5)

    for xm, zs in zip([0.165 * r_throat, 0.50 * r_throat, 0.835 * r_throat], data["zone_stats"]):
        z_txt = f"{zs['oc']:.2f}" if math.isfinite(zs["oc"]) else "N/A"
        ax.text(
            xm, ymax * 0.94, f"{zs['label']}\n{z_txt}\nP:{zs['pellet_pct']:.0f}%",
            ha="center", va="top", fontsize=7.2, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="gray", alpha=0.92),
        )

    ax.set_title("Radial Ore-to-Coke (O/C) Ratio", fontsize=9.4, fontweight="bold")
    ax.set_xlabel("Radius from Center (m)", fontsize=8.4)
    ax.set_ylabel("O/C Ratio (t/t)", fontsize=8.4)
    ax.set_xlim(0.0, max(r_max_plot, 0.5))
    ax.set_ylim(0.0, ymax)
    ax.tick_params(labelsize=7.8)
    ax.grid(True, ls=":", alpha=0.6)
    ax.legend(loc="lower right", fontsize=6.7)


def _draw_blt_gas_flow(fig, data, base_data=None, cmp_tag="Baseline"):
    """Chart 7: Ergun radial superficial BFG velocity & bed voidage profile."""
    r_throat = data["R_throat"]
    r_centers = data["r_centers"]
    r_max_plot = max(r_throat, base_data["R_throat"]) if base_data is not None else r_throat

    ax = fig.add_subplot(111)
    ax.axvspan(0.0, 0.33 * r_throat, color="#EFF6FF", alpha=0.65)
    ax.axvspan(0.33 * r_throat, 0.67 * r_throat, color="#FEFCE8", alpha=0.55)
    ax.axvspan(0.67 * r_throat, r_throat, color="#FEF2F2", alpha=0.55)

    vg = data["v_gas_radial"]
    l1, = ax.plot(r_centers, vg, color="#0284C7", lw=2.4, label="BFG Vel (m/s)")
    l_mean = ax.axhline(data["v_gas_mean"], color="#0369A1", ls=":", lw=1.2, label=f"Mean ({data['v_gas_mean']:.2f})")
    handles = [l1, l_mean]

    ymax_g = max(_finite_max([vg], default=0.2), data["v_gas_mean"], 0.2)
    if base_data is not None:
        lb, = ax.plot(
            base_data["r_centers"], base_data["v_gas_radial"],
            color="#1E293B", lw=1.7, ls="--", label=cmp_tag,
        )
        handles.append(lb)
        ymax_g = max(ymax_g, _finite_max([base_data["v_gas_radial"]], default=0.2))

    ax.set_xlim(0.0, max(r_max_plot, 0.5))
    ax.set_ylim(0.0, ymax_g * 1.32)
    ax.set_xlabel("Radius from Center (m)", fontsize=8.4)
    ax.set_ylabel("BFG Velocity (m/s)", fontsize=8.4, color="#0284C7")
    ax.tick_params(labelsize=7.8)
    ax.grid(True, ls=":", alpha=0.6)

    ax_r = ax.twinx()
    l2, = ax_r.plot(r_centers, data["eps_radial"] * 100.0, color="#16A34A", lw=1.5, ls="-.", label="Voidage (%)")
    ax_r.set_ylabel("Bed Voidage (%)", fontsize=8.1, color="#16A34A")
    ax_r.set_ylim(25.0, 55.0)
    ax_r.tick_params(axis="y", labelcolor="#16A34A", labelsize=7.4)
    handles.append(l2)

    for xm, zs in zip([0.165 * r_throat, 0.50 * r_throat, 0.835 * r_throat], data["zone_stats"]):
        ax.text(
            xm, ymax_g * 1.24, f"{zs['label']}\n{zs['gas_vel']:.2f}m/s\n({zs['gas_share_pct']:.0f}%)",
            ha="center", va="top", fontsize=7.1, fontweight="bold", color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#7DD3FC", alpha=0.92),
        )

    ax.set_title("Ergun Radial Gas Flow & Voidage", fontsize=9.4, fontweight="bold")
    ax.legend(handles=handles, loc="lower right", fontsize=6.6)


def _draw_blt_polar_oc(fig, data):
    """Chart 8: Top-down polar O/C contour map with ferrous ring drop radii & zone guides."""
    r_throat = max(data["R_throat"], 0.1)
    r_centers = data["r_centers"]
    fer_res = data["fer_res"]
    mean_oc = data["mean_oc"]
    oc_radial = data["oc_radial"]

    ax = fig.add_subplot(111, projection="polar")
    theta = np.linspace(0.0, 2.0 * np.pi, 140)
    r_grid, t_grid = np.meshgrid(r_centers, theta)
    oc_clean = np.nan_to_num(oc_radial, nan=0.0, posinf=0.0, neginf=0.0)
    oc_grid = np.tile(oc_clean, (len(theta), 1))

    center_val = float(mean_oc) if (mean_oc is not None and math.isfinite(mean_oc) and mean_oc > 0.0) else 1.0
    vmin = float(np.min(oc_clean)) if oc_clean.size else center_val * 0.5
    vmax = float(np.max(oc_clean)) if oc_clean.size else center_val * 1.5
    if vmin >= center_val:
        vmin = center_val * 0.5
    if vmax <= center_val:
        vmax = center_val * 1.5
    if not (vmin < center_val < vmax):
        vmin, center_val, vmax = 0.0, 1.0, 2.0
    norm = TwoSlopeNorm(vmin=vmin, vcenter=center_val, vmax=vmax)

    pcm = ax.pcolormesh(t_grid, r_grid, oc_grid, cmap="RdYlBu_r", norm=norm, shading="auto")

    for frac in (0.33, 0.67):
        ax.plot(theta, np.full_like(theta, frac * r_throat), color="white", ls=":", lw=0.9, alpha=0.75)

    for res in fer_res["rings"]:
        ax.plot(theta, np.full_like(theta, res["drop_radius"]), "k--", lw=0.65, alpha=0.50)

    cbar = fig.colorbar(pcm, ax=ax, pad=0.12, shrink=0.74)
    cbar.set_label(f"O/C (Mean={center_val:.2f})", fontsize=8.0, fontweight="bold")
    cbar.ax.tick_params(labelsize=7.4)
    ax.tick_params(labelsize=7.4)
    ax.set_title("Polar O/C (Blue=Coke, Red=Ore)", fontsize=9.1, fontweight="bold", pad=10)
    ax.set_rmax(r_throat)


def draw_blt_chart(fig, data, chart_idx, base_data=None, base_name=""):
    """Render BLT chart 0..7 onto the supplied Matplotlib Figure with full error protection."""
    title = CHART_NAMES[chart_idx] if 0 <= chart_idx < len(CHART_NAMES) else f"Chart {chart_idx + 1}"
    if data is None:
        _draw_chart_placeholder(
            fig, title,
            "BLT simulation data not available yet.\nOpen Tab 4 (BLT) and press RUN BLT.",
        )
        return

    fig.clear()
    cmp_tag = f"Base:{base_name[:10]}" if base_name else "Baseline"
    try:
        if chart_idx == 0:
            _draw_blt_trajectories(fig, data)
        elif chart_idx == 1:
            _draw_blt_drop_drift(fig, data)
        elif chart_idx == 2:
            _draw_blt_hopper_and_ring_mass(fig, data)
        elif chart_idx == 3:
            _draw_blt_burden_heap(fig, data, base_data=base_data, cmp_tag=cmp_tag)
        elif chart_idx == 4:
            _draw_blt_mix_segregation(fig, data, base_data=base_data, cmp_tag=cmp_tag)
        elif chart_idx == 5:
            _draw_blt_radial_oc(fig, data, base_data=base_data, cmp_tag=cmp_tag)
        elif chart_idx == 6:
            _draw_blt_gas_flow(fig, data, base_data=base_data, cmp_tag=cmp_tag)
        elif chart_idx == 7:
            _draw_blt_polar_oc(fig, data)
        else:
            _draw_chart_placeholder(fig, title, "Unsupported BLT chart index.")
            return
    except Exception as exc:
        _draw_chart_placeholder(fig, title, f"Chart render note:\n{exc}")
        return

    if chart_idx != 2:
        try:
            fig.tight_layout(pad=0.8)
        except Exception:
            pass
    else:
        try:
            fig.subplots_adjust(left=0.14, right=0.96, top=0.90, bottom=0.13)
        except Exception:
            pass

# engine.py — Part 4 of 4 (Bonus Charts 9-12, Kivy PNG Renderer & PDF/PNG/TXT Exporters)

# ==============================================================================
# PART 7: BONUS CHARTS 9 TO 12 (RIST, ABP, SLAG WINDOW, FUEL/C) & DISPATCHER
# ==============================================================================
def _draw_rist_diagram(fig, bf52_res, burden_res):
    """Chart 9: Live Rist Operating Line (O/C vs. O/Fe) with Wustite reference."""
    rist = bf52_res.get("rist") if isinstance(bf52_res, dict) else {}
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}
    if not rist or not all(
        rist.get(k) is not None and math.isfinite(rist.get(k))
        for k in ("x_top", "y_top", "y_a", "slope", "y_x1")
    ):
        _draw_chart_placeholder(
            fig, "9. Rist Operating Diagram",
            "Insufficient Blast / Top Gas / Assay inputs\nto construct the Rist operating line.",
        )
        return

    x_top = float(rist["x_top"])
    y_top = float(rist["y_top"])
    y_a = float(rist["y_a"])
    slope = float(rist["slope"])
    y_x1 = float(rist["y_x1"])
    x_w = float(rist.get("x_w", 1.295))
    y_w = float(rist.get("y_w", 1.05))
    dr_ofe = rist.get("direct_red_o_fe")
    eta_co = v.get("r23")
    y_0_line = y_top - slope * x_top

    ax = fig.add_subplot(111)
    ax.axhline(0.0, color="#334155", lw=1.0)
    ax.axvline(0.0, color="#334155", lw=1.0)
    ax.axvline(1.0, color="#64748B", lw=1.0, ls="--", label="X=1 (Pure CO)")
    ax.axvline(2.0, color="#94A3B8", lw=0.8, ls=":")

    y_min = min(y_a, y_0_line, -0.8) - 0.25
    y_max = max(y_top, y_w, 1.55) + 0.28
    ax.axhspan(y_min, 0.0, color="#FEF3C7", alpha=0.28)
    ax.axhspan(0.0, y_max, color="#E0F2FE", alpha=0.24)

    if abs(y_w - y_a) > 1e-6 and x_w > 0.0:
        slope_w = (y_w - y_a) / x_w
        x_w_end = min(2.0, x_w + max(0.0, (y_top - y_w) / max(slope_w, 1e-6)))
        y_w_end = y_a + slope_w * x_w_end
        ax.plot(
            [0.0, x_w_end], [y_a, y_w_end],
            color="#16A34A", lw=1.4, ls=":", alpha=0.85,
            label=f"Ref via W (C/Fe={slope_w:.2f})",
        )

    ax.plot(
        [0.0, x_top], [y_0_line, y_top],
        color=C_BLUE, lw=2.4,
        label=f"Active C/Fe={slope:.2f}",
    )

    if abs(y_0_line - y_a) > 0.06:
        ax.plot(
            [0.0, x_top], [y_a, y_top],
            color="#7C3AED", lw=1.1, ls="-.", alpha=0.75,
            label="A->B Chord",
        )

    if y_x1 > 0.0:
        ax.plot(
            [1.0, 1.0], [0.0, min(y_x1, y_max)],
            color=C_RED, lw=3.2, solid_capstyle="round",
            label=f"DR O/Fe={y_x1:.2f}",
        )

    ax.scatter([0.0], [y_a], color="#D97706", s=46, zorder=6, edgecolor="black", label="Blast A")
    ax.scatter([x_top], [y_top], color=C_BLUE, s=50, zorder=6, edgecolor="black", label="Top Gas B")
    ax.scatter([x_w], [y_w], color="#16A34A", s=48, marker="D", zorder=7, edgecolor="black", label="Wustite W")

    ax.annotate(f"A({y_a:.2f})", xy=(0.0, y_a), xytext=(0.06, y_a - 0.04), fontsize=6.6, color="#92400E", fontweight="bold")
    ax.annotate(
        f"B({x_top:.2f},{y_top:.2f})",
        xy=(x_top, y_top), xytext=(max(0.95, x_top - 0.56), y_top + 0.08),
        fontsize=6.6, color=C_NAVY, fontweight="bold",
    )
    ax.annotate("W", xy=(x_w, y_w), xytext=(x_w + 0.04, y_w - 0.08), fontsize=6.8, color="#166534", fontweight="bold")

    eta_s = f"{eta_co:.1f}%" if (eta_co is not None and math.isfinite(eta_co)) else "--"
    dr_s = f"{dr_ofe:.2f}" if (dr_ofe is not None and math.isfinite(dr_ofe)) else "--"
    x_at_w = x_top - (y_top - y_w) / slope if abs(slope) > 1e-6 else x_top
    gap_w = x_w - x_at_w
    ax.text(
        0.04, y_max - 0.06,
        f"EtaCO: {eta_s} | DR: {dr_s}\nFuel: {burden_res['fuel_rate']:.1f} kg/t | W-gap: {gap_w:+.2f}",
        ha="left", va="top", fontsize=6.7, fontweight="bold", color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#93C5FD", alpha=0.94),
    )

    ax.set_title("Rist Operating Diagram (O/C vs O/Fe)", fontsize=9.1, fontweight="bold")
    ax.set_xlabel("Gas Oxidation Ratio (O/C = 1 + EtaCO)", fontsize=8.0)
    ax.set_ylabel("Burden Oxygen Ratio (O/Fe)", fontsize=8.0)
    ax.set_xlim(-0.08, max(2.05, x_top + 0.14))
    ax.set_ylim(y_min, y_max)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, ls=":", alpha=0.55)
    ax.legend(loc="lower right", fontsize=5.9, ncol=2)


def _draw_abp_thermal(fig, bf52_res, blt_data=None):
    """Chart 10: ABP radial thermocouple profile (P1, M1..M12, C1, P2) vs. BLT gas flow."""
    abp = bf52_res.get("abp_profile", {}) if isinstance(bf52_res, dict) else {}
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}
    p1 = abp.get("p1")
    p2 = abp.get("p2")
    c1 = abp.get("c1")
    m_slots = [(lbl, val) for lbl, val in abp.get("m_slots", []) if val is not None and math.isfinite(val)]
    avg_t = abp.get("avg")

    all_t = [t for t in (p1, p2, c1) if t is not None and math.isfinite(t)] + [t for _, t in m_slots]
    if not all_t:
        _draw_chart_placeholder(
            fig, "10. ABP Thermal Profile",
            "No Above-Burden Probe readings entered.\nEnter P1, C1, M1..M12, P2 in Tab 3 (Ops 52).",
        )
        return

    ax = fig.add_subplot(111)
    ax.axvspan(-1.0, -0.67, color="#FEF2F2", alpha=0.55)
    ax.axvspan(-0.67, -0.33, color="#FEFCE8", alpha=0.55)
    ax.axvspan(-0.33, 0.33, color="#EFF6FF", alpha=0.65)
    ax.axvspan(0.33, 0.67, color="#FEFCE8", alpha=0.55)
    ax.axvspan(0.67, 1.0, color="#FEF2F2", alpha=0.55)

    env_x, env_y = [], []
    m_avg = abp.get("m_avg")
    if p1 is not None and math.isfinite(p1):
        env_x.append(-0.90)
        env_y.append(p1)
    if m_avg is not None and math.isfinite(m_avg):
        env_x.append(-0.50)
        env_y.append(m_avg)
    if c1 is not None and math.isfinite(c1):
        env_x.append(0.0)
        env_y.append(c1)
    if m_avg is not None and math.isfinite(m_avg):
        env_x.append(0.50)
        env_y.append(m_avg)
    if p2 is not None and math.isfinite(p2):
        env_x.append(0.90)
        env_y.append(p2)

    handles = []
    if len(env_x) >= 2:
        l_env, = ax.plot(env_x, env_y, color=C_RED, lw=2.2, label="ABP Profile (C)")
        handles.append(l_env)

    if avg_t is not None and math.isfinite(avg_t):
        l_avg = ax.axhline(avg_t, color="#475569", lw=1.1, ls="--", label=f"Avg ({avg_t:.0f} C)")
        handles.append(l_avg)

    if p1 is not None and math.isfinite(p1):
        ax.scatter([-0.90], [p1], color="#DC2626", s=52, zorder=6, edgecolor="black")
        ax.text(-0.90, p1, f"P1\n{p1:.0f}", ha="center", va="bottom", fontsize=6.4, fontweight="bold", color="#991B1B")
    if p2 is not None and math.isfinite(p2):
        ax.scatter([0.90], [p2], color="#DC2626", s=52, zorder=6, edgecolor="black")
        ax.text(0.90, p2, f"P2\n{p2:.0f}", ha="center", va="bottom", fontsize=6.4, fontweight="bold", color="#991B1B")
    if c1 is not None and math.isfinite(c1):
        ax.scatter([0.0], [c1], color="#B91C1C", s=62, marker="^", zorder=7, edgecolor="black")
        ax.text(0.0, c1, f"C1\n{c1:.0f}", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#7F1D1D")

    left_m = [item for idx, item in enumerate(m_slots) if idx % 2 == 0]
    right_m = [item for idx, item in enumerate(m_slots) if idx % 2 == 1]
    for side, group in ((-1.0, left_m), (1.0, right_m)):
        if not group:
            continue
        xs = np.linspace(0.39, 0.61, len(group)) * side if len(group) > 1 else np.array([0.50 * side])
        for xv, (mlbl, mval) in zip(xs, group):
            ax.scatter([xv], [mval], color="#D97706", s=34, zorder=6, edgecolor="white")
            ax.text(xv, mval - 12.0, f"{mlbl}", ha="center", va="top", fontsize=5.8, color="#92400E", fontweight="bold")

    t_min = min(all_t)
    t_max = max(all_t)
    t_span = max(t_max - t_min, 80.0)
    y_lo = max(0.0, t_min - 0.25 * t_span)
    y_hi = t_max + 0.34 * t_span

    if blt_data is not None and len(blt_data.get("r_centers", [])):
        r_th = max(float(blt_data["R_throat"]), 1e-6)
        r_n = np.asarray(blt_data["r_centers"], dtype=float) / r_th
        vg = np.asarray(blt_data["v_gas_radial"], dtype=float)
        r_full = np.concatenate([-r_n[::-1], r_n])
        vg_full = np.concatenate([vg[::-1], vg])
        ax_r = ax.twinx()
        l_vg, = ax_r.plot(r_full, vg_full, color="#0284C7", lw=1.8, ls="-.", alpha=0.88, label="BLT BFG (m/s)")
        ax_r.set_ylabel("BLT Gas Vel (m/s)", fontsize=7.9, color="#0284C7")
        vg_top = max(float(np.max(vg_full)), 0.2) * 1.35
        ax_r.set_ylim(0.0, vg_top)
        ax_r.tick_params(axis="y", labelcolor="#0284C7", labelsize=7.2)
        handles.append(l_vg)

    cwi = v.get("r12")
    mwi = v.get("r10")
    pwi = v.get("r11")
    c_s = f"{cwi:.2f}" if (cwi is not None and math.isfinite(cwi)) else "--"
    m_s = f"{mwi:.2f}" if (mwi is not None and math.isfinite(mwi)) else "--"
    p_s = f"{pwi:.2f}" if (pwi is not None and math.isfinite(pwi)) else "--"
    asym = abs(p1 - p2) if (p1 is not None and p2 is not None and math.isfinite(p1) and math.isfinite(p2)) else None
    asym_s = f" | dP:{asym:.0f}C" if asym is not None else ""
    ax.text(
        0.0, y_hi - 0.02 * (y_hi - y_lo),
        f"CWI {c_s} | MWI {m_s} | PWI {p_s}{asym_s}",
        ha="center", va="top", fontsize=6.7, fontweight="bold", color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.20", fc="white", ec="#FCA5A5", alpha=0.93),
    )

    ax.set_title("ABP Radial Temp vs. BLT Gas Profile", fontsize=9.0, fontweight="bold")
    ax.set_xlabel("Normalized Radius (Wall -1 | Center 0 | Wall +1)", fontsize=7.8)
    ax.set_ylabel("ABP Temp (deg C)", fontsize=8.0, color="#991B1B")
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(y_lo, y_hi)
    ax.tick_params(labelsize=7.4)
    ax.grid(True, ls=":", alpha=0.55)
    if handles:
        ax.legend(handles=handles, loc="lower center", fontsize=6.2, ncol=3)


def _draw_slag_window(fig, cfg, burden_res):
    """Chart 11: 2D Slag B2 vs MgO% operating window + Flux Advisor bar comparison."""
    from matplotlib.patches import Rectangle

    p = cfg["params"]
    fa = cfg.get("flux_advisor", {})
    fr = burden_res.get("flux_rec", {})

    b2_min = safe_float(p.get("b2_min", 1.08), 1.08)
    b2_max = safe_float(p.get("b2_max", 1.20), 1.20)
    mgo_min = safe_float(p.get("mgo_min", 6.50), 6.50)
    mgo_max = safe_float(p.get("mgo_max", 9.50), 9.50)

    b2_cur = safe_float(burden_res.get("b2", 0.0))
    mgo_cur = safe_float(burden_res.get("mgo_pct", 0.0))
    b2_tgt = safe_float(fa.get("target_b2", 1.15), 1.15)
    mgo_tgt = safe_float(fa.get("target_mgo", 8.05), 8.05)

    gs = gridspec.GridSpec(2, 1, figure=fig, height_ratios=[2.25, 1.15], hspace=0.54)

    ax = fig.add_subplot(gs[0])
    x_lo = min(b2_min, b2_cur, b2_tgt) - 0.08
    x_hi = max(b2_max, b2_cur, b2_tgt) + 0.08
    y_lo = max(0.0, min(mgo_min, mgo_cur, mgo_tgt) - 1.5)
    y_hi = max(mgo_max, mgo_cur, mgo_tgt) + 1.8

    rect = Rectangle(
        (b2_min, mgo_min), max(0.01, b2_max - b2_min), max(0.1, mgo_max - mgo_min),
        facecolor="#BBF7D0", edgecolor="#15803D", linewidth=1.6, alpha=0.55,
        label="QC Target Window",
    )
    ax.add_patch(rect)

    inside = (b2_min <= b2_cur <= b2_max) and (mgo_min <= mgo_cur <= mgo_max)
    cur_col = C_OK_FG if inside else C_ERR_FG
    ax.scatter([b2_cur], [mgo_cur], color=cur_col, s=78, marker="o", edgecolor="black", zorder=6, label=f"Current ({b2_cur:.2f}, {mgo_cur:.1f}%)")
    ax.scatter([b2_tgt], [mgo_tgt], color=C_BLUE, s=66, marker="D", edgecolor="black", zorder=7, label=f"Target ({b2_tgt:.2f}, {mgo_tgt:.1f}%)")

    if math.hypot(b2_tgt - b2_cur, (mgo_tgt - mgo_cur) * 0.05) > 0.015:
        ax.annotate(
            "", xy=(b2_tgt, mgo_tgt), xytext=(b2_cur, mgo_cur),
            arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.4, ls="--", shrinkA=5, shrinkB=5),
        )

    al = burden_res.get("al2o3_pct", 0.0)
    m_al = burden_res.get("mgo_al2o3", 0.0)
    sv = burden_res.get("slag_vol", 0.0)
    s_sl = burden_res.get("s_slag_pct", 0.0)
    ax.text(
        0.02, 0.96,
        f"Al2O3: {al:.1f}% | MgO/Al: {m_al:.2f}\nSlag: {sv:.0f} kg/t | S: {s_sl:.2f}%",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=6.5, fontweight="bold", color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.20", fc="white", ec="#86EFAC", alpha=0.92),
    )

    ax.set_title("Slag Fluidity Window (B2 vs MgO%)", fontsize=9.0, fontweight="bold")
    ax.set_xlabel("Basicity B2 (CaO / SiO2)", fontsize=7.9)
    ax.set_ylabel("Slag MgO (%)", fontsize=7.9)
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(y_lo, y_hi)
    ax.tick_params(labelsize=7.4)
    ax.grid(True, ls=":", alpha=0.55)
    ax.legend(loc="lower right", fontsize=6.1)

    ax2 = fig.add_subplot(gs[1])
    labels = ["Limestone", "Dolomite", "Quartzite"]
    pm = burden_res["per_mat"]
    cur_vals = [pm["limestone"]["wet"], pm["dolomite"]["wet"], pm["quartzite"]["wet"]]
    rec_vals = [safe_float(fr.get("ls")), safe_float(fr.get("dol")), safe_float(fr.get("qtz"))]

    xs = np.arange(len(labels))
    bw = 0.34
    ax2.bar(xs - bw / 2.0, cur_vals, width=bw, color="#64748B", edgecolor="black", lw=0.6, label="Current")
    ax2.bar(xs + bw / 2.0, rec_vals, width=bw, color=C_BLUE, edgecolor="black", lw=0.6, label="Advisor Rec")

    ymax_f = max(max(cur_vals + rec_vals), 50.0)
    for i, (cv, rv) in enumerate(zip(cur_vals, rec_vals)):
        ax2.text(i - bw / 2.0, cv + 0.03 * ymax_f, f"{cv:.0f}", ha="center", va="bottom", fontsize=6.2, color="#334155")
        ax2.text(i + bw / 2.0, rv + 0.03 * ymax_f, f"{rv:.0f}", ha="center", va="bottom", fontsize=6.2, color=C_BLUE, fontweight="bold")

    ax2.set_xticks(xs)
    ax2.set_xticklabels(labels, fontsize=7.6, fontweight="bold")
    ax2.set_ylabel("kg / ch", fontsize=7.6)
    ax2.set_ylim(0.0, ymax_f * 1.32)
    ax2.tick_params(axis="y", labelsize=7.0)
    ax2.set_title(f"Flux Advisor ({fr.get('note', '-')[:36]})", fontsize=7.5, color=C_SLATE, fontweight="bold")
    ax2.grid(True, axis="y", ls=":", alpha=0.55)
    ax2.legend(loc="upper right", fontsize=6.0, ncol=2)


def _draw_fuel_carbon_split(fig, burden_res, bf52_res):
    """Chart 12: Fuel Rate, Carbon Input (kg/tHM) & Sulphur Load Share (%) breakdown."""
    hm_t = burden_res.get("hm_ton", 0.0)
    if hm_t <= 1e-6:
        _draw_chart_placeholder(
            fig, "12. Fuel & Carbon Split",
            "Hot Metal production is zero.\nCheck metallic charge & Fe% inputs in Tab 1/2.",
        )
        return

    pm = burden_res["per_mat"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}

    f_met = safe_float(burden_res.get("only_coke", 0.0))
    f_nut = safe_float(burden_res.get("nut_coke", 0.0))
    f_pci = safe_float(burden_res.get("pci_rate", 0.0))

    c_met = sum(pm[k]["c_kg"] for k in ("coke_1", "coke_2", "coke_3") if k in pm) / hm_t
    c_nut = pm["nut_coke"]["c_kg"] / hm_t if "nut_coke" in pm else 0.0
    c_pci = pm["pci_1"]["c_kg"] / hm_t if "pci_1" in pm else 0.0
    c_oth = max(0.0, burden_res["carbon_rate"] - (c_met + c_nut + c_pci))

    tot_s = max(burden_res["tot"]["s"], 1e-9)
    s_met = sum(pm[k]["s_kg"] for k in ("coke_1", "coke_2", "coke_3") if k in pm) / tot_s * 100.0
    s_nut = (pm["nut_coke"]["s_kg"] / tot_s * 100.0) if "nut_coke" in pm else 0.0
    s_pci = (pm["pci_1"]["s_kg"] / tot_s * 100.0) if "pci_1" in pm else 0.0
    s_oth = max(0.0, 100.0 - (s_met + s_nut + s_pci))

    gs = gridspec.GridSpec(2, 1, figure=fig, height_ratios=[1.8, 1.05], hspace=0.58)

    ax = fig.add_subplot(gs[0])
    cats = ["Fuel Rate\n(Dry)", "Carbon Rate\n(Fixed C)"]
    xs = np.array([0.0, 1.0])
    bw = 0.50

    b_met = np.array([f_met, c_met])
    b_nut = np.array([f_nut, c_nut])
    b_pci = np.array([f_pci, c_pci])
    b_oth = np.array([0.0, c_oth])

    ax.bar(xs, b_met, width=bw, color="#334155", edgecolor="white", label="Met Coke")
    ax.bar(xs, b_nut, width=bw, bottom=b_met, color="#0F766E", edgecolor="white", label="Nut Coke")
    ax.bar(xs, b_pci, width=bw, bottom=b_met + b_nut, color="#D97706", edgecolor="white", label="PCI Coal")
    if c_oth > 0.5:
        ax.bar(xs, b_oth, width=bw, bottom=b_met + b_nut + b_pci, color="#94A3B8", edgecolor="white", label="DRI/Other")

    totals = b_met + b_nut + b_pci + b_oth
    norm_fuel = v.get("r13")
    y_top = max(float(np.max(totals)), float(norm_fuel) if (norm_fuel is not None and math.isfinite(norm_fuel)) else 0.0, 100.0) * 1.24

    for i in range(2):
        ax.text(xs[i], totals[i] + 0.025 * y_top, f"{totals[i]:.1f}\nkg/t", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=C_NAVY)
        if b_met[i] > 45.0:
            ax.text(xs[i], b_met[i] * 0.5, f"{b_met[i]:.0f}", ha="center", va="center", fontsize=6.8, color="white", fontweight="bold")
        if b_pci[i] > 32.0:
            ax.text(xs[i], b_met[i] + b_nut[i] + b_pci[i] * 0.5, f"{b_pci[i]:.0f}", ha="center", va="center", fontsize=6.8, color="white", fontweight="bold")

    if norm_fuel is not None and math.isfinite(norm_fuel) and norm_fuel > 0.0:
        ax.plot([-0.34, 0.34], [norm_fuel, norm_fuel], color=C_RED, lw=2.0, ls="--", label=f"Norm ({norm_fuel:.0f})")

    ax.set_xticks(xs)
    ax.set_xticklabels(cats, fontsize=7.8, fontweight="bold")
    ax.set_ylabel("kg / tHM", fontsize=8.0)
    ax.set_ylim(0.0, y_top)
    ax.set_title("Fuel, Carbon & PCI Split (Dry Basis)", fontsize=9.0, fontweight="bold")
    ax.tick_params(axis="y", labelsize=7.4)
    ax.grid(True, axis="y", ls=":", alpha=0.55)
    ax.legend(loc="upper right", fontsize=6.0, ncol=2)

    ax2 = fig.add_subplot(gs[1])
    segs = [
        ("Met Coke", s_met, "#334155"),
        ("Nut", s_nut, "#0F766E"),
        ("PCI", s_pci, "#D97706"),
        ("Ore/Flux", s_oth, "#64748B"),
    ]
    left = 0.0
    for lbl, pct, col in segs:
        if pct <= 0.1:
            continue
        ax2.barh([0], [pct], left=left, height=0.55, color=col, edgecolor="white", lw=0.8, label=f"{lbl} {pct:.1f}%")
        if pct >= 10.0:
            ax2.text(left + pct / 2.0, 0.0, f"{pct:.0f}%", ha="center", va="center", fontsize=6.6, color="white", fontweight="bold")
        left += pct

    pc = burden_res.get("pci", {})
    ax2.set_xlim(0.0, 100.0)
    ax2.set_ylim(-0.48, 0.50)
    ax2.set_yticks([])
    ax2.set_xlabel("Total Sulphur Load Share (%)", fontsize=7.6)
    ax2.tick_params(axis="x", labelsize=7.2)
    ax2.set_title(
        f"S Load: {burden_res['s_load']:.2f} kg/t | PCI Share: {pc.get('fuel_share_pct', 0):.1f}% Fuel, {pc.get('c_share_pct', 0):.1f}% C",
        fontsize=7.3, fontweight="bold", color=C_SLATE,
    )
    ax2.legend(loc="lower center", bbox_to_anchor=(0.5, -0.58), fontsize=5.9, ncol=4, frameon=False)


def draw_any_chart(fig, chart_idx, cfg, burden_res, bf52_res, blt_data=None, base_blt=None, base_name=""):
    """
    Unified 12-chart dispatcher:
      - 0..7 : BLT Physics Charts (Part 6)
      - 8    : Rist Operating Diagram
      - 9    : ABP Radial Thermal Profile vs. BLT Gas Velocity
      - 10   : Slag Fluidity Window & Flux Advisor Bars
      - 11   : Fuel Rate, Carbon Input & Sulphur Share Breakdown
    """
    if 0 <= chart_idx <= 7:
        draw_blt_chart(fig, blt_data, chart_idx, base_data=base_blt, base_name=base_name)
        return

    title = CHART_NAMES[chart_idx] if 0 <= chart_idx < len(CHART_NAMES) else f"Chart {chart_idx + 1}"
    fig.clear()
    try:
        if chart_idx == 8:
            _draw_rist_diagram(fig, bf52_res, burden_res)
        elif chart_idx == 9:
            _draw_abp_thermal(fig, bf52_res, blt_data=blt_data)
        elif chart_idx == 10:
            _draw_slag_window(fig, cfg, burden_res)
        elif chart_idx == 11:
            _draw_fuel_carbon_split(fig, burden_res, bf52_res)
        else:
            _draw_chart_placeholder(fig, title, "Unsupported chart index.")
            return
    except Exception as exc:
        _draw_chart_placeholder(fig, title, f"Chart render note:\n{exc}")
        return

    if chart_idx in (8, 9):
        try:
            fig.tight_layout(pad=0.8)
        except Exception:
            pass
    else:
        try:
            fig.subplots_adjust(left=0.14, right=0.96, top=0.90, bottom=0.19 if chart_idx == 11 else 0.14)
        except Exception:
            pass


def render_chart_png_bytes(
    chart_idx, cfg, burden_res, bf52_res,
    blt_data=None, base_blt=None, base_name="",
    figsize=(5.0, 4.3), dpi=135
):
    """
    Headless Agg renderer returning in-memory PNG bytes for Kivy Image widgets.
    Avoids disk I/O and Tkinter dependencies on Android APKs.
    """
    fig = Figure(figsize=figsize, dpi=dpi, facecolor="white")
    FigureCanvasAgg(fig)
    draw_any_chart(
        fig, chart_idx, cfg, burden_res, bf52_res,
        blt_data=blt_data, base_blt=base_blt, base_name=base_name,
    )
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    return buf.getvalue()


# ==============================================================================
# PART 8: UNIFIED REPORTS, 1-PAGE BURDEN PDF, 15-PAGE MASTER SHIFT PDF & PNGs
# ==============================================================================
def _xml_esc(text):
    """Escape text for ReportLab Paragraph XML markup."""
    return (
        ascii_clean(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _pdf_esc(text):
    """Escape text for pure-Python PDF 1.4 text operators."""
    return (
        ascii_clean(text)
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _wrap_lines(text, width=64):
    """Word-wrap multiline text safely without requiring external imports."""
    out = []
    for raw_ln in str(text).splitlines():
        if len(raw_ln) <= width:
            out.append(raw_ln)
            continue
        words = raw_ln.split(" ")
        cur = ""
        for w in words:
            if not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= width:
                cur = f"{cur} {w}"
            else:
                out.append(cur)
                cur = w
            while len(cur) > width:
                out.append(cur[:width])
                cur = cur[width:]
        if cur:
            out.append(cur)
    return out


def safe_file_tag(raw, fallback="RML6"):
    cleaned = "".join(ch if ch.isalnum() else "_" for ch in str(raw).strip()).strip("_")
    return cleaned or fallback


def build_unified_text_report(
    cfg, burden_res, bf52_res, health,
    blt_data=None, base_blt=None, base_name=""
):
    """
    Build a narrow monospace shift report (<= 38 chars/line) combining Health Advisor,
    Burden/Slag/PCI, all 52 Process Formulas & BLT Simulator with optional A/B Delta.
    """
    meta = cfg["meta"]
    p = cfg["params"]
    r = burden_res
    pc = r["pci"]
    v = bf52_res.get("vals", {})
    abp_cnt = bf52_res.get("abp_counts", {})
    now_str = datetime.datetime.now().strftime("%d-%b-%Y %H:%M")

    lines = [
        f"=== BF RML#6 MASTER SUITE v{APP_VERSION} ===",
        f"Date   : {now_str}",
        f"Charge : {meta.get('charge_no', '-')}",
        f"Plant  : {ascii_clean(meta.get('plant_name', ''))[:28]}",
        f"WV/Thr : {safe_float(p.get('working_vol_m3')):.0f}m3 | "
        f"{safe_float(p.get('throat_dia_m')):.2f}m",
        "",
    ]

    for hln in format_health_report_text(health).splitlines():
        lines.extend(_wrap_lines(hln, width=36))

    lines += [
        "",
        "=== BURDEN, SLAG & PCI ===",
        f"Metallic : {safe_float(meta.get('total_metallic_kg')):,.0f} kg "
        f"({r['mix_sum']:.1f}%)",
        f"Chg Rate : {safe_float(meta.get('charge_rate_hr')):.2f} ch/hr",
        f"HM / Chg : {r['hm_kg']:,.1f} kg ({r['hm_ton']:.3f} t)",
        f"Daily HM : {r['hm_day']:,.0f} t/d | Yld {r['net_yield']:.2f}%",
        f"HM Mn/P  : {r['mn_hm_pct']:.2f}% / {r['p_hm_pct']:.3f}%",
        f"Slag Vol : {r['slag_vol']:.1f} kg/t ({r['slag_day']:,.0f} t/d)",
        f"CaO/MgO  : {r['cao_pct']:.2f}% / {r['mgo_pct']:.2f}%",
        f"SiO2/Al  : {r['sio2_pct']:.2f}% / {r['al2o3_pct']:.2f}%",
        f"MnO/S    : {r['mno_pct']:.2f}% / {r['s_slag_pct']:.2f}% (Ls {r['ls']:.0f})",
        f"B2/B3/B4 : {r['b2']:.3f} / {r['b3']:.3f} / {r['b4']:.3f}",
        f"Met/Nut  : {r['only_coke']:.1f} / {r['nut_coke']:.1f} kg/t dry",
        f"Fuel/C   : {r['fuel_rate']:.1f} / {r['carbon_rate']:.1f} kg/t",
        f"O/C|Fe/C : {r['ore_coke']:.2f} | {r['fe_c']:.2f}",
        f"Alk/S/M  : {r['alk_load']:.2f}/{r['s_load']:.2f}/{r['moist_load']:.1f}",
        f"PCI W/D  : {pc['wet_kg_hr']:,.0f}/{pc['dry_kg_hr']:,.0f} kg/h",
        f"PCI/Chg  : {pc['wet_kg_ch']:,.1f}w / {pc['dry_kg_ch']:,.1f}d",
        f"PCI Rate : {pc['rate_dry_thm']:.1f} kg/t ({pc['fuel_share_pct']:.1f}%)",
        f"Throat   : {r['thr_met_mm']:.0f}M/{r['thr_coke_mm']:.0f}C/"
        f"{r['thr_tot_mm']:.0f}T mm",
        f"Belly    : {r['bel_met_mm']:.1f}M/{r['bel_coke_mm']:.1f}C/"
        f"{r['bel_tot_mm']:.1f}T mm",
        f"Flux Rec : LS {r['flux_rec']['ls']:.0f} | "
        f"Dol {r['flux_rec']['dol']:.0f} | Qtz {r['flux_rec']['qtz']:.0f}",
        "",
        "--- ACTIVE MATERIALS (kg/ch) ---",
        f"{'Material':<15}{'Wet':>7}{'Dry':>7}{'Fe':>6}",
    ]
    for item in cfg["materials"]:
        pm = r["per_mat"][item["id"]]
        if pm["wet"] > 0.01:
            lines.append(
                f"{ascii_clean(item['name'])[:15]:<15}"
                f"{pm['wet']:>7.0f}{pm['dry']:>7.0f}{pm['fe_kg']:>6.0f}"
            )

    lines += ["", "=== 52 PROCESS FORMULAS ==="]
    for sec_title, items in BF52_RESULT_SECTIONS:
        lines.append(f"-- {sec_title} --")
        for key, label, unit, dec in items:
            val_s = fmt_num(v.get(key), dec=dec)
            if key == "r10":
                u_tag = f"{abp_cnt.get('m', 0)}/12"
            elif key == "r11":
                u_tag = f"{abp_cnt.get('p', 0)}/2"
            elif key == "r12":
                u_tag = f"{abp_cnt.get('c', 0)}/1"
            else:
                u_tag = unit[:8]
            short_lbl = label.split(". ", 1)[-1][:17]
            lines.append(f"{short_lbl:<17}{val_s:>9} {u_tag}")

    lines += ["", "=== BLT SIMULATOR ==="]
    if blt_data is None:
        lines.append("BLT run pending. Open Tab 4 & RUN.")
    else:
        f_cfg = blt_data["f_cfg"]
        fer = blt_data["fer_res"]
        coke = blt_data["coke_res"]
        sh = fer["shares"]
        di = blt_data["drift_info"]
        lines += [
            f"BFG Flow : {blt_data['bfg_flow']:,.0f} Nm3/h",
            f"BFG Mean : {blt_data['v_gas_mean']:.2f} m/s | "
            f"{blt_data['rho_g']:.2f} kg/m3",
            f"BlastInt : {blt_data['blast_intensity']:.2f} Nm3/m/m3",
            f"Mix %    : S{sh['sinter']*100:.0f} P{sh['pellet']*100:.0f} "
            f"O{sh['iron_ore']*100:.0f}",
            f"Bunker   : {fer['bunker_order']}",
            f"Coke/Fer : {coke['total_mass_kg']/1000:.2f}t / "
            f"{fer['total_mass_kg']/1000:.2f}t",
            f"CokePush : +{coke['coke_push_center_t']:.2f}t to Center",
            f"Mean O/C : {blt_data['mean_oc']:.2f} t/t (3-cycle)",
            f"Descent  : {di['descent_m_hr']:.2f}m/h "
            f"({di['descent_cm_min']:.1f}cm/m)",
            f"Drift    : +{di['active_drift_m']:.2f}m ({di['drift_label']})",
            f"SL Drift : {f_cfg['operating_sl']:.2f}->{di['op_sl_drift']:.2f}m",
            f"Outer{di['angle']:.0f}d : {di['r_normal']:.2f}->"
            f"{di['r_drift']:.2f}m {'WALL!' if di['wall_hit'] else 'OK'}",
            f"ASC Trim : {di['angle']:.1f}->{di['asc_angle']:.1f}d "
            f"({di['asc_trim']:+.1f}d)",
            "",
            f"{'Zone':<7}{'O/C':<6}{'Pel%':<6}{'GasV':<6}{'Gas%'}",
        ]
        for zs in blt_data["zone_stats"]:
            z_oc = f"{zs['oc']:.2f}" if math.isfinite(zs["oc"]) else "N/A"
            lines.append(
                f"{zs['label']:<7}{z_oc:<6}{zs['pellet_pct']:<6.1f}"
                f"{zs['gas_vel']:<6.2f}{zs['gas_share_pct']:.1f}%"
            )

        if base_blt is not None:
            lines += [
                "",
                f"-- A/B DELTA vs {base_name[:14]} --",
                f"{'Zone':<7}{'dO/C':<8}{'dPel%':<8}{'dGasV'}",
            ]
            for zc, zb in zip(blt_data["zone_stats"], base_blt["zone_stats"]):
                doc = (zc["oc"] - zb["oc"]) if (math.isfinite(zc["oc"]) and math.isfinite(zb["oc"])) else 0.0
                lines.append(
                    f"{zc['label']:<7}{doc:+6.2f}  "
                    f"{zc['pellet_pct'] - zb['pellet_pct']:+5.1f}%  "
                    f"{zc['gas_vel'] - zb['gas_vel']:+.2f}"
                )

        lines += [
            "",
            f"-- COKE RINGS ({coke['total_mass_kg']/1000:.2f} t) --",
            f"{'Rng':<4}{'Ang':<5}{'Rot':<5}{'Drop':<6}{'Wl':<4}{'Wt(t)'}",
        ]
        for rg in coke["rings"]:
            wh = "Y" if rg["wall_hit"] else "N"
            lines.append(
                f"R{rg['ring_no']:<3}{rg['angle']:<5.1f}{rg['rotations']:<5.1f}"
                f"{rg['drop_radius']:<6.2f}{wh:<4}{rg['mass_kg']/1000:.2f}"
            )

        lines += [
            "",
            f"-- FERROUS RINGS ({fer['total_mass_kg']/1000:.2f} t) --",
            f"{'Rng':<4}{'Ang':<4}{'Drop':<6}{'S%':<4}{'P%':<4}{'O%':<4}{'Wt'}",
        ]
        for rg in fer["rings"]:
            rs = rg["ring_shares"]
            lines.append(
                f"R{rg['ring_no']:<3}{rg['angle']:<4.0f}{rg['drop_radius']:<6.2f}"
                f"{rs['sinter']*100:<4.0f}{rs['pellet']*100:<4.0f}"
                f"{rs['iron_ore']*100:<4.0f}{rg['mass_kg']/1000:.1f}"
            )

    return "\n".join(lines)


def export_burden_pdf_1page(cfg, burden_res, bf52_res, filepath):
    """Export crisp 1-page A4 Burden Sheet PDF (ReportLab primary, pure-Python fallback)."""
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    try:
        import reportlab  # noqa: F401
        _export_burden_pdf_reportlab(cfg, burden_res, bf52_res, filepath)
        return "ReportLab PDF"
    except Exception:
        _export_burden_pdf_pure_python(cfg, burden_res, bf52_res, filepath)
        return "Built-in PDF"


def _export_burden_pdf_reportlab(cfg, r, bf52_res, filepath):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    doc = SimpleDocTemplate(
        filepath, pagesize=A4,
        leftMargin=8 * mm, rightMargin=8 * mm, topMargin=7 * mm, bottomMargin=7 * mm,
    )
    st = getSampleStyleSheet()
    s_t = ParagraphStyle("T", parent=st["Normal"], fontName="Helvetica-Bold", fontSize=12.5, textColor=colors.white, leading=15)
    s_s = ParagraphStyle("S", parent=st["Normal"], fontName="Helvetica", fontSize=7.7, textColor=colors.HexColor("#E2ECF5"), leading=10)
    s_h = ParagraphStyle("H", parent=st["Normal"], fontName="Helvetica-Bold", fontSize=8.7, textColor=colors.HexColor("#162B49"), spaceBefore=2.5, spaceAfter=1.5)
    s_n = ParagraphStyle("N", parent=st["Normal"], fontName="Helvetica-Oblique", fontSize=6.8, textColor=colors.HexColor("#52606D"))
    navy, slate, ice, zebra, gridc = (colors.HexColor(x) for x in ("#162B49", "#2B5468", "#DAE8F6", "#F5F7FA", "#C5CDD8"))

    now_str = datetime.datetime.now().strftime("%d-%b-%Y %H:%M")
    plant = _xml_esc(cfg["meta"].get("plant_name", "BLAST FURNACE RML#6"))
    chrg = _xml_esc(cfg["meta"].get("charge_no", ""))
    pc = r["pci"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}
    elems = []

    banner = Table([
        [Paragraph(f"{plant} - BURDEN SHEET", s_t)],
        [Paragraph(
            f"Charge: {chrg} | Date: {now_str} | Metallic: {safe_float(cfg['meta']['total_metallic_kg']):,.0f} kg | "
            f"Rate: {safe_float(cfg['meta']['charge_rate_hr']):.2f} ch/hr | "
            f"PCI: {pc['wet_kg_hr']:,.1f} kg/hr ({pc['wet_kg_ch']:,.1f} kg/ch)", s_s,
        )],
    ], colWidths=[194 * mm])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), navy),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (0, 0), 5),
        ("BOTTOMPADDING", (0, 1), (0, 1), 5),
    ]))
    elems += [banner, Spacer(1, 2 * mm)]

    kpi_t = Table([
        ["HM / Charge", "Slag Vol", "Basicity B2", "S in Slag", "Fuel Rate", "Carbon Rate", "Daily HM"],
        [
            f"{r['hm_kg']:,.0f} kg", f"{r['slag_vol']:.1f} kg/t", f"{r['b2']:.3f}",
            f"{r['s_slag_pct']:.2f}%", f"{r['fuel_rate']:.1f} kg/t",
            f"{r['carbon_rate']:.1f} kg/t", f"{r['hm_day']:,.0f} t/d",
        ],
    ], colWidths=[27.7 * mm] * 7)
    kpi_t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), slate), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, 0), 7),
        ("BACKGROUND", (0, 1), (-1, 1), ice), ("TEXTCOLOR", (0, 1), (-1, 1), navy),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"), ("FONTSIZE", (0, 1), (-1, 1), 8.3),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("GRID", (0, 0), (-1, -1), 0.4, gridc),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    elems += [kpi_t, Spacer(1, 1.8 * mm), Paragraph("1. ACTIVE RAW MATERIAL DISTRIBUTION & LAYER THICKNESS", s_h)]

    rm_rows = [["Material", "Cat", "Wet kg", "Dry kg", "Fe kg", "CaO", "MgO", "SiO2", "Al2O3", "S kg", "C kg", "Vol m3", "Bel mm"]]
    for item in cfg["materials"]:
        pm = r["per_mat"][item["id"]]
        if pm["wet"] <= 0.001:
            continue
        rm_rows.append([
            ascii_clean(item["name"])[:18], ascii_clean(item["cat"])[:8],
            f"{pm['wet']:,.1f}", f"{pm['dry']:,.1f}", f"{pm['fe_kg']:,.1f}",
            f"{pm['cao_kg']:,.1f}", f"{pm['mgo_kg']:,.1f}", f"{pm['sio2_kg']:,.1f}",
            f"{pm['al2o3_kg']:,.1f}", f"{pm['s_kg']:.2f}", f"{pm['c_kg']:,.1f}",
            f"{pm['vol']:.2f}", f"{pm['bel_mm']:.1f}",
        ])
    t = r["tot"]
    hm_t = r["hm_ton"] if r["hm_ton"] > 0.0 else 1.0
    rm_rows.append([
        "TOTAL/CHARGE", "-", f"{t['wet']:,.1f}", f"{t['dry']:,.1f}", f"{t['fe']:,.1f}",
        f"{t['cao']:,.1f}", f"{t['mgo']:,.1f}", f"{t['sio2']:,.1f}", f"{t['al2o3']:,.1f}",
        f"{t['s']:.2f}", f"{t['c']:,.1f}", f"{t['vol']:.2f}", f"{t['bel_mm']:.1f}",
    ])
    rm_rows.append([
        "LOAD (kg/tHM)", "-", f"{t['wet']/hm_t:,.1f}", f"{t['dry']/hm_t:,.1f}", f"{t['fe']/hm_t:,.1f}",
        f"{t['cao']/hm_t:,.1f}", f"{t['mgo']/hm_t:,.1f}", f"{t['sio2']/hm_t:,.1f}", f"{t['al2o3']/hm_t:,.1f}",
        f"{t['s']/hm_t:.2f}", f"{t['c']/hm_t:,.1f}", f"{t['vol']/hm_t:.2f}", "-",
    ])
    t_rm = Table(
        rm_rows,
        colWidths=[31 * mm, 14 * mm, 15 * mm, 15 * mm, 15 * mm, 13 * mm, 12 * mm, 14 * mm, 13 * mm, 12 * mm, 15 * mm, 12 * mm, 13 * mm],
    )
    rms = [
        ("BACKGROUND", (0, 0), (-1, 0), navy), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 6.5),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("ALIGN", (0, 0), (1, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.35, gridc),
        ("BACKGROUND", (0, -2), (-1, -2), ice),
        ("FONTNAME", (0, -2), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, -1), (-1, -1), zebra),
        ("TOPPADDING", (0, 0), (-1, -1), 1.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4),
    ]
    for i in range(2, len(rm_rows) - 2, 2):
        rms.append(("BACKGROUND", (0, i), (-1, i), zebra))
    t_rm.setStyle(TableStyle(rms))
    elems += [t_rm, Spacer(1, 1.8 * mm), Paragraph("2. BLENDED MATERIAL WEIGHTED CHEMISTRY (DRY BASIS)", s_h)]

    bl_rows = [["Blend Category", "Wet kg", "Moist%", "Fe%", "CaO%", "MgO%", "SiO2%", "Al2O3%", "B2", "Ash%", "F.C.%", "S%"]]
    for cat in MULTI_CATS:
        b = r["blends"][cat]
        bl_rows.append([
            cat, f"{b['wet']:,.0f}", f"{b['moist']:.2f}", f"{b['fe']:.2f}", f"{b['cao']:.2f}",
            f"{b['mgo']:.2f}", f"{b['sio2']:.2f}", f"{b['al2o3']:.2f}", f"{b['b2']:.2f}",
            f"{b['ash']:.2f}", f"{b['fc']:.2f}", f"{b['s']:.2f}",
        ])
    t_bl = Table(
        bl_rows,
        colWidths=[29 * mm, 18 * mm, 14 * mm, 14 * mm, 14 * mm, 14 * mm, 15 * mm, 15 * mm, 14 * mm, 15 * mm, 17 * mm, 15 * mm],
    )
    t_bl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), slate), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.35, gridc),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
        ("TOPPADDING", (0, 0), (-1, -1), 1.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4),
    ]))
    elems += [t_bl, Spacer(1, 1.8 * mm), Paragraph("3. PCI INJECTION BREAKDOWN (FROM kg/hr & ch/hr)", s_h)]

    tuy_s = f"{pc['per_tuy_kg_hr']:,.1f} kg/hr ({pc['per_tuy_kg_min']:.2f}/min)" if pc["per_tuy_kg_hr"] is not None else "N/A"
    pci_t = Table([
        ["Wet Inj (kg/hr)", "Dry Inj (kg/hr)", "Wet / Dry (kg/ch)", "Rate W/D (kg/t)", "Daily W/D (t/d)", "Per Tuyere"],
        [
            f"{pc['wet_kg_hr']:,.1f} ({pc['wet_t_hr']:.2f} t/h)",
            f"{pc['dry_kg_hr']:,.1f} ({pc['dry_t_hr']:.2f} t/h)",
            f"{pc['wet_kg_ch']:,.1f} / {pc['dry_kg_ch']:,.1f}",
            f"{pc['rate_wet_thm']:.2f} / {pc['rate_dry_thm']:.2f}",
            f"{pc['wet_t_day']:.1f} / {pc['dry_t_day']:.1f}",
            tuy_s,
        ],
        ["C (kg/hr | kg/ch)", "Ash (kg/hr | kg/ch)", "S (kg/hr | kg/ch)", "Alk (kg/hr | kg/ch)", "Fuel / C / S Share", "Slag Oxides (kg/ch)"],
        [
            f"{pc['c_kg_hr']:,.1f} | {pc['c_kg_ch']:,.1f}",
            f"{pc['ash_kg_hr']:,.1f} | {pc['ash_kg_ch']:,.1f}",
            f"{pc['s_kg_hr']:.1f} | {pc['s_kg_ch']:.2f}",
            f"{pc['alk_kg_hr']:.1f} | {pc['alk_kg_ch']:.2f}",
            f"{pc['fuel_share_pct']:.1f}% / {pc['c_share_pct']:.1f}% / {pc['s_share_pct']:.1f}%",
            f"SiO2 {pc['sio2_kg_ch']:.1f} | Al {pc['al2o3_kg_ch']:.1f}",
        ],
    ], colWidths=[32.3 * mm] * 6)
    pci_t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 2), (-1, 2), slate), ("TEXTCOLOR", (0, 2), (-1, 2), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.5), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.35, gridc),
        ("BACKGROUND", (0, 1), (-1, 1), zebra), ("BACKGROUND", (0, 3), (-1, 3), zebra),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
    ]))
    elems += [pci_t, Spacer(1, 1.8 * mm), Paragraph("4. HOT METAL, SLAG, FUEL & BURDEN GEOMETRY SUMMARY", s_h)]

    lr = [
        ("HOT METAL & SLAG", "Value"),
        ("Hot Metal / Charge", f"{r['hm_kg']:,.1f} kg ({r['hm_ton']:.3f} t)"),
        ("Net Metallic Yield", f"{r['net_yield']:.2f} %"),
        ("HM Si/Mn/S/P/C", f"{cfg['hm_targets']['si_pct']:.2f}/{r['mn_hm_pct']:.2f}/{cfg['hm_targets']['s_pct']:.3f}/{r['p_hm_pct']:.3f}/{cfg['hm_targets']['c_pct']:.2f}%"),
        ("Slag / Charge & Vol", f"{r['slag_kg']:,.1f} kg | {r['slag_vol']:.1f} kg/t"),
        ("Slag CaO / MgO", f"{r['cao_pct']:.2f}% / {r['mgo_pct']:.2f}%"),
        ("Slag SiO2 / Al2O3", f"{r['sio2_pct']:.2f}% / {r['al2o3_pct']:.2f}%"),
        ("Slag MnO / S (Rect.)", f"{r['mno_pct']:.2f}% / {r['s_slag_pct']:.2f}%"),
        ("Basicity B2/B3/B4", f"{r['b2']:.3f} / {r['b3']:.3f} / {r['b4']:.3f}"),
        ("Partition Ratio Ls", f"{r['ls']:.1f} (Gas Loss {cfg['params']['s_gas_loss_pct']:.1f}%)"),
    ]
    rr = [
        ("FUEL, GEOMETRY & OUTPUT", "Value"),
        ("Met / Nut Coke (Dry)", f"{r['only_coke']:.2f} / {r['nut_coke']:.2f} kg/t"),
        ("Total Coke / PCI (Dry)", f"{r['tot_coke']:.2f} / {r['pci_rate']:.2f} kg/t"),
        ("Fuel / Carbon Rate", f"{r['fuel_rate']:.2f} / {r['carbon_rate']:.2f} kg/t"),
        ("Ore/Coke | Fe/C", f"{r['ore_coke']:.2f} | {r['fe_c']:.2f}"),
        ("Avg Coke Moist | Flux", f"{r['avg_coke_moist']:.2f}% | {r['flux_rate']:.1f} kg/t"),
        ("Alkali / S / Moist", f"{r['alk_load']:.2f} / {r['s_load']:.2f} / {r['moist_load']:.1f} kg/t"),
        ("Vol (Met/Coke/Tot)", f"{r['met_vol']:.2f} / {r['coke_vol']:.2f} / {t['vol']:.2f} m3"),
        ("Throat / Belly Layer", f"{r['thr_tot_mm']:.0f} / {r['bel_tot_mm']:.1f} mm ({cfg['params']['belly_dens_mode']})"),
        ("Tuyeres | Daily HM", f"{r['burden_tuy']:.2f} ch ({r['res_hr']:.1f}h) | {r['hm_day']:,.0f} t/d"),
    ]
    t_sum = Table([[a[0], a[1], "", b[0], b[1]] for a, b in zip(lr, rr)], colWidths=[38 * mm, 56 * mm, 6 * mm, 40 * mm, 54 * mm])
    t_sum.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (1, 0), navy), ("BACKGROUND", (3, 0), (4, 0), navy),
        ("TEXTCOLOR", (0, 0), (1, 0), colors.white), ("TEXTCOLOR", (3, 0), (4, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"), ("ALIGN", (4, 1), (4, -1), "RIGHT"),
        ("GRID", (0, 0), (1, -1), 0.35, gridc), ("GRID", (3, 0), (4, -1), 0.35, gridc),
        ("ROWBACKGROUNDS", (0, 1), (1, -1), [colors.white, zebra]),
        ("ROWBACKGROUNDS", (3, 1), (4, -1), [colors.white, zebra]),
        ("TOPPADDING", (0, 0), (-1, -1), 1.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4),
    ]))
    sb_s = f"{fmt_num(v.get('r50'), 0)} Nm3/tHM"
    vel_s = f"{fmt_num(v.get('r49'), 1)} m/s"
    raft_s = f"{fmt_num(v.get('r01'), 0)} C"
    eta_s = f"{fmt_num(v.get('r23'), 1)}%"
    dci_s = f"{fmt_num(v.get('r31'), 1)} C"
    elems += [
        t_sum,
        Spacer(1, 1.8 * mm),
        Paragraph(
            f"Blast/Hearth: SPWR={sb_s} | TuyVel={vel_s} | RAFT={raft_s} | EtaCO={eta_s} | DCI={dci_s} || "
            f"Params: FeY={cfg['params']['fe_yield_pct']:.2f}%, MnR={cfg['params']['mn_rec_pct']:.1f}%, "
            f"PR={cfg['params']['p_rec_pct']:.1f}%, SGas={cfg['params']['s_gas_loss_pct']:.1f}%, CaS={cfg['params']['cas_adj']}",
            s_n,
        ),
    ]
    doc.build(elems)


def _export_burden_pdf_pure_python(cfg, r, bf52_res, filepath):
    """Zero-dependency pure-Python PDF 1.4 generator (works natively in Android APK)."""
    now_str = datetime.datetime.now().strftime("%d-%b-%Y %H:%M")
    plant = ascii_clean(cfg["meta"].get("plant_name", "BLAST FURNACE RML#6"))
    chrg = ascii_clean(cfg["meta"].get("charge_no", ""))
    t = r["tot"]
    hm_t = r["hm_ton"] if r["hm_ton"] > 0.0 else 1.0
    pc = r["pci"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}

    lines = [
        f"{plant} - BURDEN SHEET",
        f"Charge: {chrg} | Date: {now_str} | Metallic: {safe_float(cfg['meta']['total_metallic_kg']):,.0f} kg | Rate: {safe_float(cfg['meta']['charge_rate_hr']):.2f} ch/hr",
        "=" * 94,
        f"HM: {r['hm_kg']:,.1f} kg | Slag: {r['slag_vol']:.1f} kg/t | B2: {r['b2']:.3f} | S Slag: {r['s_slag_pct']:.2f}% | Fuel: {r['fuel_rate']:.1f} | C: {r['carbon_rate']:.1f}",
        "=" * 94,
        f"{'Material':<18} {'Wet kg':>8} {'Dry kg':>8} {'Fe kg':>8} {'CaO':>7} {'MgO':>6} {'SiO2':>7} {'Al2O3':>7} {'S kg':>6} {'C kg':>7} {'Vol':>5}",
        "-" * 94,
    ]
    for item in cfg["materials"]:
        pm = r["per_mat"][item["id"]]
        if pm["wet"] > 0.001:
            lines.append(
                f"{ascii_clean(item['name'])[:18]:<18} {pm['wet']:8.1f} {pm['dry']:8.1f} "
                f"{pm['fe_kg']:8.1f} {pm['cao_kg']:7.1f} {pm['mgo_kg']:6.1f} {pm['sio2_kg']:7.1f} "
                f"{pm['al2o3_kg']:7.1f} {pm['s_kg']:6.2f} {pm['c_kg']:7.1f} {pm['vol']:5.2f}"
            )
    lines += [
        "-" * 94,
        f"{'TOTAL / CHARGE':<18} {t['wet']:8.1f} {t['dry']:8.1f} {t['fe']:8.1f} {t['cao']:7.1f} {t['mgo']:6.1f} {t['sio2']:7.1f} {t['al2o3']:7.1f} {t['s']:6.2f} {t['c']:7.1f} {t['vol']:5.2f}",
        f"{'LOAD (kg/tHM)':<18} {t['wet']/hm_t:8.1f} {t['dry']/hm_t:8.1f} {t['fe']/hm_t:8.1f} {t['cao']/hm_t:7.1f} {t['mgo']/hm_t:6.1f} {t['sio2']/hm_t:7.1f} {t['al2o3']/hm_t:7.1f} {t['s']/hm_t:6.2f} {t['c']/hm_t:7.1f} {t['vol']/hm_t:5.2f}",
        "",
        "PCI INJECTION SUMMARY (FROM kg/hr & ch/hr)",
        f"Wet Inj: {pc['wet_kg_hr']:,.1f} kg/hr ({pc['wet_t_hr']:.3f} t/h) | Dry Inj: {pc['dry_kg_hr']:,.1f} kg/hr ({pc['dry_t_day']:.1f} t/d dry)",
        f"Per Chrg: {pc['wet_kg_ch']:,.1f} wet / {pc['dry_kg_ch']:,.1f} dry kg | Rate: {pc['rate_wet_thm']:.2f} wet / {pc['rate_dry_thm']:.2f} dry kg/tHM",
        f"C: {pc['c_kg_hr']:,.1f} kg/h ({pc['c_kg_ch']:,.1f}/ch) | Ash: {pc['ash_kg_hr']:,.1f} kg/h | S: {pc['s_kg_hr']:.1f} kg/h | Fuel%: {pc['fuel_share_pct']:.1f}%",
        "",
        "BLENDED CHEMISTRY (DRY BASIS)",
        f"{'Category':<14} {'Wet kg':>8} {'Moist%':>7} {'Fe%':>7} {'CaO%':>7} {'MgO%':>7} {'SiO2%':>7} {'Al2O3%':>7} {'B2':>6} {'Ash%':>6} {'FC%':>7} {'S%':>6}",
        "-" * 94,
    ]
    for cat in MULTI_CATS:
        b = r["blends"][cat]
        lines.append(
            f"{cat:<14} {b['wet']:8.0f} {b['moist']:7.2f} {b['fe']:7.2f} {b['cao']:7.2f} "
            f"{b['mgo']:7.2f} {b['sio2']:7.2f} {b['al2o3']:7.2f} {b['b2']:6.2f} "
            f"{b['ash']:6.2f} {b['fc']:7.2f} {b['s']:6.2f}"
        )
    lines += [
        "",
        f"HM/Chrg: {r['hm_kg']:,.1f} kg ({r['hm_ton']:.3f} t) | Yield: {r['net_yield']:.2f}% | Met/Nut Coke: {r['only_coke']:.2f}/{r['nut_coke']:.2f} kg/t",
        f"Slag: {r['slag_kg']:,.1f} kg ({r['slag_vol']:.1f} kg/t) | B2/B3/B4: {r['b2']:.3f}/{r['b3']:.3f}/{r['b4']:.3f} | Fuel/C: {r['fuel_rate']:.2f}/{r['carbon_rate']:.2f}",
        f"Slag CaO/MgO/SiO2/Al2O3/S: {r['cao_pct']:.2f}/{r['mgo_pct']:.2f}/{r['sio2_pct']:.2f}/{r['al2o3_pct']:.2f}/{r['s_slag_pct']:.2f}% | Ls: {r['ls']:.1f}",
        f"Throat: {r['thr_met_mm']:.0f}M/{r['thr_coke_mm']:.0f}C/{r['thr_tot_mm']:.0f}T mm | Belly: {r['bel_met_mm']:.1f}M/{r['bel_coke_mm']:.1f}C/{r['bel_tot_mm']:.1f}T mm | HM/d: {r['hm_day']:,.0f} t/d",
        f"RAFT: {fmt_num(v.get('r01'), 0)} C | TuyVel: {fmt_num(v.get('r49'), 1)} m/s | EtaCO: {fmt_num(v.get('r23'), 1)}% | DCI: {fmt_num(v.get('r31'), 1)} C",
    ]
    cmds = ["BT", "/F1 8.4 Tf", "12 TL", "28 810 Td"]
    for i, ln in enumerate(lines):
        cmds.append(f"({_pdf_esc(ln)}) Tj" if i == 0 else f"T* ({_pdf_esc(ln)}) Tj")
    cmds.append("ET")
    comp = zlib.compress("\n".join(cmds).encode("ascii"))
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier >> endobj\n",
        f"5 0 obj << /Length {len(comp)} /Filter /FlateDecode >>\nstream\n".encode("ascii") + comp + b"\nendstream\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for o in objs:
        offs.append(len(out))
        out.extend(o)
    xp = len(out)
    out.extend(f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offs[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer << /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xp}\n%%EOF\n".encode("ascii"))
    with open(filepath, "wb") as fh:
        fh.write(out)


def _render_pdf_cover_page(cfg, r, bf52_res, health):
    """Build Page 1 (Executive Shift Handover Dashboard & Health Audit) for Master PDF."""
    from matplotlib.patches import Rectangle

    fig = Figure(figsize=(7.2, 10.2), dpi=145)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    now_str = datetime.datetime.now().strftime("%d-%b-%Y %H:%M")
    plant = ascii_clean(cfg["meta"].get("plant_name", "RASHMI GROUP - BLAST FURNACE RML#6"))
    chrg = ascii_clean(cfg["meta"].get("charge_no", "-"))
    v = bf52_res.get("vals", {})
    pc = r["pci"]

    ax.add_patch(Rectangle((0.02, 0.895), 0.96, 0.088, facecolor=C_NAVY, edgecolor="none"))
    ax.text(0.04, 0.952, f"{plant[:46]}", fontsize=12.5, fontweight="bold", color="white", va="center")
    ax.text(
        0.04, 0.916,
        f"MASTER SHIFT HANDOVER REPORT (v{APP_VERSION})  |  Charge: {chrg}  |  {now_str}",
        fontsize=8.0, color="#DCE8F5", va="center",
    )

    kpi_items = [
        ("Daily HM", f"{r['hm_day']:,.0f} t/d"),
        ("Slag B2", f"{r['b2']:.3f}"),
        ("Fuel Rate", f"{r['fuel_rate']:.1f} kg/t"),
        ("RAFT", f"{fmt_num(v.get('r01'), 0)} C"),
        ("Deadman DCI", f"{fmt_num(v.get('r31'), 1)} C"),
        ("Health Score", f"{health['score']}/100"),
    ]
    sc_col = {"ok": C_OK_FG, "warn": C_WARN_FG, "err": C_ERR_FG}.get(health["color_state"], C_NAVY)
    bw = 0.153
    for i, (lbl, val) in enumerate(kpi_items):
        x0 = 0.02 + i * (bw + 0.008)
        bg = "#ECFDF5" if (i == 5 and health["color_state"] == "ok") else (
            "#FEF3C7" if (i == 5 and health["color_state"] == "warn") else (
                "#FEE2E2" if i == 5 else "#EFF6FF"
            )
        )
        fg = sc_col if i == 5 else C_NAVY
        ax.add_patch(Rectangle((x0, 0.822), bw, 0.060, facecolor=bg, edgecolor="#94A3B8", lw=0.7))
        ax.text(x0 + bw / 2.0, 0.864, lbl, fontsize=6.9, color=C_MUTED, ha="center", va="center", fontweight="bold")
        ax.text(x0 + bw / 2.0, 0.839, val, fontsize=9.2, color=fg, ha="center", va="center", fontweight="bold")

    ax.add_patch(Rectangle((0.02, 0.782), 0.96, 0.028, facecolor=C_SLATE, edgecolor="none"))
    ax.text(
        0.035, 0.796,
        f"1. FURNACE HEALTH AUDIT  -  {health['score']}/100 [{health['grade']}]  "
        f"(OK:{health['counts']['ok']} WARN:{health['counts']['warn']} CRIT:{health['counts']['crit']})",
        fontsize=8.2, fontweight="bold", color="white", va="center",
    )

    y_cur = 0.764
    row_h = 0.0225
    ax.text(0.03, y_cur, "ST   CATEGORY   CHECK                         VALUE                  TARGET",
            family="monospace", fontsize=7.0, fontweight="bold", color=C_NAVY, va="center")
    ax.plot([0.02, 0.98], [y_cur - 0.009, y_cur - 0.009], color="#94A3B8", lw=0.7)
    y_cur -= row_h

    st_colors = {"OK": "#137333", "WARN": "#B06000", "CRIT": "#C5221F", "NA": "#64748B"}
    for idx, c in enumerate(health["checks"]):
        if idx % 2 == 0:
            ax.add_patch(Rectangle((0.02, y_cur - 0.010), 0.96, row_h, facecolor="#F8FAFC", edgecolor="none"))
        badge = {"OK": "OK  ", "WARN": "WARN", "CRIT": "CRIT", "NA": "N/A "}.get(c["status"], "N/A ")
        ax.text(0.03, y_cur, badge, family="monospace", fontsize=6.9, fontweight="bold",
                color=st_colors.get(c["status"], "#334155"), va="center")
        line_rest = (
            f"{c['group'][:9]:<10} {c['name'][:28]:<29} "
            f"{c['value_str'][:21]:<22} {c['target_str'][:18]}"
        )
        ax.text(0.095, y_cur, line_rest, family="monospace", fontsize=6.8, color="#1E293B", va="center")
        y_cur -= row_h

    y_cur -= 0.016
    ax.add_patch(Rectangle((0.02, y_cur - 0.008), 0.96, 0.028, facecolor=C_SLATE, edgecolor="none"))
    ax.text(0.035, y_cur + 0.006, "2. PRIORITY SHIFT RECOMMENDATIONS",
            fontsize=8.2, fontweight="bold", color="white", va="center")
    y_cur -= 0.028
    act_lines = []
    for i, act in enumerate(health["top_actions"][:8], start=1):
        act_lines.extend(_wrap_lines(f"{i}. {act}", width=82))
    for ln in act_lines[:11]:
        ax.text(0.035, y_cur, ascii_clean(ln), family="monospace", fontsize=7.0, color="#1F2937", va="center")
        y_cur -= 0.0175

    box_top = min(y_cur - 0.012, 0.245)
    if box_top > 0.08:
        ax.add_patch(Rectangle((0.02, box_top - 0.008), 0.96, 0.026, facecolor=C_NAVY, edgecolor="none"))
        ax.text(0.035, box_top + 0.005, "3. KEY BURDEN, PCI & PROCESS SNAPSHOT",
                fontsize=8.0, fontweight="bold", color="white", va="center")

        snap_l = [
            f"HM / Charge   : {r['hm_kg']:,.1f} kg ({r['hm_ton']:.3f} t)",
            f"Net Yield     : {r['net_yield']:.2f} %",
            f"Slag / Vol    : {r['slag_kg']:,.0f} kg | {r['slag_vol']:.1f} kg/t",
            f"Slag Chem     : CaO {r['cao_pct']:.1f} | MgO {r['mgo_pct']:.1f} | Al {r['al2o3_pct']:.1f}%",
            f"B2 / B3 / B4  : {r['b2']:.3f} / {r['b3']:.3f} / {r['b4']:.3f}",
            f"S Slag / Ls   : {r['s_slag_pct']:.2f}% | Ls={r['ls']:.1f}",
            f"PCI W/D (t/d) : {pc['wet_t_day']:.1f} / {pc['dry_t_day']:.1f} t/d ({pc['rate_dry_thm']:.1f} kg/t)",
            f"Flux Advisor  : LS {r['flux_rec']['ls']:.0f} | Dol {r['flux_rec']['dol']:.0f} | Qtz {r['flux_rec']['qtz']:.0f} kg",
        ]
        snap_r = [
            f"Dry Wind      : {fmt_num(v.get('r02'), 2)} Th Nm3/hr",
            f"Bosh Gas Vol  : {fmt_num(v.get('r03'), 2)} Th Nm3/min",
            f"O2 Enr / Hum  : {fmt_num(v.get('r07'), 2)}% | {fmt_num(v.get('r_hum'), 1)} g/Nm3",
            f"Perm-K / F    : {fmt_num(v.get('r08'), 2)} | F={fmt_num(v.get('r22'), 2)}",
            f"EtaCO / EtaH2 : {fmt_num(v.get('r23'), 1)}% | {fmt_num(v.get('r28'), 1)}%",
            f"Sol Loss/tHM  : {fmt_num(v.get('r43'), 1)} kg/tHM",
            f"Tuyere Vel    : {fmt_num(v.get('r49'), 1)} m/s | SPWR {fmt_num(v.get('r50'), 0)}",
            f"ABP CWI/PWI   : {fmt_num(v.get('r12'), 2)} / {fmt_num(v.get('r11'), 2)}",
        ]
        ys = box_top - 0.025
        for ln_l, ln_r in zip(snap_l, snap_r):
            ax.text(0.03, ys, ln_l, family="monospace", fontsize=6.8, color=C_NAVY, va="center")
            ax.text(0.51, ys, ln_r, family="monospace", fontsize=6.8, color=C_NAVY, va="center")
            ys -= 0.019

    ax.text(
        0.5, 0.014,
        "Generated offline by Blast Furnace RML#6 Unified Master Suite (Android APK)",
        fontsize=6.5, color=C_MUTED, ha="center", va="center",
    )
    return fig


def _render_pdf_data_page(cfg, r, bf52_res):
    """Build Page 2 (Active Raw Materials, Blend Chemistry & All 52 Process Formulas)."""
    fig = Figure(figsize=(7.2, 10.2), dpi=145)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    top_lines = [
        f"PAGE 2: RAW MATERIALS, BLEND CHEMISTRY & ALL 52 FORMULAS  |  Charge: {ascii_clean(cfg['meta'].get('charge_no', ''))}",
        "=" * 96,
        f"{'Material':<18} {'Wet kg':>8} {'Dry kg':>8} {'Fe kg':>8} {'CaO':>7} {'MgO':>6} {'SiO2':>7} {'Al2O3':>7} {'S kg':>6} {'C kg':>7} {'Vol':>5}",
        "-" * 96,
    ]
    for item in cfg["materials"]:
        pm = r["per_mat"][item["id"]]
        if pm["wet"] <= 0.001:
            continue
        top_lines.append(
            f"{ascii_clean(item['name'])[:18]:<18} {pm['wet']:8.1f} {pm['dry']:8.1f} "
            f"{pm['fe_kg']:8.1f} {pm['cao_kg']:7.1f} {pm['mgo_kg']:6.1f} {pm['sio2_kg']:7.1f} "
            f"{pm['al2o3_kg']:7.1f} {pm['s_kg']:6.2f} {pm['c_kg']:7.1f} {pm['vol']:5.2f}"
        )
    t = r["tot"]
    top_lines += [
        "-" * 96,
        f"{'TOTAL / CHARGE':<18} {t['wet']:8.1f} {t['dry']:8.1f} {t['fe']:8.1f} {t['cao']:7.1f} {t['mgo']:6.1f} {t['sio2']:7.1f} {t['al2o3']:7.1f} {t['s']:6.2f} {t['c']:7.1f} {t['vol']:5.2f}",
        "",
        "BLENDED CHEMISTRY (DRY BASIS):",
        f"{'Category':<14} {'Wet kg':>8} {'Moist%':>7} {'Fe%':>7} {'CaO%':>7} {'MgO%':>7} {'SiO2%':>7} {'Al2O3%':>7} {'B2':>6} {'Ash%':>6} {'FC%':>7} {'S%':>6}",
        "-" * 96,
    ]
    for cat in MULTI_CATS:
        b = r["blends"][cat]
        top_lines.append(
            f"{cat:<14} {b['wet']:8.0f} {b['moist']:7.2f} {b['fe']:7.2f} {b['cao']:7.2f} "
            f"{b['mgo']:7.2f} {b['sio2']:7.2f} {b['al2o3']:7.2f} {b['b2']:6.2f} "
            f"{b['ash']:6.2f} {b['fc']:7.2f} {b['s']:6.2f}"
        )

    ax.text(
        0.025, 0.975, "\n".join(top_lines),
        family="monospace", fontsize=6.45, color="#0F172A",
        va="top", ha="left", linespacing=1.32,
    )

    v = bf52_res.get("vals", {})
    left_secs = BF52_RESULT_SECTIONS[:4]
    right_secs = BF52_RESULT_SECTIONS[4:]

    def _build_sec_block(secs):
        out = []
        for stitle, items in secs:
            out.append(f"[{stitle.upper()}]")
            for key, label, unit, dec in items:
                val_s = fmt_num(v.get(key), dec=dec)
                out.append(f"{label[:23]:<23} {val_s:>9} {unit[:9]}")
            out.append("")
        return "\n".join(out)

    ax.plot([0.025, 0.975], [0.565, 0.565], color=C_SLATE, lw=1.2)
    ax.text(0.025, 0.550, "ALL 52 PROCESS, HEARTH, O2 & SOLUTION LOSS FORMULAS", fontsize=8.0, fontweight="bold", color=C_NAVY, va="top")
    ax.text(0.025, 0.520, _build_sec_block(left_secs), family="monospace", fontsize=6.35, color="#1E293B", va="top", linespacing=1.30)
    ax.text(0.510, 0.520, _build_sec_block(right_secs), family="monospace", fontsize=6.35, color="#1E293B", va="top", linespacing=1.30)
    return fig


def _render_pdf_blt_page(blt_data, base_blt=None, base_name=""):
    """Build Page 3 (BLT Simulation Summary, Drift/ASC, Zones, A/B Delta & Ring Tables)."""
    fig = Figure(figsize=(7.2, 10.2), dpi=145)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    if blt_data is None:
        ax.text(
            0.5, 0.55,
            "BLT SIMULATOR PAGE\n\nNo BLT simulation run available.\nOpen Tab 4 (BLT) and press RUN BLT before exporting.",
            ha="center", va="center", fontsize=11, color=C_MUTED,
        )
        return fig

    f = blt_data["f_cfg"]
    fer = blt_data["fer_res"]
    coke = blt_data["coke_res"]
    sh = fer["shares"]
    di = blt_data["drift_info"]

    lines = [
        "PAGE 3: BLT CHARGING SIMULATOR, DRIFT / ASC TRIM & RING DISTRIBUTION",
        "=" * 82,
        f"Working Vol : {f['working_volume']:.0f} m3   |  Throat Dia : {f['furnace_throat_dia']:.2f} m (R={blt_data['R_throat']:.2f} m)",
        f"Chute       : {f['chute_length']:.2f} m @ {f['chute_rpm']:.1f} RPM ({f['chute_min_angle']:.0f}-{f['chute_max_angle']:.0f} deg)",
        f"Stockline   : Pivot-Zero {f['pivot_to_zero_sl']:.2f}m + Op SL {f['operating_sl']:.2f}m = {f['pivot_to_stockline']:.2f}m",
        f"BFG Flow    : {blt_data['bfg_flow']:,.0f} Nm3/h | Mean Vel: {blt_data['v_gas_mean']:.2f} m/s | Rho: {blt_data['rho_g']:.2f} kg/m3",
        f"Bunker Mode : {fer['bunker_order']} | Mix: S {sh['sinter']*100:.1f}%  P {sh['pellet']*100:.1f}%  O {sh['iron_ore']*100:.1f}%",
        f"Batch Mass  : Coke {coke['total_mass_kg']/1000:.2f} t | Ferrous {fer['total_mass_kg']/1000:.2f} t | Mean O/C: {blt_data['mean_oc']:.2f} t/t",
        f"Coke Push   : +{coke['coke_push_center_t']:.2f} t displaced inward into Center zone",
        "",
        "DESCENT RATE & DYNAMIC STOCKLINE DRIFT",
        "-" * 82,
        f"Charge Rate : {di['charges_per_hr']:.2f} ch/hr | Retention: {di['retention_hr']:.1f} hr | Eff Chg H: {di['charge_h_eff']:.2f} m",
        f"Descent     : {di['descent_m_hr']:.2f} m/hr ({di['descent_cm_min']:.1f} cm/min) | Dump Drop: {di['dump_drop_m']:.2f} m ({di['total_dump_min']:.1f} min)",
        f"Active Drift: +{di['active_drift_m']:.2f} m ({di['drift_label']}) -> Drifted Op SL: {di['op_sl_drift']:.2f} m",
        f"Outer Ring  : {di['angle']:.1f} deg drops {di['r_normal']:.2f} m -> {di['r_drift']:.2f} m  ({'WALL HIT!' if di['wall_hit'] else 'OK'})",
        f"ASC Trim    : {di['angle']:.1f} deg -> {di['asc_angle']:.1f} deg  (Trim = {di['asc_trim']:+.1f} deg)",
        "",
        "RADIAL ZONE SUMMARY (3-CYCLE STEADY STATE)",
        "-" * 82,
        f"{'Zone':<10}{'Coke(t)':>9}{'Fer(t)':>9}{'O/C':>8}{'Sin%':>8}{'Pel%':>8}{'Ore%':>8}{'GasV':>9}{'Gas%':>8}{'Void%':>7}",
    ]
    for zs in blt_data["zone_stats"]:
        z_oc = f"{zs['oc']:.2f}" if math.isfinite(zs["oc"]) else "N/A"
        lines.append(
            f"{zs['label']:<10}{zs['coke_t']:>9.2f}{zs['fer_t']:>9.2f}{z_oc:>8}"
            f"{zs['sinter_pct']:>8.1f}{zs['pellet_pct']:>8.1f}{zs['ore_pct']:>8.1f}"
            f"{zs['gas_vel']:>9.2f}{zs['gas_share_pct']:>7.1f}%{zs['voidage_pct']:>7.1f}"
        )

    if base_blt is not None:
        lines += [
            "",
            f"A/B COMPARISON DELTA vs BASELINE: {ascii_clean(base_name)}",
            "-" * 82,
            f"{'Zone':<10}{'dO/C':>10}{'dPel%':>10}{'dGasV (m/s)':>14}{'dGas%':>10}",
        ]
        for zc, zb in zip(blt_data["zone_stats"], base_blt["zone_stats"]):
            doc = (zc["oc"] - zb["oc"]) if (math.isfinite(zc["oc"]) and math.isfinite(zb["oc"])) else 0.0
            lines.append(
                f"{zc['label']:<10}{doc:>+10.2f}{zc['pellet_pct']-zb['pellet_pct']:>+9.1f}%"
                f"{zc['gas_vel']-zb['gas_vel']:>+14.2f}{zc['gas_share_pct']-zb['gas_share_pct']:>+9.1f}%"
            )

    lines += [
        "",
        f"COKE RING DISTRIBUTION ({coke['total_mass_kg']/1000:.2f} t total)",
        "-" * 82,
        f"{'Ring':<7}{'Angle':>8}{'Rot':>8}{'Time(s)':>9}{'DropR(m)':>10}{'Wall':>7}{'Mass(t)':>10}{'Share%':>9}",
    ]
    for rg in coke["rings"]:
        lines.append(
            f"R{rg['ring_no']:<6}{rg['angle']:>8.1f}{rg['rotations']:>8.1f}{rg['time_s']:>9.1f}"
            f"{rg['drop_radius']:>10.2f}{'YES' if rg['wall_hit'] else 'No':>7}"
            f"{rg['mass_kg']/1000:>10.2f}{rg['mass_pct']:>8.1f}%"
        )

    lines += [
        "",
        f"FERROUS RING MIX & MASS ({fer['total_mass_kg']/1000:.2f} t total)",
        "-" * 82,
        f"{'Ring':<7}{'Angle':>7}{'Rot':>6}{'DropR':>8}{'Sin%':>7}{'Pel%':>7}{'Ore%':>7}{'Mass(t)':>10}{'mu':>7}",
    ]
    for rg in fer["rings"]:
        rs = rg["ring_shares"]
        lines.append(
            f"R{rg['ring_no']:<6}{rg['angle']:>7.1f}{rg['rotations']:>6.1f}{rg['drop_radius']:>8.2f}"
            f"{rs['sinter']*100:>7.1f}{rs['pellet']*100:>7.1f}{rs['iron_ore']*100:>7.1f}"
            f"{rg['mass_kg']/1000:>10.2f}{rg['mu_ring']:>7.2f}"
        )

    ax.text(
        0.025, 0.970, "\n".join(lines),
        family="monospace", fontsize=6.75, color="#0F172A",
        va="top", ha="left", linespacing=1.38,
    )
    return fig


def export_master_shift_pdf(
    cfg, burden_res, bf52_res, health, blt_data,
    filepath, base_blt=None, base_name=""
):
    """
    Export the complete 15-page Master Shift Handover PDF:
      - Page 1     : Executive Cover, 6 KPIs, 14-Rule Health Audit & Shift Recommendations
      - Page 2     : Raw Material Distribution, Weighted Blends & All 52 Process Formulas
      - Page 3     : BLT Summary, Drift/ASC, Radial Zones, A/B Delta & Ring Tables
      - Pages 4-15 : All 12 Charts (BLT 1-8 + Rist, ABP, Slag Window, Fuel/Carbon Split)
    """
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    page_count = 0
    with PdfPages(filepath) as pdf:
        p1 = _render_pdf_cover_page(cfg, burden_res, bf52_res, health)
        pdf.savefig(p1, bbox_inches="tight")
        page_count += 1

        p2 = _render_pdf_data_page(cfg, burden_res, bf52_res)
        pdf.savefig(p2, bbox_inches="tight")
        page_count += 1

        p3 = _render_pdf_blt_page(blt_data, base_blt=base_blt, base_name=base_name)
        pdf.savefig(p3, bbox_inches="tight")
        page_count += 1

        chart_fig = Figure(figsize=(7.2, 5.6), dpi=155)
        FigureCanvasAgg(chart_fig)
        for idx in range(len(CHART_NAMES)):
            draw_any_chart(
                chart_fig, idx, cfg, burden_res, bf52_res,
                blt_data=blt_data, base_blt=base_blt, base_name=base_name,
            )
            pdf.savefig(chart_fig, bbox_inches="tight")
            page_count += 1

    return page_count


def export_all_charts_png(cfg, burden_res, bf52_res, blt_data, out_dir=None, base_blt=None, base_name=""):
    """Export all 12 charts as crisp standalone PNGs into the exports directory."""
    target_dir = out_dir or os.path.join(get_export_dir(), "Charts_12")
    os.makedirs(target_dir, exist_ok=True)
    file_tags = [
        "01_blt_trajectories", "02_drop_sl_drift", "03_hopper_ring_mass",
        "04_burden_heap", "05_mix_segregation", "06_radial_oc",
        "07_ergun_gas_flow", "08_polar_oc_map", "09_rist_diagram",
        "10_abp_thermal_profile", "11_slag_window_flux", "12_fuel_carbon_split",
    ]
    export_fig = Figure(figsize=(7.2, 5.5), dpi=175)
    FigureCanvasAgg(export_fig)
    for idx, tag in enumerate(file_tags):
        draw_any_chart(
            export_fig, idx, cfg, burden_res, bf52_res,
            blt_data=blt_data, base_blt=base_blt, base_name=base_name,
        )
        export_fig.savefig(os.path.join(target_dir, f"{tag}.png"), dpi=175, bbox_inches="tight")
    return target_dir, len(file_tags)


def export_report_txt(cfg, report_text, out_dir=None):
    """Save the unified narrow monospace shift report as a timestamped .txt file."""
    target_dir = out_dir or get_export_dir()
    os.makedirs(target_dir, exist_ok=True)
    ch_tag = safe_file_tag(cfg["meta"].get("charge_no", "Shift"), "Shift")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    path = os.path.join(target_dir, f"BF_RML6_{ch_tag}_{ts}_Report.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(report_text)
    return path
