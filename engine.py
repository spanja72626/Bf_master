# engine.py — Part 1 of 4 (Core Config, Android Storage, Burden & Flux Solver)
"""
Blast Furnace - Unified Master Engineering Suite v3.0 (Android APK Engine)
Pure Python + NumPy + Matplotlib (Agg) backend with zero Tkinter dependencies (Pydroid 3 & APK).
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
DEFAULT_CONFIG_FILENAME = "bf_master_unified_defaults.json"
BACKUP_CONFIG_FILENAME = "bf_master_defaults_backup.json"
SHIFT_LOG_JSON_FILENAME = "bf_shift_snapshots.json"
SHIFT_LOG_CSV_FILENAME = "bf_shift_snapshots.csv"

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

BLT_CHART_COUNT = 10

# 3-Tier Progressive Workspace Modes (Basic <= 60%, Pro <= +20% (76%), Expert = 100%)
UI_MODES = ("basic", "pro", "expert")
TIER_RANK = {"basic": 0, "pro": 1, "expert": 2}

UI_MODE_META = {
    "basic": {
        "label": "BASIC",
        "pct": "56%",
        "tagline": "Daily Shift Burden & Core Blast Ops",
        "accent": "#0F766E",
        "tabs": ("burden", "rm3x", "ops52", "charts", "params"),
        "kpis": ("hm_day", "b2", "fuel_rate", "raft"),
        "tab5_subs": ("charts", "report"),
        "units_subs": ("conv", "bflive"),
        "charts": (12, 13),
        "bf52_secs": (0, 3, 6),
        "param_secs": (0, 1, 2),
        "summary": (
            "BASIC MODE (56% of features — Daily Control Room):\n"
            "• 5 Core Tabs: Burden, RM 3x, Ops 52 (Core), Charts (2), Params (Core)\n"
            "• 4 Core KPIs: HM t/d, Slag B2, Fuel Rate, RAFT\n"
            "• Full 3-grade Burden, Slag, Flux 2x2 Auto-Advisor & 1-Page Burden PDF\n"
            "• Core Ops (Blast/RAFT, EtaCO/H2, Tuyere Vel/SPWR), Slag & Fuel Charts, Shift .TXT"
        ),
    },
    "pro": {
        "label": "PRO",
        "pct": "76%",
        "tagline": "Basic + BLT Sim, Advisor, What-If & Units",
        "accent": "#1565C0",
        "tabs": ("burden", "rm3x", "ops52", "blt", "charts", "units", "params"),
        "kpis": ("hm_day", "b2", "fuel_rate", "raft", "dci", "health"),
        "tab5_subs": ("charts", "advisor", "whatif", "report"),
        "units_subs": ("conv", "bflive"),
        "charts": (0, 1, 3, 5, 6, 11, 12, 13, 14),
        "bf52_secs": (0, 1, 3, 4, 6),
        "param_secs": (0, 1, 2, 3),
        "summary": (
            "PRO MODE (76% of features — Basic + 20% Process Optimization):\n"
            "• Unlocks BLT Charging Simulator (3-Cycle, 8-Layer Hopper & ASC Trim)\n"
            "• Unlocks 0-100 Furnace Health Advisor, Live What-If Sliders & +LOG Trend\n"
            "• Unlocks ABP 15-Slot Grid, Perm-K, Deadman DCI & Detailed PCI Card\n"
            "• Unlocks 9 Charts, 18-Page Shift PDF, 1-Tap Share & Unit Converter + BF Live"
        ),
    },
    "expert": {
        "label": "EXPERT",
        "pct": "100%",
        "tagline": "Full 8-Tab Engineering, Solvers & Constants",
        "accent": "#6D28D9",
        "tabs": ("burden", "rm3x", "ops52", "blt", "charts", "solve", "units", "params"),
        "kpis": ("hm_day", "b2", "fuel_rate", "raft", "dci", "health"),
        "tab5_subs": ("charts", "advisor", "whatif", "report"),
        "units_subs": ("conv", "prefix", "sicgs", "bflive"),
        "charts": tuple(range(15)),
        "bf52_secs": (0, 1, 2, 3, 4, 5, 6),
        "param_secs": (0, 1, 2, 3, 4, 5, 6),
        "summary": (
            "EXPERT MODE (100% of features — Full Metallurgical Suite):\n"
            "• Unlocks Tab 8 Solvers Lab (BLT Auto-Tuner, Target-Lock, Back-Calc, Recovery, Tuyeres)\n"
            "• Unlocks All 15 Charts (Polar O/C, Flat Heaps, Hopper Mass, Mix %, Rist Diagram)\n"
            "• Unlocks Full 52 Formulas (O2 Balance, Solution Loss, Hanging F) & Oxide Assays\n"
            "• Unlocks BLT Presets/A-B Compare, SI q<->Q & SI<->CGS Lab, All 78 Params & JSON Backup"
        ),
    },
}


CHART_NAMES = [
    "1. BLT Trajectories",
    "2. Drop & SL Drift",
    "3. Hopper & Ring Mass",
    "4. Burden Heap",
    "5. Pellet & Mix %",
    "6. Radial O/C",
    "7. Radial Gas Flow",
    "8. Polar O/C Map",
    "9. Carbon Heap (Flat)",
    "10. Iron Heap (Flat)",
    "11. Rist Diagram",
    "12. ABP Thermal Profile",
    "13. Slag Window & Flux",
    "14. Fuel & Carbon Split",
    "15. Shift Trend Log",
]

CHART_SHORT = [
    "Traj", "DropR", "Mass", "Heap", "Mix%",
    "O/C", "Gas", "Polar", "C-Flat", "Fe-Flat",
    "Rist", "ABP", "Slag", "Carb", "Trend",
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

# Shared Color Palette ("Steel & Daylight" High-Contrast Multi-Ribbon Theme)
C_NAVY      = "#0F1E36"   # Top header ribbon & primary dark chrome
C_SLATE     = "#1E3A5F"   # Input card headers & primary steel-blue accent
C_RES_HDR   = "#0F5C66"   # Live result / output card headers (distinct deep teal)
C_JUMP_BTN  = "#334155"   # Crisp slate jump/tool pills on white ribbons
C_DARK      = "#0F172A"   # Bottom thumb navigation dock
C_BG        = "#E8EEF5"   # Soft cool page canvas so white cards & ribbons pop
C_CARD      = "#FFFFFF"   # Elevated card surface
C_CARD_BD   = "#B6C4D4"   # Crisp card outer border
C_ZEBRA     = "#F4F7FA"   # Subtle alternating row tint
C_INPUT     = "#FEF9C3"   # Warm high-visibility editable yellow input tint
C_INP_FG    = "#0F2B6B"   # Deep cobalt editable input text
C_TEXT      = "#0F172A"   # High-contrast primary body text
C_MUTED     = "#475569"   # Secondary label text
C_GREEN     = "#15803D"   # Primary action / OK green
C_BLUE      = "#1D4ED8"   # Active highlight / primary cobalt blue
C_PURPLE    = "#6D28D9"   # Solver / process purple
C_AMBER     = "#B45309"   # Caution / reload amber
C_RED       = "#DC2626"   # Alert / destructive red
C_ACCENT    = "#DBEAFE"   # Highlight readout strip inside cards
C_KPI_BAR   = "#CBD5E1"   # Cool steel KPI ribbon track (distinct from header & sub-bar)
C_RIBBON_BG = "#FFFFFF"   # Pure white sub-tab & quick-jump ribbon surface
C_RIBBON_BD = "#94A3B8"   # Crisp 1dp ribbon separator border
C_PILL_BG   = "#E2E8F0"   # Unselected pill button fill on white ribbons
C_PILL_BD   = "#94A3B8"   # Crisp outline on unselected pill buttons
C_DOCK_PILL = "#1E293B"   # Inactive bottom-dock tab pill
C_DOCK_BD   = "#475569"   # Subtle outline on inactive bottom-dock pills
C_DOCK_ACT  = "#2563EB"   # Vibrant active bottom-dock tab pill
C_DOCK_ACT_BD = "#93C5FD" # Bright rim around active bottom-dock pill
C_OK_BG     = "#DCFCE7"
C_OK_FG     = "#14532D"
C_WARN_BG   = "#FEF3C7"
C_WARN_FG   = "#92400E"
C_ERR_BG    = "#FEE2E2"
C_ERR_FG    = "#991B1B"

# ==============================================================================
# UNIFIED SINGLE-SOURCE-OF-TRUTH FACTORY DEFAULTS (581 m3 BF)
# ==============================================================================
DEFAULT_DATA = {
    "version": 4,
    "meta": {
        "plant_name": "BLAST FURNACE",
        "ui_mode": "basic",
        "simple_hints": True,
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
        "blt_round_flat_pct": 4.4,
        "blt_round_cycle_pct": 3.1,
        "fe_yield_pct": 98.48,
        "mn_rec_pct": 78.00,
        "p_rec_pct": 92.50,
        "s_gas_loss_pct": 5.00,
        "minor_slag_pct": 0.00,
        "cas_adj": True,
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
    "solvers": {
        "blt_ctr_oc": 2.2,
        "blt_mid_oc": 4.6,
        "blt_wal_oc": 4.2,
        "blt_coke_rots": 11.0,
        "blt_fer_rots": 8.0,
        "blt_tune_mode": "Both",
        "blt_sl_list": "1.0, 1.2, 1.5, 1.8, 2.2, 2.6",
        "tlock_mode": "RAFT+BGV (O2+Wind)",
        "tlock_coke_rr": 0.85,
        "tlock_hbt_credit": 1.5,
        "stop_mode": "Planned Stop",
        "stop_dur_hr": 8.0,
        "stop_step_charges": 6,
        "stop_leak_lpm": 25.0,
        "stop_leak_min": 30.0,
        "wave_casts_day": 10.0,
        "tuy_ring_spec": "16x120, 1x110, 1x0",
        "tuy_pci_vm": 32.0,
        "tuy_coke_size": 45.0,
        "avg_mode": "Heat Load (GJ/hr)",
        "avg_log_text": (
            "06:00  42.1  18.2  35.0\n"
            "07:00  43.8  19.0  36.1\n"
            "08:00  45.2  19.8  37.4\n"
            "09:00  44.0  18.9  36.5"
        ),
    },
    "materials": [
        {"id": "sinter_1", "name": "Sinter-1 (SP-1)", "cat": "Sinter", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 0.05, "ash": 0.00, "fc": 0.00, "fe": 53.50, "cao": 11.10, "mgo": 2.21, "sio2": 5.40, "al2o3": 3.29, "mn": 0.15, "p": 0.18, "s": 0.01, "alk": 0.24, "d1": 1.85, "in_burden": 1},
        {"id": "sinter_2", "name": "Sinter-2 (SP-2)", "cat": "Sinter", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 0.10, "ash": 0.00, "fc": 0.00, "fe": 54.00, "cao": 10.80, "mgo": 2.10, "sio2": 5.20, "al2o3": 3.15, "mn": 0.14, "p": 0.17, "s": 0.01, "alk": 0.22, "d1": 1.85, "in_burden": 1},
        {"id": "sinter_3", "name": "Sinter-3 (Ext)",  "cat": "Sinter", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 0.15, "ash": 0.00, "fc": 0.00, "fe": 52.80, "cao": 11.40, "mgo": 2.30, "sio2": 5.60, "al2o3": 3.40, "mn": 0.15, "p": 0.18, "s": 0.01, "alk": 0.25, "d1": 1.85, "in_burden": 1},
        {"id": "ore_1", "name": "Iron Ore-1 (Main)", "cat": "Iron Ore", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 5.30, "ash": 0.00, "fc": 0.00, "fe": 63.06, "cao": 0.00, "mgo": 0.00, "sio2": 2.44, "al2o3": 2.88, "mn": 0.15, "p": 0.17, "s": 0.01, "alk": 0.17, "d1": 2.20, "in_burden": 1},
        {"id": "ore_2", "name": "Iron Ore-2 (Alt)",  "cat": "Iron Ore", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 4.50, "ash": 0.00, "fc": 0.00, "fe": 62.50, "cao": 0.00, "mgo": 0.00, "sio2": 2.80, "al2o3": 3.10, "mn": 0.12, "p": 0.15, "s": 0.01, "alk": 0.16, "d1": 2.20, "in_burden": 1},
        {"id": "ore_3", "name": "Iron Ore-3 (High)", "cat": "Iron Ore", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 4.00, "ash": 0.00, "fc": 0.00, "fe": 64.00, "cao": 0.00, "mgo": 0.00, "sio2": 2.10, "al2o3": 2.40, "mn": 0.10, "p": 0.12, "s": 0.01, "alk": 0.15, "d1": 2.25, "in_burden": 1},
        {"id": "pellet_1", "name": "Pellet-1 (Main)", "cat": "Pellet", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 0.84, "ash": 0.00, "fc": 0.00, "fe": 62.94, "cao": 1.18, "mgo": 0.22, "sio2": 4.39, "al2o3": 3.69, "mn": 0.12, "p": 0.07, "s": 0.01, "alk": 0.18, "d1": 2.00, "in_burden": 1},
        {"id": "pellet_2", "name": "Pellet-2 (Alt)",  "cat": "Pellet", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 1.00, "ash": 0.00, "fc": 0.00, "fe": 63.50, "cao": 0.80, "mgo": 0.20, "sio2": 4.00, "al2o3": 3.20, "mn": 0.10, "p": 0.06, "s": 0.01, "alk": 0.16, "d1": 2.00, "in_burden": 1},
        {"id": "pellet_3", "name": "Pellet-3 (Flux)", "cat": "Pellet", "group": "Metallic", "sub_pct": 0.0,   "wet_kg": 0.0, "moist": 1.00, "ash": 0.00, "fc": 0.00, "fe": 62.00, "cao": 2.50, "mgo": 0.50, "sio2": 4.20, "al2o3": 3.10, "mn": 0.10, "p": 0.06, "s": 0.01, "alk": 0.17, "d1": 2.00, "in_burden": 1},
        {"id": "coke_1", "name": "Coke-1 (Main)",    "cat": "Met Coke", "group": "Met Coke", "sub_pct": 69.75, "wet_kg": 4150.0, "moist": 3.00, "ash": 14.00, "fc": 84.95, "fe": 1.29, "cao": 0.45, "mgo": 0.22, "sio2": 7.06, "al2o3": 3.84, "mn": 0.00, "p": 0.05, "s": 0.57, "alk": 0.23, "d1": 0.60, "in_burden": 1},
        {"id": "coke_2", "name": "Coke-2 (Alt)", "cat": "Met Coke", "group": "Met Coke", "sub_pct": 30.25, "wet_kg": 1800.0, "moist": 4.00, "ash": 12.50, "fc": 87.00, "fe": 1.40, "cao": 0.45, "mgo": 0.22, "sio2": 6.02, "al2o3": 3.32, "mn": 0.00, "p": 0.07, "s": 0.62, "alk": 0.24, "d1": 0.60, "in_burden": 1},
        {"id": "coke_3", "name": "Coke-3 (Extra)",  "cat": "Met Coke", "group": "Met Coke", "sub_pct": 0.00,  "wet_kg": 0.0,    "moist": 3.50, "ash": 13.00, "fc": 86.00, "fe": 1.35, "cao": 0.45, "mgo": 0.22, "sio2": 6.50, "al2o3": 3.50, "mn": 0.00, "p": 0.06, "s": 0.60, "alk": 0.23, "d1": 0.60, "in_burden": 1},
        {"id": "mn_ore", "name": "Manganese Ore", "cat": "Manganese", "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 3.00, "ash": 0.00, "fc": 0.00, "fe": 0.00,  "cao": 0.00,  "mgo": 0.00, "sio2": 10.96, "al2o3": 0.70, "mn": 28.98, "p": 0.00, "s": 0.03, "alk": 0.14, "d1": 2.00, "in_burden": 1},
        {"id": "dri_1",  "name": "DRI",           "cat": "DRI",       "group": "Metallic", "sub_pct": 100.0, "wet_kg": 0.0, "moist": 1.18, "ash": 0.00, "fc": 7.25, "fe": 49.83, "cao": 10.37, "mgo": 1.36, "sio2": 9.04,  "al2o3": 2.92, "mn": 0.00,  "p": 0.09, "s": 0.30, "alk": 0.81, "d1": 1.80, "in_burden": 1},
        {"id": "limestone", "name": "Limestone", "cat": "Flux", "group": "Flux", "sub_pct": 100.0, "wet_kg": 0.0,   "moist": 2.33, "ash": 0.00, "fc": 0.00, "fe": 0.00, "cao": 52.50, "mgo": 1.60,  "sio2": 1.30,  "al2o3": 0.70, "mn": 0.00, "p": 0.03, "s": 0.01, "alk": 0.30, "d1": 1.70, "in_burden": 1},
        {"id": "dolomite",  "name": "Dolomite",  "cat": "Flux", "group": "Flux", "sub_pct": 100.0, "wet_kg": 100.0, "moist": 2.00, "ash": 0.00, "fc": 0.00, "fe": 0.41, "cao": 31.57, "mgo": 20.17, "sio2": 0.90,  "al2o3": 0.56, "mn": 0.00, "p": 0.03, "s": 0.01, "alk": 0.34, "d1": 1.70, "in_burden": 1},
        {"id": "quartzite", "name": "Quartzite", "cat": "Flux", "group": "Flux", "sub_pct": 100.0, "wet_kg": 350.0, "moist": 4.00, "ash": 0.00, "fc": 0.00, "fe": 0.44, "cao": 0.00,  "mgo": 0.00,  "sio2": 95.00, "al2o3": 0.67, "mn": 0.00, "p": 0.00, "s": 0.01, "alk": 0.09, "d1": 1.77, "in_burden": 1},
        {"id": "nut_coke", "name": "Coke (Nut)", "cat": "Nut Coke", "group": "Nut Coke", "sub_pct": 100.0, "wet_kg": 250.0,  "moist": 6.30, "ash": 13.00, "fc": 84.00, "fe": 1.33, "cao": 0.45, "mgo": 0.25, "sio2": 6.38, "al2o3": 3.52, "mn": 0.00, "p": 0.06, "s": 0.60, "alk": 0.20, "d1": 0.60, "in_burden": 1},
        {"id": "pci_1",    "name": "PCI",        "cat": "PCI",      "group": "PCI",      "sub_pct": 100.0, "wet_kg": 2371.4, "moist": 1.00, "ash": 10.39, "fc": 68.17, "fe": 0.07, "cao": 0.10, "mgo": 0.10, "sio2": 6.03, "al2o3": 3.12, "mn": 0.00, "p": 0.07, "s": 0.60, "alk": 0.24, "d1": 0.60, "in_burden": 0},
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
        "blast", "abp", "assays", "blt", "params", "solvers",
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
    if data["meta"].get("ui_mode") not in UI_MODES:
        data["meta"]["ui_mode"] = "basic"
    data["meta"]["simple_hints"] = bool(data["meta"].get("simple_hints", True))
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
    """Persist entire unified app state (all 8 tabs including Solvers) in one file."""
    cfg_path = path or get_default_config_path()
    os.makedirs(os.path.dirname(cfg_path) or ".", exist_ok=True)
    tmp_path = cfg_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2)
    os.replace(tmp_path, cfg_path)
    return cfg_path

def export_defaults_backup(cfg, out_dir=None):
    """Export unified defaults JSON to external Exports folder so it survives APK reinstalls."""
    target_dir = out_dir or get_export_dir()
    os.makedirs(target_dir, exist_ok=True)
    path = os.path.join(target_dir, BACKUP_CONFIG_FILENAME)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2)
    os.replace(tmp_path, path)
    return path


def list_backup_json_files(out_dir=None):
    """Return available JSON backup files in the Exports directory (canonical backup first)."""
    target_dir = out_dir or get_export_dir()
    found = []
    try:
        for fn in sorted(os.listdir(target_dir)):
            if fn.lower().endswith(".json"):
                found.append((fn, os.path.join(target_dir, fn)))
    except Exception:
        pass
    found.sort(key=lambda pair: (0 if pair[0] == BACKUP_CONFIG_FILENAME else 1, pair[0].lower()))
    return found


def import_defaults_backup(filepath):
    """Load and merge a JSON backup file safely into DEFAULT_DATA schema."""
    if not filepath or not os.path.exists(filepath):
        raise FileNotFoundError(f"Backup file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, dict) or not any(k in raw for k in ("meta", "materials", "params", "blast")):
        raise ValueError("Selected JSON is not a valid Blast Furnace defaults backup.")
    return merge_with_defaults(raw), filepath


def get_shift_log_json_path():
    """Persistent JSON file storing timestamped shift KPI snapshots."""
    base_dir = os.path.dirname(get_default_config_path()) or "."
    return os.path.join(base_dir, SHIFT_LOG_JSON_FILENAME)


def get_shift_log_csv_path():
    """CSV mirror of shift snapshots in Exports folder for Excel analysis."""
    return os.path.join(get_export_dir(), SHIFT_LOG_CSV_FILENAME)


def load_shift_log(path=None):
    """Load list of logged shift snapshots; returns [] if none saved yet."""
    jpath = path or get_shift_log_json_path()
    if not os.path.exists(jpath):
        return []
    try:
        with open(jpath, "r", encoding="utf-8") as fh:
            arr = json.load(fh)
        return arr if isinstance(arr, list) else []
    except Exception:
        return []


def _write_shift_log_csv(entries, csv_path=None):
    cpath = csv_path or get_shift_log_csv_path()
    try:
        os.makedirs(os.path.dirname(cpath) or ".", exist_ok=True)
        cols = [
            "ts", "hm_day", "b2", "fuel_rate", "coke_rate", "pci_rate",
            "slag_vol", "raft", "dci", "perm_k", "eta_co", "health_score", "note",
        ]
        lines = [",".join(cols)]
        for e in entries:
            vals = []
            for k in cols:
                v = e.get(k, "")
                if v is None:
                    vals.append("")
                elif isinstance(v, float):
                    vals.append(f"{v:.3f}" if math.isfinite(v) else "")
                else:
                    s = str(v).replace(",", ";").replace("\n", " ")
                    vals.append(s)
            lines.append(",".join(vals))
        with open(cpath, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return cpath
    except Exception:
        return cpath


def append_shift_snapshot(cfg, burden_res, bf52_res, health, note="", max_entries=200):
    """Append a live shift KPI snapshot to local JSON + CSV log for trend plotting."""
    jpath = get_shift_log_json_path()
    entries = load_shift_log(jpath)
    now = datetime.datetime.now()
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}

    def _clean(val):
        return round(float(val), 4) if (val is not None and math.isfinite(val)) else None

    entry = {
        "ts": now.strftime("%Y-%m-%d %H:%M"),
        "label": now.strftime("%m-%d %H:%M"),
        "hm_day": _clean(burden_res.get("hm_day")),
        "b2": _clean(burden_res.get("b2")),
        "fuel_rate": _clean(burden_res.get("fuel_rate")),
        "coke_rate": _clean(burden_res.get("tot_coke")),
        "pci_rate": _clean(burden_res.get("pci_rate")),
        "slag_vol": _clean(burden_res.get("slag_vol")),
        "raft": _clean(v.get("r01")),
        "dci": _clean(v.get("r31")),
        "perm_k": _clean(v.get("r08")),
        "eta_co": _clean(v.get("r23")),
        "health_score": int(health.get("score", 0)) if isinstance(health, dict) else 0,
        "note": str(note or "").strip(),
    }
    entries.append(entry)
    if len(entries) > max_entries:
        entries = entries[-max_entries:]

    os.makedirs(os.path.dirname(jpath) or ".", exist_ok=True)
    tmp_p = jpath + ".tmp"
    with open(tmp_p, "w", encoding="utf-8") as fh:
        json.dump(entries, fh, indent=2)
    os.replace(tmp_p, jpath)
    cpath = _write_shift_log_csv(entries)
    return entry, len(entries), cpath


def clear_shift_log():
    """Remove all saved shift trend snapshots."""
    jpath = get_shift_log_json_path()
    cpath = get_shift_log_csv_path()
    for p in (jpath, cpath):
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


def share_file_android(filepath, mime_type="application/pdf", title="Share Report"):
    """
    Launch Android's native share sheet (WhatsApp, Gmail, Drive, etc.) via pyjnius.
    Returns (ok: bool, message: str) and degrades gracefully on desktop/Pydroid 3.
    """
    if not filepath or not os.path.exists(filepath):
        return False, "File not found on disk."
    try:
        from jnius import autoclass, cast
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        File = autoclass("java.io.File")
        JString = autoclass("java.lang.String")

        activity = PythonActivity.mActivity
        if activity is None:
            return False, f"File saved to:\n{filepath}\n(Android share sheet requires APK runtime.)"

        # Allow file:// URI sharing on Android 7+ when no custom FileProvider XML is bundled
        try:
            StrictMode = autoclass("android.os.StrictMode")
            VmPolicyBuilder = autoclass("android.os.StrictMode$VmPolicy$Builder")
            StrictMode.setVmPolicy(VmPolicyBuilder().build())
        except Exception:
            pass

        java_file = File(os.path.abspath(filepath))
        file_uri = None
        try:
            FileProvider = autoclass("androidx.core.content.FileProvider")
            authority = f"{activity.getPackageName()}.fileprovider"
            file_uri = FileProvider.getUriForFile(activity, authority, java_file)
        except Exception:
            file_uri = Uri.fromFile(java_file)

        send_intent = Intent(Intent.ACTION_SEND)
        send_intent.setType(mime_type)
        send_intent.putExtra(Intent.EXTRA_STREAM, cast("android.os.Parcelable", file_uri))
        send_intent.putExtra(Intent.EXTRA_SUBJECT, JString(os.path.basename(filepath)))
        send_intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        chooser = Intent.createChooser(send_intent, cast("java.lang.CharSequence", JString(title)))
        activity.startActivity(chooser)
        return True, f"Opened share sheet for {os.path.basename(filepath)}"
    except Exception:
        return False, f"Saved to:\n{filepath}\n\n(1-tap Android Share Sheet activates automatically in the installed APK.)"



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
        vol = (wet / (d1 * 1000.0)) if (in_b == 1 and d1 > 0.0) else 0.0
        thr_mm = (vol / a_thr * 1000.0) if a_thr > 0.0 else 0.0
        bel_mm = (vol / a_bel * 1000.0) if a_bel > 0.0 else 0.0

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


def smooth_granular_profile(vols_list, base_h, bin_areas, dr, length_scale_m=0.20):
    """
    Volume-conserving cylindrical-annular granular crest & toe rounding.
    Models finite falling-stream impact footprint and dynamic-to-static
    angle-of-repose avalanche rounding while strictly conserving every species.
    """
    vols = [v.copy() for v in vols_list]
    n = len(bin_areas)
    if n < 3 or length_scale_m <= 0.0:
        return vols
    ratio_sq = (length_scale_m / max(dr, 1e-6)) ** 2
    n_steps = max(4, min(260, int(round(ratio_sq / 0.38))))
    alpha = min(0.22, 0.5 * ratio_sq / n_steps)
    harm_area = (bin_areas[:-1] * bin_areas[1:]) / (bin_areas[:-1] + bin_areas[1:])

    for _ in range(n_steps):
        tot_v = np.zeros(n)
        for v in vols:
            tot_v += v
        h = base_h + tot_v / bin_areas
        dv_req = alpha * harm_area * (h[:-1] - h[1:])

        out_r = np.maximum(dv_req, 0.0)
        out_l = np.maximum(-dv_req, 0.0)
        out_tot = np.zeros(n)
        out_tot[:-1] += out_r
        out_tot[1:] += out_l

        scale = np.ones(n)
        mask = out_tot > 0.45 * tot_v
        scale[mask] = (0.45 * tot_v[mask]) / np.maximum(out_tot[mask], 1e-15)
        dv_net = out_r * scale[:-1] - out_l * scale[1:]

        pos = dv_net > 0.0
        neg = dv_net < 0.0
        frac_pos = np.where(pos, dv_net / np.maximum(tot_v[:-1], 1e-15), 0.0)
        frac_neg = np.where(neg, (-dv_net) / np.maximum(tot_v[1:], 1e-15), 0.0)

        for v in vols:
            if np.any(pos):
                mv = v[:-1] * frac_pos
                v[:-1] -= mv
                v[1:] += mv
            if np.any(neg):
                mv = v[1:] * frac_neg
                v[1:] -= mv
                v[:-1] += mv

    return vols


def relax_single_layer(layer_vol, base_h, bin_areas, dr, repose_deg, iterations=220, round_len_m=0.16):
    """
    Fast alternating Gauss-Seidel volume-conserving repose-angle relaxation for Coke,
    followed by cylindrical-annular granular crest & toe rounding.
    """
    n = len(layer_vol)
    if n < 2:
        return layer_vol.copy(), layer_vol / bin_areas
    vol = layer_vol.tolist()
    areas = bin_areas.tolist()
    inv_a = [1.0 / a for a in areas]
    harm = [(areas[k] * areas[k + 1]) / (areas[k] + areas[k + 1]) for k in range(n - 1)]
    h = [float(base_h[k]) + vol[k] * inv_a[k] for k in range(n)]
    max_dh = float(dr * np.tan(np.radians(repose_deg)))

    for it in range(iterations):
        max_shift = 0.0
        rng = range(n - 1) if (it & 1) == 0 else range(n - 2, -1, -1)
        for k in rng:
            k1 = k + 1
            diff = h[k] - h[k1]
            if diff > max_dh:
                vk = vol[k]
                if vk > 1e-12:
                    dv = (diff - max_dh) * harm[k]
                    if dv > vk:
                        dv = vk
                    vol[k] = vk - dv
                    vol[k1] += dv
                    h[k] -= dv * inv_a[k]
                    h[k1] += dv * inv_a[k1]
                    if dv > max_shift:
                        max_shift = dv
            elif -diff > max_dh:
                vk1 = vol[k1]
                if vk1 > 1e-12:
                    dv = (-diff - max_dh) * harm[k]
                    if dv > vk1:
                        dv = vk1
                    vol[k1] = vk1 - dv
                    vol[k] += dv
                    h[k1] -= dv * inv_a[k1]
                    h[k] += dv * inv_a[k]
                    if dv > max_shift:
                        max_shift = dv
        if max_shift < 2e-5:
            break

    vol_arr = np.array(vol, dtype=float)
    if round_len_m > 0.0:
        [vol_arr] = smooth_granular_profile([vol_arr], base_h, bin_areas, dr, length_scale_m=round_len_m)

    return vol_arr, vol_arr / bin_areas


def relax_mixed_ferrous_layer(
    vol_sinter, vol_pellet, vol_ore, base_h, bin_areas, dr,
    sinter_repose, pellet_repose, ore_repose,
    sinter_frac, ore_frac, pellet_roll_idx, iterations=180
):
    """Fast alternating Gauss-Seidel volume-conserving relaxation of ferrous layers with pellet rolling."""
    n = len(vol_sinter)
    vs = vol_sinter.tolist()
    vo = vol_ore.tolist()

    if (sinter_frac + ore_frac) <= 1e-6:
        lock_frac = 0.0 if pellet_roll_idx > 0.0 else 1.0
    else:
        lock_frac = (1.0 - pellet_roll_idx) + pellet_roll_idx * 0.25 * (sinter_frac + 0.5 * ore_frac)
        lock_frac = 0.0 if lock_frac < 0.0 else (1.0 if lock_frac > 1.0 else float(lock_frac))

    vp_mob = (vol_pellet * (1.0 - lock_frac)).tolist()
    vp_lock = (vol_pellet * lock_frac).tolist()

    theta_p_dyn = max(12.0, pellet_repose - 6.0 * pellet_roll_idx)
    max_dh_p = float(dr * np.tan(np.radians(theta_p_dyn)))
    max_dh_o = float(dr * np.tan(np.radians(ore_repose)))
    max_dh_s = float(dr * np.tan(np.radians(sinter_repose)))
    max_dh_pl = float(dr * np.tan(np.radians(pellet_repose)))
    min_dh = min(max_dh_p, max_dh_o, max_dh_pl)

    areas = bin_areas.tolist()
    inv_a = [1.0 / a for a in areas]
    harm = [(areas[k] * areas[k + 1]) / (areas[k] + areas[k + 1]) for k in range(n - 1)]
    h = [float(base_h[k]) + (vs[k] + vo[k] + vp_mob[k] + vp_lock[k]) * inv_a[k] for k in range(n)]

    for it in range(iterations):
        max_shift = 0.0
        rng = range(n - 1) if (it & 1) == 0 else range(n - 2, -1, -1)
        for k in rng:
            k1 = k + 1
            diff = h[k] - h[k1]
            if diff > min_dh:
                hi, lo = k, k1
            elif -diff > min_dh:
                hi, lo = k1, k
                diff = -diff
            else:
                continue

            hk = harm[k]
            ahi, alo = inv_a[hi], inv_a[lo]

            # 1. Mobile spherical pellets roll first
            if diff > max_dh_p:
                vpm = vp_mob[hi]
                if vpm > 1e-12:
                    dv = 0.95 * (diff - max_dh_p) * hk
                    if dv > vpm:
                        dv = vpm
                    vp_mob[hi] = vpm - dv
                    vp_mob[lo] += dv
                    h[hi] -= dv * ahi
                    h[lo] += dv * alo
                    diff = h[hi] - h[lo]
                    if dv > max_shift:
                        max_shift = dv

            # 2. Lump iron ore relaxes next
            if diff > max_dh_o:
                voh = vo[hi]
                if voh > 1e-12:
                    dv = 0.92 * (diff - max_dh_o) * hk
                    if dv > voh:
                        dv = voh
                    vo[hi] = voh - dv
                    vo[lo] += dv
                    h[hi] -= dv * ahi
                    h[lo] += dv * alo
                    diff = h[hi] - h[lo]
                    if dv > max_shift:
                        max_shift = dv

            # 3. Interlocked sinter + trapped pellets relax at weighted repose angle
            vsh = vs[hi]
            vplh = vp_lock[hi]
            vb = vsh + vplh
            if vb > 1e-12:
                fs = vsh / vb
                mdh_l = fs * max_dh_s + (1.0 - fs) * max_dh_pl
                if diff > mdh_l:
                    dv_tot = 0.95 * (diff - mdh_l) * hk
                    if dv_tot > vb:
                        dv_tot = vb
                    dvs = dv_tot * fs
                    dvpl = dv_tot - dvs
                    vs[hi] = vsh - dvs
                    vs[lo] += dvs
                    vp_lock[hi] = vplh - dvpl
                    vp_lock[lo] += dvpl
                    h[hi] -= dv_tot * ahi
                    h[lo] += dv_tot * alo
                    if dv_tot > max_shift:
                        max_shift = dv_tot

        if max_shift < 2e-5:
            break

    return (
        np.array(vs, dtype=float),
        np.array(vp_mob, dtype=float) + np.array(vp_lock, dtype=float),
        np.array(vo, dtype=float),
    )


def apply_coke_push(
    coke_vol, fer_impact_mom_areal, r_centers, base_h, bin_areas, dr,
    r_throat, coke_repose, round_len_m=0.16
):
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

    return relax_single_layer(pushed, base_h, bin_areas, dr, coke_repose, iterations=220, round_len_m=round_len_m)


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


def deposit_ferrous_sequentially(
    ring_deposits, surface_after_coke, bin_areas, dr, mats, allow_roll=True, round_len_m=0.16
):
    """Deposit and relax each ferrous ring in discharge order, enforce total repose stability & round crest/toe."""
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
            roll_r, iterations=180,
        )
        vs_tot += vs_r
        vp_tot += vp_r
        vo_tot += vo_r
        curr_h = curr_h + (vs_r + vp_r + vo_r) / bin_areas

    tot_v_sum = float(np.sum(vs_tot + vp_tot + vo_tot))
    if tot_v_sum > 1e-9:
        ms = float(np.sum(vs_tot)) * mats["sinter"]["bulk_density"]
        mp = float(np.sum(vp_tot)) * mats["pellet"]["bulk_density"]
        mo = float(np.sum(vo_tot)) * mats["iron_ore"]["bulk_density"]
        mt = max(ms + mp + mo, 1e-9)
        fs_all, fp_all, fo_all = ms / mt, mp / mt, mo / mt
        roll_all = auto_pellet_roll_index(fs_all, fp_all, fo_all) if allow_roll else 0.0
        vs_tot, vp_tot, vo_tot = relax_mixed_ferrous_layer(
            vs_tot, vp_tot, vo_tot,
            surface_after_coke, bin_areas, dr,
            mats["sinter"]["angle_of_repose"],
            mats["pellet"]["angle_of_repose"],
            mats["iron_ore"]["angle_of_repose"],
            fs_all, fo_all, roll_all, iterations=220,
        )
        if round_len_m > 0.0:
            vs_tot, vp_tot, vo_tot = smooth_granular_profile(
                [vs_tot, vp_tot, vo_tot], surface_after_coke, bin_areas, dr, length_scale_m=round_len_m
            )

    return vs_tot, vp_tot, vo_tot


def run_single_cycle(f_cfg, coke_cfg, mix_cfg, r_centers, bin_areas, dr, base_h, v_gas_radial, calc_refs=False):
    """Execute one complete Coke -> Coke-Push -> Sequential Layered Ferrous cycle."""
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    d_throat = f_cfg["furnace_throat_dia"]
    cyc_round_len = float(f_cfg.get("cycle_round_len_m", 0.031 * d_throat))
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
        coke_dep_vol, base_h, bin_areas, dr, coke_cfg["angle_of_repose"],
        iterations=220, round_len_m=cyc_round_len,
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
        r_throat, coke_cfg["angle_of_repose"], round_len_m=cyc_round_len,
    )
    surface_after_coke = base_h + h_coke_post

    # 4. Sequential Ring-by-Ring Ferrous Deposition & Rolling Relaxation
    vs, vp, vo = deposit_ferrous_sequentially(
        ring_deposits, surface_after_coke, bin_areas, dr, mats,
        allow_roll=True, round_len_m=cyc_round_len,
    )

    mass_fer_nr = None
    blended_pellet_pct_ref = None
    if calc_refs:
        vs_nr, vp_nr, vo_nr = deposit_ferrous_sequentially(
            ring_deposits, surface_after_coke, bin_areas, dr, mats,
            allow_roll=False, round_len_m=cyc_round_len,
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
                b_deps, surface_after_coke, bin_areas, dr, mats,
                allow_roll=True, round_len_m=cyc_round_len,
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


def compute_flat_surface_heaps(f_cfg, coke_cfg, mix_cfg, r_centers, bin_areas, dr, v_gas_radial):
    """
    Compute standalone heap curves when Carbon-bearing (Coke) and Iron-bearing
    (Sinter/Ore/Pellet) batches are each dropped separately onto a flat surface (z = 0).
    """
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    d_throat = f_cfg["furnace_throat_dia"]
    throat_area = float(np.sum(bin_areas))
    n_bins = len(r_centers)
    mats = mix_cfg["materials"]
    flat_h = np.zeros(n_bins)

    # 1. Carbon-bearing (Coke) dropped separately onto a flat surface
    coke_dep_vol = np.zeros(n_bins)
    coke_total_mass = 0.0
    coke_rings_flat = []
    sig_coke = coke_cfg["stream_spread_sigma"]
    rho_coke = coke_cfg["bulk_density"]

    for idx, (angle, rotations) in enumerate(coke_cfg["distribution_chart"], start=1):
        tr = simulate_free_fall(
            angle, f_cfg, coke_cfg,
            r_grid=r_centers, base_h=flat_h, v_gas_radial=v_gas_radial, include_bfg_drag=True,
        )
        t_s = (rotations / f_cfg["chute_rpm"]) * 60.0
        m_kg = coke_cfg["material_flow_rate"] * t_s
        coke_total_mass += m_kg

        r_d = tr["drop_radius"]
        w = (
            np.exp(-0.5 * ((r_centers - r_d) / sig_coke) ** 2)
            + np.exp(-0.5 * ((r_centers + r_d) / sig_coke) ** 2)
            + np.exp(-0.5 * ((2.0 * r_throat - r_centers - r_d) / sig_coke) ** 2)
        )
        w /= np.sum(w)
        coke_dep_vol += (m_kg * w) / rho_coke
        coke_rings_flat.append({
            "ring_no": idx, "angle": angle, "rotations": rotations,
            "drop_radius": r_d, "mass_kg": m_kg, "wall_hit": tr["wall_hit"],
        })

    flat_round_len = float(f_cfg.get("flat_round_len_m", 0.044 * d_throat))
    coke_vol, coke_h = relax_single_layer(
        coke_dep_vol, flat_h, bin_areas, dr, coke_cfg["angle_of_repose"],
        iterations=240, round_len_m=flat_round_len,
    )
    c_peak_i = int(np.argmax(coke_h)) if n_bins else 0
    c_max_sl = float(np.max(np.abs(np.degrees(np.arctan(np.diff(coke_h) / max(dr, 1e-9)))))) if n_bins > 1 else 0.0
    flat_coke = {
        "total_mass_kg": coke_total_mass,
        "total_vol_m3": float(np.sum(coke_vol)),
        "h_layer": coke_h,
        "h_mean": float(np.sum(coke_vol) / max(throat_area, 1e-9)),
        "max_h": float(coke_h[c_peak_i]) if n_bins else 0.0,
        "peak_r": float(r_centers[c_peak_i]) if n_bins else 0.0,
        "h_center": float(coke_h[0]) if n_bins else 0.0,
        "h_wall": float(coke_h[-1]) if n_bins else 0.0,
        "repose_deg": float(coke_cfg["angle_of_repose"]),
        "max_slope_deg": c_max_sl,
        "round_len_m": flat_round_len,
        "rings": coke_rings_flat,
    }

    # 2. Iron-bearing (Sinter / Iron Ore / Pellet) dropped separately onto a flat surface
    ring_rots = [rot for _, rot in mix_cfg["distribution_chart"]]
    ring_plans, _ = compute_ring_discharge_plan(ring_rots, mix_cfg, mats)
    fer_deposits = []
    fer_rings_flat = []
    fer_total_mass = 0.0

    for idx, ((angle, rotations), plan) in enumerate(zip(mix_cfg["distribution_chart"], ring_plans), start=1):
        m_kg = plan["mass_kg"]
        r_sh = plan["ring_shares"]
        fer_total_mass += m_kg

        ring_mat = build_coupled_material(r_sh, mats, d_throat)
        tr = simulate_free_fall(
            angle, f_cfg, ring_mat,
            r_grid=r_centers, base_h=flat_h, v_gas_radial=v_gas_radial, include_bfg_drag=True,
        )
        r_d = tr["drop_radius"]
        sig_eff = ring_mat["stream_spread_sigma"]
        w = (
            np.exp(-0.5 * ((r_centers - r_d) / sig_eff) ** 2)
            + np.exp(-0.5 * ((r_centers + r_d) / sig_eff) ** 2)
            + np.exp(-0.5 * ((2.0 * r_throat - r_centers - r_d) / sig_eff) ** 2)
        )
        w /= np.sum(w)
        fer_deposits.append({
            "vol_s": plan["comp_vols"]["sinter"] * w,
            "vol_p": plan["comp_vols"]["pellet"] * w,
            "vol_o": plan["comp_vols"]["iron_ore"] * w,
            "ring_shares": r_sh,
        })
        fer_rings_flat.append({
            "ring_no": idx, "angle": angle, "rotations": rotations,
            "drop_radius": r_d, "mass_kg": m_kg, "wall_hit": tr["wall_hit"],
        })

    vs, vp, vo = deposit_ferrous_sequentially(
        fer_deposits, flat_h, bin_areas, dr, mats, allow_roll=True, round_len_m=flat_round_len
    )
    vs_nr, vp_nr, vo_nr = deposit_ferrous_sequentially(
        fer_deposits, flat_h, bin_areas, dr, mats, allow_roll=False, round_len_m=flat_round_len
    )

    h_s = vs / bin_areas
    h_p = vp / bin_areas
    h_o = vo / bin_areas
    h_tot = h_s + h_p + h_o
    h_noroll = (vs_nr + vp_nr + vo_nr) / bin_areas
    f_peak_i = int(np.argmax(h_tot)) if n_bins else 0
    f_max_sl = float(np.max(np.abs(np.degrees(np.arctan(np.diff(h_tot) / max(dr, 1e-9)))))) if n_bins > 1 else 0.0
    sh_m = mix_cfg["shares"]
    eff_repose = (
        sh_m["sinter"] * mats["sinter"]["angle_of_repose"]
        + sh_m["pellet"] * mats["pellet"]["angle_of_repose"]
        + sh_m["iron_ore"] * mats["iron_ore"]["angle_of_repose"]
    )

    flat_ferrous = {
        "total_mass_kg": fer_total_mass,
        "total_vol_m3": float(np.sum(vs + vp + vo)),
        "h_sinter": h_s,
        "h_pellet": h_p,
        "h_iron_ore": h_o,
        "h_layer": h_tot,
        "h_noroll": h_noroll,
        "h_mean": float(np.sum(vs + vp + vo) / max(throat_area, 1e-9)),
        "max_h": float(h_tot[f_peak_i]) if n_bins else 0.0,
        "peak_r": float(r_centers[f_peak_i]) if n_bins else 0.0,
        "h_center": float(h_tot[0]) if n_bins else 0.0,
        "h_wall": float(h_tot[-1]) if n_bins else 0.0,
        "repose_deg": float(eff_repose),
        "max_slope_deg": f_max_sl,
        "round_len_m": flat_round_len,
        "shares": sh_m,
        "bunker_order": mix_cfg["bunker_order"],
        "pellet_roll_idx": mix_cfg["pellet_roll_idx"],
        "rings": fer_rings_flat,
    }
    return {"coke": flat_coke, "ferrous": flat_ferrous}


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
    flat_heaps = compute_flat_surface_heaps(
        f_cfg, coke_cfg, mix_cfg, r_centers, bin_areas, dr, v_gas_radial
    )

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
        "flat_heaps": flat_heaps,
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
        "flat_round_len_m": d_throat * (max(0.0, min(15.0, safe_float(p.get("blt_round_flat_pct", 4.4), 4.4))) / 100.0),
        "cycle_round_len_m": d_throat * (max(0.0, min(15.0, safe_float(p.get("blt_round_cycle_pct", 3.1), 3.1))) / 100.0),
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


def _draw_blt_flat_coke_heap(fig, data, base_data=None, cmp_tag="Baseline"):
    """Chart 9: Carbon-bearing (Coke) standalone heap curve dropped onto a flat surface."""
    fh = (data.get("flat_heaps") or {}).get("coke")
    if fh is None:
        _draw_chart_placeholder(
            fig, "9. Carbon Heap (Flat)",
            "Re-run BLT simulation to compute flat-surface Carbon (Coke) heap.",
        )
        return

    r_throat = data["R_throat"]
    r_centers = data["r_centers"]
    r_max_plot = max(r_throat, base_data["R_throat"]) if base_data is not None else r_throat

    ax = fig.add_subplot(111)
    r_full = np.concatenate([-r_centers[::-1], r_centers])
    h_c = fh["h_layer"]
    h_full = np.concatenate([h_c[::-1], h_c])

    ymax_h = max(fh["max_h"], fh["h_mean"], 0.15)
    ax.axhspan(-0.08 * ymax_h, 0.0, color="#E2E8F0", alpha=0.85, zorder=1)
    ax.axhline(0.0, color="#334155", lw=1.6, zorder=2, label="Flat Surface (0 m)")

    ax.fill_between(r_full, 0.0, h_full, color=PLOT_COLORS["coke"], alpha=0.78, zorder=3, label="Coke Heap")
    ax.plot(r_full, h_full, color="#0F172A", lw=2.1, zorder=4, label="Heap Curve")
    ax.axhline(
        fh["h_mean"], color=C_BLUE, ls="-.", lw=1.3, zorder=4,
        label=f"Mean ({fh['h_mean']:.2f} m)",
    )

    if base_data is not None and (base_data.get("flat_heaps") or {}).get("coke") is not None:
        bfh = base_data["flat_heaps"]["coke"]
        br = base_data["r_centers"]
        br_full = np.concatenate([-br[::-1], br])
        bh_full = np.concatenate([bfh["h_layer"][::-1], bfh["h_layer"]])
        ax.plot(br_full, bh_full, color="#0D9488", lw=1.8, ls="--", zorder=5, label=cmp_tag)
        ymax_h = max(ymax_h, bfh["max_h"])

    ring_rs = [rg["drop_radius"] for rg in fh["rings"]]
    if ring_rs:
        ring_hs = np.interp(ring_rs, r_centers, h_c)
        ax.scatter(
            ring_rs, ring_hs, color="#F59E0B", edgecolor="#0F172A",
            s=30, zorder=6, label="Ring Drop R",
        )

    ax.axvline(-r_throat, color="firebrick", lw=2.2)
    ax.axvline(r_throat, color="firebrick", lw=2.2)
    ax.axvline(0.0, color="#64748B", ls=":", lw=0.9)

    ax.text(
        0.02, 0.97,
        f"Coke: {fh['total_mass_kg']/1000:.2f} t | Peak: {fh['max_h']:.2f} m @ r={fh['peak_r']:.2f} m\n"
        f"Ctr:{fh['h_center']:.2f}m | Wal:{fh['h_wall']:.2f}m | Slp:{fh.get('max_slope_deg', 0.0):.1f}/{fh['repose_deg']:.0f}d | R:{fh.get('round_len_m', 0.0):.2f}m",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=6.7, fontweight="bold", color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#94A3B8", alpha=0.94),
    )

    ax.set_title("Carbon-Bearing (Coke) Heap on Flat Surface", fontsize=9.1, fontweight="bold")
    ax.set_xlabel("Wall (-R) to Center (0) to Wall (+R) [m]", fontsize=8.2)
    ax.set_ylabel("Heap Height Above Flat Surface (m)", fontsize=8.2)
    ax.set_xlim(-r_max_plot - 0.15, r_max_plot + 0.15)
    ax.set_ylim(-0.08 * ymax_h, ymax_h * 1.38)
    ax.tick_params(labelsize=7.7)
    ax.grid(True, ls=":", alpha=0.55)
    ax.legend(loc="upper right", fontsize=6.2, ncol=2)


def _draw_blt_flat_ferrous_heap(fig, data, base_data=None, cmp_tag="Baseline"):
    """Chart 10: Iron-bearing (Sinter/Ore/Pellet) standalone heap curve dropped onto a flat surface."""
    fh = (data.get("flat_heaps") or {}).get("ferrous")
    if fh is None:
        _draw_chart_placeholder(
            fig, "10. Iron Heap (Flat)",
            "Re-run BLT simulation to compute flat-surface Iron-bearing heap.",
        )
        return

    r_throat = data["R_throat"]
    r_centers = data["r_centers"]
    r_max_plot = max(r_throat, base_data["R_throat"]) if base_data is not None else r_throat
    shares = fh["shares"]

    ax = fig.add_subplot(111)
    r_full = np.concatenate([-r_centers[::-1], r_centers])

    h1 = fh["h_sinter"]
    h2 = h1 + fh["h_iron_ore"]
    h3 = h2 + fh["h_pellet"]

    f1 = np.concatenate([h1[::-1], h1])
    f2 = np.concatenate([h2[::-1], h2])
    f3 = np.concatenate([h3[::-1], h3])

    ymax_h = max(fh["max_h"], fh["h_mean"], 0.15)
    ax.axhspan(-0.08 * ymax_h, 0.0, color="#E2E8F0", alpha=0.85, zorder=1)
    ax.axhline(0.0, color="#334155", lw=1.6, zorder=2)

    if shares["sinter"] > 0.0:
        ax.fill_between(r_full, 0.0, f1, color=PLOT_COLORS["sinter"], alpha=0.82, zorder=3, label="Sinter")
    if shares["iron_ore"] > 0.0:
        ax.fill_between(r_full, f1, f2, color=PLOT_COLORS["iron_ore"], alpha=0.84, zorder=3, label="Ore")
    if shares["pellet"] > 0.0:
        ax.fill_between(r_full, f2, f3, color=PLOT_COLORS["pellet"], alpha=0.84, zorder=3, label="Pellet")

    ax.plot(r_full, f3, color="#0F172A", lw=2.1, zorder=4, label="Heap Curve")
    ax.axhline(
        fh["h_mean"], color=C_BLUE, ls="-.", lw=1.3, zorder=4,
        label=f"Mean ({fh['h_mean']:.2f} m)",
    )

    if shares["pellet"] > 0.0 and fh["pellet_roll_idx"] > 0.0:
        fnr = np.concatenate([fh["h_noroll"][::-1], fh["h_noroll"]])
        ax.plot(r_full, fnr, color="#0F766E", lw=1.4, ls=":", zorder=5, label="No-Roll Ref")
        ymax_h = max(ymax_h, float(np.max(fh["h_noroll"])) if len(fh["h_noroll"]) else 0.0)

    if base_data is not None and (base_data.get("flat_heaps") or {}).get("ferrous") is not None:
        bfh = base_data["flat_heaps"]["ferrous"]
        br = base_data["r_centers"]
        br_full = np.concatenate([-br[::-1], br])
        bh_full = np.concatenate([bfh["h_layer"][::-1], bfh["h_layer"]])
        ax.plot(br_full, bh_full, color="#0D9488", lw=1.8, ls="--", zorder=5, label=cmp_tag)
        ymax_h = max(ymax_h, bfh["max_h"])

    ring_rs = [rg["drop_radius"] for rg in fh["rings"]]
    if ring_rs:
        ring_hs = np.interp(ring_rs, r_centers, h3)
        ax.scatter(
            ring_rs, ring_hs, color="#FACC15", edgecolor="#0F172A",
            s=30, zorder=6, label="Ring Drop R",
        )

    ax.axvline(-r_throat, color="firebrick", lw=2.2)
    ax.axvline(r_throat, color="firebrick", lw=2.2)
    ax.axvline(0.0, color="#64748B", ls=":", lw=0.9)

    ax.text(
        0.02, 0.97,
        f"Iron-Bearing: {fh['total_mass_kg']/1000:.2f} t | Peak: {fh['max_h']:.2f} m @ r={fh['peak_r']:.2f} m\n"
        f"Ctr:{fh['h_center']:.2f}m | Wal:{fh['h_wall']:.2f}m | Slp:{fh.get('max_slope_deg', 0.0):.1f}/{fh.get('repose_deg', 32.0):.0f}d | R:{fh.get('round_len_m', 0.0):.2f}m",
        transform=ax.transAxes, ha="left", va="top",
        fontsize=6.6, fontweight="bold", color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#FDBA74", alpha=0.94),
    )

    ax.set_title("Iron-Bearing (Ferrous) Heap on Flat Surface", fontsize=9.1, fontweight="bold")
    ax.set_xlabel("Wall (-R) to Center (0) to Wall (+R) [m]", fontsize=8.2)
    ax.set_ylabel("Heap Height Above Flat Surface (m)", fontsize=8.2)
    ax.set_xlim(-r_max_plot - 0.15, r_max_plot + 0.15)
    ax.set_ylim(-0.08 * ymax_h, ymax_h * 1.40)
    ax.tick_params(labelsize=7.7)
    ax.grid(True, ls=":", alpha=0.55)
    ax.legend(loc="upper right", fontsize=6.0, ncol=2)


def draw_blt_chart(fig, data, chart_idx, base_data=None, base_name=""):
    """Render BLT chart 0..9 onto the supplied Matplotlib Figure with full error protection."""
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
        elif chart_idx == 8:
            _draw_blt_flat_coke_heap(fig, data, base_data=base_data, cmp_tag=cmp_tag)
        elif chart_idx == 9:
            _draw_blt_flat_ferrous_heap(fig, data, base_data=base_data, cmp_tag=cmp_tag)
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
            fig, "11. Rist Operating Diagram",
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
            fig, "12. ABP Thermal Profile",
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
            fig, "14. Fuel & Carbon Split",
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



def _draw_shift_trend(fig, cfg, burden_res, bf52_res):
    """Chart 15: Multi-Shift Snapshot Trend (HM/Fuel, B2/DCI, RAFT/Health Score)."""
    entries = load_shift_log()
    p = cfg["params"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}

    # Always append a virtual 'Live' point at the right edge for immediate comparison
    pts = list(entries[-24:])
    pts.append({
        "label": "LIVE",
        "hm_day": burden_res.get("hm_day"),
        "b2": burden_res.get("b2"),
        "fuel_rate": burden_res.get("fuel_rate"),
        "raft": v.get("r01"),
        "dci": v.get("r31"),
        "health_score": compute_furnace_health(cfg, burden_res, bf52_res).get("score", 0),
        "_live": True,
    })

    xs = np.arange(len(pts))
    labels = [pt.get("label", str(i + 1))[-11:] for i, pt in enumerate(pts)]
    hm_y = [pt.get("hm_day") if pt.get("hm_day") is not None else np.nan for pt in pts]
    fl_y = [pt.get("fuel_rate") if pt.get("fuel_rate") is not None else np.nan for pt in pts]
    b2_y = [pt.get("b2") if pt.get("b2") is not None else np.nan for pt in pts]
    dc_y = [pt.get("dci") if pt.get("dci") is not None else np.nan for pt in pts]
    rf_y = [pt.get("raft") if pt.get("raft") is not None else np.nan for pt in pts]
    hs_y = [pt.get("health_score") if pt.get("health_score") is not None else np.nan for pt in pts]

    gs = gridspec.GridSpec(3, 1, figure=fig, hspace=0.40)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[2, 0])

    # Panel 1: HM t/d & Fuel Rate
    ax1.plot(xs, hm_y, "-o", color=C_BLUE, lw=1.6, ms=4, label="HM (t/d)")
    ax1.set_ylabel("HM t/d", fontsize=7.5, color=C_BLUE, fontweight="bold")
    ax1.tick_params(axis="y", labelsize=6.8, colors=C_BLUE)
    ax1.tick_params(axis="x", labelbottom=False)
    ax1.grid(True, alpha=0.25)
    ax1b = ax1.twinx()
    ax1b.plot(xs, fl_y, "--s", color=C_AMBER, lw=1.4, ms=3.5, label="Fuel (kg/t)")
    ax1b.set_ylabel("Fuel kg/t", fontsize=7.5, color=C_AMBER, fontweight="bold")
    ax1b.tick_params(axis="y", labelsize=6.8, colors=C_AMBER)
    n_log = len(entries)
    sub_hdr = (
        f"Shift Trend ({n_log} logged + LIVE)"
        if n_log > 0
        else "Shift Trend (LIVE only — tap LOG SHIFT to build history)"
    )
    ax1.set_title(sub_hdr, fontsize=8.4, fontweight="bold", color=C_NAVY)

    # Panel 2: Slag B2 & Deadman DCI
    ax2.axhspan(p["b2_min"], p["b2_max"], color="#DCFCE7", alpha=0.55)
    ax2.plot(xs, b2_y, "-o", color=C_GREEN, lw=1.6, ms=4, label="Slag B2")
    ax2.set_ylabel("Slag B2", fontsize=7.5, color=C_GREEN, fontweight="bold")
    ax2.tick_params(axis="y", labelsize=6.8, colors=C_GREEN)
    ax2.tick_params(axis="x", labelbottom=False)
    ax2.grid(True, alpha=0.25)
    ax2b = ax2.twinx()
    ax2b.plot(xs, dc_y, "--^", color=C_PURPLE, lw=1.4, ms=3.8, label="DCI (C)")
    ax2b.set_ylabel("DCI (C)", fontsize=7.5, color=C_PURPLE, fontweight="bold")
    ax2b.tick_params(axis="y", labelsize=6.8, colors=C_PURPLE)

    # Panel 3: RAFT & Health Score
    ax3.axhspan(p["raft_min_c"], p["raft_max_c"], color="#EFF6FF", alpha=0.6)
    ax3.plot(xs, rf_y, "-o", color=C_RED, lw=1.6, ms=4, label="RAFT (C)")
    ax3.set_ylabel("RAFT (C)", fontsize=7.5, color=C_RED, fontweight="bold")
    ax3.tick_params(axis="y", labelsize=6.8, colors=C_RED)
    ax3.grid(True, alpha=0.25)
    ax3b = ax3.twinx()
    ax3b.plot(xs, hs_y, "-d", color=C_NAVY, lw=1.4, ms=3.5, label="Health /100")
    ax3b.set_ylim(0, 105)
    ax3b.set_ylabel("Score", fontsize=7.5, color=C_NAVY, fontweight="bold")
    ax3b.tick_params(axis="y", labelsize=6.8, colors=C_NAVY)

    step = max(1, len(xs) // 5)
    tick_idx = list(range(0, len(xs), step))
    if (len(xs) - 1) not in tick_idx:
        tick_idx.append(len(xs) - 1)
    ax3.set_xticks(tick_idx)
    ax3.set_xticklabels([labels[i] for i in tick_idx], fontsize=6.5, rotation=22, ha="right")


def draw_any_chart(fig, chart_idx, cfg, burden_res, bf52_res, blt_data=None, base_blt=None, base_name=""):
    """
    Unified 15-chart dispatcher:
      - 0..9 : BLT Physics Charts (incl. Flat-Surface Carbon & Iron Heaps)
      - 10   : Rist Operating Diagram
      - 11   : ABP Radial Thermal Profile vs. BLT Gas Velocity
      - 12   : Slag Fluidity Window & Flux Advisor Bars
      - 13   : Fuel Rate, Carbon Input & Sulphur Share Breakdown
      - 14   : Multi-Shift Snapshot Trend Log
    """
    if 0 <= chart_idx < BLT_CHART_COUNT:
        draw_blt_chart(fig, blt_data, chart_idx, base_data=base_blt, base_name=base_name)
        return

    title = CHART_NAMES[chart_idx] if 0 <= chart_idx < len(CHART_NAMES) else f"Chart {chart_idx + 1}"
    fig.clear()
    try:
        if chart_idx == 10:
            _draw_rist_diagram(fig, bf52_res, burden_res)
        elif chart_idx == 11:
            _draw_abp_thermal(fig, bf52_res, blt_data=blt_data)
        elif chart_idx == 12:
            _draw_slag_window(fig, cfg, burden_res)
        elif chart_idx == 13:
            _draw_fuel_carbon_split(fig, burden_res, bf52_res)
        elif chart_idx == 14:
            _draw_shift_trend(fig, cfg, burden_res, bf52_res)
        else:
            _draw_chart_placeholder(fig, title, "Unsupported chart index.")
            return
    except Exception as exc:
        _draw_chart_placeholder(fig, title, f"Chart render note:\n{exc}")
        return

    if chart_idx in (10, 11):
        try:
            fig.tight_layout(pad=0.8)
        except Exception:
            pass
    else:
        try:
            if chart_idx == 14:
                fig.subplots_adjust(left=0.14, right=0.86, top=0.91, bottom=0.16)
            else:
                fig.subplots_adjust(left=0.14, right=0.96, top=0.90, bottom=0.19 if chart_idx == 13 else 0.14)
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
# PART 8: UNIFIED REPORTS, 1-PAGE BURDEN PDF, 18-PAGE MASTER SHIFT PDF & PNGs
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


def safe_file_tag(raw, fallback="BF"):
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
        f"=== BF MASTER SUITE v{APP_VERSION} ===",
        f"Date   : {now_str}",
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
    plant = _xml_esc(cfg["meta"].get("plant_name", "BLAST FURNACE"))
    pc = r["pci"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}
    elems = []

    banner = Table([
        [Paragraph(f"{plant} - BURDEN SHEET", s_t)],
        [Paragraph(
            f"Date: {now_str} | Metallic: {safe_float(cfg['meta']['total_metallic_kg']):,.0f} kg | "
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
        ("Throat / Belly Layer", f"{r['thr_tot_mm']:.0f} / {r['bel_tot_mm']:.1f} mm"),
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
    plant = ascii_clean(cfg["meta"].get("plant_name", "BLAST FURNACE"))
    t = r["tot"]
    hm_t = r["hm_ton"] if r["hm_ton"] > 0.0 else 1.0
    pc = r["pci"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}

    lines = [
        f"{plant} - BURDEN SHEET",
        f"Date: {now_str} | Metallic: {safe_float(cfg['meta']['total_metallic_kg']):,.0f} kg | Rate: {safe_float(cfg['meta']['charge_rate_hr']):.2f} ch/hr",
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
    plant = ascii_clean(cfg["meta"].get("plant_name", "BLAST FURNACE"))
    v = bf52_res.get("vals", {})
    pc = r["pci"]

    ax.add_patch(Rectangle((0.02, 0.895), 0.96, 0.088, facecolor=C_NAVY, edgecolor="none"))
    ax.text(0.04, 0.952, f"{plant[:46]}", fontsize=12.5, fontweight="bold", color="white", va="center")
    ax.text(
        0.04, 0.916,
        f"MASTER SHIFT HANDOVER REPORT (v{APP_VERSION})  |  {now_str}",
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
        "Generated offline by Blast Furnace Unified Master Suite (Android APK)",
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
        "PAGE 2: RAW MATERIALS, BLEND CHEMISTRY & ALL 52 FORMULAS",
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
    Export the complete 18-page Master Shift Handover PDF:
      - Page 1     : Executive Cover, 6 KPIs, 14-Rule Health Audit & Shift Recommendations
      - Page 2     : Raw Material Distribution, Weighted Blends & All 52 Process Formulas
      - Page 3     : BLT Summary, Drift/ASC, Radial Zones, A/B Delta & Ring Tables
      - Pages 4-18 : All 15 Charts (BLT 1-10 + Rist, ABP, Slag, Fuel/Carbon, Shift Trend)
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
    """Export all 15 charts as crisp standalone PNGs into the exports directory."""
    target_dir = out_dir or os.path.join(get_export_dir(), "Charts_15")
    os.makedirs(target_dir, exist_ok=True)
    file_tags = [
        "01_blt_trajectories", "02_drop_sl_drift", "03_hopper_ring_mass",
        "04_burden_heap", "05_mix_segregation", "06_radial_oc",
        "07_ergun_gas_flow", "08_polar_oc_map", "09_carbon_heap_flat",
        "10_iron_heap_flat", "11_rist_diagram", "12_abp_thermal_profile",
        "13_slag_window_flux", "14_fuel_carbon_split", "15_shift_trend_log",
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
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M")
    path = os.path.join(target_dir, f"BF_Master_{ts}_Report.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(report_text)
    return path
# ==============================================================================
# PART 9: UNIT CONVERTER LAB, SI PREFIX SCALE (q..Q) & SI <-> CGS ENGINE
# ==============================================================================
_C0_SI = 2.99792458e8               # Speed of light in m/s (exact 2019 SI)
_C_CM = _C0_SI * 100.0              # Speed of light in cm/s
_C2_E5 = (_C0_SI ** 2) * 1e-5       # 8.987551787368176e11 (statOhm -> Ohm, F -> statF)

# All 24 official BIPM SI prefixes (incl. 2022 r/q/R/Q) + base unit (10^0)
SI_PREFIX_LIST = [
    ("quecto", "q",  -30),
    ("ronto",  "r",  -27),
    ("yocto",  "y",  -24),
    ("zepto",  "z",  -21),
    ("atto",   "a",  -18),
    ("femto",  "f",  -15),
    ("pico",   "p",  -12),
    ("nano",   "n",   -9),
    ("micro",  "µ",   -6),
    ("milli",  "m",   -3),
    ("centi",  "c",   -2),
    ("deci",   "d",   -1),
    ("(base)", "",     0),
    ("deca",   "da",   1),
    ("hecto",  "h",    2),
    ("kilo",   "k",    3),
    ("mega",   "M",    6),
    ("giga",   "G",    9),
    ("tera",   "T",   12),
    ("peta",   "P",   15),
    ("exa",    "E",   18),
    ("zetta",  "Z",   21),
    ("yotta",  "Y",   24),
    ("ronna",  "R",   27),
    ("quetta", "Q",   30),
]

SI_PREFIX_BY_SYM = {sym: (name, exp) for name, sym, exp in SI_PREFIX_LIST}
SI_BASE_CHOICES = ["m", "g", "s", "W", "Pa", "J", "N", "Hz", "V", "A", "Ohm", "F", "L", "T", "B"]

# Dimensionally pure conversion registry (General, Physics, Thermal, EM, CGS & BF Plant)
UNIT_CATEGORIES = {
    "Length": {
        "base": "m",
        "note": "Exact SI / Int'l definitions (1 in = 25.4 mm, 1 m = 100 cm).",
        "units": [
            ("pm", 1e-12), ("Å", 1e-10), ("nm", 1e-9), ("µm", 1e-6),
            ("mm", 1e-3), ("cm", 1e-2), ("dm", 1e-1), ("m", 1.0),
            ("km", 1e3), ("Mm", 1e6), ("Gm", 1e9),
            ("in", 0.0254), ("ft", 0.3048), ("yd", 0.9144),
            ("mi", 1609.344), ("nmi", 1852.0),
        ],
    },
    "Pressure": {
        "base": "Pa",
        "note": "1 bar = 100 kPa = 1,019.72 g/cm² = 10.197 t/m²; 1 Pa = 10 Ba (CGS).",
        "units": [
            ("nPa", 1e-9), ("µPa", 1e-6), ("mPa", 1e-3), ("Ba (dyn/cm²)", 0.1),
            ("Pa", 1.0), ("hPa/mbar", 100.0), ("kPa", 1e3), ("MPa", 1e6), ("GPa", 1e9),
            ("bar", 1e5), ("atm", 101325.0), ("psi", 6894.757293168361),
            ("kgf/cm²", 98066.5), ("g/cm²", 98.0665), ("t/m²", 9806.65),
            ("mmHg/Torr", 101325.0 / 760.0), ("mmH2O", 9.80665),
            ("inH2O", 249.08890833333333), ("inHg", 3386.388640341),
        ],
    },
    "Temperature": {
        "base": "K",
        "special": "temp",
        "note": "Absolute scales. Intervals: 1 d°C = 1 dK = 1.8 d°F = 1.8 d°R.",
        "units": [("°C", None), ("°F", None), ("K", None), ("°R", None)],
    },
    "Mass": {
        "base": "kg",
        "note": "1 kg = 1,000 g (CGS); Metric ton (t) = 1,000 kg; Short ton = 2,000 lb.",
        "units": [
            ("ng", 1e-12), ("µg", 1e-9), ("mg", 1e-6), ("g", 1e-3),
            ("kg", 1.0), ("quintal", 100.0), ("t", 1000.0), ("kt", 1e6), ("Mt", 1e9),
            ("oz", 0.028349523125), ("lb", 0.45359237),
            ("ST (US)", 907.18474), ("LT (UK)", 1016.0469088),
            ("slug", 14.5939029372), ("u (amu)", 1.66053906892e-27),
        ],
    },
    "Mass Flow": {
        "base": "kg/s",
        "note": "Matches BF PCI (kg/hr), Steam (t/hr) & HM output (t/day).",
        "units": [
            ("mg/s", 1e-6), ("g/s", 1e-3), ("kg/s", 1.0),
            ("kg/min", 1.0 / 60.0), ("kg/hr", 1.0 / 3600.0),
            ("t/hr", 1000.0 / 3600.0), ("t/day", 1000.0 / 86400.0),
            ("t/yr", 1000.0 / (86400.0 * 365.0)),
            ("lb/s", 0.45359237), ("lb/min", 0.45359237 / 60.0),
            ("lb/hr", 0.45359237 / 3600.0), ("ST/day", 907.18474 / 86400.0),
        ],
    },
    "Vol. Flow": {
        "base": "m³/s",
        "note": "Use BF Live sub-tab for Nm³ <-> Actual m³ at T, P.",
        "units": [
            ("cm³/s", 1e-6), ("L/s", 1e-3), ("L/min", 1e-3 / 60.0),
            ("L/hr", 1e-3 / 3600.0), ("m³/s", 1.0), ("m³/min", 1.0 / 60.0),
            ("m³/hr", 1.0 / 3600.0), ("Th m³/hr", 1000.0 / 3600.0),
            ("CFM", (0.3048 ** 3) / 60.0), ("ft³/s", 0.3048 ** 3),
            ("GPM (US)", 0.003785411784 / 60.0),
        ],
    },
    "Energy": {
        "base": "J",
        "note": "1 J = 10^7 erg (CGS); thermochemical cal = 4.184 J; exact eV.",
        "units": [
            ("eV", 1.602176634e-19), ("keV", 1.602176634e-16),
            ("MeV", 1.602176634e-13), ("GeV", 1.602176634e-10),
            ("erg", 1e-7), ("nJ", 1e-9), ("µJ", 1e-6), ("mJ", 1e-3),
            ("J", 1.0), ("kJ", 1e3), ("MJ", 1e6), ("GJ", 1e9),
            ("cal", 4.184), ("kcal", 4184.0), ("Gcal", 4.184e9),
            ("BTU", 1055.05585262), ("MMBTU", 1.05505585262e9),
            ("Wh", 3600.0), ("kWh", 3.6e6), ("MWh", 3.6e9),
            ("ft·lbf", 1.3558179483314),
        ],
    },
    "Power": {
        "base": "W",
        "note": "1 W = 10^7 erg/s (CGS); 1 hp = 745.70 W; 1 PS = 735.50 W.",
        "units": [
            ("nW", 1e-9), ("erg/s", 1e-7), ("µW", 1e-6), ("mW", 1e-3),
            ("W", 1.0), ("kW", 1e3), ("MW", 1e6), ("GW", 1e9),
            ("hp", 745.69987158227), ("PS", 735.49875),
            ("kcal/hr", 4184.0 / 3600.0), ("BTU/hr", 1055.05585262 / 3600.0),
            ("TR", 3516.8528420667),
        ],
    },
    "Specific Energy": {
        "base": "J/kg",
        "note": "PCI coal GCV / calorific value comparisons.",
        "units": [
            ("J/kg", 1.0), ("kJ/kg", 1e3), ("MJ/kg", 1e6),
            ("cal/g", 4184.0), ("kcal/kg", 4184.0),
            ("BTU/lb", 2326.0), ("kWh/t", 3600.0), ("MWh/t", 3.6e6),
        ],
    },
    "Specific Heat": {
        "base": "J/(kg·K)",
        "note": "Matches BF Params Cp values (kcal/kg·°C) & CGS erg/(g·K).",
        "units": [
            ("erg/(g·K)", 1e-4), ("J/(kg·K)", 1.0), ("kJ/(kg·K)", 1000.0),
            ("cal/(g·°C)", 4184.0), ("kcal/(kg·°C)", 4184.0),
            ("BTU/(lb·°F)", 4186.8),
        ],
    },
    "Thermal Cond.": {
        "base": "W/(m·K)",
        "note": "BF refractory stave heat transfer; 1 W/(m·K) = 10^5 erg/(s·cm·K).",
        "units": [
            ("erg/(s·cm·K)", 1e-5), ("mW/(m·K)", 1e-3), ("W/(m·K)", 1.0),
            ("kW/(m·K)", 1e3), ("kcal/(h·m·°C)", 4184.0 / 3600.0),
            ("cal/(s·cm·°C)", 418.4), ("BTU/(h·ft·°F)", 1.7307346664),
        ],
    },
    "Heat Flux": {
        "base": "W/m²",
        "note": "BF stave cooling load: 1 kW/m² = 10^6 erg/(s·cm²).",
        "units": [
            ("erg/(s·cm²)", 1e-3), ("W/m²", 1.0), ("kW/m²", 1e3),
            ("MW/m²", 1e6), ("kcal/(h·m²)", 4184.0 / 3600.0),
            ("BTU/(h·ft²)", 3.15459074506),
        ],
    },
    "Force": {
        "base": "N",
        "note": "1 N = 10^5 dyn (CGS); standard gravity g_n = 9.80665 m/s².",
        "units": [
            ("nN", 1e-9), ("µN", 1e-6), ("dyn", 1e-5), ("mN", 1e-3),
            ("N", 1.0), ("kN", 1e3), ("MN", 1e6), ("GN", 1e9),
            ("gf", 0.00980665), ("kgf", 9.80665), ("tf", 9806.65),
            ("lbf", 4.4482216152605), ("kip", 4448.2216152605),
        ],
    },
    "Torque": {
        "base": "N·m",
        "note": "1 N·m = 10^7 dyn·cm (CGS); BLT gearbox & chute drive sizing.",
        "units": [
            ("dyn·cm", 1e-7), ("mN·m", 1e-3), ("N·cm", 0.01),
            ("N·m", 1.0), ("kN·m", 1e3),
            ("kgf·m", 9.80665), ("kgf·cm", 0.0980665),
            ("lbf·ft", 1.3558179483314), ("lbf·in", 1.3558179483314 / 12.0),
        ],
    },
    "Acceleration": {
        "base": "m/s²",
        "note": "1 Gal = 1 cm/s² = 0.01 m/s² (CGS); g_n = 9.80665 m/s².",
        "units": [
            ("mGal", 1e-5), ("Gal (cm/s²)", 1e-2), ("m/s²", 1.0),
            ("ft/s²", 0.3048), ("g_n", 9.80665),
        ],
    },
    "Momentum": {
        "base": "kg·m/s",
        "note": "1 kg·m/s = 10^5 g·cm/s (CGS).",
        "units": [
            ("g·cm/s", 1e-5), ("kg·m/s", 1.0), ("N·s", 1.0), ("lbf·s", 4.4482216152605),
        ],
    },
    "Moment of Inertia": {
        "base": "kg·m²",
        "note": "1 kg·m² = 10^7 g·cm² (BLT rotor / chute inertia).",
        "units": [
            ("g·cm²", 1e-7), ("kg·m²", 1.0), ("lb·ft²", 0.45359237 * (0.3048 ** 2)),
        ],
    },
    "Density": {
        "base": "kg/m³",
        "note": "1 t/m³ = 1 g/cm³ (CGS) = 1,000 kg/m³.",
        "units": [
            ("g/m³", 1e-3), ("kg/m³", 1.0), ("g/L", 1.0),
            ("g/cm³", 1000.0), ("t/m³", 1000.0), ("kg/L", 1000.0),
            ("lb/ft³", 16.01846337396), ("lb/in³", 27679.9047102),
            ("lb/gal(US)", 119.826427317),
        ],
    },
    "Velocity": {
        "base": "m/s",
        "note": "Includes cm/s (CGS), cm/min & m/hr for BLT burden descent speeds.",
        "units": [
            ("nm/s", 1e-9), ("µm/s", 1e-6), ("mm/s", 1e-3), ("cm/s", 1e-2),
            ("cm/min", 0.01 / 60.0), ("m/hr", 1.0 / 3600.0),
            ("m/min", 1.0 / 60.0), ("m/s", 1.0), ("km/hr", 1.0 / 3.6),
            ("km/s", 1000.0), ("ft/s", 0.3048), ("ft/min", 0.3048 / 60.0),
            ("mph", 0.44704), ("knot", 1852.0 / 3600.0), ("Mach (SL)", 340.29),
        ],
    },
    "Viscosity": {
        "base": "Pa·s",
        "note": "Dynamic viscosity: 1 Pa·s = 10 P (poise). BFG @ 160°C ~ 22 µPa·s.",
        "units": [
            ("nPa·s", 1e-9), ("µPa·s", 1e-6), ("mPa·s/cP", 1e-3),
            ("P (poise)", 0.1), ("Pa·s", 1.0),
            ("lb/(ft·s)", 1.48816394357), ("lb/(ft·hr)", 1.48816394357 / 3600.0),
        ],
    },
    "Kinematic Visc.": {
        "base": "m²/s",
        "note": "1 St (stokes) = 1 cm²/s = 10^-4 m²/s; 1 cSt = 1 mm²/s.",
        "units": [
            ("cSt (mm²/s)", 1e-6), ("St (cm²/s)", 1e-4), ("m²/s", 1.0), ("ft²/s", 0.3048 ** 2),
        ],
    },
    "Surface Tension": {
        "base": "N/m",
        "note": "1 dyn/cm = 1 erg/cm² = 1 mN/m = 10^-3 N/m.",
        "units": [
            ("dyn/cm", 1e-3), ("mN/m", 1e-3), ("N/m", 1.0), ("lbf/in", 4.4482216152605 / 0.0254),
        ],
    },
    "Area": {
        "base": "m²",
        "note": "Throat/belly cross-sections, tuyere orifice & land area.",
        "units": [
            ("nm²", 1e-18), ("µm²", 1e-12), ("mm²", 1e-6), ("cm²", 1e-4),
            ("m²", 1.0), ("are", 100.0), ("ha", 1e4), ("km²", 1e6),
            ("in²", 0.0254 ** 2), ("ft²", 0.3048 ** 2), ("yd²", 0.9144 ** 2),
            ("acre", 4046.8564224), ("mi²", 1609.344 ** 2),
        ],
    },
    "Volume": {
        "base": "m³",
        "note": "Working volume, hopper capacity & liquid tanks (1 m³ = 10^6 cm³).",
        "units": [
            ("mm³", 1e-9), ("mL/cm³", 1e-6), ("cL", 1e-5), ("L/dm³", 1e-3),
            ("m³", 1.0), ("in³", 0.0254 ** 3), ("ft³", 0.3048 ** 3),
            ("yd³", 0.9144 ** 3), ("US gal", 0.003785411784),
            ("UK gal", 0.00454609), ("bbl (oil)", 0.158987294928),
        ],
    },
    "Specific Load": {
        "base": "kg/t",
        "note": "Assays, ppm, alkali/S loads & US short-ton rates.",
        "units": [
            ("ppb", 1e-6), ("ppm (g/t)", 1e-3), ("kg/t", 1.0),
            ("wt%", 10.0), ("lb/ST", 0.5), ("lb/LT", 1.0 / 2.24),
            ("ratio", 1000.0),
        ],
    },
    "Time": {
        "base": "s",
        "note": "Full span from femtoseconds (fs) to years (365d).",
        "units": [
            ("fs", 1e-15), ("ps", 1e-12), ("ns", 1e-9), ("µs", 1e-6),
            ("ms", 1e-3), ("s", 1.0), ("min", 60.0), ("hr", 3600.0),
            ("d", 86400.0), ("wk", 604800.0), ("yr (365d)", 31536000.0),
        ],
    },
    "Frequency": {
        "base": "Hz",
        "note": "Includes RPM & rad/s for rotating BLT chutes & blowers.",
        "units": [
            ("mHz", 1e-3), ("Hz", 1.0), ("kHz", 1e3), ("MHz", 1e6),
            ("GHz", 1e9), ("THz", 1e12), ("RPM", 1.0 / 60.0),
            ("rad/s", 1.0 / (2.0 * math.pi)), ("deg/s", 1.0 / 360.0),
        ],
    },
    "Angle": {
        "base": "rad",
        "note": "Chute tilt angles, repose slopes & trigonometry.",
        "units": [
            ("arcsec", math.pi / 648000.0), ("arcmin", math.pi / 10800.0),
            ("mrad", 1e-3), ("deg", math.pi / 180.0),
            ("grad", math.pi / 200.0), ("rad", 1.0),
            ("rev", 2.0 * math.pi),
        ],
    },
    "Electric Charge": {
        "base": "C",
        "note": "CGS-ESU/Gaussian: statC (Fr); CGS-EMU: abC = 10 C.",
        "units": [
            ("statC (Fr)", 1.0 / (_C_CM / 10.0)), ("pC", 1e-12), ("nC", 1e-9),
            ("µC", 1e-6), ("mC", 1e-3), ("C", 1.0), ("abC", 10.0), ("A·h", 3600.0),
        ],
    },
    "Voltage": {
        "base": "V",
        "note": "Thermocouple mV to HV; includes CGS statV & abV.",
        "units": [
            ("pV", 1e-12), ("nV", 1e-9), ("abV", 1e-8), ("µV", 1e-6),
            ("mV", 1e-3), ("V", 1.0), ("statV", _C_CM * 1e-8),
            ("kV", 1e3), ("MV", 1e6), ("GV", 1e9),
        ],
    },
    "Current": {
        "base": "A",
        "note": "4-20 mA loops to feeders; includes CGS statA & abA (Bi).",
        "units": [
            ("pA", 1e-12), ("statA", 1.0 / (_C_CM / 10.0)), ("nA", 1e-9),
            ("µA", 1e-6), ("mA", 1e-3), ("A", 1.0), ("abA (Bi)", 10.0),
            ("kA", 1e3), ("MA", 1e6),
        ],
    },
    "Electric Field": {
        "base": "V/m",
        "note": "1 statV/cm = 29,979.25 V/m (Gaussian/ESU).",
        "units": [
            ("abV/cm", 1e-6), ("V/m", 1.0), ("V/cm", 100.0),
            ("kV/m", 1e3), ("statV/cm", _C_CM * 1e-6),
        ],
    },
    "Resistance": {
        "base": "Ohm",
        "note": "1 abOhm = 1 nOhm (EMU); 1 statOhm ~ 8.988×10^11 Ohm (ESU).",
        "units": [
            ("nOhm", 1e-9), ("abOhm", 1e-9), ("µOhm", 1e-6), ("mOhm", 1e-3),
            ("Ohm", 1.0), ("kOhm", 1e3), ("MOhm", 1e6), ("GOhm", 1e9),
            ("statOhm", _C2_E5), ("TOhm", 1e12),
        ],
    },
    "Capacitance": {
        "base": "F",
        "note": "1 statF (cm) ~ 1.11265 pF (ESU); 1 abF = 10^9 F (EMU).",
        "units": [
            ("fF", 1e-15), ("pF", 1e-12), ("statF (cm)", 1.0 / _C2_E5),
            ("nF", 1e-9), ("µF", 1e-6), ("mF", 1e-3), ("F", 1.0),
            ("kF", 1e3), ("abF", 1e9),
        ],
    },
    "Inductance": {
        "base": "H",
        "note": "1 abH (cm) = 1 nH (EMU); 1 statH ~ 8.988×10^11 H (ESU).",
        "units": [
            ("abH (cm)", 1e-9), ("nH", 1e-9), ("µH", 1e-6),
            ("mH", 1e-3), ("H", 1.0), ("statH", _C2_E5),
        ],
    },
    "Mag. Flux D.": {
        "base": "T",
        "note": "1 Tesla (SI) = 10,000 Gauss (CGS).",
        "units": [
            ("nT", 1e-9), ("µT", 1e-6), ("mT", 1e-3),
            ("G (gauss)", 1e-4), ("T", 1.0), ("kT", 1e3),
        ],
    },
    "Magnetic Flux": {
        "base": "Wb",
        "note": "1 Wb (weber) = 10^8 Mx (maxwell).",
        "units": [
            ("nWb", 1e-9), ("Mx (maxwell)", 1e-8), ("µWb", 1e-6), ("mWb", 1e-3), ("Wb", 1.0),
        ],
    },
    "Magnetic Field H": {
        "base": "A/m",
        "note": "1 Oe (oersted) = 1000 / (4*pi) ~ 79.577 A/m.",
        "units": [
            ("A/m", 1.0), ("Oe (oersted)", 1000.0 / (4.0 * math.pi)), ("kA/m", 1e3),
        ],
    },
    "Dipole Moment": {
        "base": "C·m",
        "note": "1 D (debye) = 10^-18 statC·cm ~ 3.33564×10^-30 C·m.",
        "units": [
            ("D (debye)", 1.0 / (_C0_SI * 1e21)), ("C·m", 1.0),
        ],
    },
    "Data Storage": {
        "base": "B",
        "note": "Decimal SI (kB = 1000 B) vs Binary IEC (KiB = 1024 B).",
        "units": [
            ("bit", 0.125), ("B", 1.0),
            ("kB", 1e3), ("MB", 1e6), ("GB", 1e9), ("TB", 1e12), ("PB", 1e15),
            ("KiB", 1024.0), ("MiB", 1024.0 ** 2),
            ("GiB", 1024.0 ** 3), ("TiB", 1024.0 ** 4), ("PiB", 1024.0 ** 5),
        ],
    },
}

UNIT_CAT_ORDER = list(UNIT_CATEGORIES.keys())

# Master SI <-> CGS Table:
# (group, quantity, si_unit, cgs_unit, factor_si_to_cgs, formula_note, conv_cat_link, em_tag)
SI_CGS_TABLE = [
    # --- Mechanics ---
    ("Mechanics", "Length",            "m",       "cm",           1e2,            "1 m = 10^2 cm",                        "Length",            ""),
    ("Mechanics", "Mass",              "kg",      "g",            1e3,            "1 kg = 10^3 g",                        "Mass",              ""),
    ("Mechanics", "Area",              "m²",      "cm²",          1e4,            "1 m² = 10^4 cm²",                      "Area",              ""),
    ("Mechanics", "Volume",            "m³",      "cm³",          1e6,            "1 m³ = 10^6 cm³",                      "Volume",            ""),
    ("Mechanics", "Velocity",          "m/s",     "cm/s",         1e2,            "1 m/s = 10^2 cm/s",                    "Velocity",          ""),
    ("Mechanics", "Acceleration",      "m/s²",    "Gal (cm/s²)",  1e2,            "1 m/s² = 10^2 Gal",                    "Acceleration",      ""),
    ("Mechanics", "Momentum",          "kg·m/s",  "g·cm/s",       1e5,            "1 kg·m/s = 10^5 g·cm/s",               "Momentum",          ""),
    ("Mechanics", "Force",             "N",       "dyn",          1e5,            "1 N = 10^5 dyn",                       "Force",             ""),
    ("Mechanics", "Energy / Work",     "J",       "erg",          1e7,            "1 J = 10^7 erg",                       "Energy",            ""),
    ("Mechanics", "Power",             "W",       "erg/s",        1e7,            "1 W = 10^7 erg/s",                     "Power",             ""),
    ("Mechanics", "Pressure / Stress", "Pa",      "Ba (dyn/cm²)", 10.0,           "1 Pa = 10 barye (dyn/cm²)",           "Pressure",          ""),
    ("Mechanics", "Density",           "kg/m³",   "g/cm³",        1e-3,           "1 kg/m³ = 10^-3 g/cm³",                "Density",           ""),
    ("Mechanics", "Torque",            "N·m",     "dyn·cm",       1e7,            "1 N·m = 10^7 dyn·cm",                  "Torque",            ""),
    ("Mechanics", "Moment of Inertia", "kg·m²",   "g·cm²",        1e7,            "1 kg·m² = 10^7 g·cm²",                 "Moment of Inertia", ""),
    # --- Fluids & Thermal ---
    ("Fluids & Thermal", "Dynamic Viscosity",   "Pa·s",     "P (poise)",     10.0, "1 Pa·s = 10 P (1 mPa·s = 1 cP)",      "Viscosity",       ""),
    ("Fluids & Thermal", "Kinematic Viscosity", "m²/s",     "St (stokes)",   1e4,  "1 m²/s = 10^4 St (1 mm²/s = 1 cSt)",   "Kinematic Visc.", ""),
    ("Fluids & Thermal", "Surface Tension",     "N/m",      "dyn/cm",        1e3,  "1 N/m = 10^3 dyn/cm (= 10^3 mN/m)",     "Surface Tension", ""),
    ("Fluids & Thermal", "Mass Flow Rate",      "kg/s",     "g/s",           1e3,  "1 kg/s = 10^3 g/s",                    "Mass Flow",       ""),
    ("Fluids & Thermal", "Vol. Flow Rate",      "m³/s",     "cm³/s",         1e6,  "1 m³/s = 10^6 cm³/s",                  "Vol. Flow",       ""),
    ("Fluids & Thermal", "Specific Heat",       "J/(kg·K)", "erg/(g·K)",     1e4,  "1 J/(kg·K) = 10^4 erg/(g·K)",          "Specific Heat",   ""),
    ("Fluids & Thermal", "Thermal Cond.",       "W/(m·K)",  "erg/(s·cm·K)",  1e5,  "1 W/(m·K) = 10^5 erg/(s·cm·K)",        "Thermal Cond.",   ""),
    ("Fluids & Thermal", "Heat Flux",           "W/m²",     "erg/(s·cm²)",   1e3,  "1 W/m² = 10^3 erg/(s·cm²)",            "Heat Flux",       ""),
    # --- Electromagnetic (Gaussian / ESU / EMU) ---
    ("EM (Gauss/EMU/ESU)", "Charge (ESU)",      "C",    "statC (Fr)",  _C_CM / 10.0,        "1 C ~ 2.99792×10^9 statC",       "Electric Charge",  "ESU"),
    ("EM (Gauss/EMU/ESU)", "Charge (EMU)",      "C",    "abC",         0.1,                 "1 C = 0.1 abC (1 abC = 10 C)",  "Electric Charge",  "EMU"),
    ("EM (Gauss/EMU/ESU)", "Current (ESU)",     "A",    "statA",       _C_CM / 10.0,        "1 A ~ 2.99792×10^9 statA",       "Current",          "ESU"),
    ("EM (Gauss/EMU/ESU)", "Current (EMU)",     "A",    "abA (Bi)",    0.1,                 "1 A = 0.1 abA (biot)",          "Current",          "EMU"),
    ("EM (Gauss/EMU/ESU)", "Voltage (ESU)",     "V",    "statV",       1e8 / _C_CM,         "1 V ~ 3.33564×10^-3 statV",      "Voltage",          "ESU"),
    ("EM (Gauss/EMU/ESU)", "Voltage (EMU)",     "V",    "abV",         1e8,                 "1 V = 10^8 abV",                 "Voltage",          "EMU"),
    ("EM (Gauss/EMU/ESU)", "E-Field (ESU)",     "V/m",  "statV/cm",    1e6 / _C_CM,         "1 statV/cm ~ 29,979.25 V/m",    "Electric Field",   "ESU"),
    ("EM (Gauss/EMU/ESU)", "Resistance (ESU)",  "Ohm",  "statOhm",     1.0 / _C2_E5,        "1 statOhm ~ 8.98755×10^11 Ohm",      "Resistance",       "ESU"),
    ("EM (Gauss/EMU/ESU)", "Resistance (EMU)",  "Ohm",  "abOhm",       1e9,                 "1 Ohm = 10^9 abOhm (1 abOhm = 1 nOhm)",  "Resistance",       "EMU"),
    ("EM (Gauss/EMU/ESU)", "Capacitance (ESU)", "F",    "statF (cm)",  _C2_E5,              "1 F ~ 8.98755×10^11 statF",      "Capacitance",      "ESU"),
    ("EM (Gauss/EMU/ESU)", "Capacitance (EMU)", "F",    "abF",         1e-9,                "1 F = 10^-9 abF",                "Capacitance",      "EMU"),
    ("EM (Gauss/EMU/ESU)", "Inductance (ESU)",  "H",    "statH",       1.0 / _C2_E5,        "1 statH ~ 8.98755×10^11 H",      "Inductance",       "ESU"),
    ("EM (Gauss/EMU/ESU)", "Inductance (EMU)",  "H",    "abH (cm)",    1e9,                 "1 H = 10^9 abH (1 abH = 1 nH)",  "Inductance",       "EMU"),
    ("EM (Gauss/EMU/ESU)", "Mag. Flux D. (B)",  "T",    "G (gauss)",   1e4,                 "1 T = 10^4 G (gauss)",           "Mag. Flux D.",     "Gauss"),
    ("EM (Gauss/EMU/ESU)", "Mag. Flux (Phi)",     "Wb",   "Mx (maxwell)",1e8,                 "1 Wb = 10^8 Mx (maxwell)",       "Magnetic Flux",    "Gauss"),
    ("EM (Gauss/EMU/ESU)", "Mag. Field (H)",    "A/m",  "Oe (oersted)",4.0 * math.pi * 1e-3,"1 Oe = 1000/(4*pi) ~ 79.58 A/m", "Magnetic Field H", "Gauss"),
    ("EM (Gauss/EMU/ESU)", "Electric Dipole",   "C·m",  "D (debye)",   _C0_SI * 1e21,       "1 D ~ 3.33564×10^-30 C·m",       "Dipole Moment",    "Gauss"),
]

SI_CGS_GROUPS = ["All", "Mechanics", "Fluids & Thermal", "EM (Gauss/EMU/ESU)"]
SI_CGS_BY_NAME = {row[1]: row for row in SI_CGS_TABLE}

# Dimensional formula recognition map: (a=M, b=L, c=T) -> (Name, SI, CGS)
_DIM_SIGNATURES = {
    (0, 1, 0):   ("Length",             "m",        "cm"),
    (1, 0, 0):   ("Mass",               "kg",       "g"),
    (0, 0, 1):   ("Time",               "s",        "s"),
    (0, 2, 0):   ("Area",               "m²",       "cm²"),
    (0, 3, 0):   ("Volume",             "m³",       "cm³"),
    (0, 1, -1):  ("Velocity",           "m/s",      "cm/s"),
    (0, 1, -2):  ("Acceleration",       "m/s²",     "Gal (cm/s²)"),
    (1, 1, -1):  ("Momentum / Impulse", "kg·m/s",   "g·cm/s"),
    (1, 1, -2):  ("Force",              "N",        "dyn"),
    (1, 2, -2):  ("Energy / Torque",    "J / N·m",  "erg / dyn·cm"),
    (1, 2, -3):  ("Power",              "W",        "erg/s"),
    (1, -1, -2): ("Pressure / Stress",  "Pa",       "Ba (dyn/cm²)"),
    (1, -3, 0):  ("Density",            "kg/m³",    "g/cm³"),
    (1, 2, 0):   ("Moment of Inertia",  "kg·m²",    "g·cm²"),
    (1, 2, -1):  ("Angular Momentum",   "kg·m²/s",  "g·cm²/s"),
    (1, -1, -1): ("Dynamic Viscosity",  "Pa·s",     "P (poise)"),
    (0, 2, -1):  ("Kinematic Viscosity","m²/s",     "St (stokes)"),
    (1, 0, -2):  ("Surface Tension",    "N/m",      "dyn/cm"),
    (1, 0, -1):  ("Mass Flow Rate",     "kg/s",     "g/s"),
    (0, 3, -1):  ("Vol. Flow Rate",     "m³/s",     "cm³/s"),
    (1, 0, -3):  ("Heat Flux",          "W/m²",     "erg/(s·cm²)"),
    (0, 0, -1):  ("Frequency",          "Hz",       "s^-1"),
}

# Fundamental Physics Constants (CODATA 2022 / exact 2019 SI definitions)
PHYSICS_CONSTANTS = [
    ("c",   "Speed of light",       "2.99792458 × 10^8 m/s",       "exact"),
    ("h",   "Planck constant",      "6.62607015 × 10^-34 J·Hz^-1", "exact"),
    ("k_B", "Boltzmann constant",   "1.380649 × 10^-23 J/K",       "exact"),
    ("N_A", "Avogadro constant",    "6.02214076 × 10^23 mol^-1",   "exact"),
    ("e",   "Elementary charge",    "1.602176634 × 10^-19 C",      "exact"),
    ("R",   "Molar gas constant",   "8.314462618 J/(mol·K)",       "exact"),
    ("F",   "Faraday constant",     "96,485.33212 C/mol",          "exact"),
    ("sigma", "Stefan-Boltzmann",     "5.670374419 × 10^-8 W/(m²·K^4)","exact"),
    ("g_n", "Standard gravity",     "9.80665 m/s²",                "exact"),
    ("V_m", "Ideal gas vol (STP)",  "22.41397 L/mol (0°C, 1 atm)", "exact"),
    ("eps_0", "Vacuum permittivity",  "8.8541878188 × 10^-12 F/m",   "CODATA22"),
    ("µ_0",   "Vacuum permeability",  "1.2566370613 × 10^-6 N/A²",   "CODATA22"),
    ("G",   "Gravitational const.", "6.67430 × 10^-11 m³/(kg·s²)", "CODATA22"),
    ("m_e", "Electron mass",        "9.1093837139 × 10^-31 kg",    "CODATA22"),
    ("m_p", "Proton mass",          "1.6726219260 × 10^-27 kg",    "CODATA22"),
]

_SCALE_ANCHORS = {
    "m": [
        (-27, "Sub-quark scale"),
        (-15, "~ proton diameter"),
        (-10, "~ atom width (1 Å)"),
        (-9,  "~ DNA helix width (2 nm)"),
        (-6,  "~ bacteria / fine dust"),
        (-4,  "~ human hair (~70 µm)"),
        (-3,  "~ fine sand / ore fines"),
        (-2,  "~ BF sinter/pellet (12-20 mm)"),
        (0,   "~ BLT chute length (2 m)"),
        (1,   "~ BF working height (17.5 m)"),
        (3,   "~ 1 km plant stretch"),
        (6,   "~ Earth radius (6.4 Mm)"),
        (8,   "~ Earth-Moon (0.38 Gm)"),
        (11,  "~ Earth-Sun (150 Gm)"),
        (16,  "~ 1 light-year (9.5 Pm)"),
    ],
    "kg": [
        (-30, "~ electron mass"),
        (-27, "~ proton mass"),
        (-15, "~ bacterial cell"),
        (-9,  "~ grain of pollen"),
        (-6,  "~ fine dust speck"),
        (-3,  "~ paperclip (~1 g)"),
        (0,   "~ 1 L water (1 kg)"),
        (1,   "~ 15 kg ore sample bag"),
        (4,   "~ 1 BF metallic batch (26 t)"),
        (6,   "~ daily HM output (~1,500 t)"),
        (24,  "~ Earth mass (~6 Rg)"),
    ],
    "s": [
        (-15, "~ molecular vibration"),
        (-9,  "~ 1 GHz CPU clock (1 ns)"),
        (-6,  "~ flash strobe pulse"),
        (-3,  "~ 1 ms PLC tick"),
        (0,   "~ 1 heartbeat / BLT step"),
        (1,   "~ 1 chute rev (~7.5 s @ 8 RPM)"),
        (4,   "~ BF residence time (~6-8 hr)"),
        (7,   "~ 1 year (3.15 × 10^7 s)"),
    ],
    "Pa": [
        (-3,  "~ deep lab vacuum"),
        (2,   "~ gentle breeze (1 mbar)"),
        (5,   "~ 1 atm / 1 bar (100 kPa)"),
        (5.5, "~ BF HBP (~2.6 bar g)"),
        (8,   "~ deep ocean / hydraulic"),
        (11,  "~ steel Young's modulus (~200 GPa)"),
    ],
    "W": [
        (-9,  "~ radio antenna signal"),
        (-3,  "~ LED / laser pointer"),
        (2,   "~ desktop PC / lamp"),
        (6,   "~ BF blower motor (MW scale)"),
        (9,   "~ large power station (GW)"),
    ],
    "J": [
        (-19, "~ 1 electron-volt (eV)"),
        (-3,  "~ keystroke / tiny spark"),
        (3,   "~ 1 kcal heat (~4.2 kJ)"),
        (6,   "~ 1 kWh (3.6 MJ)"),
        (9,   "~ 1 GJ (~32 kg coal GCV)"),
    ],
}


def _split_sci_exp(val):
    """Return normalized (mantissa, exp10) tuple using exact decimal rounding."""
    if val == 0.0:
        return 0.0, 0
    if not math.isfinite(val):
        return float("nan"), 0
    m_s, e_s = f"{val:.12e}".split("e")
    return float(m_s), int(e_s)


def format_sci_eng_from_parts(mant, exp, sig=5):
    """Overflow-safe formatting returning (std_str, sci_str, eng_str, eng_exp)."""
    if not math.isfinite(mant):
        return "--", "--", "--", 0
    if mant == 0.0:
        return "0", "0", "0 × 10^0", 0

    sci_str = f"{mant:.{max(2, sig - 1)}g} × 10^{exp}"
    eng_exp = (exp // 3) * 3
    eng_mant = mant * (10.0 ** (exp - eng_exp))
    eng_str = f"{eng_mant:.{max(2, sig - 1)}g} × 10^{eng_exp}"

    if -5 <= exp <= 8:
        val = mant * (10.0 ** exp)
        if abs(val) >= 1000.0:
            dec = max(0, 5 - max(0, exp - 2))
            std_str = f"{val:,.{dec}f}"
            if "." in std_str:
                std_str = std_str.rstrip("0").rstrip(".")
        else:
            std_str = f"{val:.{sig}g}"
    else:
        std_str = sci_str

    return std_str, sci_str, eng_str, eng_exp


def format_unit_value(val, sig=6):
    """Return (std_str, sci_str, eng_str, exp10) for any finite Python float."""
    if val is None or not math.isfinite(val):
        return "--", "--", "--", 0
    if val == 0.0:
        return "0", "0", "0 × 10^0", 0
    mant, exp = _split_sci_exp(val)
    std_s, sci_s, eng_s, _ = format_sci_eng_from_parts(mant, exp, sig=sig)
    return std_s, sci_s, eng_s, exp


def get_scale_anchor(base_unit, exp10):
    """Find nearest human-scale intuition anchor for a base unit & order of magnitude."""
    eff_unit, eff_exp = base_unit, exp10
    if base_unit == "g":
        eff_unit, eff_exp = "kg", exp10 - 3
    anchors = _SCALE_ANCHORS.get(eff_unit)
    if not anchors:
        return f"Order of magnitude: 10^{exp10} {base_unit}"
    best_e, best_txt = min(anchors, key=lambda pair: abs(pair[0] - eff_exp))
    if abs(best_e - eff_exp) <= 2.5:
        return f"Scale clue: {best_txt}"
    return f"Order of magnitude: 10^{exp10} {base_unit}"


def _convert_temp(val, from_u, to_u):
    if from_u == "°C":
        k = val + 273.15
    elif from_u == "°F":
        k = (val - 32.0) * (5.0 / 9.0) + 273.15
    elif from_u == "°R":
        k = val * (5.0 / 9.0)
    else:
        k = val
    if to_u == "°C":
        res = k - 273.15
    elif to_u == "°F":
        res = (k - 273.15) * (9.0 / 5.0) + 32.0
    elif to_u == "°R":
        res = k * (9.0 / 5.0)
    else:
        res = k
    return res, k


def convert_unit(value, category, from_unit, to_unit):
    """Convert `value` inside `UNIT_CATEGORIES[category]` from `from_unit` to `to_unit`."""
    spec = UNIT_CATEGORIES[category]
    units = spec["units"]
    u_map = dict(units)
    if from_unit not in u_map or to_unit not in u_map:
        raise ValueError(f"Unknown unit in {category}.")

    val = float(value)
    if not math.isfinite(val):
        raise ValueError("Input number is not finite.")

    warning = ""
    if spec.get("special") == "temp":
        res, k_val = _convert_temp(val, from_unit, to_unit)
        if k_val < -1e-6:
            warning = "Below absolute zero (0 K = -273.15 °C)"
        all_rows = [(u, _convert_temp(val, from_unit, u)[0]) for u, _ in units]
        if from_unit == to_unit:
            factor_str = f"1 {from_unit} = 1 {to_unit}"
        elif (from_unit, to_unit) == ("°C", "°F"):
            factor_str = "°F = (°C × 9/5) + 32"
        elif (from_unit, to_unit) == ("°F", "°C"):
            factor_str = "°C = (°F − 32) × 5/9"
        elif (from_unit, to_unit) == ("°C", "K"):
            factor_str = "K = °C + 273.15"
        elif (from_unit, to_unit) == ("K", "°C"):
            factor_str = "°C = K − 273.15"
        else:
            factor_str = f"via K ({k_val:.2f} K)"
        return {
            "val": res, "base_val": k_val, "base_unit": "K",
            "factor_str": factor_str, "warning": warning, "all_rows": all_rows,
        }

    f_from, f_to = u_map[from_unit], u_map[to_unit]
    base_val = val * f_from
    res = base_val / f_to
    ratio = f_from / f_to
    r_std, _, _, r_exp = format_unit_value(ratio, sig=5)
    jump_s = f" ({r_exp:+d} dec)" if abs(r_exp) >= 1 else ""
    factor_str = f"1 {from_unit} = {r_std} {to_unit}{jump_s}"
    all_rows = [(u, base_val / fac) for u, fac in units]
    return {
        "val": res, "base_val": base_val, "base_unit": spec["base"],
        "factor_str": factor_str, "warning": warning, "all_rows": all_rows,
    }


def convert_si_prefix(val, from_idx, to_idx, base_sym="m"):
    """Overflow-safe SI prefix jump across quecto (10^-30) .. quetta (10^+30)."""
    from_idx = int(max(0, min(len(SI_PREFIX_LIST) - 1, from_idx)))
    to_idx = int(max(0, min(len(SI_PREFIX_LIST) - 1, to_idx)))
    fn, fs, fe = SI_PREFIX_LIST[from_idx]
    tn, ts, te = SI_PREFIX_LIST[to_idx]
    delta_exp = fe - te

    fval = float(val)
    if fval == 0.0:
        return {
            "from_lbl": f"{fs}{base_sym}", "to_lbl": f"{ts}{base_sym}",
            "from_name": fn, "to_name": tn, "from_exp": fe, "to_exp": te,
            "delta_exp": delta_exp, "std": "0", "sci": "0", "eng": "0 × 10^0",
            "base_exp": 0, "anchor": f"0 {base_sym}",
        }

    m0, e0 = _split_sci_exp(fval)
    std_s, sci_s, eng_s, _ = format_sci_eng_from_parts(m0, e0 + delta_exp, sig=6)
    base_exp = e0 + fe
    return {
        "from_lbl": f"{fs}{base_sym}", "to_lbl": f"{ts}{base_sym}",
        "from_name": fn, "to_name": tn, "from_exp": fe, "to_exp": te,
        "delta_exp": delta_exp, "std": std_s, "sci": sci_s, "eng": eng_s,
        "base_exp": base_exp, "anchor": get_scale_anchor(base_sym, base_exp),
    }


def convert_si_cgs(val, qty_name, direction="SI->CGS"):
    """Convert any quantity in SI_CGS_TABLE in either direction."""
    grp, name, si_u, cgs_u, fac_si_to_cgs, note, cat_link, em_tag = SI_CGS_BY_NAME[qty_name]
    fval = float(val)
    if direction == "SI->CGS":
        out = fval * fac_si_to_cgs
        from_u, to_u, eff_fac = si_u, cgs_u, fac_si_to_cgs
    else:
        out = fval / fac_si_to_cgs
        from_u, to_u, eff_fac = cgs_u, si_u, 1.0 / fac_si_to_cgs

    std_s, sci_s, eng_s, _ = format_unit_value(out, sig=6)
    f_std, f_sci, _, f_exp = format_unit_value(eff_fac, sig=5)
    return {
        "group": grp, "qty": name, "from_u": from_u, "to_u": to_u,
        "val_out": out, "std": std_s, "sci": sci_s, "eng": eng_s,
        "factor_std": f_std, "factor_sci": f_sci, "factor_exp": f_exp,
        "note": note, "cat_link": cat_link, "em_tag": em_tag,
    }


def _fmt_dim_expr(symbols_exps):
    parts = [sym if e == 1 else f"{sym}^{e}" for sym, e in symbols_exps if e != 0]
    return " · ".join(parts) if parts else "1 (dimensionless)"


def convert_si_cgs_dimensions(val, m_exp, l_exp, t_exp, direction="SI->CGS"):
    """Dimensional Analysis converter [M^a L^b T^c]: SI -> CGS multiplies by 10^(3a + 2b)."""
    a, b, c = int(m_exp), int(l_exp), int(t_exp)
    exp_shift = (3 * a + 2 * b) if direction == "SI->CGS" else -(3 * a + 2 * b)
    si_expr = _fmt_dim_expr([("kg", a), ("m", b), ("s", c)])
    cgs_expr = _fmt_dim_expr([("g", a), ("cm", b), ("s", c)])
    dim_str = _fmt_dim_expr([("M", a), ("L", b), ("T", c)])
    sig_match = _DIM_SIGNATURES.get((a, b, c))
    match_txt = f"{sig_match[0]}  ({sig_match[1]} <-> {sig_match[2]})" if sig_match else "Custom derived unit"

    fval = float(val)
    if fval == 0.0:
        std_s, sci_s, eng_s = "0", "0", "0 × 10^0"
    else:
        m0, e0 = _split_sci_exp(fval)
        std_s, sci_s, eng_s, _ = format_sci_eng_from_parts(m0, e0 + exp_shift, sig=6)

    return {
        "dim_str": dim_str, "match": match_txt,
        "from_u": si_expr if direction == "SI->CGS" else cgs_expr,
        "to_u": cgs_expr if direction == "SI->CGS" else si_expr,
        "exp_shift": exp_shift, "std": std_s, "sci": sci_s, "eng": eng_s,
    }


def convert_nm3_actual(vol, temp_c, p_gauge_bar, mode="Nm3 -> Am3"):
    """Convert Normal gas volume (0°C, 101.325 kPa abs) <-> Actual volume at (T, P_g)."""
    t_k = safe_float(temp_c, 0.0) + 273.15
    p_abs_kpa = 101.325 + safe_float(p_gauge_bar, 0.0) * 100.0
    if t_k <= 0.0:
        raise ValueError("Temperature must be > -273.15 °C (0 K).")
    if p_abs_kpa <= 0.0:
        raise ValueError("Absolute pressure must be > 0 kPa (P_g > -1.01325 bar).")
    factor = (t_k / 273.15) * (101.325 / p_abs_kpa)
    if mode == "Nm3 -> Am3":
        return float(vol) * factor, factor
    return float(vol) / factor, (1.0 / factor)


_UNIT_EXACT_ALIASES = {
    "degc": "°C", "degf": "°F", "degr": "°R",
    "ohm": "Ohm", "ohms": "Ohm", "ω": "Ohm", "statohm": "statOhm", "abohm": "abOhm",
    "barye": "Ba (dyn/cm²)", "ba": "Ba (dyn/cm²)",
    "dyn/cm2": "Ba (dyn/cm²)", "dyn/cm²": "Ba (dyn/cm²)", "dyne/cm2": "Ba (dyn/cm²)",
    "dyne": "dyn", "dynes": "dyn", "ergs": "erg",
    "gal": "Gal (cm/s²)", "poise": "P (poise)", "stokes": "St (cm²/s)", "st": "St (cm²/s)",
    "cst": "cSt (mm²/s)", "gauss": "G (gauss)", "maxwell": "Mx (maxwell)",
    "oersted": "Oe (oersted)", "franklin": "statC (Fr)", "fr": "statC (Fr)",
    "statc": "statC (Fr)", "biot": "abA (Bi)", "bi": "abA (Bi)", "aba": "abA (Bi)",
    "statf": "statF (cm)", "abh": "abH (cm)", "debye": "D (debye)",
    "n.m": "N·m", "n*m": "N·m", "pa.s": "Pa·s", "pa*s": "Pa·s",
    "dyn.cm": "dyn·cm", "dyn*cm": "dyn·cm", "kg.m/s": "kg·m/s", "kg*m/s": "kg·m/s",
    "g.cm/s": "g·cm/s", "g*cm/s": "g·cm/s", "kg.m2": "kg·m²", "g.cm2": "g·cm²",
    "c.m": "C·m", "c*m": "C·m", "m/s2": "m/s²", "cm/s2": "Gal (cm/s²)",
    "w/m2": "W/m²", "erg/(s.cm2)": "erg/(s·cm²)", "erg/(s*cm2)": "erg/(s·cm²)",
    "erg/(s.cm.k)": "erg/(s·cm·K)", "erg/(g.k)": "erg/(g·K)", "um": "µm",
}

_TEMP_SHORTHAND = {"C": "°C", "c": "°C", "F": "°F", "f": "°F", "R": "°R"}


def _normalize_alias(tok):
    s = tok.strip()
    if s.lower() in _UNIT_EXACT_ALIASES:
        return _UNIT_EXACT_ALIASES[s.lower()]
    s = s.replace("degC", "°C").replace("degF", "°F").replace("degR", "°R")
    s = s.replace("Ω", "Ohm").replace("ohm", "Ohm").replace("OHM", "Ohm")
    s = s.replace("m2", "m²").replace("m3", "m³").replace("cm2", "cm²").replace("cm3", "cm³")
    s = s.replace("mm2", "mm²").replace("mm3", "mm³").replace("ft2", "ft²").replace("ft3", "ft³")
    s = s.replace("in2", "in²").replace("in3", "in³").replace("s2", "s²")
    if s.startswith("u") and len(s) >= 2 and s not in ("u", "umol"):
        s = "µ" + s[1:]
    return s


def _resolve_unit_in_categories(raw_tok):
    """Resolve unit token to [(category, canonical_label), ...] avoiding C/F/d collisions."""
    raw = raw_tok.strip()
    tok = _normalize_alias(raw)
    tok_l = tok.lower()
    exact_hits = []
    ci_hits = []

    for cat, spec in UNIT_CATEGORIES.items():
        for u_lbl, _ in spec["units"]:
            clean_lbl = re.sub(r"\s*\(.*?\)", "", u_lbl).strip()
            cands = {u_lbl, clean_lbl}
            if clean_lbl in ("hPa/mbar", "mmHg/Torr", "mPa·s/cP", "mL/cm³", "L/dm³"):
                cands.update(p.strip() for p in clean_lbl.split("/"))
            if tok in cands:
                exact_hits.append((cat, u_lbl))
            elif any(tok_l == c.lower() for c in cands):
                ci_hits.append((cat, u_lbl))

    if raw in _TEMP_SHORTHAND:
        t_pair = ("Temperature", _TEMP_SHORTHAND[raw])
        if t_pair not in exact_hits:
            exact_hits.append(t_pair)

    return exact_hits if exact_hits else ci_hits


def _split_si_prefix_token(raw_tok):
    """Split a compound token like 'nm', 'GHz', 'daPa', 'µW' into (prefix_idx, base_sym)."""
    s = raw_tok.strip()
    if s.startswith("u") and len(s) >= 2:
        s = "µ" + s[1:]
    if s.startswith("da") and len(s) > 2:
        idx = next(i for i, (_, sym, _) in enumerate(SI_PREFIX_LIST) if sym == "da")
        return idx, s[2:]
    if len(s) >= 2 and s[0] in SI_PREFIX_BY_SYM and s[0] != "":
        idx = next(i for i, (_, sym, _) in enumerate(SI_PREFIX_LIST) if sym == s[0])
        return idx, s[1:]
    idx_base = next(i for i, (_, sym, _) in enumerate(SI_PREFIX_LIST) if sym == "")
    return idx_base, s


def parse_and_convert_expr(expr):
    """
    Smart natural expression converter:
      e.g. '450 nm to m', '2.6 bar -> psi', '1490 C in F', '5 N to dyn', '1 C to statC'
    """
    raw = str(expr or "").strip()
    if not raw:
        return {"ok": False, "error": "Type e.g. '450 nm to m' or '5 N to dyn'."}

    m = re.match(
        r"^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(.+?)\s*(?:->|=>|=|\bto\b)\s*(.+?)\s*$",
        raw,
        flags=re.IGNORECASE,
    )
    if not m:
        m = re.match(
            r"^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(.+?)\s+\bin\b\s+(.+?)\s*$",
            raw,
            flags=re.IGNORECASE,
        )
    if not m:
        return {"ok": False, "error": "Format: '<val> <from> to <to>' (e.g. '2.6 bar to psi')."}

    num = float(m.group(1))
    from_raw, to_raw = m.group(2).strip(), m.group(3).strip()

    f_hits = _resolve_unit_in_categories(from_raw)
    t_hits = _resolve_unit_in_categories(to_raw)
    f_cats = {c: u for c, u in f_hits}
    t_cats = {c: u for c, u in t_hits}
    common = [c for c in UNIT_CAT_ORDER if c in f_cats and c in t_cats]
    if common:
        cat = common[0]
        fu, tu = f_cats[cat], t_cats[cat]
        res = convert_unit(num, cat, fu, tu)
        std_s, sci_s, eng_s, _ = format_unit_value(res["val"], sig=6)
        return {
            "ok": True, "mode": "cat", "category": cat,
            "from_unit": fu, "to_unit": tu, "value": num,
            "result_str": f"{std_s} {tu}",
            "summary": f"{num:g} {fu} = {std_s} {tu}  (Sci: {sci_s} | Eng: {eng_s})",
            "warning": res["warning"],
        }

    fi, fb = _split_si_prefix_token(from_raw)
    ti, tb = _split_si_prefix_token(to_raw)
    if fb and fb == tb:
        si = convert_si_prefix(num, fi, ti, base_sym=fb)
        return {
            "ok": True, "mode": "si", "from_idx": fi, "to_idx": ti,
            "base_sym": fb, "value": num,
            "result_str": f"{si['std']} {si['to_lbl']}",
            "summary": (
                f"{num:g} {si['from_lbl']} = {si['std']} {si['to_lbl']}  "
                f"({si['delta_exp']:+d} dec | Eng: {si['eng']})"
            ),
            "warning": "",
        }

    return {
        "ok": False,
        "error": f"Cannot match '{from_raw}' -> '{to_raw}'. Check spelling/case (e.g. MW vs mW).",
    }


def render_si_ladder_png_bytes(from_idx, to_idx, base_sym="m", val=1.0, figsize=(5.2, 2.35), dpi=135):
    """Headless Agg renderer for the Logarithmic SI Prefix Ruler (quecto 10^-30 .. quetta 10^30)."""
    from matplotlib.patches import Rectangle

    from_idx = int(max(0, min(len(SI_PREFIX_LIST) - 1, from_idx)))
    to_idx = int(max(0, min(len(SI_PREFIX_LIST) - 1, to_idx)))
    info = convert_si_prefix(val, from_idx, to_idx, base_sym=base_sym)
    fe, te, de = info["from_exp"], info["to_exp"], info["delta_exp"]

    fig = Figure(figsize=figsize, dpi=dpi, facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_xlim(-32.8, 32.8)
    ax.set_ylim(-1.35, 1.88)
    ax.axis("off")

    bands = [
        (-32.5, -10.5, "#EDE9FE", "Atomic / Sub"),
        (-10.5,  -1.5, "#DBEAFE", "Nano / Micro"),
        ( -1.5,   4.5, "#DCFCE7", "Human"),
        (  4.5,  10.5, "#FEF3C7", "Mega / Giga"),
        ( 10.5,  32.5, "#FEE2E2", "Tera / Cosmic"),
    ]
    for x0, x1, col, lbl in bands:
        ax.add_patch(Rectangle((x0, -0.52), x1 - x0, 0.72, facecolor=col, edgecolor="#CBD5E1", lw=0.6))
        ax.text((x0 + x1) / 2.0, -0.78, lbl, ha="center", va="top", fontsize=6.4, color=C_MUTED, fontweight="bold")

    ax.plot([-31.0, 31.0], [0.0, 0.0], color=C_NAVY, lw=1.6, zorder=2)
    major_exps = [-30, -24, -18, -12, -9, -6, -3, 0, 3, 6, 9, 12, 18, 24, 30]
    for _, sym, exp in SI_PREFIX_LIST:
        is_maj = exp in major_exps
        th = 0.22 if is_maj else 0.11
        ax.plot([exp, exp], [-th, th], color=C_NAVY if exp != 0 else C_GREEN, lw=1.3 if is_maj else 0.8, zorder=3)
        if is_maj:
            s_lbl = base_sym if exp == 0 else sym
            ax.text(exp, -0.26, s_lbl, ha="center", va="top", fontsize=6.3, fontweight="bold",
                    color=C_GREEN if exp == 0 else C_NAVY)
            ax.text(exp, -1.07, f"$10^{{{exp}}}$", ha="center", va="top", fontsize=5.3, color=C_MUTED)

    ax.scatter([fe], [0.0], s=115, color=C_BLUE, edgecolor="white", linewidth=1.6, zorder=6)
    ax.scatter([te], [0.0], s=115, color=C_RED, edgecolor="white", linewidth=1.6, zorder=7)

    if fe == te:
        ax.text(fe, 0.62, f"FROM = TO: {info['from_lbl']} ($10^{{{fe}}}$)", ha="center", va="bottom",
                fontsize=7.0, fontweight="bold", color=C_NAVY,
                bbox=dict(boxstyle="round,pad=0.22", fc="#F1F5F9", ec="#94A3B8"))
    else:
        arrow_col = C_RED if te > fe else C_BLUE
        rad = (-0.24 if te > fe else 0.24) if abs(te - fe) >= 6 else (-0.45 if te > fe else 0.45)
        ax.annotate(
            "", xy=(te, 0.22), xytext=(fe, 0.22),
            arrowprops=dict(arrowstyle="-|>", color=arrow_col, lw=2.2, connectionstyle=f"arc3,rad={rad}"),
            zorder=5,
        )
        ax.text(
            0.5 * (fe + te), 1.38,
            f"Jump: {de:+d} decades  (x $10^{{{de}}}$)",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color=arrow_col,
            bbox=dict(boxstyle="round,pad=0.24", fc="white", ec=arrow_col, lw=1.0),
        )
        fx = max(-27.0, min(27.0, fe))
        tx = max(-27.0, min(27.0, te))
        if abs(tx - fx) < 9.0:
            fx_off = -5.0 if fe <= te else 5.0
            fx = max(-27.0, min(27.0, fe + fx_off))
            tx = max(-27.0, min(27.0, te - fx_off))
        ax.text(fx, 0.62, f"FROM\n{info['from_lbl']} ($10^{{{fe}}}$)", ha="center", va="bottom",
                fontsize=6.4, fontweight="bold", color=C_BLUE)
        ax.text(tx, 0.62, f"TO\n{info['to_lbl']} ($10^{{{te}}}$)", ha="center", va="bottom",
                fontsize=6.4, fontweight="bold", color=C_RED)

    ax.set_title(
        f"SI Logarithmic Prefix Ruler - Base: {base_sym}  (quecto $10^{{-30}}$ <-> quetta $10^{{30}}$)",
        fontsize=8.1, fontweight="bold", color=C_NAVY, pad=2,
    )
    fig.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.03)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    return buf.getvalue()


def render_si_cgs_chart_png_bytes(qty_name, direction="SI->CGS", figsize=(5.2, 2.55), dpi=135):
    """Headless Agg bar chart of log10(SI<->CGS factor) for the active physics group."""
    row = SI_CGS_BY_NAME.get(qty_name, SI_CGS_TABLE[7])
    grp = row[0]
    grp_rows = [r for r in SI_CGS_TABLE if r[0] == grp]
    cap = 13.0
    labels, exps_raw, exps_plot = [], [], []
    sel_idx = 0
    for idx, r in enumerate(grp_rows):
        if r[1] == row[1]:
            sel_idx = idx
        fac = r[4] if direction == "SI->CGS" else (1.0 / r[4])
        lg = math.log10(fac)
        labels.append(
            r[1].replace(" (ESU)", "[E]").replace(" (EMU)", "[M]")
                .replace(" / Work", "").replace(" / Stress", "")
        )
        exps_raw.append(lg)
        exps_plot.append(max(-cap, min(cap, lg)))

    fig = Figure(figsize=figsize, dpi=dpi, facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ys = np.arange(len(grp_rows))
    cols = [C_RED if i == sel_idx else (C_BLUE if lg >= 0 else "#0D9488") for i, lg in enumerate(exps_raw)]

    ax.barh(ys, exps_plot, height=0.68, color=cols, alpha=0.88, edgecolor="none")
    ax.axvline(0.0, color=C_NAVY, lw=1.1)

    ax.set_xlim(min(min(exps_plot), -1.0) - 2.2, max(max(exps_plot), 1.0) + 2.8)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=6.1, color=C_TEXT)
    ax.invert_yaxis()

    for y, lp, lr in zip(ys, exps_plot, exps_raw):
        tag = f"10^{lr:+.1f}" if abs(lr - round(lr)) > 0.08 else f"10^{int(round(lr)):+d}"
        off = 0.25 if lp >= 0 else -0.25
        ax.text(lp + off, y, tag, va="center", ha="left" if lp >= 0 else "right", fontsize=5.6,
                fontweight="bold" if y == sel_idx else "normal",
                color=C_RED if y == sel_idx else C_NAVY)

    arrow_lbl = "SI -> CGS" if direction == "SI->CGS" else "CGS -> SI"
    ax.set_title(f"{grp}  |  {arrow_lbl}  Factor Exponent (log10)", fontsize=7.9, fontweight="bold", color=C_NAVY, pad=4)
    ax.tick_params(axis="x", labelsize=6.5)
    ax.grid(axis="x", ls=":", alpha=0.5)
    fig.subplots_adjust(left=0.31, right=0.96, top=0.88, bottom=0.14)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    buf.seek(0)
    return buf.getvalue()
# ==============================================================================
# PART 10: ADVANCED ENGINEERING SOLVERS (SOLVERS 2 TO 6 - PURE NUMPY OFFLINE)
# ==============================================================================

# ------------------------------------------------------------------------------
# SOLVER 2: REVERSE BLT MATRIX AUTO-TUNER & MULTI-STOCKLINE DRIFT CHEAT SHEET
# ------------------------------------------------------------------------------
def compute_multi_stockline_drift_table(cfg, burden_res, sl_list=None):
    """
    Generate a control-desk Multi-Stockline Drift Table showing normal vs drifted
    outer-ring landing radii, wall-hit warnings, and exact ASC compensated chute
    angles across a range of Operating Stocklines (m).
    """
    f_cfg, coke_cfg, mix_cfg = build_blt_configs_from_unified(cfg, burden_res)
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    c_min, c_max = f_cfg["chute_min_angle"], f_cfg["chute_max_angle"]
    pz = f_cfg["pivot_to_zero_sl"]
    base_op_sl = f_cfg["operating_sl"]

    coupled_mat = build_coupled_material(
        mix_cfg["shares"], mix_cfg["materials"], f_cfg["furnace_throat_dia"]
    )
    outer_fer_ang = max(a for a, _ in mix_cfg["distribution_chart"])
    outer_coke_ang = max(a for a, _ in coke_cfg["distribution_chart"])

    if not sl_list:
        sl_vals = [1.0, 1.2, 1.5, 1.8, 2.2, 2.6]
    else:
        sl_vals = [float(x) for x in sl_list if math.isfinite(float(x)) and float(x) >= 0.0]
        if not sl_vals:
            sl_vals = [1.0, 1.2, 1.5, 1.8, 2.2, 2.6]

    if all(abs(x - base_op_sl) > 0.03 for x in sl_vals):
        sl_vals.append(round(base_op_sl, 2))
    sl_vals = sorted(set(round(x, 2) for x in sl_vals))

    sweep_ang = np.linspace(c_min, c_max, 24)
    base_h_stock = pz + base_op_sl
    tr_base_f = simulate_free_fall(outer_fer_ang, f_cfg, coupled_mat, h_stock_override=base_h_stock)
    target_r_f = tr_base_f["drop_radius"]

    rows = []
    for sl in sl_vals:
        h_s = pz + sl
        tr_f = simulate_free_fall(outer_fer_ang, f_cfg, coupled_mat, h_stock_override=h_s)
        tr_c = simulate_free_fall(outer_coke_ang, f_cfg, coke_cfg, h_stock_override=h_s)
        sw_r = [
            simulate_free_fall(a, f_cfg, coupled_mat, h_stock_override=h_s)["drop_radius"]
            for a in sweep_ang
        ]
        asc_a = find_compensated_angle(target_r_f, sweep_ang, sw_r)
        rows.append({
            "op_sl": sl,
            "pivot_sl": h_s,
            "delta_sl": sl - base_op_sl,
            "is_base": abs(sl - base_op_sl) <= 0.02,
            "fer_drop_r": tr_f["drop_radius"],
            "coke_drop_r": tr_c["drop_radius"],
            "wall_hit": bool(tr_f["wall_hit"]),
            "asc_angle": asc_a,
            "asc_trim": asc_a - outer_fer_ang,
        })

    return {
        "base_op_sl": base_op_sl,
        "r_throat": r_throat,
        "outer_fer_ang": outer_fer_ang,
        "outer_coke_ang": outer_coke_ang,
        "target_r_f": target_r_f,
        "rows": rows,
    }


def solve_blt_reverse_matrix(
    cfg, burden_res,
    target_ctr_oc=2.0, target_mid_oc=4.5, target_wal_oc=4.0,
    target_coke_rots=None, target_fer_rots=None,
    tune_mode="Both",
):
    """
    Fast Reverse BLT Matrix Auto-Tuner (< 2 s on Android):
    Pre-computes ring free-fall drop footprints ONCE, optimizes Coke and/or Ferrous
    ring rotations using fast repose + coke-push + pellet-rolling physics, then
    verifies the Top 3 distinct candidate matrices with the full multi-cycle BLT solver.
    """
    f_cfg, coke_cfg, mix_cfg = build_blt_configs_from_unified(cfg, burden_res)
    coke_angles = [a for a, _ in coke_cfg["distribution_chart"]]
    coke_rots0 = np.array([r for _, r in coke_cfg["distribution_chart"]], dtype=float)
    fer_angles = [a for a, _ in mix_cfg["distribution_chart"]]
    fer_rots0 = np.array([r for _, r in mix_cfg["distribution_chart"]], dtype=float)

    tot_c_rot = float(target_coke_rots) if (target_coke_rots and target_coke_rots > 0) else float(np.sum(coke_rots0))
    tot_f_rot = float(target_fer_rots) if (target_fer_rots and target_fer_rots > 0) else float(np.sum(fer_rots0))
    nc, nf = len(coke_angles), len(fer_angles)

    coke_mass_tot = burden_res["bridge"]["coke_batch_t"] * 1000.0
    fer_mass_tot = mix_cfg["total_mass_kg"]
    mean_oc = fer_mass_tot / max(coke_mass_tot, 1e-9)
    t_oc = np.array([
        max(0.2, float(target_ctr_oc)),
        max(0.2, float(target_mid_oc)),
        max(0.2, float(target_wal_oc)),
    ], dtype=float)

    q_step = 0.5
    c_units = max(nc, int(round(tot_c_rot / q_step)))
    f_units = max(nf, int(round(tot_f_rot / q_step)))

    def _norm_u(arr, target_sum):
        u = np.maximum(1, np.round(arr / q_step).astype(int))
        while int(np.sum(u)) > target_sum:
            cand = np.where(u > 1)[0]
            if cand.size == 0:
                break
            u[cand[int(np.argmax(u[cand]))]] -= 1
        while int(np.sum(u)) < target_sum:
            u[int(np.argmin(u))] += 1
        return u

    tune_c = tune_mode in ("Both", "Coke Only")
    tune_f = tune_mode in ("Both", "Ferrous Only")
    base_cu = _norm_u(coke_rots0, c_units) if tune_c else np.round(coke_rots0 / q_step).astype(int)
    base_fu = _norm_u(fer_rots0, f_units) if tune_f else np.round(fer_rots0 / q_step).astype(int)

    # Pre-compute trajectories & ring footprint kernels ONCE (makes search ~25x faster!)
    r_throat = f_cfg["furnace_throat_dia"] / 2.0
    d_throat = f_cfg["furnace_throat_dia"]
    n_fast = 28
    r_edges = np.linspace(0.0, r_throat, n_fast + 1)
    r_centers = 0.5 * (r_edges[:-1] + r_edges[1:])
    r_norm = r_centers / max(r_throat, 1e-9)
    dr = r_edges[1] - r_edges[0]
    bin_areas = np.pi * (r_edges[1:] ** 2 - r_edges[:-1] ** 2)
    base_h = np.zeros(n_fast)
    z_masks = [
        (r_norm >= 0.0) & (r_norm < 0.33),
        (r_norm >= 0.33) & (r_norm < 0.67),
        (r_norm >= 0.67) & (r_norm <= 1.0),
    ]

    mats = mix_cfg["materials"]
    sh = mix_cfg["shares"]
    coupled_mat = build_coupled_material(sh, mats, d_throat)
    sig_c = coke_cfg["stream_spread_sigma"]
    sig_f = coupled_mat["stream_spread_sigma"]
    rho_c = coke_cfg["bulk_density"]
    roll_all = mix_cfg["pellet_roll_idx"]
    cyc_rl = float(f_cfg.get("cycle_round_len_m", 0.031 * d_throat))

    def _gauss_kernel(rd, sig):
        w = (
            np.exp(-0.5 * ((r_centers - rd) / sig) ** 2)
            + np.exp(-0.5 * ((r_centers + rd) / sig) ** 2)
            + np.exp(-0.5 * ((2.0 * r_throat - r_centers - rd) / sig) ** 2)
        )
        return w / max(float(np.sum(w)), 1e-12)

    W_c = np.zeros((nc, n_fast), dtype=float)
    for i, ang in enumerate(coke_angles):
        tr = simulate_free_fall(ang, f_cfg, coke_cfg)
        W_c[i, :] = _gauss_kernel(tr["drop_radius"], sig_c)

    W_f = np.zeros((nf, n_fast), dtype=float)
    v_imp_f = np.zeros(nf, dtype=float)
    for j, ang in enumerate(fer_angles):
        tr = simulate_free_fall(ang, f_cfg, coupled_mat)
        W_f[j, :] = _gauss_kernel(tr["drop_radius"], sig_f)
        v_imp_f[j] = tr["v_impact"]

    tot_vs_all = (fer_mass_tot * sh["sinter"]) / mats["sinter"]["bulk_density"]
    tot_vp_all = (fer_mass_tot * sh["pellet"]) / mats["pellet"]["bulk_density"]
    tot_vo_all = (fer_mass_tot * sh["iron_ore"]) / mats["iron_ore"]["bulk_density"]

    cache = {}
    def _eval_fast(cu, fu):
        key = (tuple(cu.tolist()), tuple(fu.tolist()))
        if key in cache:
            return cache[key]
        cf = cu / max(float(np.sum(cu)), 1e-9)
        ff = fu / max(float(np.sum(fu)), 1e-9)
        coke_dep = (coke_mass_tot / rho_c) * (cf @ W_c)
        vc_pre, _ = relax_single_layer(coke_dep, base_h, bin_areas, dr, coke_cfg["angle_of_repose"], iterations=65, round_len_m=cyc_rl)
        fer_w_tot = ff @ W_f
        fer_mom = (fer_mass_tot * ((ff * v_imp_f) @ W_f)) / bin_areas
        vc_post, hc_post = apply_coke_push(vc_pre, fer_mom, r_centers, base_h, bin_areas, dr, r_throat, coke_cfg["angle_of_repose"], round_len_m=cyc_rl)
        vs, vp, vo = relax_mixed_ferrous_layer(
            tot_vs_all * fer_w_tot, tot_vp_all * fer_w_tot, tot_vo_all * fer_w_tot,
            hc_post, bin_areas, dr,
            mats["sinter"]["angle_of_repose"], mats["pellet"]["angle_of_repose"], mats["iron_ore"]["angle_of_repose"],
            sh["sinter"], sh["iron_ore"], roll_all, iterations=70,
        )
        if cyc_rl > 0.0:
            vs, vp, vo = smooth_granular_profile([vs, vp, vo], hc_post, bin_areas, dr, length_scale_m=cyc_rl)
        m_c = vc_post * rho_c
        m_f = vs * mats["sinter"]["bulk_density"] + vp * mats["pellet"]["bulk_density"] + vo * mats["iron_ore"]["bulk_density"]
        ocs = []
        for zm in z_masks:
            mc_z = float(np.sum(m_c[zm]))
            mf_z = float(np.sum(m_f[zm]))
            ocs.append((mf_z / mc_z) if mc_z > 10.0 else 40.0)
        res = np.array(ocs, dtype=float)
        cache[key] = res
        return res

    c_ord = list(np.argsort(coke_angles))[::-1]
    f_ord = list(np.argsort(fer_angles))[::-1]

    def _loss(oc_vec, w_vec):
        rel = (oc_vec - t_oc) / np.maximum(t_oc, 0.5)
        return float(np.sum(w_vec * (rel ** 2)))

    def _greedy_tune(cu_init, fu_init, w_vec, max_iters=10):
        cu = cu_init.copy()
        fu = fu_init.copy()
        best_l = _loss(_eval_fast(cu, fu), w_vec)
        step_u = 2 if (c_units >= 12 or f_units >= 10) else 1

        c_picks = sorted(set([c_ord[0], c_ord[len(c_ord) // 2], c_ord[-1]] + ([c_ord[1], c_ord[-2]] if nc >= 4 else [])))
        f_picks = sorted(set([f_ord[0], f_ord[len(f_ord) // 2], f_ord[-1]] + ([f_ord[1], f_ord[-2]] if nf >= 4 else [])))

        for it in range(max_iters):
            s = step_u if it < 5 else 1
            best_move = None
            moves = []
            if tune_c and nc >= 2:
                for i in c_picks:
                    if cu[i] <= s:
                        continue
                    for j in c_picks:
                        if i != j:
                            moves.append(("c", i, j, s))
            if tune_f and nf >= 2:
                for i in f_picks:
                    if fu[i] <= s:
                        continue
                    for j in f_picks:
                        if i != j:
                            moves.append(("f", i, j, s))

            for kind, i, j, ds in moves:
                if kind == "c":
                    cu[i] -= ds; cu[j] += ds
                    lv = _loss(_eval_fast(cu, fu), w_vec)
                    cu[i] += ds; cu[j] -= ds
                else:
                    fu[i] -= ds; fu[j] += ds
                    lv = _loss(_eval_fast(cu, fu), w_vec)
                    fu[i] += ds; fu[j] -= ds
                if lv + 1e-6 < best_l:
                    best_l = lv
                    best_move = (kind, i, j, ds)

            if best_move is None:
                if s > 1:
                    step_u = 1
                    continue
                break
            kind, i, j, ds = best_move
            if kind == "c":
                cu[i] -= ds; cu[j] += ds
            else:
                fu[i] -= ds; fu[j] += ds
        return cu, fu, best_l

    profiles = [
        ("Best Target Fit",      np.array([1.3, 1.0, 1.3])),
        ("Center-Open Priority", np.array([2.8, 0.7, 0.9])),
        ("Wall-Burden Priority", np.array([0.8, 0.9, 2.8])),
    ]

    raw_cands = []
    seen = set()
    for pname, wv in profiles:
        cu, fu, _ = _greedy_tune(base_cu, base_fu, wv, max_iters=10)
        key = (tuple(cu.tolist()), tuple(fu.tolist()))
        if key in seen:
            cu2, fu2 = cu.copy(), fu.copy()
            if "Center" in pname and tune_c and nc >= 2 and cu2[c_ord[0]] > 1:
                cu2[c_ord[0]] -= 1; cu2[c_ord[-1]] += 1
            elif "Wall" in pname and tune_f and nf >= 2 and fu2[f_ord[-1]] > 1:
                fu2[f_ord[-1]] -= 1; fu2[f_ord[0]] += 1
            elif tune_c and nc >= 2 and cu2[c_ord[-1]] > 1:
                cu2[c_ord[-1]] -= 1; cu2[c_ord[0]] += 1
            cu, fu = cu2, fu2
            key = (tuple(cu.tolist()), tuple(fu.tolist()))
        seen.add(key)
        c_str = ", ".join(f"{a:g}:{u*q_step:g}" for a, u in zip(coke_angles, cu))
        f_str = ", ".join(f"{a:g}:{u*q_step:g}" for a, u in zip(fer_angles, fu))
        raw_cands.append((pname, c_str, f_str))

    # Verify Top 3 candidates with full multi-cycle BLT physics
    verified = []
    for idx, (pname, c_str, f_str) in enumerate(raw_cands):
        cfg_c = copy.deepcopy(cfg)
        cfg_c["blt"]["coke_chart"] = c_str
        cfg_c["blt"]["fer_chart"] = f_str
        fc_i, cc_i, mc_i = build_blt_configs_from_unified(cfg_c, burden_res)
        nb = 60 if idx == 0 else 42
        ncy = 3 if idx == 0 else 2
        sim = run_full_blt_simulation(fc_i, cc_i, mc_i, n_bins=nb, n_cycles=ncy)
        zs = sim["zone_stats"]
        oc_vals = [z["oc"] if math.isfinite(z["oc"]) else 99.0 for z in zs]
        gas_vals = [z["gas_share_pct"] for z in zs]
        err_rms = float(np.sqrt(np.mean(((np.array(oc_vals) - t_oc) / np.maximum(t_oc, 0.5)) ** 2))) * 100.0
        verified.append({
            "rank": idx + 1,
            "label": pname,
            "coke_chart": c_str,
            "fer_chart": f_str,
            "oc": (oc_vals[0], oc_vals[1], oc_vals[2]),
            "gas_pct": (gas_vals[0], gas_vals[1], gas_vals[2]),
            "err_pct": err_rms,
            "wall_hit": bool(sim["drift_info"]["wall_hit"]),
        })

    verified.sort(key=lambda x: x["err_pct"])
    for rk, item in enumerate(verified, start=1):
        item["rank"] = rk

    return {
        "ok": True,
        "mean_oc": mean_oc,
        "targets": (float(target_ctr_oc), float(target_mid_oc), float(target_wal_oc)),
        "tune_mode": tune_mode,
        "candidates": verified,
    }


# ------------------------------------------------------------------------------
# SOLVER 3: COUPLED "TARGET-LOCK" BLAST & FUEL SOLVER (SIMULTANEOUS BALANCE)
# ------------------------------------------------------------------------------
def solve_target_lock_blast(
    cfg, burden_res, bf52_res,
    target_raft, target_bgv, new_pci_rate, new_hbt_c,
    mode="RAFT+BGV (O2+Wind)",
    coke_rr=0.85,
    hbt_coke_credit=1.5,
):
    """
    Simultaneous coupled root solver using the app's exact compute_burden + compute_bf52
    physics. Locks RAFT (and optionally Bosh Gas Volume) while changing PCI rate and/or
    HBT, solving exact O2 Flow, Cold Blast Wind, Steam trim, and Coke Batch adjustment.
    """
    sim_cfg = copy.deepcopy(cfg)
    base_pci = safe_float(cfg["meta"].get("pci_rate_kg_thm", 155.0))
    base_hbt = safe_float(cfg["blast"].get("hbt_c", 1050.0))
    base_cb = safe_float(cfg["blast"].get("cold_blast_nm3hr", 130000.0))
    base_o2 = safe_float(cfg["blast"].get("o2_flow_nm3hr", 4500.0))
    base_stm = safe_float(cfg["blast"].get("steam_tph", 2.0))
    base_raft = bf52_res["vals"].get("r01") or 2100.0
    base_bgv = bf52_res["vals"].get("r03") or 2.8

    new_pci = max(0.0, safe_float(new_pci_rate, base_pci))
    new_hbt = max(400.0, min(1350.0, safe_float(new_hbt_c, base_hbt)))
    tgt_raft = max(1400.0, min(2600.0, safe_float(target_raft, base_raft)))
    tgt_bgv = max(0.5, min(20.0, safe_float(target_bgv, base_bgv)))

    sim_cfg["meta"]["pci_rate_kg_thm"] = new_pci
    sim_cfg["blast"]["hbt_c"] = new_hbt

    d_pci = new_pci - base_pci
    d_hbt = new_hbt - base_hbt
    d_coke_dry_thm = -(safe_float(coke_rr, 0.85) * d_pci) - (safe_float(hbt_coke_credit, 1.5) * d_hbt / 10.0)

    hm_t = burden_res.get("hm_ton", 15.0)
    avg_ck_moist = burden_res.get("avg_coke_moist", 3.5)
    dry_fac = max(0.5, 1.0 - avg_ck_moist / 100.0)
    d_coke_wet_ch = (d_coke_dry_thm * hm_t) / dry_fac

    br_new = compute_burden(sim_cfg)

    def _eval_pair(cb_val, o2_val, stm_val):
        c_tmp = copy.deepcopy(sim_cfg)
        c_tmp["blast"]["cold_blast_nm3hr"] = max(20000.0, cb_val)
        c_tmp["blast"]["o2_flow_nm3hr"] = max(0.0, o2_val)
        c_tmp["blast"]["steam_tph"] = max(0.0, stm_val)
        r52 = compute_bf52(c_tmp, br_new)
        return r52["vals"].get("r01"), r52["vals"].get("r03"), r52

    cb_sol, o2_sol, stm_sol = base_cb, base_o2, base_stm
    warnings = []
    converged = False

    if mode == "RAFT+BGV (O2+Wind)":
        x = np.array([base_cb, base_o2], dtype=float)
        for _ in range(18):
            r_v, b_v, _ = _eval_pair(x[0], x[1], stm_sol)
            if r_v is None or b_v is None:
                break
            f0 = np.array([r_v - tgt_raft, b_v - tgt_bgv], dtype=float)
            if abs(f0[0]) < 0.25 and abs(f0[1]) < 0.002:
                converged = True
                break
            h0, h1 = max(200.0, 0.005 * x[0]), max(50.0, 0.01 * max(x[1], 1000.0))
            r_dx, b_dx, _ = _eval_pair(x[0] + h0, x[1], stm_sol)
            r_dy, b_dy, _ = _eval_pair(x[0], x[1] + h1, stm_sol)
            J = np.array([
                [(r_dx - r_v) / h0, (r_dy - r_v) / h1],
                [(b_dx - b_v) / h0, (b_dy - b_v) / h1],
            ], dtype=float)
            if abs(float(np.linalg.det(J))) < 1e-12:
                break
            step = np.linalg.solve(J, -f0)
            x_new = x + 0.85 * step
            x[0] = float(np.clip(x_new[0], 20000.0, 600000.0))
            x[1] = float(np.clip(x_new[1], 0.0, 60000.0))
        cb_sol, o2_sol = float(x[0]), float(x[1])
        if o2_sol <= 1.0:
            warnings.append("O2 hit 0 Nm3/hr floor — add Steam or cut HBT to lower RAFT further.")

    elif mode == "RAFT+BGV (Stm+Wind)":
        x = np.array([base_cb, base_stm], dtype=float)
        for _ in range(18):
            r_v, b_v, _ = _eval_pair(x[0], o2_sol, x[1])
            if r_v is None or b_v is None:
                break
            f0 = np.array([r_v - tgt_raft, b_v - tgt_bgv], dtype=float)
            if abs(f0[0]) < 0.25 and abs(f0[1]) < 0.002:
                converged = True
                break
            h0, h1 = max(200.0, 0.005 * x[0]), 0.05
            r_dx, b_dx, _ = _eval_pair(x[0] + h0, o2_sol, x[1])
            r_dy, b_dy, _ = _eval_pair(x[0], o2_sol, x[1] + h1)
            J = np.array([
                [(r_dx - r_v) / h0, (r_dy - r_v) / h1],
                [(b_dx - b_v) / h0, (b_dy - b_v) / h1],
            ], dtype=float)
            if abs(float(np.linalg.det(J))) < 1e-12:
                break
            step = np.linalg.solve(J, -f0)
            x_new = x + 0.85 * step
            x[0] = float(np.clip(x_new[0], 20000.0, 600000.0))
            x[1] = float(np.clip(x_new[1], 0.0, 25.0))
        cb_sol, stm_sol = float(x[0]), float(x[1])
        if stm_sol <= 0.01:
            warnings.append("Steam hit 0 t/hr floor — raise O2 or HBT to hit Target RAFT.")

    elif mode == "RAFT Only (O2 Flow)":
        o2_v = base_o2
        for _ in range(18):
            r_v, _, _ = _eval_pair(cb_sol, o2_v, stm_sol)
            if r_v is None:
                break
            err = r_v - tgt_raft
            if abs(err) < 0.25:
                converged = True
                break
            h = 80.0
            r_p, _, _ = _eval_pair(cb_sol, o2_v + h, stm_sol)
            slope = (r_p - r_v) / h
            if abs(slope) < 1e-9:
                break
            o2_v = float(np.clip(o2_v - 0.85 * err / slope, 0.0, 60000.0))
        o2_sol = o2_v
        if o2_sol <= 1.0:
            warnings.append("O2 hit 0 Nm3/hr floor — add Steam to reduce RAFT further.")

    else:
        st_v = base_stm
        for _ in range(18):
            r_v, _, _ = _eval_pair(cb_sol, o2_sol, st_v)
            if r_v is None:
                break
            err = r_v - tgt_raft
            if abs(err) < 0.25:
                converged = True
                break
            h = 0.05
            r_p, _, _ = _eval_pair(cb_sol, o2_sol, st_v + h)
            slope = (r_p - r_v) / h
            if abs(slope) < 1e-9:
                break
            st_v = float(np.clip(st_v - 0.85 * err / slope, 0.0, 25.0))
        stm_sol = st_v
        if stm_sol <= 0.01:
            warnings.append("Steam hit 0 t/hr floor — add O2 or HBT to reach Target RAFT.")

    sim_cfg["blast"]["cold_blast_nm3hr"] = round(cb_sol, 0)
    sim_cfg["blast"]["o2_flow_nm3hr"] = round(o2_sol, 0)
    sim_cfg["blast"]["steam_tph"] = round(stm_sol, 2)

    cfg_with_coke = apply_what_if_to_cfg(sim_cfg, {"coke_kg_delta": d_coke_wet_ch})
    br_final = compute_burden(cfg_with_coke)
    bf52_final = compute_bf52(cfg_with_coke, br_final)
    fv = bf52_final["vals"]
    bv = bf52_res["vals"]

    if not converged:
        warnings.append("Target sits near physical clamp limit; closest feasible point shown.")

    return {
        "ok": True,
        "converged": converged,
        "mode": mode,
        "warnings": warnings,
        "solved_cfg": cfg_with_coke,
        "solved_cfg_blast_only": sim_cfg,
        "levers": {
            "cold_blast": (base_cb, round(cb_sol, 0)),
            "o2_flow": (base_o2, round(o2_sol, 0)),
            "steam_tph": (base_stm, round(stm_sol, 2)),
            "hbt_c": (base_hbt, new_hbt),
            "pci_rate": (base_pci, new_pci),
            "coke_wet_ch": (burden_res["grp_wet"]["Met Coke"], br_final["grp_wet"]["Met Coke"]),
            "d_coke_wet_ch": d_coke_wet_ch,
            "d_coke_dry_thm": d_coke_dry_thm,
        },
        "outcomes": {
            "raft": (bv.get("r01"), fv.get("r01")),
            "bgv": (bv.get("r03"), fv.get("r03")),
            "o2_enr": (bv.get("r07"), fv.get("r07")),
            "tot_hum": (bv.get("r_hum"), fv.get("r_hum")),
            "tuy_vel": (bv.get("r49"), fv.get("r49")),
            "perm_k": (bv.get("r08"), fv.get("r08")),
            "fuel_rate": (burden_res["fuel_rate"], br_final["fuel_rate"]),
            "tot_coke": (burden_res["tot_coke"], br_final["tot_coke"]),
            "b2": (burden_res["b2"], br_final["b2"]),
        },
    }


# ------------------------------------------------------------------------------
# SOLVER 4: ACTUAL-VS.-THEORETICAL BACK-CALCULATOR (HIDDEN ERROR FINDER)
# ------------------------------------------------------------------------------
def solve_actual_vs_theoretical(
    cfg, burden_res,
    actual_hm_t_day, actual_charges_day,
    act_cao, act_sio2, act_mgo, act_al2o3, act_hm_si,
):
    """
    Invert cast-to-burden discrepancies via Al2O3 internal tracer + regularized
    least-squares Jacobian inversion to pinpoint hidden weigh-feeder, coke-moisture,
    Fe-yield, or sinter assay drifts.
    """
    act_chg = max(1.0, safe_float(actual_charges_day, safe_float(cfg["meta"]["charge_rate_hr"]) * 24.0))
    act_hm_day = max(1.0, safe_float(actual_hm_t_day, burden_res["hm_day"]))
    act_hm_ch = act_hm_day / act_chg

    theo_hm_ch = max(1e-6, burden_res["hm_ton"])
    theo_b2 = burden_res["b2"]
    theo_slag_vol = burden_res["slag_vol"]

    c_a = safe_float(act_cao, burden_res["cao_pct"])
    s_a = safe_float(act_sio2, burden_res["sio2_pct"])
    m_a = safe_float(act_mgo, burden_res["mgo_pct"])
    a_a = safe_float(act_al2o3, burden_res["al2o3_pct"])
    si_a = safe_float(act_hm_si, safe_float(cfg["hm_targets"]["si_pct"], 0.60))

    act_b2 = (c_a / s_a) if s_a > 0.0 else 0.0
    act_b3 = ((c_a + m_a) / s_a) if s_a > 0.0 else 0.0

    tot_al_kg = burden_res["tot"]["al2o3"]
    est_slag_kg_ch = (tot_al_kg / (a_a / 100.0)) if a_a > 0.5 else burden_res["slag_kg"]
    est_slag_vol = est_slag_kg_ch / max(act_hm_ch, 1e-6)

    base_fe_y = safe_float(cfg["params"].get("fe_yield_pct", 98.48), 98.48)
    implied_fe_y = base_fe_y * (act_hm_ch / theo_hm_ch)
    fe_loss_kg_ch = (theo_hm_ch - act_hm_ch) * 1000.0 * (burden_res["fe_hm_pct"] / 100.0)
    scale_drift_pct = ((act_hm_ch / theo_hm_ch) - 1.0) * 100.0

    cfg0 = copy.deepcopy(cfg)
    cfg0["hm_targets"]["si_pct"] = si_a
    r0 = compute_burden(cfg0)
    y0 = np.array([r0["hm_ton"], r0["cao_pct"], r0["sio2_pct"], r0["mgo_pct"], r0["al2o3_pct"]], dtype=float)
    y_act = np.array([act_hm_ch, c_a, s_a, m_a, a_a], dtype=float)
    dy = y_act - y0

    w_out = np.array([1.0 / 0.25, 1.0 / 0.60, 1.0 / 0.60, 1.0 / 0.35, 1.0 / 0.40], dtype=float)

    def _perturb_cfg(idx, delta):
        c = copy.deepcopy(cfg0)
        if idx == 0:
            c["params"]["fe_yield_pct"] = max(50.0, safe_float(c["params"]["fe_yield_pct"]) + delta)
        elif idx == 1:
            for m in c["materials"]:
                if m["cat"] == "Sinter":
                    m["cao"] = max(0.0, safe_float(m["cao"]) + delta)
        elif idx == 2:
            for m in c["materials"]:
                if m["cat"] == "Sinter":
                    m["sio2"] = max(0.1, safe_float(m["sio2"]) + delta)
        elif idx == 3:
            for m in c["materials"]:
                if m["id"] == "dolomite":
                    m["wet_kg"] = max(0.0, safe_float(m["wet_kg"]) + delta)
        elif idx == 4:
            for m in c["materials"]:
                if m["id"] == "quartzite":
                    m["wet_kg"] = max(0.0, safe_float(m["wet_kg"]) + delta)
        elif idx == 5:
            for m in c["materials"]:
                if m["cat"] == "Met Coke":
                    m["moist"] = max(0.0, min(25.0, safe_float(m["moist"]) + delta))
        r_p = compute_burden(c)
        return np.array([r_p["hm_ton"], r_p["cao_pct"], r_p["sio2_pct"], r_p["mgo_pct"], r_p["al2o3_pct"]], dtype=float)

    params_meta = [
        ("Fe Yield / Scale Drift", "%",     1.0,  2.5),
        ("Sinter CaO% Assay",      "% abs", 0.4,  0.8),
        ("Sinter SiO2% Assay",     "% abs", 0.4,  0.8),
        ("Dolomite Feeder Drift",  "kg/ch", 40.0, 80.0),
        ("Quartzite Feeder Drift", "kg/ch", 40.0, 80.0),
        ("Coke Moisture Drift",    "% abs", 1.5,  3.0),
    ]
    n_p = len(params_meta)
    J = np.zeros((5, n_p), dtype=float)
    prior_scales = np.array([pm[3] for pm in params_meta], dtype=float)

    for j, (_, _, step, _) in enumerate(params_meta):
        yp = _perturb_cfg(j, step)
        J[:, j] = (yp - y0) / step

    Jw = J * w_out[:, None]
    dyw = dy * w_out
    lam = 0.25
    A = np.vstack([Jw, np.diag(np.sqrt(lam) / prior_scales)])
    b = np.concatenate([dyw, np.zeros(n_p)])
    dp, *_ = np.linalg.lstsq(A, b, rcond=None)

    norm0 = float(np.linalg.norm(dyw))
    res_comb = float(np.linalg.norm(Jw @ dp - dyw))
    fit_pct = max(0.0, min(100.0, 100.0 * (1.0 - res_comb / max(norm0, 1e-9)))) if norm0 > 1e-4 else 100.0

    suspects = []
    for j, (name, unit, _, p_scale) in enumerate(params_meta):
        col = Jw[:, j]
        denom = float(np.dot(col, col)) + (0.15 / (p_scale ** 2))
        alpha = float(np.dot(col, dyw)) / max(denom, 1e-12)
        res_j = float(np.linalg.norm(col * alpha - dyw))
        expl = max(0.0, 100.0 * (1.0 - (res_j / max(norm0, 1e-9)) ** 2)) if norm0 > 1e-4 else 0.0
        suspects.append({
            "name": name,
            "unit": unit,
            "joint_delta": float(dp[j]),
            "single_delta": alpha,
            "explain_pct": expl,
        })
    suspects.sort(key=lambda s: -s["explain_pct"])

    return {
        "ok": True,
        "theo_hm_ch": theo_hm_ch,
        "act_hm_ch": act_hm_ch,
        "theo_b2": theo_b2,
        "act_b2": act_b2,
        "act_b3": act_b3,
        "theo_slag_vol": theo_slag_vol,
        "est_slag_vol": est_slag_vol,
        "base_fe_y": base_fe_y,
        "implied_fe_y": implied_fe_y,
        "fe_loss_kg_ch": fe_loss_kg_ch,
        "scale_drift_pct": scale_drift_pct,
        "fit_pct": fit_pct,
        "dy_b2": act_b2 - theo_b2,
        "dy_mgo": m_a - burden_res["mgo_pct"],
        "dy_al": a_a - burden_res["al2o3_pct"],
        "suspects": suspects,
    }


# ------------------------------------------------------------------------------
# SOLVER 5: SHUTDOWN / WATER-LEAK RECOVERY & BURDEN-WAVE ARRIVAL CLOCK
# ------------------------------------------------------------------------------
def solve_shutdown_recovery(
    cfg, burden_res,
    mode="Planned Stop",
    duration_hr=8.0,
    water_leak_lpm=0.0,
    leak_duration_min=30.0,
    light_charges=6,
):
    """
    Calculate coke blank tonnes, ash-flux compensation, lightened metallic step-up
    schedule, and safe wind ramp for either a Planned Stoppage/Banking or a Tuyere
    Water Leak / Chill-Hearth upset.
    """
    p = cfg["params"]
    wv = max(100.0, safe_float(p.get("working_vol_m3", 581.0)))
    coke_batch_kg = max(500.0, burden_res["grp_wet"]["Met Coke"])
    met_batch_kg = max(1000.0, burden_res["grp_wet"]["Metallic"])
    base_pci = burden_res["pci_rate"]
    ck_blend = burden_res["blends"]["Met Coke"]
    ck_fc = max(60.0, ck_blend["fc"] if ck_blend["fc"] > 10.0 else 85.0)
    ck_sio2 = ck_blend["sio2"] if ck_blend["sio2"] > 0.5 else 6.7
    ck_cao = ck_blend["cao"] if ck_blend["cao"] > 0.0 else 0.45
    ck_moist = ck_blend["moist"] if ck_blend["moist"] >= 0.0 else 3.5

    tgt_b2 = safe_float(cfg["flux_advisor"].get("target_b2", 1.15), 1.15)
    n_light = max(3, min(12, int(round(safe_float(light_charges, 6)))))
    dur_h = max(0.0, safe_float(duration_hr, 8.0))
    leak_lpm = max(0.0, safe_float(water_leak_lpm, 0.0))
    leak_min = max(0.0, safe_float(leak_duration_min, 30.0))

    if mode == "Water Leak / Chill":
        water_kg = leak_lpm * leak_min
        heat_sink_gcal = (water_kg * 2650.0) / 1e6
        eff_kcal_per_kg_wet = 2350.0 * (ck_fc / 100.0) * (1.0 - ck_moist / 100.0)
        extra_coke_kg = ((water_kg * 2650.0) / max(eff_kcal_per_kg_wet, 500.0)) * 1.15
        extra_coke_t = extra_coke_kg / 1000.0
        hm_4hr = max(1.0, burden_res["hm_hr"] * 4.0)
        eq_coke_rate_boost = (extra_coke_kg * (1.0 - ck_moist / 100.0)) / hm_4hr
        pci_cut = min(base_pci, round(min(80.0, max(15.0, 3.0 * eq_coke_rate_boost)), 0)) if water_kg > 50.0 else 0.0
        start_met_pct = max(55.0, min(92.0, 100.0 - min(42.0, (water_kg / max(wv, 200.0)) * 18.0)))
        headline = (
            f"Water Ingress: {water_kg:,.0f} L ({heat_sink_gcal:.2f} Gcal heat sink) -> "
            f"Extra Coke: {extra_coke_t:.2f} t | Cut PCI by -{pci_cut:.0f} kg/t"
        )
        ramp = [
            ("0-1 hr",  "Isolate leaking tuyere; hold 65-75% wind, max HBT, cut PCI"),
            ("1-3 hr",  "Monitor HM Temp & [Si]; dump coke blank + lightened charges"),
            ("3-6 hr",  "Resume PCI gradually once cast Temp > 1470 C & slag fluid"),
            ("6+ hr",   "Return to 100% wind & normal metallic ratio after wave clears"),
        ]
    else:
        blank_per_100 = max(0.08, 0.08 + 0.036 * dur_h - 0.00024 * (min(dur_h, 60.0) ** 2))
        extra_coke_t = (wv / 100.0) * blank_per_100
        extra_coke_kg = extra_coke_t * 1000.0
        pci_cut = min(base_pci, 100.0 if dur_h >= 6.0 else 40.0)
        start_met_pct = max(50.0, min(90.0, 92.0 - 1.6 * min(dur_h, 24.0)))
        headline = (
            f"Stoppage {dur_h:.1f} hr ({wv:.0f} m3 WV) -> "
            f"Coke Blank: {extra_coke_t:.2f} t ({extra_coke_kg/coke_batch_kg:.1f} coke batches)"
        )
        ramp = [
            ("0-0.5 hr", "Open 50-60% tuyeres; 35-45% wind, 0 PCI, HBT >= 950 C"),
            ("0.5-2 hr", "Open to 80% tuyeres; ramp 65% wind, verify first slag drainage"),
            ("2-4 hr",   "Open 100% tuyeres; 85% wind, start low PCI (50-70 kg/t)"),
            ("4-8 hr",   "100% wind & normal PCI once stockline descent & Cast Temp steady"),
        ]

    dry_extra_ck = extra_coke_kg * (1.0 - ck_moist / 100.0)
    ash_sio2_kg = dry_extra_ck * (ck_sio2 / 100.0)
    ash_cao_kg = dry_extra_ck * (ck_cao / 100.0)
    cao_need_kg = max(0.0, tgt_b2 * ash_sio2_kg - ash_cao_kg)

    dol_m = burden_res["mats_by_id"]["dolomite"]
    ls_m = burden_res["mats_by_id"]["limestone"]
    dol_cao_eff = (1.0 - safe_float(dol_m["moist"]) / 100.0) * (safe_float(dol_m["cao"]) / 100.0)
    ls_cao_eff = (1.0 - safe_float(ls_m["moist"]) / 100.0) * (safe_float(ls_m["cao"]) / 100.0)
    extra_dol_kg = (0.40 * cao_need_kg) / max(dol_cao_eff, 0.15)
    extra_ls_kg = (0.60 * cao_need_kg) / max(ls_cao_eff, 0.30)

    pcts = np.linspace(start_met_pct, 100.0, n_light)
    step_rows = []
    for i, mpct in enumerate(pcts, start=1):
        m_kg = met_batch_kg * (mpct / 100.0)
        oc_r = m_kg / max(coke_batch_kg, 1.0)
        step_rows.append({
            "step": i,
            "met_pct": float(mpct),
            "met_kg": float(m_kg),
            "coke_kg": float(coke_batch_kg),
            "oc": float(oc_r),
        })

    return {
        "ok": True,
        "mode": mode,
        "headline": headline,
        "extra_coke_t": extra_coke_t,
        "extra_coke_batches": extra_coke_kg / coke_batch_kg,
        "extra_dol_kg": extra_dol_kg,
        "extra_ls_kg": extra_ls_kg,
        "pci_cut": pci_cut,
        "steps": step_rows,
        "ramp": ramp,
    }


def solve_burden_wave_clock(
    cfg, burden_res,
    start_time_hhmm="08:00",
    change_charge_no=100,
    current_charge_no=100,
    casts_per_day=10.0,
):
    """
    Plug-flow Burden-Change Arrival Clock:
    Predicts exact clock times and cast offsets when a burden change at charge #N
    reaches the Upper Stack, Cohesive Zone, Tuyeres, First Cast Response & Steady State.
    """
    ch_hr = max(0.5, safe_float(cfg["meta"].get("charge_rate_hr", 7.0), 7.0))
    res_hr = burden_res.get("res_hr", 6.5)
    if res_hr <= 0.1:
        res_hr = 6.5
    chg_to_tuy = burden_res.get("burden_tuy", res_hr * ch_hr)
    c_chg = int(round(safe_float(change_charge_no, 100)))
    c_now = int(round(safe_float(current_charge_no, c_chg)))
    casts_d = max(1.0, safe_float(casts_per_day, 10.0))
    hr_per_cast = 24.0 / casts_d

    try:
        parts = str(start_time_hhmm).strip().replace(".", ":").split(":")
        hh = int(parts[0]) % 24
        mm = int(parts[1]) % 60 if len(parts) > 1 else 0
    except Exception:
        hh, mm = 8, 0

    now_dt = datetime.datetime.now().replace(hour=hh, minute=mm, second=0, microsecond=0)
    elapsed_since_change_hr = (c_now - c_chg) / ch_hr

    stages = [
        ("1. Thermal Reserve (35% WV)",  0.35 * res_hr,        0.35 * chg_to_tuy),
        ("2. Cohesive Zone (65% WV)",    0.65 * res_hr,        0.65 * chg_to_tuy),
        ("3. Tuyere / Raceway (95% WV)", 0.95 * res_hr,        0.95 * chg_to_tuy),
        ("4. First Cast Shift (B2/Si)",  1.00 * res_hr + 1.0,  1.00 * chg_to_tuy + ch_hr * 1.0),
        ("5. 90% Steady-State Cast",     1.00 * res_hr + 2.5,  1.00 * chg_to_tuy + ch_hr * 2.5),
    ]

    milestones = []
    for name, hr_from_chg, ch_offset in stages:
        rem_hr = hr_from_chg - elapsed_since_change_hr
        arr_dt = now_dt + datetime.timedelta(hours=hr_from_chg)
        day_diff = (arr_dt.date() - now_dt.date()).days
        day_tag = f" (+{day_diff}d)" if day_diff > 0 else ""
        cast_off = hr_from_chg / hr_per_cast
        milestones.append({
            "stage": name,
            "at_charge": int(round(c_chg + ch_offset)),
            "hr_total": hr_from_chg,
            "rem_hr": rem_hr,
            "clock_str": arr_dt.strftime("%H:%M") + day_tag,
            "cast_offset": cast_off,
            "status": "PASSED" if rem_hr <= 0.0 else f"in {rem_hr:.1f}h",
        })

    return {
        "ok": True,
        "res_hr": res_hr,
        "chg_to_tuy": chg_to_tuy,
        "ch_hr": ch_hr,
        "hr_per_cast": hr_per_cast,
        "change_charge": c_chg,
        "current_charge": c_now,
        "milestones": milestones,
    }


# ------------------------------------------------------------------------------
# SOLVER 6: UNEVEN TUYERE RING, RACEWAY DEPTH, PCI m-FACTOR & SHIFT AVERAGER
# ------------------------------------------------------------------------------
def parse_tuyere_ring_spec(spec_str, default_n=18, default_dia_mm=120.0):
    """
    Parse tuyere ring string like '16x120, 1x110, 1x0' or '18x120' into
    [(count, dia_mm), ...]. Diameter <= 0 represents plugged/blanked tuyeres.
    """
    raw = str(spec_str or "").strip()
    if not raw:
        return [(int(max(1, round(default_n))), float(default_dia_mm))]
    groups = []
    for tok in raw.replace(";", ",").split(","):
        tok = tok.strip()
        if not tok:
            continue
        low = tok.lower().replace("*", "x")
        if "x" in low:
            c_s, d_s = low.split("x", 1)
            cnt = int(round(float(c_s.strip())))
            dia = float(d_s.strip())
            if cnt <= 0 or dia < 0.0:
                raise ValueError(f"Invalid tuyere group '{tok}'. Use e.g. 16x120, 1x110, 1x0.")
            groups.append((cnt, dia))
        else:
            dia = float(low)
            if dia < 0.0:
                raise ValueError(f"Invalid tuyere diameter '{tok}'.")
            groups.append((1, dia))
    if not groups:
        raise ValueError("Tuyere spec cannot be empty.")
    return groups


def solve_uneven_tuyeres(
    cfg, burden_res, bf52_res,
    tuyere_spec_str="",
    pci_vm_pct=32.0,
    coke_size_mm=45.0,
):
    """
    Calculate actual blast velocity, kinetic energy (kJ/s), Wagstaff raceway
    penetration depth (DR), per-tuyere PCI loading, PCI stoichiometric O2 ratio
    (m-factor), O2/C ratio, estimated PCI burnout %, and unburnt char load.
    """
    p = cfg["params"]
    bl = cfg["blast"]
    pi_val = safe_float(p.get("pi_val", 3.141593), 3.141593)
    t0_k = safe_float(p.get("t0_k", 273.15), 273.15)
    air_o2 = safe_float(p.get("air_o2_pct", 21.0), 21.0)
    molar_vol = safe_float(p.get("molar_vol", 22.4), 22.4)

    def_n = safe_float(p.get("num_tuyeres", 18.0), 18.0)
    def_d = safe_float(p.get("tuyere_dia_mm", 120.0), 120.0)
    groups = parse_tuyere_ring_spec(tuyere_spec_str, default_n=def_n, default_dia_mm=def_d)

    total_tuy = sum(c for c, _ in groups)
    open_tuy = sum(c for c, d in groups if d > 0.0)
    plugged_tuy = total_tuy - open_tuy
    if open_tuy <= 0:
        raise ValueError("At least 1 tuyere must be open (diameter > 0 mm).")

    cb_wet = safe_float(bl.get("cold_blast_nm3hr", 130000.0))
    o2_flow = safe_float(bl.get("o2_flow_nm3hr", 4500.0))
    hbt = safe_float(bl.get("hbt_c", 1050.0))
    hbp = safe_float(bl.get("hbp_bar", 2.60))

    tot_blast_nm3_hr = cb_wet + o2_flow
    q_act_m3_s = (tot_blast_nm3_hr / 3600.0) * ((hbt + t0_k) / t0_k) / max(1.0 + hbp, 0.2)

    m_dot_tot_kg_s = (cb_wet * 1.293 + o2_flow * 1.429) / 3600.0
    rho_blast_act = m_dot_tot_kg_s / max(q_act_m3_s, 1e-9)

    tot_open_area = sum(c * (pi_val * ((d / 1000.0) ** 2) / 4.0) for c, d in groups if d > 0.0)
    v_exit = q_act_m3_s / max(tot_open_area, 1e-9)

    nom_area = def_n * (pi_val * ((def_d / 1000.0) ** 2) / 4.0)
    v_nominal = q_act_m3_s / max(nom_area, 1e-9)

    hearth_r = 0.5 * 0.84 * safe_float(p.get("belly_dia_m", 7.60), 7.60)
    d_coke_m = max(0.020, safe_float(coke_size_mm, 45.0) / 1000.0)
    rho_coke_part = 1050.0

    pci_wet_hr = burden_res["pci"]["wet_kg_hr"]
    pci_dry_hr = burden_res["pci"]["dry_kg_hr"]
    pci_rate_dry = burden_res["pci_rate"]

    group_rows = []
    dr_list = []
    ke_list = []
    for cnt, d_mm in groups:
        if d_mm <= 0.0:
            group_rows.append({
                "count": cnt, "dia_mm": 0.0, "status": "PLUGGED",
                "vel_ms": 0.0, "ke_kjs": 0.0, "dr_m": 0.0,
                "dr_pct_hr": 0.0, "pci_kg_hr": 0.0,
            })
            continue
        d_m = d_mm / 1000.0
        a_one = pi_val * (d_m ** 2) / 4.0
        q_one = v_exit * a_one
        m_one = rho_blast_act * q_one
        ke_kjs = 0.5 * m_one * (v_exit ** 2) / 1000.0
        rf_num = (rho_blast_act * (v_exit ** 2)) / (G * rho_coke_part * d_coke_m * 0.55)
        dr_m = d_m * 0.62 * (max(rf_num, 1.0) ** 0.50)
        pci_one = pci_wet_hr / open_tuy
        dr_list.append(dr_m)
        ke_list.append(ke_kjs)
        st = "OK"
        if v_exit > 265.0 or dr_m > 0.52 * hearth_r:
            st = "HIGH VEL/DR"
        elif v_exit < 175.0 or dr_m < 0.24 * hearth_r:
            st = "SHALLOW"
        group_rows.append({
            "count": cnt, "dia_mm": d_mm, "status": st,
            "vel_ms": v_exit, "ke_kjs": ke_kjs, "dr_m": dr_m,
            "dr_pct_hr": (dr_m / max(hearth_r, 0.5)) * 100.0,
            "pci_kg_hr": pci_one,
        })

    dry_wind = bf52_res.get("dry_wind_nm3") or cb_wet
    o2_avail_nm3_hr = (air_o2 / 100.0) * dry_wind + o2_flow
    coal_fc = safe_float(burden_res["mats_by_id"]["pci_1"]["fc"], 68.17)
    coal_ash = safe_float(burden_res["mats_by_id"]["pci_1"]["ash"], 10.39)
    coal_h2 = safe_float(cfg["assays"].get("coal_h2", 4.50), 4.50)
    o2_enr = bf52_res["vals"].get("r07") or 0.0

    vm_eff = max(5.0, min(45.0, safe_float(pci_vm_pct, 32.0)))
    c_tot_pct = min(92.0, coal_fc + max(0.0, (100.0 - coal_ash - coal_fc) * 0.55))
    c_pci_kg_hr = pci_dry_hr * (c_tot_pct / 100.0)
    h2_pci_kg_hr = pci_dry_hr * (coal_h2 / 100.0)

    o2_stoich_nm3_hr = ((c_pci_kg_hr / 12.011) + (h2_pci_kg_hr / 4.032)) * molar_vol
    m_factor = (o2_avail_nm3_hr / o2_stoich_nm3_hr) if o2_stoich_nm3_hr > 1e-6 else 9.99
    o2_c_ratio = (o2_avail_nm3_hr / max(c_pci_kg_hr, 1e-6)) if c_pci_kg_hr > 1e-6 else 9.99

    if pci_dry_hr <= 1.0:
        burnout_pct = 100.0
        unburnt_char_thm = 0.0
    else:
        burnout_pct = (
            62.0
            + 0.42 * vm_eff
            + 8.5 * np.tanh((m_factor - 1.05) / 0.45)
            + 1.30 * o2_enr
            + 0.015 * (hbt - 1050.0)
        )
        burnout_pct = float(np.clip(burnout_pct, 45.0, 96.0))
        unburnt_char_thm = pci_rate_dry * (1.0 - coal_ash / 100.0) * (1.0 - burnout_pct / 100.0)

    pci_overload_pct = (((def_n / open_tuy) - 1.0) * 100.0) if plugged_tuy > 0 else 0.0
    char_verdict = (
        "OK (Clean deadman)"
        if (m_factor >= 1.10 and unburnt_char_thm <= 32.0)
        else (
            "WATCH (Rising char load)"
            if (m_factor >= 0.85 and unburnt_char_thm <= 44.0)
            else "ALERT (Deadman blinding risk! Boost O2 or trim PCI)"
        )
    )

    return {
        "ok": True,
        "total_tuy": total_tuy,
        "open_tuy": open_tuy,
        "plugged_tuy": plugged_tuy,
        "v_exit": v_exit,
        "v_nominal": v_nominal,
        "v_delta_pct": ((v_exit / max(v_nominal, 1e-6)) - 1.0) * 100.0,
        "ke_avg": float(np.mean(ke_list)) if ke_list else 0.0,
        "dr_avg": float(np.mean(dr_list)) if dr_list else 0.0,
        "hearth_r": hearth_r,
        "pci_per_tuy": pci_wet_hr / open_tuy,
        "pci_overload_pct": pci_overload_pct,
        "m_factor": m_factor,
        "o2_c_ratio": o2_c_ratio,
        "burnout_pct": burnout_pct,
        "unburnt_char_thm": unburnt_char_thm,
        "char_verdict": char_verdict,
        "groups": group_rows,
    }


def compute_weighted_shift_averages(raw_text, mode="Heat Load (GJ/hr)"):
    """
    Parse pasted/typed shift logs and compute exact statistics:
      - 'Heat Load (GJ/hr)': [optional Label/Hour,] Total, BoshBelly, Effective
      - 'Cast Lab (Weighted)': [optional CastID,] Tonnes, TempC, Si%, S%, [B2, MgO%]
    """
    lines = [ln.strip() for ln in str(raw_text or "").splitlines() if ln.strip()]
    if not lines:
        raise ValueError("Enter at least 1 data row.")

    def _extract_nums(line):
        tokens = re.split(r"[\s,;\t|]+", line.strip())
        nums = []
        label = ""
        for idx, tok in enumerate(tokens):
            if not tok:
                continue
            val = safe_opt_float(tok)
            if val is None:
                if idx == 0:
                    label = tok
                continue
            nums.append(val)
        return label, nums

    if mode == "Heat Load (GJ/hr)":
        rows = []
        for idx, ln in enumerate(lines, start=1):
            lbl, nums = _extract_nums(ln)
            if len(nums) < 3:
                continue
            rows.append((lbl or f"Hr{idx}", nums[0], nums[1], nums[2]))
        if not rows:
            raise ValueError("Need >= 3 numbers per row: Total, Bosh&Belly, Effective (GJ/hr).")

        arr = np.array([[r[1], r[2], r[3]] for r in rows], dtype=float)
        means = np.mean(arr, axis=0)
        mins = np.min(arr, axis=0)
        maxs = np.max(arr, axis=0)
        stds = np.std(arr, axis=0)

        flags = []
        for lbl, tot, bb, eff in rows:
            if (bb > means[1] + max(1.4 * stds[1], 0.08 * means[1])) or (
                tot > means[0] + max(1.4 * stds[0], 0.08 * means[0])
            ):
                flags.append(f"{lbl} (Tot {tot:.1f}, B&B {bb:.1f})")

        eff_pct = (means[2] / means[0] * 100.0) if means[0] > 1e-6 else 0.0
        bb_pct = (means[1] / means[0] * 100.0) if means[0] > 1e-6 else 0.0
        return {
            "ok": True,
            "mode": mode,
            "count": len(rows),
            "means": {"total": float(means[0]), "bosh_belly": float(means[1]), "effective": float(means[2])},
            "mins": {"total": float(mins[0]), "bosh_belly": float(mins[1]), "effective": float(mins[2])},
            "maxs": {"total": float(maxs[0]), "bosh_belly": float(maxs[1]), "effective": float(maxs[2])},
            "stds": {"total": float(stds[0]), "bosh_belly": float(stds[1]), "effective": float(stds[2])},
            "eff_pct": float(eff_pct),
            "bb_pct": float(bb_pct),
            "flags": flags,
        }

    rows = []
    for idx, ln in enumerate(lines, start=1):
        lbl, nums = _extract_nums(ln)
        if len(nums) < 4:
            continue
        t_hm, temp_c, si_p, s_p = nums[0], nums[1], nums[2], nums[3]
        b2_v = nums[4] if len(nums) >= 5 else float("nan")
        mgo_v = nums[5] if len(nums) >= 6 else float("nan")
        if t_hm <= 0.0:
            continue
        rows.append((lbl or f"C{idx}", t_hm, temp_c, si_p, s_p, b2_v, mgo_v))
    if not rows:
        raise ValueError("Need >= 4 numbers per cast: Tonnes, TempC, Si%, S% [, B2, MgO%].")

    w = np.array([r[1] for r in rows], dtype=float)
    w_sum = float(np.sum(w))
    def _wavg(col_idx):
        vals = np.array([r[col_idx] for r in rows], dtype=float)
        ok = np.isfinite(vals)
        if not np.any(ok):
            return None
        return float(np.sum(vals[ok] * w[ok]) / max(float(np.sum(w[ok])), 1e-9))

    w_temp = _wavg(2)
    w_si = _wavg(3)
    w_s = _wavg(4)
    w_b2 = _wavg(5)
    w_mgo = _wavg(6)

    flags = []
    for lbl, t_hm, tc, si_p, s_p, b2_v, _ in rows:
        issues = []
        if tc < 1450.0:
            issues.append(f"Cold {tc:.0f}C")
        if s_p > 0.050:
            issues.append(f"HiS {s_p:.3f}%")
        if si_p > 1.00 or si_p < 0.30:
            issues.append(f"Si {si_p:.2f}%")
        if math.isfinite(b2_v) and (b2_v < 1.05 or b2_v > 1.24):
            issues.append(f"B2 {b2_v:.2f}")
        if issues:
            flags.append(f"{lbl}: {', '.join(issues)}")

    return {
        "ok": True,
        "mode": mode,
        "count": len(rows),
        "total_tonnes": w_sum,
        "avg_cast_t": w_sum / len(rows),
        "w_temp": w_temp,
        "w_si": w_si,
        "w_s": w_s,
        "w_b2": w_b2,
        "w_mgo": w_mgo,
        "flags": flags,
    }


# ==============================================================================
# PART 11: PLAIN-ENGLISH HELP SYSTEM & LIVE SMART COACH (KID-FRIENDLY UX)
# ==============================================================================
KPI_PLAIN_HELP = {
    "hm_day": {
        "title": "Hot Metal per Day (HM t/d)",
        "what": "How many tons of melted liquid iron the furnace makes in 24 hours.",
        "good": "Higher output means more iron made per day (depends on your furnace size and charge rate).",
        "fix": "To change it, adjust 'Metallic (kg)' or 'Rate (ch/hr)' in Step 1 on the Burden tab.",
        "jump_tab": "burden",
    },
    "b2": {
        "title": "Slag Balance (Basicity B2)",
        "what": "Shows how runny or thick the melted waste rock (slag) is — like warm honey vs. thick mud. It equals CaO divided by SiO2.",
        "good": "Keep it in the GREEN window (usually 1.08 to 1.20) so slag flows smoothly and cleans out sulphur.",
        "fix": "If B2 is Red, scroll to 'Auto Flux Helper' on the Burden tab and tap 'AUTO-FIX FLUX'!",
        "jump_tab": "burden",
    },
    "fuel_rate": {
        "title": "Total Fuel Rate (kg/tHM)",
        "what": "Total kilograms of fuel (Coke + Nut Coke + Coal/PCI) burned to make 1 ton of liquid iron.",
        "good": "Lower fuel rate saves money — as long as the furnace stays hot enough!",
        "fix": "Adjust Met Coke weights, Nut Coke, or PCI rate on the Burden tab.",
        "jump_tab": "burden",
    },
    "raft": {
        "title": "Flame Heat (RAFT deg C)",
        "what": "The super-hot flame temperature right in front of the air nozzles (tuyeres) at the bottom of the furnace.",
        "good": "Keep it inside the GREEN band (usually 1950 to 2250 C). Too cold chills the furnace; too hot causes sticking.",
        "fix": "Open the Blast tab: add O2 or Hot Blast Temp to raise RAFT, or add Steam/PCI to cool it down.",
        "jump_tab": "ops52",
    },
    "dci": {
        "title": "Hearth Cleanliness (Deadman DCI)",
        "what": "Checks if the coke bed at the very bottom of the furnace is hot and draining liquid iron cleanly.",
        "good": "Aim for 30 C or higher (Green). Below 10 C means the bottom is getting cold or sluggish.",
        "fix": "Check Hot Metal Temp, Slag B2, and Blast heat on the Burden and Blast tabs.",
        "jump_tab": "ops52",
    },
    "health": {
        "title": "Furnace Health Score (0 to 100)",
        "what": "An overall report card combining 14 safety and quality checks across Burden, Slag, Blast, and BLT.",
        "good": "85+ is Optimal (Green), 70-84 is Stable, under 55 needs quick attention.",
        "fix": "Open Charts -> Advisor to see the exact 14-point checklist and what to fix first.",
        "jump_tab": "charts",
    },
}

TAB_SIMPLE_GUIDES = {
    "burden": "START HERE: Fill the yellow boxes from Step 1 to Step 4. All results update live — watch for Green!",
    "rm3x":   "RECIPE BOOK: Pick a material group below to edit its moisture, iron %, ash, or oxides.",
    "ops52":  "AIR & GAS: Enter hot air (blast) and top gas readings below to check flame heat (RAFT) and efficiency.",
    "blt":    "TOP CHARGING: Set chute angles & hopper layers, then tap RUN BLT to see where coke and ore land.",
    "charts": "VISUALS & REPORTS: Swipe or tap a chart button below to inspect graphs, health score, or text report.",
    "solve":  "SMART SOLVERS: Pick a solver tab above to auto-tune BLT rings, lock RAFT+BGV, or diagnose errors.",
    "units":  "UNIT LAB: Convert any engineering unit, type '2.6 bar to psi', or convert Nm3 <-> Actual m3.",
    "params": "SETTINGS & EXPORTS: Edit furnace size, QC green limits, and export PDF / TXT / Backup files.",
}

CARD_SIMPLE_HELP = {
    "t1_setup": (
        "Step 1: Charge Setup",
        "Enter how much total iron-bearing mix (Metallic kg) drops in one batch, how many batches drop per hour (Rate), "
        "how much coal powder (PCI) is blown in, and your Hot Metal targets (Si, S, C, Temp).\n\n"
        "Tip: Only yellow boxes are editable — white boxes calculate automatically!",
    ),
    "t1_mix": (
        "Step 2: Metal Mix %",
        "Choose the percentage of Sinter, Iron Ore, Pellet, Manganese, and DRI in your metallic charge.\n\n"
        "Rule: All 5 percentages MUST add up to 100.0% (Green badge). If it turns Red, just tap 'FIX MIX -> 100%'.",
    ),
    "t1_blends": (
        "Step 3: 3-Grade Sub-Blends",
        "If your plant uses more than one stockpile of Sinter, Ore, or Pellet, split each category across up to 3 grades.\n\n"
        "If you only use 1 grade, just leave Grade-1 at 100% and the others at 0%. Tap 'FIX ALL -> 100%' anytime.",
    ),
    "t1_coke": (
        "Step 4: Coke & Flux Weights",
        "Enter how many kg of Met Coke, Nut Coke, and Fluxes (Limestone, Dolomite, Quartzite) go into one charge.\n\n"
        "Fluxes balance your melted slag. Not sure how much flux to add? Use the 'Auto Flux Helper' card below!",
    ),
    "t1_flux": (
        "Auto Flux Helper (Magic Balance)",
        "Type your desired Slag B2 (usually 1.15) and MgO% (usually 8.0%). The app solves the exact kg of Limestone, "
        "Dolomite, and Quartzite needed.\n\n"
        "Just tap 'AUTO-FIX FLUX' and it fills the right numbers for you automatically!",
    ),
    "t2_rm": (
        "Raw Material Chemistry",
        "Pick Sinter, Iron Ore, Pellet, Met Coke, or Other RM at the top to edit each material's lab test numbers "
        "(Moisture%, Fe%, CaO%, SiO2%, Al2O3%, Ash%, Fixed Carbon%).\n\n"
        "Every change updates the Burden & Blast screens instantly.",
    ),
    "t3_blast": (
        "Blast Air & Top Gas",
        "Enter the hot air blown into the bottom of the furnace (Cold Blast, Steam, HBT, O2, Pressure) and the "
        "exhaust gas measured at the top (CO, CO2, H2).\n\n"
        "The app calculates Flame Temp (RAFT), Bosh Gas, Gas Efficiency (Eta CO), and Tuyere Velocity live.",
    ),
    "t4_blt": (
        "BLT Charging Simulator",
        "Simulates how the rotating chute at the top spreads Coke and Iron Ore across the furnace.\n\n"
        "1. Check chute angles (angle:rotations like 38:2).\n"
        "2. Tap the green 'RUN BLT' button.\n"
        "3. Tap 'CHARTS' to see the burden heap and gas flow!",
    ),
    "t6_params": (
        "Settings & Exports",
        "Change your plant name, furnace dimensions (Working Vol, Throat Dia, Tuyeres), or Green QC windows here.\n\n"
        "Important: Tap 'SAVE DEF' in the top menu to permanently remember your changes for next time!",
    ),
}

QUICK_START_TOUR_TEXT = (
    "WELCOME TO BLAST FURNACE MASTER!\n"
    "Everything is built to be fast and simple — follow these 4 easy steps:\n\n"
    "STEP 1 — ENTER YOUR CHARGE (Burden tab)\n"
    "  • Yellow boxes = Type your numbers.\n"
    "  • White boxes = Calculated automatically.\n"
    "  • Make sure Mix % badges are GREEN (100%).\n\n"
    "STEP 2 — CHECK THE LIVE TRAFFIC LIGHTS (Top Strip)\n"
    "  • GREEN = Healthy and inside target.\n"
    "  • YELLOW = Getting close to limit.\n"
    "  • RED = Needs fixing! Tap ANY top box to see what it means & how to fix it.\n\n"
    "STEP 3 — USE 1-TAP MAGIC FIXES\n"
    "  • Watch the 'Furnace Coach' card at the top of Burden.\n"
    "  • It tells you in plain English what to do next and gives a 1-tap fix button.\n\n"
    "STEP 4 — SAVE & EXPORT (Top Menu)\n"
    "  • Tap the top-left Menu button anytime to:\n"
    "    - Switch BASIC (simple) / PRO / EXPERT (all tools)\n"
    "    - Turn Simple Hints ON or OFF\n"
    "    - Tap SAVE DEF to remember your numbers, or export a PDF!"
)


def build_smart_coach(cfg, burden_res, bf52_res, health, blt_data=None, ui_mode="basic"):
    """
    Analyze live furnace state and return a plain-English, 12-year-old-friendly
    next-step coach banner with a 1-tap action button and 4-step progress strip.
    """
    p = cfg["params"]
    v = bf52_res.get("vals", {}) if isinstance(bf52_res, dict) else {}

    mix_ok = abs(burden_res["mix_sum"] - 100.0) <= 0.1
    sub_bad = [
        c for c, s in burden_res["sub_sums"].items()
        if (c != "Met Coke" or cfg["meta"].get("coke_mode") == "By %") and abs(s - 100.0) > 0.1
    ]
    sub_ok = len(sub_bad) == 0

    b2 = burden_res["b2"]
    b2_min, b2_max = p["b2_min"], p["b2_max"]
    b2_ok = b2_min <= b2 <= b2_max

    mgo = burden_res["mgo_pct"]
    mgo_ok = p["mgo_min"] <= mgo <= p["mgo_max"]
    slag_ok = b2_ok and mgo_ok

    raft = v.get("r01")
    raft_ok = True
    if raft is not None and math.isfinite(raft):
        raft_ok = p["raft_min_c"] <= raft <= p["raft_max_c"]

    steps = [
        (mix_ok,  "1.Mix"),
        (sub_ok,  "2.Grades"),
        (slag_ok, "3.Slag"),
        (raft_ok, "4.Blast"),
    ]

    if not mix_ok:
        return {
            "status": "err",
            "badge": "STEP 1 FIX",
            "headline": f"Metal Mix adds up to {burden_res['mix_sum']:.1f}% (needs 100%)",
            "detail": "Tap the button below and I will automatically balance Sinter, Ore & Pellet to 100%.",
            "action_label": "FIX MIX TO 100% NOW",
            "action_id": "norm_mix",
            "steps": steps,
        }

    if not sub_ok:
        return {
            "status": "err",
            "badge": "STEP 2 FIX",
            "headline": f"Grade split off 100% ({', '.join(sub_bad)})",
            "detail": "One of your 3-grade splits doesn't total 100%. Tap below to fix them automatically.",
            "action_label": "FIX GRADE SPLITS -> 100%",
            "action_id": "norm_sub",
            "steps": steps,
        }

    if not b2_ok or not mgo_ok:
        why = (
            f"Slag B2 is {b2:.3f} (good: {b2_min:.2f}-{b2_max:.2f})"
            if not b2_ok
            else f"Slag MgO is {mgo:.2f}% (good: {p['mgo_min']:.1f}-{p['mgo_max']:.1f}%)"
        )
        return {
            "status": "warn",
            "badge": "AUTO-FIX READY",
            "headline": f"Slag needs balance: {why}",
            "detail": "Tap below to automatically apply the best Limestone, Dolomite & Quartzite weights.",
            "action_label": "AUTO-FIX FLUX NOW",
            "action_id": "fix_flux",
            "steps": steps,
        }

    if not raft_ok and raft is not None:
        too_low = raft < p["raft_min_c"]
        tip = (
            "Too cool! Raise O2 Flow or Hot Blast Temp (or lower Steam)."
            if too_low
            else "Too hot! Add a little Steam or PCI (or lower O2 Flow)."
        )
        return {
            "status": "warn",
            "badge": "CHECK BLAST",
            "headline": f"Flame Temp (RAFT) is {raft:,.0f} C (good: {p['raft_min_c']:.0f}-{p['raft_max_c']:.0f} C)",
            "detail": tip,
            "action_label": "OPEN BLAST TAB",
            "action_id": "goto_blast",
            "steps": steps,
        }

    if ui_mode in ("pro", "expert") and blt_data is not None and blt_data["drift_info"].get("wall_hit"):
        return {
            "status": "err",
            "badge": "BLT WALL HIT",
            "headline": "Top charging hits furnace wall during stockline drift!",
            "detail": "Open BLT Sim and tap 'Apply ASC Trim' to pull the outer ring safely off the wall.",
            "action_label": "OPEN BLT SIMULATOR",
            "action_id": "goto_blt",
            "steps": steps,
        }

    score = health.get("score", 100) if isinstance(health, dict) else 100
    if score < 72 and ui_mode in ("pro", "expert"):
        top_act = (health.get("top_actions") or ["Review Advisor checklist"])[0]
        return {
            "status": "warn",
            "badge": f"SCORE {score}/100",
            "headline": "Burden is balanced, but check 1 furnace warning",
            "detail": top_act[:115],
            "action_label": "OPEN HEALTH ADVISOR",
            "action_id": "goto_advisor",
            "steps": steps,
        }

    return {
        "status": "ok",
        "badge": "ALL GOOD!",
        "headline": f"Furnace looks great! ({burden_res['hm_day']:,.0f} t/day | B2 {b2:.3f})",
        "detail": "All main checks are GREEN. You can save your defaults or export a clean 1-page PDF report.",
        "action_label": "EXPORT 1-PAGE BURDEN PDF",
        "action_id": "export_pdf",
        "steps": steps,
    }
