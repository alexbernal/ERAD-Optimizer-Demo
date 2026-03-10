#!/usr/bin/env python3
"""
Synthetic Server Metrics Data Generator for ERAD Process
=========================================================

Generates 1 month of realistic server metrics for 4 distinct servers
with time-of-day aware workload patterns.

States (from industry standards):
- DEEP_IDLE: cpu < 5%, power < idle_power * 1.1
- IDLE: cpu < 20%, power < idle_power * 1.3  
- NORMAL: cpu < 70%, power < TDP * 0.7
- HYPER: cpu >= 70%, power >= TDP * 0.7

Author: ZON Radiance Team
Date: March 2026
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json
import os

# Reproducibility
np.random.seed(42)

# =============================================================================
# SERVER PROFILES
# =============================================================================

SERVER_PROFILES = {
    "server-alpha": {
        "description": "GPU Workstation - Bursty renders, then idle",
        "tdp_watts": 800,
        "idle_power_watts": 120,
        "cpu_cores": 16,
        "mem_total_gb": 64,
        "swap_total_gb": 16,
        "gpu_count": 2,
        "gpu_model": "RTX 4090",
        "gpu_tdp_per_unit": 450,
        "gpu_idle_power_per_unit": 25,
        "disk_capacity_percent": 45,  # Starting disk usage
        "behavior": "bursty",  # Long idle, sudden HYPER spikes
    },
    "server-beta": {
        "description": "Heavy GPU Server (bizon1-like) - Sustained ML training",
        "tdp_watts": 3300,
        "idle_power_watts": 400,
        "cpu_cores": 64,
        "mem_total_gb": 1024,
        "swap_total_gb": 128,
        "gpu_count": 8,
        "gpu_model": "H100",
        "gpu_tdp_per_unit": 350,
        "gpu_idle_power_per_unit": 80,
        "disk_capacity_percent": 20,
        "behavior": "sustained",  # When HYPER, stays HYPER for hours
    },
    "server-gamma": {
        "description": "CPU Compute Server - Batch jobs at night",
        "tdp_watts": 450,
        "idle_power_watts": 65,
        "cpu_cores": 32,
        "mem_total_gb": 128,
        "swap_total_gb": 32,
        "gpu_count": 0,
        "gpu_model": None,
        "gpu_tdp_per_unit": 0,
        "gpu_idle_power_per_unit": 0,
        "disk_capacity_percent": 55,
        "behavior": "batch_night",  # HYPER at 2-6 AM for batch jobs
    },
    "server-theta": {
        "description": "Edge/Inference Server - Frequent small spikes",
        "tdp_watts": 200,
        "idle_power_watts": 30,
        "cpu_cores": 8,
        "mem_total_gb": 32,
        "swap_total_gb": 8,
        "gpu_count": 1,
        "gpu_model": "T4",
        "gpu_tdp_per_unit": 70,
        "gpu_idle_power_per_unit": 10,
        "disk_capacity_percent": 30,
        "behavior": "spiky",  # Frequent NORMAL spikes, rarely HYPER
    },
}

# =============================================================================
# STATE DEFINITIONS
# =============================================================================

STATES = ["DEEP_IDLE", "IDLE", "NORMAL", "HYPER"]

# CPU ranges per state
STATE_CPU_RANGES = {
    "DEEP_IDLE": (0, 5),
    "IDLE": (5, 20),
    "NORMAL": (20, 70),
    "HYPER": (70, 100),
}

# Memory usage ranges (% of total) per state
STATE_MEM_RANGES = {
    "DEEP_IDLE": (10, 25),
    "IDLE": (15, 35),
    "NORMAL": (30, 70),
    "HYPER": (50, 95),
}

# GPU utilization ranges per state (for servers with GPUs)
STATE_GPU_RANGES = {
    "DEEP_IDLE": (0, 2),
    "IDLE": (0, 10),
    "NORMAL": (10, 60),
    "HYPER": (60, 100),
}

# =============================================================================
# TIME-OF-DAY STATE PROBABILITIES (EST)
# =============================================================================

# Base probabilities: [DEEP_IDLE, IDLE, NORMAL, HYPER]
TIME_BLOCK_PROBS = {
    # (start_hour, end_hour): [DEEP_IDLE, IDLE, NORMAL, HYPER]
    (0, 6): [0.55, 0.30, 0.10, 0.05],    # Night
    (6, 9): [0.15, 0.35, 0.35, 0.15],    # Morning ramp
    (9, 12): [0.05, 0.15, 0.45, 0.35],   # Peak AM
    (12, 14): [0.10, 0.30, 0.40, 0.20],  # Lunch
    (14, 18): [0.05, 0.10, 0.40, 0.45],  # Peak PM
    (18, 21): [0.20, 0.40, 0.30, 0.10],  # Evening
    (21, 24): [0.40, 0.40, 0.15, 0.05],  # Late night
}

# Weekend modifier: shift probabilities toward idle states
WEEKEND_IDLE_BOOST = 0.25


def get_time_block_probs(hour: int) -> List[float]:
    """Get base state probabilities for a given hour."""
    for (start, end), probs in TIME_BLOCK_PROBS.items():
        if start <= hour < end:
            return probs.copy()
    return TIME_BLOCK_PROBS[(0, 6)].copy()  # Default to night


def adjust_probs_for_weekend(probs: List[float]) -> List[float]:
    """Shift probabilities toward idle states for weekends."""
    # Move probability mass from NORMAL/HYPER to DEEP_IDLE/IDLE
    shift = min(probs[2] + probs[3], WEEKEND_IDLE_BOOST) * 0.5
    probs[0] += shift * 0.6  # More goes to DEEP_IDLE
    probs[1] += shift * 0.4
    probs[2] -= shift * 0.6
    probs[3] -= shift * 0.4
    # Normalize
    total = sum(probs)
    return [p / total for p in probs]


def adjust_probs_for_behavior(probs: List[float], behavior: str, hour: int, 
                               prev_state: Optional[str]) -> List[float]:
    """Adjust probabilities based on server behavior pattern."""
    
    if behavior == "bursty":
        # Increase state persistence - if idle, likely to stay idle
        if prev_state in ["DEEP_IDLE", "IDLE"]:
            probs[0] *= 1.3
            probs[1] *= 1.2
        elif prev_state == "HYPER":
            # But HYPER bursts are short
            probs[3] *= 0.7
            
    elif behavior == "sustained":
        # Strong state persistence
        if prev_state == "HYPER":
            probs[3] *= 2.0  # Much more likely to stay HYPER
        elif prev_state == "NORMAL":
            probs[2] *= 1.5
            
    elif behavior == "batch_night":
        # HYPER probability boost during 2-6 AM
        if 2 <= hour < 6:
            probs[3] *= 3.0  # Batch jobs running
            probs[0] *= 0.3
            
    elif behavior == "spiky":
        # Frequent transitions, rarely HYPER
        probs[3] *= 0.5  # Halve HYPER probability
        probs[2] *= 1.3  # More NORMAL
    
    # Normalize
    total = sum(probs)
    return [p / total for p in probs]


# =============================================================================
# METRIC GENERATION FUNCTIONS
# =============================================================================

def generate_cpu_metrics(state: str, profile: Dict, prev_cpu: float) -> Tuple[float, float, float, float]:
    """Generate CPU-related metrics with temporal smoothing."""
    cpu_min, cpu_max = STATE_CPU_RANGES[state]
    
    # Generate target CPU with some randomness
    target_cpu = np.random.uniform(cpu_min, cpu_max)
    
    # Smooth transition from previous value (momentum)
    alpha = 0.3  # Smoothing factor
    cpu_percent = alpha * target_cpu + (1 - alpha) * prev_cpu
    cpu_percent = np.clip(cpu_percent, cpu_min, cpu_max)
    
    # Load averages correlate with CPU but are smoothed
    cores = profile["cpu_cores"]
    base_load = (cpu_percent / 100) * cores
    noise = np.random.normal(0, 0.1 * base_load)
    
    load1 = max(0, base_load + noise + np.random.normal(0, 0.5))
    load5 = max(0, base_load * 0.95 + np.random.normal(0, 0.3))
    load15 = max(0, base_load * 0.90 + np.random.normal(0, 0.2))
    
    return cpu_percent, load1, load5, load15


def generate_memory_metrics(state: str, profile: Dict, prev_mem_pct: float) -> Dict:
    """Generate memory-related metrics."""
    mem_min, mem_max = STATE_MEM_RANGES[state]
    
    target_mem = np.random.uniform(mem_min, mem_max)
    
    # Smooth transition
    alpha = 0.2
    mem_percent = alpha * target_mem + (1 - alpha) * prev_mem_pct
    mem_percent = np.clip(mem_percent, mem_min, mem_max)
    
    mem_total = profile["mem_total_gb"] * 1024 * 1024 * 1024
    mem_used = int(mem_total * mem_percent / 100)
    mem_available = mem_total - mem_used
    
    swap_total = profile["swap_total_gb"] * 1024 * 1024 * 1024
    # Swap usage increases significantly only in HYPER state
    if state == "HYPER" and mem_percent > 80:
        swap_percent = np.random.uniform(5, 30)
    else:
        swap_percent = np.random.uniform(0, 2)
    swap_used = int(swap_total * swap_percent / 100)
    
    return {
        "mem_total_bytes": int(mem_total),
        "mem_used_bytes": mem_used,
        "mem_available_bytes": int(mem_available),
        "mem_percent": round(mem_percent, 1),
        "swap_total_bytes": int(swap_total),
        "swap_used_bytes": swap_used,
        "swap_percent": round(swap_percent, 1),
    }


def generate_gpu_metrics(state: str, profile: Dict, prev_gpu_util: float) -> Dict:
    """Generate GPU-related metrics."""
    gpu_count = profile["gpu_count"]
    
    if gpu_count == 0:
        return {
            "gpu_count": 0,
            "gpu_util_avg": 0,
            "gpu_mem_used_avg": 0,
            "gpu_temp_avg": 0,
            "gpu_power_avg": 0,
            "gpu_power_total": 0,
        }
    
    gpu_min, gpu_max = STATE_GPU_RANGES[state]
    target_util = np.random.uniform(gpu_min, gpu_max)
    
    # Smooth transition
    alpha = 0.25
    gpu_util = alpha * target_util + (1 - alpha) * prev_gpu_util
    gpu_util = np.clip(gpu_util, gpu_min, gpu_max)
    
    # GPU memory correlates with utilization
    gpu_mem = gpu_util * np.random.uniform(0.8, 1.2)
    gpu_mem = np.clip(gpu_mem, 0, 100)
    
    # Temperature: 35-50°C idle, up to 85°C under load
    base_temp = 38
    temp_increase = gpu_util * 0.45  # Max ~45°C increase at 100% util
    gpu_temp = base_temp + temp_increase + np.random.normal(0, 2)
    gpu_temp = np.clip(gpu_temp, 30, 85)
    
    # Power: scales with utilization
    gpu_idle = profile["gpu_idle_power_per_unit"]
    gpu_tdp = profile["gpu_tdp_per_unit"]
    # Power scales roughly linearly with utilization
    gpu_power_per = gpu_idle + (gpu_tdp - gpu_idle) * (gpu_util / 100)
    gpu_power_per += np.random.normal(0, 5)  # Some noise
    gpu_power_per = np.clip(gpu_power_per, gpu_idle * 0.9, gpu_tdp)
    
    gpu_power_total = gpu_power_per * gpu_count
    
    return {
        "gpu_count": gpu_count,
        "gpu_util_avg": round(gpu_util, 1),
        "gpu_mem_used_avg": round(gpu_mem, 1),
        "gpu_temp_avg": round(gpu_temp, 1),
        "gpu_power_avg": round(gpu_power_per, 2),
        "gpu_power_total": round(gpu_power_total, 2),
    }


def generate_power_metrics(state: str, profile: Dict, cpu_percent: float, 
                           gpu_metrics: Dict) -> float:
    """Generate total power consumption based on CPU and GPU."""
    idle_power = profile["idle_power_watts"]
    tdp = profile["tdp_watts"]
    
    # CPU contribution (excluding GPU portion of TDP)
    cpu_tdp = tdp - (profile["gpu_count"] * profile["gpu_tdp_per_unit"])
    cpu_power = idle_power + (cpu_tdp - idle_power) * (cpu_percent / 100)
    
    # GPU contribution
    gpu_power = gpu_metrics["gpu_power_total"]
    
    # Total with some noise
    total_power = cpu_power + gpu_power + np.random.normal(0, 5)
    total_power = max(idle_power * 0.8, total_power)  # Floor at 80% idle
    
    return round(total_power, 2)


def generate_disk_metrics(state: str, profile: Dict, base_disk_pct: float, 
                          day_offset: int) -> Dict:
    """Generate disk-related metrics."""
    # Disk usage slowly drifts upward over time
    disk_drift = day_offset * 0.02  # ~0.6% increase over 30 days
    disk_percent = base_disk_pct + disk_drift + np.random.normal(0, 0.1)
    disk_percent = np.clip(disk_percent, 5, 95)
    
    # I/O rates depend on state
    if state == "DEEP_IDLE":
        read_bps = np.random.exponential(100_000)  # ~100 KB/s
        write_bps = np.random.exponential(50_000)
    elif state == "IDLE":
        read_bps = np.random.exponential(500_000)
        write_bps = np.random.exponential(200_000)
    elif state == "NORMAL":
        read_bps = np.random.exponential(5_000_000)  # ~5 MB/s
        write_bps = np.random.exponential(2_000_000)
    else:  # HYPER
        read_bps = np.random.exponential(50_000_000)  # ~50 MB/s
        write_bps = np.random.exponential(20_000_000)
    
    return {
        "disk_root_percent": round(disk_percent, 1),
        "disk_read_bps": round(read_bps, 2),
        "disk_write_bps": round(write_bps, 2),
    }


def generate_network_metrics(state: str) -> Dict:
    """Generate network-related metrics."""
    if state == "DEEP_IDLE":
        recv = np.random.exponential(10_000)
        send = np.random.exponential(5_000)
    elif state == "IDLE":
        recv = np.random.exponential(100_000)
        send = np.random.exponential(50_000)
    elif state == "NORMAL":
        recv = np.random.exponential(5_000_000)
        send = np.random.exponential(2_000_000)
    else:  # HYPER
        recv = np.random.exponential(50_000_000)
        send = np.random.exponential(30_000_000)
    
    return {
        "net_recv_bps": round(recv, 2),
        "net_send_bps": round(send, 2),
    }


# =============================================================================
# MAIN GENERATION LOGIC
# =============================================================================

def generate_server_data(server_name: str, profile: Dict, 
                         start_date: datetime, days: int = 30,
                         interval_seconds: int = 30) -> pd.DataFrame:
    """Generate synthetic data for a single server."""
    
    print(f"\nGenerating data for {server_name}...")
    print(f"  Profile: {profile['description']}")
    print(f"  TDP: {profile['tdp_watts']}W, Idle: {profile['idle_power_watts']}W")
    print(f"  GPUs: {profile['gpu_count']}x {profile['gpu_model'] or 'None'}")
    
    rows = []
    samples_per_day = 86400 // interval_seconds
    total_samples = samples_per_day * days
    
    # Initialize previous values for smoothing
    prev_state = "IDLE"
    prev_cpu = 10.0
    prev_mem_pct = 20.0
    prev_gpu_util = 0.0
    uptime_sec = np.random.uniform(86400, 86400 * 30)  # Random starting uptime
    
    current_time = start_date
    
    for i in range(total_samples):
        if i % 10000 == 0:
            print(f"  Progress: {i}/{total_samples} ({100*i/total_samples:.1f}%)")
        
        # Get time features
        hour = current_time.hour
        day_of_week = current_time.weekday()
        is_weekend = day_of_week >= 5
        day_offset = (current_time - start_date).days
        
        # Determine state probabilities
        probs = get_time_block_probs(hour)
        if is_weekend:
            probs = adjust_probs_for_weekend(probs)
        probs = adjust_probs_for_behavior(probs, profile["behavior"], hour, prev_state)
        
        # Sample state
        state = np.random.choice(STATES, p=probs)
        
        # Generate metrics
        cpu_percent, load1, load5, load15 = generate_cpu_metrics(state, profile, prev_cpu)
        mem_metrics = generate_memory_metrics(state, profile, prev_mem_pct)
        gpu_metrics = generate_gpu_metrics(state, profile, prev_gpu_util)
        total_power = generate_power_metrics(state, profile, cpu_percent, gpu_metrics)
        disk_metrics = generate_disk_metrics(state, profile, profile["disk_capacity_percent"], day_offset)
        net_metrics = generate_network_metrics(state)
        
        # Update uptime
        uptime_sec += interval_seconds
        
        # Build row
        row = {
            "ts": current_time.isoformat(),
            "host": server_name,
            "machine_id": server_name,
            "uptime_sec": round(uptime_sec, 2),
            "cpu_percent": round(cpu_percent, 1),
            "load1": round(load1, 2),
            "load5": round(load5, 2),
            "load15": round(load15, 2),
            **mem_metrics,
            **disk_metrics,
            **net_metrics,
            **gpu_metrics,
            "total_power_watts": total_power,
            # Metadata for analysis
            "_state": state,
            "_hour": hour,
            "_is_weekend": is_weekend,
        }
        rows.append(row)
        
        # Update previous values for smoothing
        prev_state = state
        prev_cpu = cpu_percent
        prev_mem_pct = mem_metrics["mem_percent"]
        prev_gpu_util = gpu_metrics["gpu_util_avg"]
        
        # Advance time
        current_time += timedelta(seconds=interval_seconds)
    
    df = pd.DataFrame(rows)
    print(f"  Generated {len(df)} rows")
    
    # Print state distribution
    state_counts = df["_state"].value_counts()
    print(f"  State distribution:")
    for state in STATES:
        count = state_counts.get(state, 0)
        pct = 100 * count / len(df)
        print(f"    {state}: {count} ({pct:.1f}%)")
    
    return df


def validate_data(df: pd.DataFrame) -> Dict:
    """Validate generated data quality."""
    validations = {}
    
    # Check bounds
    validations["cpu_in_range"] = (df["cpu_percent"] >= 0).all() and (df["cpu_percent"] <= 100).all()
    validations["mem_in_range"] = (df["mem_percent"] >= 0).all() and (df["mem_percent"] <= 100).all()
    validations["gpu_in_range"] = (df["gpu_util_avg"] >= 0).all() and (df["gpu_util_avg"] <= 100).all()
    validations["power_positive"] = (df["total_power_watts"] > 0).all()
    
    # Check correlations
    cpu_power_corr = df["cpu_percent"].corr(df["total_power_watts"])
    validations["cpu_power_correlation"] = cpu_power_corr
    
    # For rows with GPU
    gpu_rows = df[df["gpu_count"] > 0]
    if len(gpu_rows) > 0:
        gpu_power_corr = gpu_rows["gpu_util_avg"].corr(gpu_rows["gpu_power_total"])
        validations["gpu_power_correlation"] = gpu_power_corr
    
    # State distribution
    state_dist = df["_state"].value_counts(normalize=True).to_dict()
    validations["state_distribution"] = state_dist
    
    return validations


def main():
    """Main generation pipeline."""
    print("=" * 70)
    print("ERAD Synthetic Server Metrics Generator")
    print("=" * 70)
    
    # Configuration
    start_date = datetime(2026, 3, 1, 0, 0, 0)  # March 1, 2026
    days = 31  # Full month of March
    interval_seconds = 30
    
    output_dir = os.path.dirname(os.path.abspath(__file__))
    
    print(f"\nConfiguration:")
    print(f"  Start date: {start_date}")
    print(f"  Duration: {days} days")
    print(f"  Interval: {interval_seconds} seconds")
    print(f"  Expected rows per server: {86400 * days // interval_seconds}")
    print(f"  Output directory: {output_dir}")
    
    # Generate data for each server
    all_dfs = []
    for server_name, profile in SERVER_PROFILES.items():
        df = generate_server_data(server_name, profile, start_date, days, interval_seconds)
        all_dfs.append(df)
    
    # Combine all servers
    print("\n" + "=" * 70)
    print("Combining all servers...")
    combined_df = pd.concat(all_dfs, ignore_index=True)
    print(f"Total rows: {len(combined_df)}")
    
    # Sort by timestamp
    combined_df = combined_df.sort_values("ts").reset_index(drop=True)
    
    # Validate
    print("\nValidating data quality...")
    validations = validate_data(combined_df)
    for check, result in validations.items():
        if isinstance(result, bool):
            status = "✓" if result else "✗"
            print(f"  {status} {check}: {result}")
        elif isinstance(result, float):
            status = "✓" if result > 0.5 else "⚠"
            print(f"  {status} {check}: {result:.3f}")
        elif isinstance(result, dict):
            print(f"  {check}:")
            for k, v in result.items():
                print(f"      {k}: {v*100:.1f}%")
    
    # Save metadata columns separately for analysis, then remove for final output
    metadata_cols = ["_state", "_hour", "_is_weekend"]
    metadata_df = combined_df[["ts", "host"] + metadata_cols].copy()
    metadata_df.to_csv(os.path.join(output_dir, "synthetic_metadata.csv"), index=False)
    print(f"\nSaved metadata to: synthetic_metadata.csv")
    
    # Remove metadata columns for final output
    final_df = combined_df.drop(columns=metadata_cols)
    
    # Save as Parquet
    parquet_path = os.path.join(output_dir, "synthetic_server_metrics.parquet")
    final_df.to_parquet(parquet_path, index=False, engine="pyarrow")
    file_size_mb = os.path.getsize(parquet_path) / 1024 / 1024
    print(f"\nSaved to: {parquet_path}")
    print(f"File size: {file_size_mb:.2f} MB")
    
    # Also save config for reference
    config = {
        "start_date": start_date.isoformat(),
        "days": days,
        "interval_seconds": interval_seconds,
        "servers": list(SERVER_PROFILES.keys()),
        "server_profiles": SERVER_PROFILES,
        "total_rows": len(final_df),
        "columns": list(final_df.columns),
    }
    config_path = os.path.join(output_dir, "generation_config.json")
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2, default=str)
    print(f"Saved config to: {config_path}")
    
    print("\n" + "=" * 70)
    print("Generation complete!")
    print("=" * 70)
    
    return final_df


if __name__ == "__main__":
    main()
