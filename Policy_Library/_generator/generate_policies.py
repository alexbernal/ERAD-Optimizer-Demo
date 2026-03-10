#!/usr/bin/env python3
"""
ERAD Policy Library Generator
==============================

Generates 50 hardware profiles × 25 policies = 1,250 total policy files.

Usage:
    python generate_policies.py

Output:
    - 50 _profile.json files (one per hardware profile)
    - 1,250 policy JSON files (25 per profile)
    - policy_manifest.json (master index)
    - hardware_profiles.json (all profiles index)
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════════

STATES = ["deep_idle", "light", "moderate", "heavy", "burst"]
GOALS = ["power_efficiency", "performance", "carbon_reduction", "cost_optimization", "latency_slo"]

STATE_CPU_THRESHOLDS = {
    "deep_idle": {"cpu_max": 3, "description": "< 3% CPU"},
    "light": {"cpu_min": 3, "cpu_max": 15, "description": "3-15% CPU"},
    "moderate": {"cpu_min": 15, "cpu_max": 50, "description": "15-50% CPU"},
    "heavy": {"cpu_min": 50, "cpu_max": 85, "description": "50-85% CPU"},
    "burst": {"cpu_min": 85, "description": "> 85% CPU"},
}

RAMP_RATES = {
    "deep_idle": "gradual",
    "light": "gradual",
    "moderate": "moderate",
    "heavy": "fast",
    "burst": "immediate",
}

HOLD_TIMES = {
    "deep_idle": 120,
    "light": 90,
    "moderate": 60,
    "heavy": 45,
    "burst": 30,
}

# ═══════════════════════════════════════════════════════════════════════════════
# HARDWARE PROFILES DATABASE
# ═══════════════════════════════════════════════════════════════════════════════

HARDWARE_PROFILES = [
    # ─────────────────────────────────────────────────────────────────────────────
    # CPU GENERAL (15 profiles)
    # ─────────────────────────────────────────────────────────────────────────────
    {
        "profile_id": "dell_poweredge_r760",
        "vendor": "Dell",
        "model": "PowerEdge R760",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 150, "typical_power_watts": 400, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["Virtualization", "Database servers", "Web hosting", "General compute"],
        "market_prevalence": "very_high"
    },
    {
        "profile_id": "dell_poweredge_r660",
        "vendor": "Dell",
        "model": "PowerEdge R660",
        "category": "cpu_general",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 500, "idle_power_watts": 120, "typical_power_watts": 300, "max_power_watts": 600},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["High-density compute", "Web servers", "Microservices"],
        "market_prevalence": "very_high"
    },
    {
        "profile_id": "dell_poweredge_r650",
        "vendor": "Dell",
        "model": "PowerEdge R650",
        "category": "cpu_general",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 3rd Gen", "codename": "Ice Lake", "sockets": 2, "cores_per_socket": 40, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.6},
        "power": {"tdp_watts": 450, "idle_power_watts": 100, "typical_power_watts": 280, "max_power_watts": 550},
        "memory": {"max_gb": 4096, "type": "DDR4", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["Legacy workloads", "Web hosting", "Database"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "hpe_proliant_dl380_gen11",
        "vendor": "HPE",
        "model": "ProLiant DL380 Gen11",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 150, "typical_power_watts": 400, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["Enterprise workloads", "Virtualization", "SAP", "Database"],
        "market_prevalence": "very_high"
    },
    {
        "profile_id": "hpe_proliant_dl360_gen11",
        "vendor": "HPE",
        "model": "ProLiant DL360 Gen11",
        "category": "cpu_general",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 500, "idle_power_watts": 120, "typical_power_watts": 300, "max_power_watts": 600},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["High-density compute", "Web tier", "Containers"],
        "market_prevalence": "very_high"
    },
    {
        "profile_id": "lenovo_thinksystem_sr650_v3",
        "vendor": "Lenovo",
        "model": "ThinkSystem SR650 V3",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 150, "typical_power_watts": 400, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Lenovo XCC"},
        "common_use_cases": ["Enterprise", "Virtualization", "Database"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "lenovo_thinksystem_sr630_v3",
        "vendor": "Lenovo",
        "model": "ThinkSystem SR630 V3",
        "category": "cpu_general",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 500, "idle_power_watts": 120, "typical_power_watts": 300, "max_power_watts": 600},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Lenovo XCC"},
        "common_use_cases": ["High-density", "Web servers", "Edge"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_sys_621p_tr",
        "vendor": "Supermicro",
        "model": "SYS-621P-TR",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 140, "typical_power_watts": 380, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["Cloud", "Colocation", "HPC"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_sys_121h_tnr",
        "vendor": "Supermicro",
        "model": "SYS-121H-TNR",
        "category": "cpu_general",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 500, "idle_power_watts": 110, "typical_power_watts": 290, "max_power_watts": 600},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["Cloud", "CDN", "Web tier"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "cisco_ucs_c240_m7",
        "vendor": "Cisco",
        "model": "UCS C240 M7",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 160, "typical_power_watts": 420, "max_power_watts": 850},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Cisco IMC"},
        "common_use_cases": ["Unified computing", "Virtualization", "Enterprise"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "dell_poweredge_r960",
        "vendor": "Dell",
        "model": "PowerEdge R960",
        "category": "cpu_general",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 4, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 1400, "idle_power_watts": 350, "typical_power_watts": 900, "max_power_watts": 1600},
        "memory": {"max_gb": 16384, "type": "DDR5", "channels": 32},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["Mission-critical", "Large databases", "SAP HANA", "In-memory analytics"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "hpe_proliant_dl560_gen11",
        "vendor": "HPE",
        "model": "ProLiant DL560 Gen11",
        "category": "cpu_general",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 4, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 1400, "idle_power_watts": 350, "typical_power_watts": 900, "max_power_watts": 1600},
        "memory": {"max_gb": 16384, "type": "DDR5", "channels": 32},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["SAP HANA", "Large VMs", "In-memory databases"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "inspur_nf5280m7",
        "vendor": "Inspur",
        "model": "NF5280M7",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 145, "typical_power_watts": 390, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Inspur BMC"},
        "common_use_cases": ["Cloud", "Enterprise", "Hyperscale"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "huawei_fusionserver_2288h_v7",
        "vendor": "Huawei",
        "model": "FusionServer 2288H V7",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 150, "typical_power_watts": 400, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Huawei iBMC"},
        "common_use_cases": ["Telecom", "Enterprise", "Cloud"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "asus_rs720a_e12",
        "vendor": "ASUS",
        "model": "RS720A-E12",
        "category": "cpu_general",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 140, "typical_power_watts": 380, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "ASUS ASMB"},
        "common_use_cases": ["OEM", "Cloud", "HPC"],
        "market_prevalence": "medium"
    },
    
    # ─────────────────────────────────────────────────────────────────────────────
    # AMD EPYC (8 profiles)
    # ─────────────────────────────────────────────────────────────────────────────
    {
        "profile_id": "dell_poweredge_r7625",
        "vendor": "Dell",
        "model": "PowerEdge R7625",
        "category": "amd_epyc",
        "form_factor": "2U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 2, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 800, "idle_power_watts": 180, "typical_power_watts": 500, "max_power_watts": 950},
        "memory": {"max_gb": 12288, "type": "DDR5", "channels": 24},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["HPC", "Cloud-native", "Virtualization", "Containers"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "dell_poweredge_r6625",
        "vendor": "Dell",
        "model": "PowerEdge R6625",
        "category": "amd_epyc",
        "form_factor": "1U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 2, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 600, "idle_power_watts": 140, "typical_power_watts": 380, "max_power_watts": 700},
        "memory": {"max_gb": 12288, "type": "DDR5", "channels": 24},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["High-density compute", "Web", "Microservices"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "hpe_proliant_dl385_gen11",
        "vendor": "HPE",
        "model": "ProLiant DL385 Gen11",
        "category": "amd_epyc",
        "form_factor": "2U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 2, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 800, "idle_power_watts": 180, "typical_power_watts": 500, "max_power_watts": 950},
        "memory": {"max_gb": 12288, "type": "DDR5", "channels": 24},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["Enterprise", "Virtualization", "Database"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "hpe_proliant_dl325_gen11",
        "vendor": "HPE",
        "model": "ProLiant DL325 Gen11",
        "category": "amd_epyc",
        "form_factor": "1U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 1, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 400, "idle_power_watts": 90, "typical_power_watts": 260, "max_power_watts": 480},
        "memory": {"max_gb": 6144, "type": "DDR5", "channels": 12},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["Single-socket density", "Edge", "Branch office"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "lenovo_thinksystem_sr675_v3",
        "vendor": "Lenovo",
        "model": "ThinkSystem SR675 V3",
        "category": "amd_epyc",
        "form_factor": "2U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 2, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 800, "idle_power_watts": 180, "typical_power_watts": 500, "max_power_watts": 950},
        "memory": {"max_gb": 12288, "type": "DDR5", "channels": 24},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Lenovo XCC"},
        "common_use_cases": ["HPC", "AI/ML", "Cloud"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_as_2125gs_tnrt",
        "vendor": "Supermicro",
        "model": "AS-2125GS-TNRT",
        "category": "amd_epyc",
        "form_factor": "2U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 2, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 800, "idle_power_watts": 175, "typical_power_watts": 480, "max_power_watts": 950},
        "memory": {"max_gb": 12288, "type": "DDR5", "channels": 24},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["Cloud", "HPC", "AI training"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_as_1115s_fwtrt",
        "vendor": "Supermicro",
        "model": "AS-1115S-FWTRT",
        "category": "amd_epyc",
        "form_factor": "1U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 1, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 400, "idle_power_watts": 85, "typical_power_watts": 250, "max_power_watts": 480},
        "memory": {"max_gb": 6144, "type": "DDR5", "channels": 12},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["Single-socket", "Web", "CDN"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "gigabyte_r283_z96",
        "vendor": "Gigabyte",
        "model": "R283-Z96",
        "category": "amd_epyc",
        "form_factor": "2U",
        "cpu": {"vendor": "AMD", "family": "EPYC 9004", "codename": "Genoa", "sockets": 2, "cores_per_socket": 96, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.7},
        "power": {"tdp_watts": 800, "idle_power_watts": 170, "typical_power_watts": 470, "max_power_watts": 950},
        "memory": {"max_gb": 12288, "type": "DDR5", "channels": 24},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Gigabyte MCC"},
        "common_use_cases": ["OEM", "Cloud", "HPC"],
        "market_prevalence": "medium"
    },
    
    # ─────────────────────────────────────────────────────────────────────────────
    # GPU TRAINING (10 profiles)
    # ─────────────────────────────────────────────────────────────────────────────
    {
        "profile_id": "nvidia_dgx_h100",
        "vendor": "NVIDIA",
        "model": "DGX H100",
        "category": "gpu_training",
        "form_factor": "8U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 10200, "idle_power_watts": 1500, "typical_power_watts": 7000, "max_power_watts": 10500},
        "memory": {"max_gb": 2048, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "H100 SXM5", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 700},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "NVIDIA BMC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["LLM training", "Foundation models", "AI research"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "nvidia_dgx_h200",
        "vendor": "NVIDIA",
        "model": "DGX H200",
        "category": "gpu_training",
        "form_factor": "8U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 10200, "idle_power_watts": 1500, "typical_power_watts": 7200, "max_power_watts": 10500},
        "memory": {"max_gb": 2048, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "H200 SXM", "vendor": "NVIDIA", "memory_gb_per_gpu": 141, "tdp_per_gpu_watts": 700},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "NVIDIA BMC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["LLM training", "Large context models", "AI research"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "nvidia_dgx_a100",
        "vendor": "NVIDIA",
        "model": "DGX A100",
        "category": "gpu_training",
        "form_factor": "6U",
        "cpu": {"vendor": "AMD", "family": "EPYC 7003", "codename": "Milan", "sockets": 2, "cores_per_socket": 64, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.5},
        "power": {"tdp_watts": 6500, "idle_power_watts": 1000, "typical_power_watts": 4500, "max_power_watts": 6800},
        "memory": {"max_gb": 2048, "type": "DDR4", "channels": 16},
        "gpu": {"count": 8, "model": "A100 SXM4", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 400},
        "power_management": {"c_states_available": ["C0", "C1", "C2"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "NVIDIA BMC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["ML training", "HPC", "Scientific computing"],
        "market_prevalence": "very_high"
    },
    {
        "profile_id": "dell_poweredge_xe9680_8xh100",
        "vendor": "Dell",
        "model": "PowerEdge XE9680",
        "category": "gpu_training",
        "form_factor": "8U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 10000, "idle_power_watts": 1400, "typical_power_watts": 6800, "max_power_watts": 10500},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "H100 SXM5", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 700},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["LLM training", "AI/ML", "Enterprise AI"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "dell_poweredge_xe8640_4xh100",
        "vendor": "Dell",
        "model": "PowerEdge XE8640",
        "category": "gpu_training",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 5500, "idle_power_watts": 800, "typical_power_watts": 3800, "max_power_watts": 5800},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 4, "model": "H100 SXM5", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 700},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["ML training", "Inference", "HPC"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "hpe_proliant_dl380a_gen11_4xa100",
        "vendor": "HPE",
        "model": "ProLiant DL380a Gen11",
        "category": "gpu_training",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 4000, "idle_power_watts": 600, "typical_power_watts": 2800, "max_power_watts": 4300},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 4, "model": "A100 PCIe", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 300},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "HPE iLO", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["ML training", "Enterprise AI", "HPC"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_gpu_4124gs_tnr",
        "vendor": "Supermicro",
        "model": "GPU 4124GS-TNR",
        "category": "gpu_training",
        "form_factor": "4U",
        "cpu": {"vendor": "AMD", "family": "EPYC 7003", "codename": "Milan", "sockets": 2, "cores_per_socket": 64, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.5},
        "power": {"tdp_watts": 6500, "idle_power_watts": 950, "typical_power_watts": 4400, "max_power_watts": 6800},
        "memory": {"max_gb": 4096, "type": "DDR4", "channels": 16},
        "gpu": {"count": 8, "model": "A100 SXM4", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 400},
        "power_management": {"c_states_available": ["C0", "C1", "C2"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["ML training", "HPC", "Cloud GPU"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_sys_421ge_tnrt2",
        "vendor": "Supermicro",
        "model": "SYS-421GE-TNRT2",
        "category": "gpu_training",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 8000, "idle_power_watts": 1100, "typical_power_watts": 5500, "max_power_watts": 8500},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "H100 NVL", "vendor": "NVIDIA", "memory_gb_per_gpu": 94, "tdp_per_gpu_watts": 400},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["LLM training", "Enterprise AI", "Cloud GPU"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "lenovo_thinksystem_sr680a_v3",
        "vendor": "Lenovo",
        "model": "ThinkSystem SR680a V3",
        "category": "gpu_training",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 6500, "idle_power_watts": 950, "typical_power_watts": 4500, "max_power_watts": 6800},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "A100 SXM4", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 400},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Lenovo XCC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["ML training", "Enterprise AI", "HPC"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "inspur_nf5688m7",
        "vendor": "Inspur",
        "model": "NF5688M7",
        "category": "gpu_training",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 8000, "idle_power_watts": 1100, "typical_power_watts": 5500, "max_power_watts": 8500},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "H100 SXM5", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 700},
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Inspur BMC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["LLM training", "AI research", "Hyperscale"],
        "market_prevalence": "high"
    },
    
    # ─────────────────────────────────────────────────────────────────────────────
    # GPU INFERENCE (7 profiles)
    # ─────────────────────────────────────────────────────────────────────────────
    {
        "profile_id": "nvidia_dgx_station_a100",
        "vendor": "NVIDIA",
        "model": "DGX Station A100",
        "category": "gpu_inference",
        "form_factor": "tower",
        "cpu": {"vendor": "AMD", "family": "Threadripper Pro", "codename": "Chagall", "sockets": 1, "cores_per_socket": 64, "base_frequency_ghz": 2.7, "turbo_frequency_ghz": 4.0},
        "power": {"tdp_watts": 1500, "idle_power_watts": 300, "typical_power_watts": 1100, "max_power_watts": 1600},
        "memory": {"max_gb": 512, "type": "DDR4", "channels": 8},
        "gpu": {"count": 4, "model": "A100", "vendor": "NVIDIA", "memory_gb_per_gpu": 80, "tdp_per_gpu_watts": 250},
        "power_management": {"c_states_available": ["C0", "C1", "C2"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "NVIDIA BMC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["Inference", "Development", "Research"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "dell_poweredge_r760xa_2xl40s",
        "vendor": "Dell",
        "model": "PowerEdge R760xa",
        "category": "gpu_inference",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 1500, "idle_power_watts": 250, "typical_power_watts": 1000, "max_power_watts": 1700},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 2, "model": "L40S", "vendor": "NVIDIA", "memory_gb_per_gpu": 48, "tdp_per_gpu_watts": 350},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": False}},
        "common_use_cases": ["Inference", "Generative AI", "Video transcoding"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "dell_poweredge_r760xa_4xt4",
        "vendor": "Dell",
        "model": "PowerEdge R760xa",
        "category": "gpu_inference",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 800, "idle_power_watts": 200, "typical_power_watts": 550, "max_power_watts": 900},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 4, "model": "T4", "vendor": "NVIDIA", "memory_gb_per_gpu": 16, "tdp_per_gpu_watts": 70},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": False}},
        "common_use_cases": ["Inference", "Video analytics", "Edge AI"],
        "market_prevalence": "very_high"
    },
    {
        "profile_id": "hpe_proliant_dl380_gen11_2xl4",
        "vendor": "HPE",
        "model": "ProLiant DL380 Gen11",
        "category": "gpu_inference",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 1000, "idle_power_watts": 200, "typical_power_watts": 700, "max_power_watts": 1100},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 2, "model": "L4", "vendor": "NVIDIA", "memory_gb_per_gpu": 24, "tdp_per_gpu_watts": 72},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "HPE iLO", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": False}},
        "common_use_cases": ["Inference", "Video analytics", "Enterprise AI"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_sys_421ge_tnrt_4xt4",
        "vendor": "Supermicro",
        "model": "SYS-421GE-TNRT",
        "category": "gpu_inference",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 800, "idle_power_watts": 190, "typical_power_watts": 540, "max_power_watts": 900},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 4, "model": "T4", "vendor": "NVIDIA", "memory_gb_per_gpu": 16, "tdp_per_gpu_watts": 70},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": False}},
        "common_use_cases": ["Inference", "Cloud GPU", "Video processing"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "lenovo_thinksystem_sr670_v2",
        "vendor": "Lenovo",
        "model": "ThinkSystem SR670 V2",
        "category": "gpu_inference",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 3rd Gen", "codename": "Ice Lake", "sockets": 2, "cores_per_socket": 40, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.6},
        "power": {"tdp_watts": 1200, "idle_power_watts": 220, "typical_power_watts": 800, "max_power_watts": 1350},
        "memory": {"max_gb": 4096, "type": "DDR4", "channels": 16},
        "gpu": {"count": 2, "model": "A30", "vendor": "NVIDIA", "memory_gb_per_gpu": 24, "tdp_per_gpu_watts": 165},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Lenovo XCC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": True}},
        "common_use_cases": ["Inference", "Enterprise AI", "Mixed training/inference"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "lambda_hyperplane_8xl40s",
        "vendor": "Lambda",
        "model": "Hyperplane 8",
        "category": "gpu_inference",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 2400, "idle_power_watts": 400, "typical_power_watts": 1700, "max_power_watts": 2600},
        "memory": {"max_gb": 4096, "type": "DDR5", "channels": 16},
        "gpu": {"count": 8, "model": "L40S", "vendor": "NVIDIA", "memory_gb_per_gpu": 48, "tdp_per_gpu_watts": 350},
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Lambda BMC", "gpu_power_management": {"nvidia_smi_supported": True, "persistence_mode_supported": True, "mig_supported": False}},
        "common_use_cases": ["High-throughput inference", "Generative AI", "Batch inference"],
        "market_prevalence": "medium"
    },
    
    # ─────────────────────────────────────────────────────────────────────────────
    # EDGE/COMPACT (5 profiles)
    # ─────────────────────────────────────────────────────────────────────────────
    {
        "profile_id": "dell_poweredge_r360",
        "vendor": "Dell",
        "model": "PowerEdge R360",
        "category": "edge_compact",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon E-2400", "codename": "Alder Lake", "sockets": 1, "cores_per_socket": 8, "base_frequency_ghz": 2.9, "turbo_frequency_ghz": 5.0},
        "power": {"tdp_watts": 300, "idle_power_watts": 50, "typical_power_watts": 180, "max_power_watts": 350},
        "memory": {"max_gb": 128, "type": "DDR5", "channels": 2},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6", "C10"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["Edge", "Branch office", "Small business", "Web hosting"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "hpe_proliant_dl20_gen11",
        "vendor": "HPE",
        "model": "ProLiant DL20 Gen11",
        "category": "edge_compact",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon E-2400", "codename": "Alder Lake", "sockets": 1, "cores_per_socket": 8, "base_frequency_ghz": 2.9, "turbo_frequency_ghz": 5.0},
        "power": {"tdp_watts": 300, "idle_power_watts": 50, "typical_power_watts": 180, "max_power_watts": 350},
        "memory": {"max_gb": 128, "type": "DDR5", "channels": 2},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C3", "C6", "C10"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["Edge", "Remote office", "Small business"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_e403_9p",
        "vendor": "Supermicro",
        "model": "E403-9P",
        "category": "edge_compact",
        "form_factor": "tower",
        "cpu": {"vendor": "Intel", "family": "Xeon D-2700", "codename": "Ice Lake-D", "sockets": 1, "cores_per_socket": 20, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.5},
        "power": {"tdp_watts": 200, "idle_power_watts": 40, "typical_power_watts": 130, "max_power_watts": 250},
        "memory": {"max_gb": 512, "type": "DDR4", "channels": 4},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["Edge", "IoT gateway", "Network appliance"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "lenovo_thinkedge_se455_v3",
        "vendor": "Lenovo",
        "model": "ThinkEdge SE455 V3",
        "category": "edge_compact",
        "form_factor": "1U",
        "cpu": {"vendor": "AMD", "family": "EPYC 8004", "codename": "Siena", "sockets": 1, "cores_per_socket": 64, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.0},
        "power": {"tdp_watts": 350, "idle_power_watts": 70, "typical_power_watts": 220, "max_power_watts": 400},
        "memory": {"max_gb": 768, "type": "DDR5", "channels": 6},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C2", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Lenovo XCC"},
        "common_use_cases": ["Rugged edge", "Telco", "Manufacturing"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "dell_poweredge_xe2420",
        "vendor": "Dell",
        "model": "PowerEdge XE2420",
        "category": "edge_compact",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 3rd Gen", "codename": "Ice Lake", "sockets": 2, "cores_per_socket": 24, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.6},
        "power": {"tdp_watts": 400, "idle_power_watts": 90, "typical_power_watts": 260, "max_power_watts": 480},
        "memory": {"max_gb": 1024, "type": "DDR4", "channels": 8},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil", "ondemand"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["Telco edge", "5G", "Network functions"],
        "market_prevalence": "medium"
    },
    
    # ─────────────────────────────────────────────────────────────────────────────
    # STORAGE (5 profiles)
    # ─────────────────────────────────────────────────────────────────────────────
    {
        "profile_id": "dell_poweredge_r760xd2",
        "vendor": "Dell",
        "model": "PowerEdge R760xd2",
        "category": "storage_nvme",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 800, "idle_power_watts": 180, "typical_power_watts": 500, "max_power_watts": 950},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["NVMe storage", "High-performance storage", "All-flash"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_sse_f1048s",
        "vendor": "Supermicro",
        "model": "SSE-F1048S",
        "category": "storage_nvme",
        "form_factor": "1U",
        "cpu": {"vendor": "Intel", "family": "Xeon D-2700", "codename": "Ice Lake-D", "sockets": 1, "cores_per_socket": 20, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.5},
        "power": {"tdp_watts": 1000, "idle_power_watts": 200, "typical_power_watts": 650, "max_power_watts": 1100},
        "memory": {"max_gb": 512, "type": "DDR4", "channels": 4},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["NVMe JBOF", "Storage tier", "Ceph OSD"],
        "market_prevalence": "medium"
    },
    {
        "profile_id": "dell_poweredge_r760xd",
        "vendor": "Dell",
        "model": "PowerEdge R760xd",
        "category": "storage_hdd",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 160, "typical_power_watts": 420, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Dell iDRAC"},
        "common_use_cases": ["Bulk storage", "Backup", "Archive"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "hpe_proliant_dl380_gen11_lff",
        "vendor": "HPE",
        "model": "ProLiant DL380 Gen11 LFF",
        "category": "storage_hdd",
        "form_factor": "2U",
        "cpu": {"vendor": "Intel", "family": "Xeon Scalable 4th Gen", "codename": "Sapphire Rapids", "sockets": 2, "cores_per_socket": 56, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.8},
        "power": {"tdp_watts": 700, "idle_power_watts": 160, "typical_power_watts": 420, "max_power_watts": 800},
        "memory": {"max_gb": 8192, "type": "DDR5", "channels": 16},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E", "C6"], "p_states_available": ["P0", "P1", "P2"], "governors_available": ["performance", "powersave", "schedutil"], "rapl_supported": True, "vendor_power_capping": "HPE iLO"},
        "common_use_cases": ["Bulk storage", "File server", "Backup"],
        "market_prevalence": "high"
    },
    {
        "profile_id": "supermicro_sse_d3188",
        "vendor": "Supermicro",
        "model": "SSE-D3188",
        "category": "storage_hdd",
        "form_factor": "4U",
        "cpu": {"vendor": "Intel", "family": "Xeon D-2100", "codename": "Skylake-D", "sockets": 1, "cores_per_socket": 16, "base_frequency_ghz": 2.0, "turbo_frequency_ghz": 3.0},
        "power": {"tdp_watts": 1200, "idle_power_watts": 300, "typical_power_watts": 800, "max_power_watts": 1400},
        "memory": {"max_gb": 512, "type": "DDR4", "channels": 4},
        "gpu": None,
        "power_management": {"c_states_available": ["C0", "C1", "C1E"], "p_states_available": ["P0", "P1"], "governors_available": ["performance", "schedutil"], "rapl_supported": True, "vendor_power_capping": "Supermicro IPMI"},
        "common_use_cases": ["High-density storage", "JBOD", "Cold storage"],
        "market_prevalence": "medium"
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# POLICY GENERATION LOGIC
# ═══════════════════════════════════════════════════════════════════════════════

def get_cpu_actions(profile: dict, state: str, goal: str) -> dict:
    """Generate CPU-related actions based on profile, state, and goal."""
    power = profile["power"]
    pm = profile["power_management"]
    vendor_tool = pm.get("vendor_power_capping", "RAPL")
    
    actions = {}
    
    # Power limit
    if goal == "power_efficiency":
        multipliers = {"deep_idle": 1.1, "light": 1.3, "moderate": 0.7, "heavy": 0.9, "burst": 1.0}
        base = power["idle_power_watts"] if state in ["deep_idle", "light"] else power["tdp_watts"]
        value = int(base * multipliers[state])
        enabled = state != "burst"  # Don't limit during burst
    elif goal == "performance":
        multipliers = {"deep_idle": 1.0, "light": 1.0, "moderate": 1.0, "heavy": 1.0, "burst": 1.0}
        value = power["tdp_watts"]
        enabled = False  # No limit for performance
    else:
        multipliers = {"deep_idle": 1.1, "light": 1.2, "moderate": 0.8, "heavy": 0.95, "burst": 1.0}
        base = power["idle_power_watts"] if state in ["deep_idle", "light"] else power["tdp_watts"]
        value = int(base * multipliers[state])
        enabled = state != "burst"
    
    actions["set_power_limit"] = {
        "value_watts": value,
        "formula": f"{'idle' if state in ['deep_idle', 'light'] else 'tdp'}_power * {multipliers.get(state, 1.0)}",
        "enabled": enabled,
        "priority": 1,
        "method": "rapl" if pm.get("rapl_supported") else "ipmi"
    }
    
    # Governor
    if goal == "performance" or state == "burst":
        governor = "performance"
    elif goal == "power_efficiency" and state in ["deep_idle", "light"]:
        governor = "powersave"
    else:
        governor = "schedutil"
    
    if governor in pm.get("governors_available", []):
        actions["set_governor"] = {
            "value": governor,
            "enabled": True,
            "priority": 2
        }
    
    # C-state
    c_states = pm.get("c_states_available", [])
    if goal == "performance" or state == "burst":
        c_state = "C0" if "C0" in c_states else c_states[0] if c_states else None
    elif state == "deep_idle":
        c_state = "C6" if "C6" in c_states else "C3" if "C3" in c_states else c_states[-1] if c_states else None
    elif state == "light":
        c_state = "C3" if "C3" in c_states else "C1E" if "C1E" in c_states else c_states[-1] if c_states else None
    elif state == "moderate":
        c_state = "C1E" if "C1E" in c_states else "C1" if "C1" in c_states else c_states[0] if c_states else None
    else:
        c_state = "C1" if "C1" in c_states else "C0" if "C0" in c_states else c_states[0] if c_states else None
    
    if c_state:
        actions["set_c_state"] = {
            "value": c_state,
            "enabled": True,
            "priority": 3
        }
    
    # Vendor-specific power capping
    if vendor_tool and vendor_tool != "RAPL":
        actions["vendor_power_cap"] = {
            "tool": vendor_tool,
            "enabled": enabled,
            "priority": 10,
            "note": f"Use {vendor_tool} for hardware-level power capping"
        }
    
    return actions


def get_gpu_actions(profile: dict, state: str, goal: str) -> dict:
    """Generate GPU-related actions for GPU servers."""
    gpu = profile.get("gpu")
    if not gpu:
        return {}
    
    pm = profile["power_management"]
    gpu_pm = pm.get("gpu_power_management", {})
    
    if not gpu_pm.get("nvidia_smi_supported"):
        return {}
    
    actions = {}
    gpu_tdp = gpu["tdp_per_gpu_watts"]
    
    # GPU power limit
    if goal == "power_efficiency":
        multipliers = {"deep_idle": 0.3, "light": 0.5, "moderate": 0.7, "heavy": 0.9, "burst": 1.0}
    elif goal == "performance":
        multipliers = {"deep_idle": 0.5, "light": 0.7, "moderate": 0.9, "heavy": 1.0, "burst": 1.0}
    else:
        multipliers = {"deep_idle": 0.4, "light": 0.6, "moderate": 0.8, "heavy": 0.95, "burst": 1.0}
    
    gpu_power = int(gpu_tdp * multipliers[state])
    
    actions["set_gpu_power_limit"] = {
        "value_watts": gpu_power,
        "formula": f"gpu_tdp * {multipliers[state]}",
        "enabled": state != "burst" or goal != "performance",
        "priority": 5,
        "method": "nvidia-smi",
        "command_template": f"nvidia-smi -pl {gpu_power}"
    }
    
    # Persistence mode
    if gpu_pm.get("persistence_mode_supported"):
        # Enable persistence mode for faster response, disable for power savings in deep idle
        actions["set_persistence_mode"] = {
            "value": state not in ["deep_idle"],
            "enabled": True,
            "priority": 4,
            "method": "nvidia-smi",
            "note": "Persistence mode reduces GPU initialization latency"
        }
    
    # MIG mode (only for supported GPUs like A100, H100)
    if gpu_pm.get("mig_supported") and goal == "power_efficiency" and state in ["light", "moderate"]:
        actions["suggest_mig_mode"] = {
            "value": True,
            "enabled": False,  # Suggestion only, requires manual setup
            "priority": 20,
            "note": "Consider MIG partitioning to improve GPU utilization efficiency"
        }
    
    return actions


def get_effectiveness_scores(actions: dict, state: str, goal: str) -> dict:
    """Generate effectiveness scores for each action."""
    scores = {}
    
    # Base scores by action type
    base_scores = {
        "set_power_limit": 0.70,
        "set_governor": 0.65,
        "set_c_state": 0.75,
        "set_gpu_power_limit": 0.70,
        "set_persistence_mode": 0.60,
        "vendor_power_cap": 0.65,
    }
    
    # Adjust by state-goal combination
    for action_name in actions:
        if action_name in base_scores:
            base = base_scores[action_name]
            
            # Higher confidence for power efficiency in idle states
            if goal == "power_efficiency" and state in ["deep_idle", "light"]:
                base += 0.10
            # Higher confidence for performance in active states
            elif goal == "performance" and state in ["heavy", "burst"]:
                base += 0.10
            # Lower confidence for cross-purpose (e.g., power efficiency during burst)
            elif goal == "power_efficiency" and state == "burst":
                base -= 0.15
            elif goal == "performance" and state == "deep_idle":
                base -= 0.10
            
            scores[action_name] = round(min(0.95, max(0.40, base)), 2)
    
    return scores


def generate_policy(profile: dict, state: str, goal: str) -> dict:
    """Generate a complete policy for a profile/state/goal combination."""
    profile_id = profile["profile_id"]
    policy_id = f"{profile_id}__{state}__{goal}__v1"
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Get actions
    cpu_actions = get_cpu_actions(profile, state, goal)
    gpu_actions = get_gpu_actions(profile, state, goal)
    actions = {**cpu_actions, **gpu_actions}
    
    # Get effectiveness scores
    effectiveness_scores = get_effectiveness_scores(actions, state, goal)
    
    # Build description
    state_desc = STATE_CPU_THRESHOLDS[state]["description"]
    goal_readable = goal.replace("_", " ").title()
    description = f"{goal_readable} optimization for {profile['vendor']} {profile['model']} in {state.replace('_', ' ')} state ({state_desc})"
    
    # Expected power reduction (rough estimate)
    if goal == "power_efficiency":
        power_reduction = {"deep_idle": 35, "light": 25, "moderate": 15, "heavy": 8, "burst": 0}
    elif goal == "carbon_reduction":
        power_reduction = {"deep_idle": 40, "light": 30, "moderate": 20, "heavy": 10, "burst": 5}
    else:
        power_reduction = {"deep_idle": 10, "light": 5, "moderate": 0, "heavy": 0, "burst": 0}
    
    policy = {
        "policy_id": policy_id,
        "version": 1,
        "hardware_profile": profile_id,
        "state": state,
        "goal": goal,
        "description": description,
        "actions": actions,
        "effectiveness_scores": effectiveness_scores,
        "avoid_list": [],
        "parameters": {
            "min_hold_time_seconds": HOLD_TIMES[state],
            "ramp_rate": RAMP_RATES[state],
            "expected_power_reduction_percent": power_reduction[state]
        },
        "source": {
            "type": "industry_standard",
            "version": "v1.0",
            "references": [
                f"{profile['cpu']['vendor']} Power Management Guide",
                f"{profile['vendor']} Server Technical Specifications"
            ]
        },
        "created_at": now,
        "updated_at": now
    }
    
    return policy


# ═══════════════════════════════════════════════════════════════════════════════
# FILE GENERATION
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """Generate all policy files."""
    base_path = Path(__file__).parent.parent
    
    print(f"Generating policy library at: {base_path}")
    print(f"Profiles: {len(HARDWARE_PROFILES)}")
    print(f"States: {len(STATES)}")
    print(f"Goals: {len(GOALS)}")
    print(f"Total policies: {len(HARDWARE_PROFILES) * len(STATES) * len(GOALS)}")
    print()
    
    manifest = {
        "manifest_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_profiles": len(HARDWARE_PROFILES),
        "total_policies": len(HARDWARE_PROFILES) * len(STATES) * len(GOALS),
        "states": STATES,
        "goals": GOALS,
        "policies_per_profile": len(STATES) * len(GOALS),
        "categories": {}
    }
    
    all_profiles = []
    
    for profile in HARDWARE_PROFILES:
        profile_id = profile["profile_id"]
        category = profile["category"]
        
        # Create category folder if needed
        category_path = base_path / category
        category_path.mkdir(exist_ok=True)
        
        # Create profile folder
        profile_path = category_path / profile_id
        profile_path.mkdir(exist_ok=True)
        
        # Write _profile.json
        profile_file = profile_path / "_profile.json"
        with open(profile_file, "w") as f:
            json.dump(profile, f, indent=2)
        
        all_profiles.append(profile)
        
        # Update manifest categories
        if category not in manifest["categories"]:
            manifest["categories"][category] = {
                "profile_count": 0,
                "policy_count": 0,
                "profiles": []
            }
        manifest["categories"][category]["profile_count"] += 1
        manifest["categories"][category]["profiles"].append(profile_id)
        
        # Generate policies
        for state in STATES:
            for goal in GOALS:
                policy = generate_policy(profile, state, goal)
                policy_file = profile_path / f"{state}_{goal}.json"
                
                with open(policy_file, "w") as f:
                    json.dump(policy, f, indent=2)
                
                manifest["categories"][category]["policy_count"] += 1
        
        print(f"✓ {profile_id}: {len(STATES) * len(GOALS)} policies")
    
    # Write manifest
    index_path = base_path / "_index"
    index_path.mkdir(exist_ok=True)
    
    manifest_file = index_path / "policy_manifest.json"
    with open(manifest_file, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\n✓ Manifest: {manifest_file}")
    
    # Write hardware_profiles.json
    profiles_file = index_path / "hardware_profiles.json"
    with open(profiles_file, "w") as f:
        json.dump({"profiles": all_profiles, "count": len(all_profiles)}, f, indent=2)
    print(f"✓ Profiles index: {profiles_file}")
    
    # Write sync_metadata.json
    sync_file = index_path / "sync_metadata.json"
    sync_data = {
        "version": "1.0",
        "last_generated": datetime.now(timezone.utc).isoformat(),
        "checksum": None,  # Would compute hash of all files
        "compatible_with": {
            "temporal_sdk": ">=1.0.0",
            "supabase_schema": "erad_v1",
            "policy_schema_version": "1.0"
        }
    }
    with open(sync_file, "w") as f:
        json.dump(sync_data, f, indent=2)
    print(f"✓ Sync metadata: {sync_file}")
    
    print(f"\n✅ Generation complete!")
    print(f"   {len(HARDWARE_PROFILES)} profiles")
    print(f"   {len(HARDWARE_PROFILES) * len(STATES) * len(GOALS)} policies")


if __name__ == "__main__":
    main()
