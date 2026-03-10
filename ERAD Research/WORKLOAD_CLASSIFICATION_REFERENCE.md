# Workload Classification & Power Optimization Reference

> **Component**: A/O Server (Clustering) + E-RAD (Optimization Selection)  
> **Version**: 1.0  
> **Last Updated**: March 5, 2026  
> **Status**: KNOWLEDGE CORPUS — Definitive Reference  
> **Purpose**: Inform clustering algorithms and optimization selection logic

---

## Table of Contents

1. [Workload Taxonomy](#1-workload-taxonomy)
2. [Detection Metrics & Thresholds](#2-detection-metrics--thresholds)
3. [Workload Classification Decision Tree](#3-workload-classification-decision-tree)
4. [Power Configurations by Workload Type](#4-power-configurations-by-workload-type)
5. [Idle & Zombie Server Detection](#5-idle--zombie-server-detection)
6. [Time-of-Day Patterns](#6-time-of-day-patterns)
7. [ML-Based Workload Prediction](#7-ml-based-workload-prediction)
8. [Academic Foundations](#8-academic-foundations)
9. [Implementation Guidance for ZON Radiance](#9-implementation-guidance-for-zon-radiance)

---

## 1. Workload Taxonomy

### 1.1 The Four Primary Workload Classes

Every server workload is fundamentally constrained by one (or more) hardware resources. Identifying the **dominant bottleneck** is the key to selecting the right power optimization strategy.

```
┌─────────────────────────────────────────────────────────────────┐
│                    SERVER WORKLOAD TAXONOMY                      │
├─────────────┬───────────────┬──────────────┬───────────────────┤
│  CPU-BOUND  │ MEMORY-BOUND  │   I/O-BOUND  │    GPU-BOUND      │
├─────────────┼───────────────┼──────────────┼───────────────────┤
│ Computation │ Data movement │ Storage or   │ Parallel compute  │
│ limited by  │ limited by    │ network      │ limited by GPU    │
│ processor   │ memory band-  │ limited by   │ cores, VRAM, or   │
│ clock speed │ width or      │ disk/network │ interconnect      │
│ and core    │ latency       │ throughput   │ bandwidth         │
│ count       │               │ or latency   │                   │
├─────────────┼───────────────┼──────────────┼───────────────────┤
│ Examples:   │ Examples:     │ Examples:    │ Examples:         │
│ • Crypto    │ • In-memory   │ • Database   │ • ML training     │
│ • Video     │   databases   │   servers    │ • ML inference    │
│   encoding  │ • Scientific  │ • File       │ • Rendering       │
│ • Compila-  │   simulation  │   servers    │ • Scientific      │
│   tion      │ • Graph       │ • Web        │   simulation      │
│ • Compres-  │   analytics   │   servers    │ • Video           │
│   sion      │ • Large       │ • Backup     │   transcoding     │
│ • ML infer- │   dataset     │   systems    │                   │
│   ence (CPU)│   processing  │ • CDN nodes  │                   │
└─────────────┴───────────────┴──────────────┴───────────────────┘
```

### 1.2 Mixed Workloads

In practice, most servers exhibit **mixed workload profiles** that shift over time. The A/O Server's clustering should identify the **dominant** type and any **secondary** characteristics:

| Mixed Profile | Description | Example |
|---|---|---|
| **CPU + Memory** | High computation with large working sets | Scientific simulation, ML training on CPU |
| **CPU + I/O** | Computation with frequent data access | ETL pipelines, log processing |
| **Memory + I/O** | Large datasets with persistent storage | In-memory databases with durability |
| **Balanced** | No single dominant bottleneck | General web application servers |

### 1.3 Workload Phases

Critical insight: workloads are **not static**. A single job may transition through phases:

```
ML Training Job Phases:
  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
  │ Data Load │───▶│ Forward  │───▶│ Backward │───▶│ Gradient │
  │ (I/O)    │    │ Pass     │    │ Pass     │    │ Sync     │
  │          │    │ (GPU)    │    │ (GPU)    │    │ (Network)│
  └──────────┘    └──────────┘    └──────────┘    └──────────┘
       ▲                                                │
       └────────────────────────────────────────────────┘
```

**Implication for ZON Radiance**: The probe sampling interval must be fast enough to capture phase transitions, but the clustering algorithm should classify based on the **dominant phase** over a meaningful window (typically 5-15 minutes).

---

## 2. Detection Metrics & Thresholds

### 2.1 Primary Classification Metrics

The following metrics form the **workload fingerprint** that the A/O Server uses for clustering:

#### CPU-Bound Detection

| Metric | Source | Threshold | Interpretation |
|---|---|---|---|
| **CPU Utilization** | `/proc/stat`, `mpstat` | > 70% sustained | High CPU demand |
| **Instructions Per Cycle (IPC)** | `perf stat` (hardware counters) | > 1.0 | Efficient CPU use (compute-heavy) |
| **CPU Frequency** | `cpufreq`, `turbostat` | At/near max turbo | CPU is being pushed |
| **Run Queue Length** | `vmstat` (r column) | > 2× core count | CPU saturation |
| **Context Switch Rate** | `/proc/stat` | Low (< 5K/sec/core) | Long-running compute tasks |
| **LLC (Last-Level Cache) Hit Rate** | `perf stat` | > 90% | Working set fits in cache |
| **Memory Bandwidth Utilization** | `perf stat`, IMC counters | < 30% of max | Memory is NOT the bottleneck |

**CPU-Bound Signature**: High CPU util + High IPC + Low memory bandwidth + Low I/O wait

#### Memory-Bound Detection

| Metric | Source | Threshold | Interpretation |
|---|---|---|---|
| **Memory Bandwidth Utilization** | IMC counters via `perf` | > 60% of theoretical max | Memory bus saturated |
| **LLC Miss Rate** | `perf stat` | > 10 misses per 1K instructions | Frequent main memory access |
| **IPC** | `perf stat` | < 0.5 | CPU stalling on memory |
| **Memory Stall Cycles** | `perf stat` (cycle_activity.stalls_mem_any) | > 40% of total cycles | CPU waiting for data |
| **NUMA Remote Access Ratio** | `numastat` | > 20% remote | Cross-socket memory traffic |
| **Memory Utilization** | `/proc/meminfo` | > 80% | High memory pressure |
| **Page Fault Rate** | `perf stat` | Elevated | Working set exceeds physical memory |

**Memory-Bound Signature**: Low IPC + High LLC misses + High memory bandwidth + CPU stalls on memory

> **Key Reference**: Molka et al. (ICPE 2017) "Detecting Memory-Boundedness with Hardware Performance Counters" demonstrated that memory bandwidth utilization and memory-related stall cycles are the most reliable indicators. They found that a single metric is insufficient — the combination of bandwidth utilization AND stall cycle ratio provides robust classification across architectures.

#### I/O-Bound Detection

| Metric | Source | Threshold | Interpretation |
|---|---|---|---|
| **I/O Wait (iowait%)** | `/proc/stat`, `iostat` | > 20% | CPU idle waiting for I/O |
| **Disk IOPS** | `iostat` | Near device max | Storage saturated |
| **Disk Queue Depth** | `iostat` (avgqu-sz) | > 4 | I/O requests queuing |
| **Disk Latency** | `iostat` (await) | > 10ms (SSD), > 20ms (HDD) | Storage responding slowly |
| **Network Throughput** | `/proc/net/dev` | > 70% of NIC capacity | Network saturated |
| **Network Packet Rate** | `sar -n DEV` | Near NIC limit | Small-packet I/O bound |
| **CPU Utilization** | `/proc/stat` | < 40% | CPU is underutilized |
| **Disk Throughput (MB/s)** | `iostat` | Near device max | Sequential I/O bound |

**I/O-Bound Signature**: High iowait + Low CPU util + High disk/network activity + CPU stalls on I/O

#### GPU-Bound Detection

| Metric | Source | Threshold | Interpretation |
|---|---|---|---|
| **GPU Utilization** | `nvidia-smi`, DCGM | > 80% sustained | GPU compute saturated |
| **GPU Memory Utilization** | `nvidia-smi` | > 70% | VRAM pressure |
| **GPU Power Draw** | `nvidia-smi` | > 80% of TDP | Near thermal limit |
| **GPU Memory Bandwidth** | DCGM metrics | > 70% of max | Memory-bound on GPU |
| **SM (Streaming Multiprocessor) Activity** | DCGM | > 80% | Compute kernels active |
| **PCIe Throughput** | `nvidia-smi` | Near max | Host-device transfer bound |
| **Tensor Core Utilization** | DCGM | High | ML workload specifically |
| **CPU Utilization** | `/proc/stat` | Low-moderate | CPU feeding GPU |

**GPU-Bound Signature**: High GPU util + High GPU power + Low-moderate CPU util + Active tensor cores

### 2.2 The Workload Fingerprint Vector

Following the methodology from Parikh et al. (arXiv:2601.11935, Jan 2026), each server's workload is represented as a **resource utilization vector**:

```
W_i = (cpu_util, mem_bw, disk_iops, disk_throughput, net_throughput, 
       iowait, ipc, llc_miss_rate, gpu_util, gpu_power)
```

The **dominant resource type** is determined by:

```
T_i = argmax{normalized(cpu_util × ipc), 
             normalized(mem_bw × llc_miss_rate),
             normalized(disk_iops + net_throughput),
             normalized(gpu_util × gpu_power)}
```

### 2.3 Hardware Performance Counter Reference

For deeper classification, these Linux `perf` events are essential:

```bash
# CPU-bound indicators
perf stat -e instructions,cycles,cache-references,cache-misses \
          -e branch-instructions,branch-misses \
          -a sleep 10

# Memory-bound indicators  
perf stat -e LLC-loads,LLC-load-misses,LLC-stores,LLC-store-misses \
          -e cycle_activity.stalls_mem_any \
          -e offcore_response.all_data_rd.any_response \
          -a sleep 10

# Combined workload fingerprint
perf stat -e instructions,cycles \
          -e cache-references,cache-misses \
          -e LLC-loads,LLC-load-misses \
          -e cycle_activity.stalls_mem_any \
          -e cycle_activity.stalls_total \
          -a sleep 10
```

**Derived Metrics**:
- `IPC = instructions / cycles`
- `LLC Miss Rate = LLC-load-misses / LLC-loads`  
- `Memory Stall Ratio = cycle_activity.stalls_mem_any / cycles`
- `Total Stall Ratio = cycle_activity.stalls_total / cycles`

---

## 3. Workload Classification Decision Tree

### 3.1 Primary Classification Algorithm

```
                        ┌─────────────────────┐
                        │   Collect Metrics    │
                        │   (5-min window)     │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │  GPU Present AND     │
                   ┌────│  GPU Util > 30%?     │────┐
                   │YES └─────────────────────┘ NO  │
                   │                                 │
          ┌────────▼────────┐               ┌───────▼────────┐
          │  GPU Util > 80% │               │  CPU Util > 70%│
          │  AND GPU Power  │               │  AND IPC > 1.0 │
          │  > 80% TDP?     │               │  AND iowait    │
          │                 │               │  < 10%?        │
          └───┬─────────┬───┘               └──┬──────────┬──┘
           YES│         │NO                  YES│          │NO
              │         │                      │          │
     ┌────────▼──┐  ┌───▼──────────┐  ┌───────▼──┐  ┌───▼──────────┐
     │ GPU-BOUND │  │ GPU-MIXED    │  │ CPU-BOUND│  │  iowait > 20%│
     │           │  │ (check CPU/  │  │          │  │  OR disk_q>4 │
     │           │  │  mem/IO too) │  │          │  │  OR net>70%? │
     └───────────┘  └──────────────┘  └──────────┘  └──┬────────┬──┘
                                                     YES│        │NO
                                                        │        │
                                                ┌───────▼──┐ ┌───▼──────────┐
                                                │ I/O-BOUND│ │ mem_stall    │
                                                │          │ │ > 40% cycles │
                                                │          │ │ OR LLC miss  │
                                                │          │ │ > 10/1K inst?│
                                                └──────────┘ └──┬────────┬──┘
                                                              YES│        │NO
                                                                 │        │
                                                         ┌───────▼──┐ ┌───▼──────┐
                                                         │ MEMORY-  │ │ BALANCED │
                                                         │ BOUND    │ │ /MIXED   │
                                                         └──────────┘ └──────────┘
```

### 3.2 Confidence Scoring

Each classification should include a **confidence score** (0.0 - 1.0):

```python
def classify_workload(metrics: dict) -> tuple[str, float]:
    """
    Returns (workload_type, confidence) based on metric fingerprint.
    
    Confidence is based on how strongly metrics align with a single type.
    Mixed workloads get lower confidence scores.
    """
    scores = {
        'cpu_bound': 0.0,
        'memory_bound': 0.0,
        'io_bound': 0.0,
        'gpu_bound': 0.0,
        'idle': 0.0
    }
    
    # Idle detection (highest priority)
    if metrics['cpu_util'] < 5 and metrics.get('gpu_util', 0) < 5:
        return ('idle', 0.95)
    
    # GPU-bound scoring
    if metrics.get('gpu_util', 0) > 80 and metrics.get('gpu_power_pct', 0) > 80:
        scores['gpu_bound'] = 0.9
    elif metrics.get('gpu_util', 0) > 50:
        scores['gpu_bound'] = 0.5
    
    # CPU-bound scoring
    if metrics['cpu_util'] > 70 and metrics.get('ipc', 0.5) > 1.0:
        scores['cpu_bound'] = 0.8
        if metrics.get('iowait', 0) < 10 and metrics.get('mem_stall_ratio', 0) < 0.2:
            scores['cpu_bound'] = 0.9
    elif metrics['cpu_util'] > 50:
        scores['cpu_bound'] = 0.4
    
    # I/O-bound scoring
    if metrics.get('iowait', 0) > 20 or metrics.get('disk_queue', 0) > 4:
        scores['io_bound'] = 0.8
        if metrics['cpu_util'] < 40:
            scores['io_bound'] = 0.9
    elif metrics.get('iowait', 0) > 10:
        scores['io_bound'] = 0.4
    
    # Memory-bound scoring
    if metrics.get('mem_stall_ratio', 0) > 0.4 and metrics.get('ipc', 1.0) < 0.5:
        scores['memory_bound'] = 0.9
    elif metrics.get('llc_miss_rate', 0) > 0.1:  # >10% miss rate
        scores['memory_bound'] = 0.5
    
    # Select dominant type
    dominant = max(scores, key=scores.get)
    confidence = scores[dominant]
    
    # Reduce confidence if multiple types score high (mixed workload)
    sorted_scores = sorted(scores.values(), reverse=True)
    if sorted_scores[1] > 0.5:  # Second-highest is also significant
        confidence *= 0.7  # Mixed workload penalty
    
    return (dominant, round(confidence, 2))
```

### 3.3 Clustering Feature Vector for A/O Server

The A/O Server should cluster servers using these **normalized features** (all scaled 0.0-1.0):

```python
CLUSTERING_FEATURES = [
    # Primary utilization (4 features)
    'cpu_util_normalized',        # CPU utilization / 100
    'memory_util_normalized',     # Memory used / total
    'disk_io_normalized',         # Current IOPS / max IOPS for device
    'network_util_normalized',    # Current throughput / NIC capacity
    
    # Behavioral indicators (4 features)
    'ipc_normalized',             # IPC / max_ipc_for_architecture (typically ~4.0)
    'iowait_normalized',          # iowait% / 100
    'llc_miss_rate_normalized',   # LLC misses / LLC accesses
    'context_switch_normalized',  # ctx_switches / (cores × 10000)
    
    # GPU (2 features, 0 if no GPU)
    'gpu_util_normalized',        # GPU utilization / 100
    'gpu_power_normalized',       # GPU power / TDP
    
    # Temporal (2 features)
    'util_variance_1h',           # Variance of CPU util over last hour
    'util_trend_1h',              # Linear trend slope of CPU util
]
```

---

## 4. Power Configurations by Workload Type

### 4.1 CPU Power States Reference

Modern x86 processors support two key power management mechanisms:

**P-States (Performance States)** — Active power management via DVFS:
```
P0: Maximum performance (highest frequency + voltage)
P1: Reduced frequency/voltage (typically 80-90% of max)
P2: Further reduced (typically 60-70% of max)
...
Pn: Minimum operational frequency
```

**C-States (Idle States)** — Idle power management:
```
C0:  Active (CPU executing instructions)
C1:  Halt (clock gated, ~1μs wake latency)
C1E: Enhanced Halt (reduced voltage, ~10μs wake)
C3:  Sleep (L1/L2 cache flushed, ~50μs wake)
C6:  Deep Sleep (core voltage near 0, ~100μs wake)
C7:  Deeper Sleep (L2 cache flushed, ~150μs wake)
C8+: Package-level deep sleep (~200μs+ wake)
```

**CPU Frequency Governors** (Linux):
```
performance:  Always max frequency (no DVFS)
powersave:    Always min frequency
ondemand:     Scale based on load (legacy, polling-based)
conservative: Scale gradually (slower ramp-up than ondemand)
schedutil:    Scale based on scheduler utilization (modern, recommended)
```

### 4.2 Optimal Configurations by Workload Type

#### CPU-Bound Workloads

```yaml
power_profile: "cpu_performance"
rationale: >
  CPU-bound workloads are directly limited by clock speed. Reducing 
  frequency has a near-linear impact on performance. DVFS savings are 
  minimal because the CPU is always active (no idle time to exploit).
  
settings:
  cpu_governor: "performance"        # Max frequency at all times
  cpu_min_freq: "max"                # No frequency floor reduction
  turbo_boost: "enabled"             # Allow turbo for burst capacity
  c_states_max: "C1E"               # Shallow idle only (fast wake)
  energy_perf_bias: "performance"    # Intel EPB = 0
  uncore_freq: "max"                 # Keep uncore (LLC, memory controller) fast
  
  # Power savings opportunity: NONE on CPU itself
  # Instead, optimize OTHER subsystems:
  disk_power: "low_power"            # Disk not needed much
  network_power: "moderate"          # Network not bottleneck
  memory_power: "performance"        # Keep memory fast for cache misses
  
estimated_savings: "5-10%"           # From non-CPU subsystem reduction
performance_impact: "< 1%"
```

**Key insight from research**: Rister Machado et al. (J. Supercomputing, Jan 2026) showed that for CPU-bound FaaS workloads, DVFS can still save 10-15% energy by exploiting **micro-idle periods** between function invocations, but for sustained CPU-bound workloads, frequency reduction directly hurts throughput.

#### Memory-Bound Workloads

```yaml
power_profile: "memory_optimized"
rationale: >
  Memory-bound workloads spend most cycles waiting for data from DRAM.
  CPU frequency can be REDUCED significantly because the CPU is stalled
  waiting for memory anyway. This is the highest-opportunity workload
  type for DVFS savings.
  
settings:
  cpu_governor: "schedutil"          # Dynamic scaling
  cpu_max_freq: "70-80% of max"      # Reduce — CPU is stalling anyway
  turbo_boost: "disabled"            # Turbo wastes power during stalls
  c_states_max: "C3"                 # Moderate idle depth
  energy_perf_bias: "balance_power"  # Intel EPB = 8
  uncore_freq: "max"                 # CRITICAL: Keep memory controller fast
  
  # Memory subsystem: KEEP AT MAX
  memory_power: "performance"        # Memory bandwidth is the bottleneck
  memory_interleaving: "enabled"     # Maximize bandwidth across channels
  numa_balancing: "enabled"          # Keep data local to requesting core
  
  disk_power: "moderate"
  network_power: "moderate"
  
estimated_savings: "15-25%"          # Significant CPU power reduction
performance_impact: "< 5%"          # CPU was stalling anyway
```

**Key insight**: Da Costa (HAL, Mar 2025) demonstrated that for memory-bound applications, reducing CPU core frequency by 20-30% results in only 2-5% performance degradation because the CPU spends most time in memory stall cycles. The **uncore frequency** (memory controller, LLC) must remain high.

#### I/O-Bound Workloads

```yaml
power_profile: "io_optimized"
rationale: >
  I/O-bound workloads spend most time waiting for disk or network.
  CPU frequency can be AGGRESSIVELY reduced. Deep C-states can be
  enabled because the CPU has long idle periods between I/O completions.
  This is the BEST workload type for power savings.
  
settings:
  cpu_governor: "powersave"          # Minimum frequency when idle
  cpu_max_freq: "50-60% of max"      # Aggressive reduction
  turbo_boost: "disabled"            # Not needed
  c_states_max: "C6"                 # Deep sleep during I/O waits
  energy_perf_bias: "power"          # Intel EPB = 15
  uncore_freq: "min"                 # Can reduce — not memory-bound
  
  # I/O subsystem: KEEP PERFORMANT
  disk_power: "performance"          # Disk is the bottleneck
  disk_scheduler: "mq-deadline"      # Optimize I/O scheduling
  network_power: "performance"       # If network-I/O bound
  
  memory_power: "low_power"          # Memory not bottleneck
  
estimated_savings: "20-35%"          # Major CPU power reduction
performance_impact: "< 3%"          # CPU was idle waiting for I/O
```

**Key insight**: Parikh et al. (arXiv:2601.11935) showed that I/O-bound ETL workloads achieved the highest energy savings (up to 20%) when CPU frequency scaling was combined with workload consolidation, because idle hosts could be fully powered down.

#### GPU-Bound Workloads

```yaml
power_profile: "gpu_optimized"
rationale: >
  GPU-bound workloads concentrate power in the GPU. The CPU acts as a
  data feeder and can often be reduced. GPU power management via power
  capping and clock management offers significant savings with
  controlled performance impact.
  
settings:
  # CPU settings (data feeder role)
  cpu_governor: "schedutil"          # Dynamic — CPU bursts during data prep
  cpu_max_freq: "60-80% of max"      # Reduce when GPU is computing
  turbo_boost: "disabled"            # Save power on CPU side
  c_states_max: "C3"                 # Moderate idle depth
  
  # GPU settings (primary compute)
  gpu_power_limit: "80-90% of TDP"   # Power capping — best lever
  gpu_clock_limit: "85-95% of max"   # Slight frequency reduction
  gpu_memory_clock: "max"            # Keep VRAM bandwidth high
  gpu_persistence_mode: "enabled"    # Avoid cold-start overhead
  
  # For inference specifically:
  gpu_power_limit_inference: "60-70% of TDP"  # Much lower for inference
  gpu_clock_limit_inference: "70-80% of max"
  
  memory_power: "performance"        # Feed GPU fast
  pcie_power: "performance"          # Keep host-device link fast
  
estimated_savings_training: "10-20%"
estimated_savings_inference: "25-40%"
performance_impact_training: "5-10%"
performance_impact_inference: "< 5%"
```

**Key insight**: Spaan et al. (arXiv:2601.08539, Jan 2026) "Reducing Compute Waste in LLMs through Kernel-Level DVFS" showed that **kernel-level** GPU frequency scaling during LLM inference can save 15-30% energy by reducing GPU frequency during memory-bound attention kernels while keeping it high during compute-bound FFN kernels. This is the frontier of GPU power optimization.

#### Idle / Zombie Servers

```yaml
power_profile: "idle_aggressive"
rationale: >
  Idle servers consume 30-60% of peak power while doing NO useful work.
  Lawrence Berkeley National Lab estimates 20-30% of data center servers
  are "zombies" — running but serving no production workload.
  This is the SINGLE LARGEST energy waste opportunity.
  
settings:
  # Immediate actions (< 1 hour idle)
  cpu_governor: "powersave"
  cpu_max_freq: "minimum"
  c_states_max: "C8"                 # Deepest available
  turbo_boost: "disabled"
  uncore_freq: "min"
  
  # Extended idle actions (> 1 hour idle)
  action: "consolidate_and_suspend"
  migrate_vms: true                  # Move any remaining VMs
  target_state: "S3_suspend"         # Suspend to RAM
  
  # Deep idle actions (> 24 hours idle)
  action: "power_off"
  wake_on_lan: "enabled"             # Can be woken remotely
  
estimated_savings: "60-95%"          # Massive savings
performance_impact: "N/A"           # No workload to impact
```

### 4.3 Power Savings Summary Table

| Workload Type | CPU Freq | C-States | Turbo | GPU Power | Est. Savings | Perf Impact |
|---|---|---|---|---|---|---|
| **CPU-Bound** | Max | C1E max | ON | N/A | 5-10% | < 1% |
| **Memory-Bound** | 70-80% | C3 max | OFF | N/A | 15-25% | < 5% |
| **I/O-Bound** | 50-60% | C6 max | OFF | N/A | 20-35% | < 3% |
| **GPU-Bound (Train)** | 60-80% | C3 max | OFF | 80-90% TDP | 10-20% | 5-10% |
| **GPU-Bound (Infer)** | 50-70% | C3 max | OFF | 60-70% TDP | 25-40% | < 5% |
| **Idle** | Min | C8 max | OFF | Off/Min | 60-95% | N/A |
| **Balanced/Mixed** | schedutil | C3 max | Auto | Auto | 10-15% | < 5% |

---

## 5. Idle & Zombie Server Detection

### 5.1 The Zombie Server Problem

**Scale of the problem**: Lawrence Berkeley National Laboratory (LBNL, June 2024) published guidance identifying that **20-30% of data center servers are zombies** — powered on, consuming electricity, but performing no useful work. Industry studies consistently show **30-40% of cloud spending** goes to idle or underutilized resources.

### 5.2 Detection Criteria

A server is classified as **idle** when ALL of the following are true over a sustained period:

```python
IDLE_DETECTION_CRITERIA = {
    'cpu_util': {'threshold': 5.0, 'operator': '<'},      # < 5% CPU
    'network_in_bytes': {'threshold': 1000, 'operator': '<'},  # < 1KB/s
    'network_out_bytes': {'threshold': 1000, 'operator': '<'}, # < 1KB/s  
    'disk_iops': {'threshold': 10, 'operator': '<'},       # < 10 IOPS
    'active_connections': {'threshold': 5, 'operator': '<'},# < 5 connections
    'evaluation_period': '7_days',                          # Sustained period
}
```

A server is classified as a **zombie** when:
- Meets idle criteria for > 30 days
- No scheduled jobs in the job scheduler
- No DNS records pointing to it (or DNS records exist but no traffic)
- No recent SSH logins (> 30 days)
- Not tagged as "standby" or "disaster recovery"

### 5.3 Graduated Response

```
┌──────────────────────────────────────────────────────────────┐
│                 IDLE SERVER RESPONSE LADDER                   │
├──────────┬───────────────────────────────────────────────────┤
│ Duration │ Action                                            │
├──────────┼───────────────────────────────────────────────────┤
│ 0-15 min │ Normal — workloads have natural pauses            │
│ 15-60min │ ALERT: Apply aggressive power saving profile      │
│ 1-4 hrs  │ WARN: Reduce to minimum power state               │
│ 4-24 hrs │ ESCALATE: Notify ops, prepare for consolidation   │
│ 1-7 days │ CONSOLIDATE: Migrate any VMs, suspend server      │
│ 7-30 days│ REVIEW: Flag for decommission review              │
│ 30+ days │ ZOMBIE: Recommend power-off or decommission       │
└──────────┴───────────────────────────────────────────────────┘
```

### 5.4 False Positive Prevention

Critical: avoid powering down servers that are idle for a reason:

```python
IDLE_EXCLUSIONS = [
    'disaster_recovery',      # DR standby servers
    'scheduled_batch',        # Waiting for nightly batch jobs
    'auto_scaling_reserve',   # Pre-provisioned for scale-out
    'maintenance_window',     # Temporarily idle during maintenance
    'newly_provisioned',      # < 48 hours since provisioning
]
```

---

## 6. Time-of-Day Patterns

### 6.1 Diurnal Workload Patterns

Most data centers exhibit predictable **diurnal (24-hour) patterns**:

```
Typical Web/Application Server Load Pattern:

100%│                    ╭──────╮
    │                 ╭──╯      ╰──╮
 80%│              ╭──╯              ╰──╮
    │           ╭──╯                    ╰──╮
 60%│        ╭──╯                          ╰──╮
    │     ╭──╯                                ╰──╮
 40%│  ╭──╯                                      ╰──╮
    │──╯                                              ╰──
 20%│                                                    
    │
  0%├──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┤
    0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23
                                Hour of Day (Local Time)
    
    ◄─── Off-Peak ───►◄────── Peak Hours ──────►◄─── Evening ──►◄─ Night ─►
```

### 6.2 Exploitable Patterns

| Pattern | Typical Timing | Optimization Opportunity |
|---|---|---|
| **Night trough** | 00:00-06:00 local | Consolidate VMs, power down servers, run batch jobs |
| **Morning ramp** | 06:00-09:00 local | Pre-warm servers, scale out proactively |
| **Business peak** | 09:00-17:00 local | Performance mode, all servers active |
| **Evening decline** | 17:00-22:00 local | Begin consolidation, reduce power profiles |
| **Weekend trough** | Sat-Sun all day | Major consolidation opportunity (30-50% less load) |
| **Monthly patterns** | End of month | Financial/reporting workloads spike |
| **Seasonal patterns** | Holiday periods | Retail spikes, enterprise troughs |

### 6.3 Time-Aware Power Strategies

```python
def get_time_aware_power_profile(
    base_profile: str,
    current_hour: int,
    day_of_week: int,  # 0=Monday
    historical_load: float  # Average load at this time
) -> dict:
    """
    Adjust power profile based on time-of-day patterns.
    """
    adjustments = {}
    
    # Weekend adjustment
    if day_of_week >= 5:  # Saturday, Sunday
        adjustments['cpu_max_freq_multiplier'] = 0.8
        adjustments['consolidation_threshold'] = 0.3  # More aggressive
    
    # Night trough (00:00-06:00)
    if 0 <= current_hour < 6:
        adjustments['cpu_max_freq_multiplier'] = 0.7
        adjustments['c_states_max'] = 'C6'
        adjustments['consolidation_threshold'] = 0.25
        adjustments['batch_scheduling'] = True  # Good time for batch
    
    # Morning ramp (06:00-09:00)
    elif 6 <= current_hour < 9:
        adjustments['pre_warm_servers'] = True
        adjustments['scale_out_buffer'] = 1.2  # 20% headroom
    
    # Peak hours (09:00-17:00)
    elif 9 <= current_hour < 17:
        adjustments['cpu_max_freq_multiplier'] = 1.0  # Full performance
        adjustments['consolidation_threshold'] = 0.7  # Conservative
    
    # Evening decline (17:00-22:00)
    elif 17 <= current_hour < 22:
        adjustments['cpu_max_freq_multiplier'] = 0.85
        adjustments['consolidation_threshold'] = 0.5
    
    # Late night (22:00-00:00)
    else:
        adjustments['cpu_max_freq_multiplier'] = 0.75
        adjustments['consolidation_threshold'] = 0.35
    
    return adjustments
```

### 6.4 Carbon-Aware Temporal Shifting

A cutting-edge approach from Sun et al. (arXiv:2602.23935, Feb 2026) and Sukprasert et al. (UMass Amherst, 2023): shift **deferrable workloads** to times when the electrical grid has lower carbon intensity:

```
Grid Carbon Intensity (gCO2/kWh) — Example Day:

600│  ╭╮
   │ ╭╯╰╮                                    ╭╮
500│╭╯   ╰╮                                 ╭╯╰╮
   │╯     ╰╮                               ╭╯   ╰╮
400│        ╰╮                             ╭╯     ╰
   │         ╰╮                           ╭╯
300│          ╰╮         ╭──╮            ╭╯
   │           ╰╮      ╭╯  ╰╮          ╭╯
200│            ╰╮    ╭╯    ╰╮        ╭╯
   │             ╰──╮╭╯      ╰──────╮╭╯
100│                ╰╯    SOLAR      ╰╯
   │                      PEAK
  0├──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┬──┤
   0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23

   ◄── High Carbon ──►◄── Low Carbon (Solar) ──►◄── High Carbon ──►
   
   Strategy: Shift batch/training jobs to 10:00-15:00 solar window
```

**Workload categories for temporal shifting**:
- **Deferrable**: Batch jobs, backups, ML training, ETL — can be shifted hours
- **Flexible**: Development/test workloads — can be shifted within SLA
- **Latency-sensitive**: User-facing APIs — cannot be shifted
- **Real-time**: Trading, monitoring — must run immediately

---

## 7. ML-Based Workload Prediction

### 7.1 Why Prediction Matters

Reactive optimization (respond after detecting workload change) introduces latency. **Proactive optimization** (predict workload and pre-configure) enables:
- Pre-warming servers before demand spikes
- Pre-consolidating before demand drops
- Smoother power transitions (avoid oscillation)
- Better SLA compliance during transitions

### 7.2 Prediction Approaches

#### Time-Series Forecasting (Recommended Starting Point)

```python
# Workload prediction using historical patterns
# Based on Le Duc et al. (Electronics, Aug 2025) methodology

PREDICTION_FEATURES = {
    'temporal': [
        'hour_of_day',           # 0-23 (cyclical encoding)
        'day_of_week',           # 0-6 (cyclical encoding)
        'day_of_month',          # 1-31
        'is_weekend',            # Boolean
        'is_holiday',            # Boolean
        'minutes_since_midnight' # Continuous
    ],
    'historical': [
        'cpu_util_1h_ago',       # Same metric, 1 hour ago
        'cpu_util_24h_ago',      # Same metric, 24 hours ago
        'cpu_util_7d_ago',       # Same metric, 7 days ago
        'cpu_util_rolling_mean_1h',  # Rolling average
        'cpu_util_rolling_std_1h',   # Rolling std (volatility)
    ],
    'workload': [
        'active_connections',
        'request_rate',
        'queue_depth',
    ]
}

PREDICTION_TARGETS = [
    'cpu_util_15min_ahead',      # 15-minute forecast
    'cpu_util_1h_ahead',         # 1-hour forecast
    'cpu_util_4h_ahead',         # 4-hour forecast
    'workload_type_1h_ahead',    # Classification forecast
]
```

#### Model Selection Hierarchy

| Model | Complexity | Accuracy | Training Data Needed | Best For |
|---|---|---|---|---|
| **Exponential Smoothing** | Low | Moderate | 2 weeks | Stable, periodic workloads |
| **ARIMA/SARIMA** | Low-Med | Good | 4 weeks | Seasonal patterns |
| **Gradient Boosting (XGBoost)** | Medium | Very Good | 4-8 weeks | Feature-rich prediction |
| **LSTM/GRU** | High | Excellent | 8+ weeks | Complex temporal patterns |
| **Transformer** | Very High | Excellent | 12+ weeks | Multi-variate, long-range |

**Recommendation for ZON Radiance**: Start with **Gradient Boosting (XGBoost/LightGBM)** — it provides excellent accuracy with moderate complexity and handles the mixed feature types (temporal + historical + workload) well. Graduate to LSTM only if XGBoost accuracy is insufficient.

### 7.3 Prediction-Driven Optimization Loop

```
┌─────────────┐     ┌──────────────┐     ┌──────────────────┐
│ Collect      │────▶│ Predict      │────▶│ Pre-configure    │
│ Current      │     │ Next 15min   │     │ Power Profile    │
│ Metrics      │     │ Workload     │     │ for Predicted    │
│              │     │ Type + Load  │     │ Workload         │
└─────────────┘     └──────────────┘     └────────┬─────────┘
       ▲                                           │
       │            ┌──────────────┐               │
       │            │ Compare      │               │
       └────────────│ Prediction   │◀──────────────┘
                    │ vs Actual    │
                    │ (feedback)   │
                    └──────────────┘
```

### 7.4 Handling Prediction Uncertainty

```python
def apply_predicted_profile(
    predicted_type: str,
    confidence: float,
    current_type: str
) -> str:
    """
    Apply power profile based on prediction confidence.
    Conservative: only change if confident.
    """
    if confidence > 0.8:
        # High confidence: apply predicted profile immediately
        return predicted_type
    elif confidence > 0.6:
        # Medium confidence: apply a blended profile
        return f"blend_{current_type}_{predicted_type}"
    else:
        # Low confidence: stay with current profile
        return current_type
```

---

## 8. Academic Foundations

### 8.1 Key Papers

| Paper | Year | Key Contribution | Relevance to ZON Radiance |
|---|---|---|---|
| **Parikh et al.** "Big Data Workload Profiling for Energy-Aware Cloud Resource Management" (arXiv:2601.11935) | 2026 | Workload profiling vector W_i = (c,m,d,n); 15-20% energy savings with SLA compliance | Direct methodology for A/O Server clustering |
| **Spaan et al.** "Reducing Compute Waste in LLMs through Kernel-Level DVFS" (arXiv:2601.08539) | 2026 | Kernel-level GPU DVFS for LLM inference; phase-aware frequency scaling | GPU workload optimization for E-RAD |
| **Sun et al.** "Green or Fast? Learning to Balance Cold Starts and Idle Carbon" (arXiv:2602.23935) | 2026 | RL-based keep-alive optimization; 51.69% cold start reduction + 77.08% idle carbon reduction | Carbon-aware temporal optimization |
| **Rister Machado et al.** "Energy-aware DVFS-driven workload provisioning in heterogeneous cloud FaaS" (J. Supercomputing) | 2026 | DVFS for heterogeneous FaaS; workload-aware frequency selection | DVFS strategy selection per workload type |
| **Molka et al.** "Detecting Memory-Boundedness with Hardware Performance Counters" (ICPE 2017) | 2017 | Memory bandwidth + stall cycles as reliable memory-bound indicators | Hardware counter-based classification |
| **Da Costa** "Hardware and application aware performance, power and energy models" (HAL) | 2025 | DVFS power models for HPC; application-aware frequency selection | Power model calibration |
| **Arroba et al.** "DVFS-aware dynamic consolidation of VMs for energy efficient cloud data centers" (CCPE) | 2017 | Combined DVFS + VM consolidation; 20-30% energy savings | Consolidation strategy |
| **Le Duc et al.** "Workload Prediction for Proactive Resource Allocation" (Electronics) | 2025 | Hybrid LSTM-GRU for workload prediction; 24h forecast | ML prediction methodology |
| **Larsson et al.** "Workload Buoyancy: Keeping Apps Afloat by Identifying Shared Resource Bottlenecks" (arXiv:2602.22852) | 2026 | Multi-tenant bottleneck identification beyond simple CPU util | Noisy-neighbor detection for clustering |
| **LBNL** "Guidance on Identifying Zombie Servers in Data Centers" | 2024 | 20-30% of servers are zombies; detection methodology | Idle/zombie detection criteria |
| **Wu** "Multi-Objective Deep RL for Dynamic Task Scheduling Under Time-of-Use Electricity Price" (Electronics) | 2026 | RL for time-of-use price optimization in cloud DCs | Time-aware scheduling |
| **Abad et al.** "Efficient Server Consolidation through Transformer-based and Conventional Applications" (ICS 2025) | 2025 | LLM inference profiling on CPUs; backend bottleneck analysis | Mixed workload consolidation |

### 8.2 Key Findings Summary

1. **Workload profiling enables 15-20% energy savings** without SLA violations (Parikh et al. 2026)
2. **Memory-bound workloads benefit most from DVFS** — 20-30% CPU frequency reduction with < 5% performance impact (Da Costa 2025)
3. **I/O-bound workloads benefit most from consolidation** — idle hosts can be powered down (Arroba et al. 2017)
4. **GPU inference workloads can save 25-40%** through power capping at 60-70% TDP (Spaan et al. 2026)
5. **Zombie servers waste 20-30% of data center energy** (LBNL 2024)
6. **Carbon-aware temporal shifting can reduce emissions by 30-50%** for deferrable workloads (Sukprasert et al. 2023)
7. **RL-based optimization outperforms static policies** by 50%+ on cold-start/carbon tradeoffs (Sun et al. 2026)

---

## 9. Implementation Guidance for ZON Radiance

### 9.1 A/O Server: Clustering Integration

The A/O Server should implement workload classification as a **pre-clustering step**:

```
┌─────────────────────────────────────────────────────────────┐
│                    A/O SERVER PIPELINE                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. COLLECT: Gather metrics from all probes                  │
│     └─▶ Build workload fingerprint vector per server         │
│                                                              │
│  2. CLASSIFY: Apply decision tree (Section 3.1)              │
│     └─▶ Label each server: cpu/mem/io/gpu/idle/mixed         │
│     └─▶ Assign confidence score                              │
│                                                              │
│  3. CLUSTER: Group servers by behavior similarity            │
│     └─▶ Use classification as a feature (not sole basis)     │
│     └─▶ K-means or DBSCAN on fingerprint vectors             │
│     └─▶ Clusters naturally align with workload types         │
│                                                              │
│  4. PROFILE: Assign power profile per cluster                │
│     └─▶ Map cluster → workload type → power config           │
│     └─▶ Apply time-of-day adjustments                        │
│                                                              │
│  5. PREDICT: Forecast next-period workload type              │
│     └─▶ Pre-configure power profiles proactively             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 9.2 E-RAD: Optimization Selection Logic

E-RAD should use workload classification to select optimization strategies:

```python
OPTIMIZATION_STRATEGY_MAP = {
    'cpu_bound': {
        'primary': ['optimize_non_cpu_subsystems', 'consolidate_underutilized'],
        'secondary': ['schedule_during_low_carbon'],
        'avoid': ['reduce_cpu_frequency'],  # Would hurt performance
    },
    'memory_bound': {
        'primary': ['reduce_cpu_frequency', 'disable_turbo_boost'],
        'secondary': ['optimize_numa_placement', 'consolidate_similar'],
        'avoid': ['reduce_uncore_frequency'],  # Would hurt memory bandwidth
    },
    'io_bound': {
        'primary': ['aggressive_cpu_dvfs', 'enable_deep_cstates', 'consolidate'],
        'secondary': ['schedule_batch_offpeak', 'optimize_io_scheduler'],
        'avoid': ['reduce_disk_power', 'reduce_network_power'],
    },
    'gpu_bound': {
        'primary': ['gpu_power_capping', 'reduce_cpu_for_gpu_workloads'],
        'secondary': ['kernel_level_gpu_dvfs', 'optimize_pcie_power'],
        'avoid': ['reduce_gpu_memory_clock'],  # Would hurt bandwidth
    },
    'idle': {
        'primary': ['maximum_power_savings', 'consolidate_and_suspend'],
        'secondary': ['flag_for_decommission_review'],
        'avoid': ['any_performance_optimization'],  # No workload to optimize
    },
    'balanced': {
        'primary': ['moderate_dvfs', 'schedutil_governor'],
        'secondary': ['time_aware_adjustments', 'consolidation_during_troughs'],
        'avoid': ['aggressive_single_dimension_optimization'],
    },
}
```

### 9.3 Probe Requirements

For workload classification, probes must collect these metrics at minimum:

```yaml
required_metrics:
  # Collected every 30 seconds
  high_frequency:
    - cpu_utilization_per_core    # Per-core CPU %
    - memory_utilization          # Total memory %
    - disk_iops_read              # Read IOPS
    - disk_iops_write             # Write IOPS
    - disk_throughput_read_mbps   # Read MB/s
    - disk_throughput_write_mbps  # Write MB/s
    - network_rx_bytes            # Network receive bytes/s
    - network_tx_bytes            # Network transmit bytes/s
    - iowait_percent              # CPU iowait %
    - gpu_utilization             # GPU % (if present)
    - gpu_power_watts             # GPU power (if present)
    
  # Collected every 5 minutes (hardware counters — higher overhead)
  medium_frequency:
    - instructions_per_cycle      # IPC from perf counters
    - llc_miss_rate               # Last-level cache miss ratio
    - context_switches_per_sec    # Context switch rate
    - memory_bandwidth_utilization # Memory bus utilization %
    
  # Collected every 15 minutes (derived/aggregated)
  low_frequency:
    - cpu_util_variance_1h        # Utilization stability
    - cpu_util_trend_1h           # Utilization direction
    - workload_classification     # Computed classification
    - classification_confidence   # Confidence score
    - active_connections          # Network connections
    - process_count               # Running processes
```

### 9.4 Recommended Implementation Phases

```
Phase 1: Basic Classification (Week 1-2)
├── Implement CPU/IO/Idle detection using basic metrics
├── cpu_util, iowait, disk_iops, network_throughput
├── Simple threshold-based decision tree
└── Apply conservative power profiles

Phase 2: Hardware Counter Integration (Week 3-4)
├── Add IPC, LLC miss rate, memory stall detection
├── Enable memory-bound classification
├── Refine thresholds based on fleet data
└── Add confidence scoring

Phase 3: GPU Support (Week 5-6)
├── Integrate nvidia-smi / DCGM metrics
├── GPU-bound classification
├── GPU power capping optimization
└── Training vs inference detection

Phase 4: Prediction (Week 7-10)
├── Collect 4+ weeks of classified data
├── Train XGBoost workload predictor
├── Implement proactive profile switching
└── Add time-of-day adjustments

Phase 5: Advanced (Week 11+)
├── Carbon-aware temporal shifting
├── RL-based optimization (per Sun et al. 2026)
├── Cross-cluster knowledge transfer (E-RAD)
└── Continuous model retraining
```

---

## Appendix A: Linux Commands Quick Reference

```bash
# === CPU Metrics ===
# Overall CPU utilization
mpstat -P ALL 1 5

# CPU frequency and C-state residency
turbostat --interval 5

# Set CPU governor
cpupower frequency-set -g schedutil

# Set max frequency (example: 2.4 GHz)
cpupower frequency-set -u 2400MHz

# === Memory Metrics ===
# Memory utilization
free -m

# NUMA statistics
numastat -m

# === Disk Metrics ===
# Disk I/O statistics
iostat -xz 1 5

# === Network Metrics ===
# Network throughput
sar -n DEV 1 5

# === Hardware Performance Counters ===
# IPC and cache metrics
perf stat -e instructions,cycles,cache-references,cache-misses -a sleep 10

# Memory stall detection
perf stat -e cycle_activity.stalls_mem_any,cycles -a sleep 10

# === GPU Metrics (NVIDIA) ===
# GPU utilization and power
nvidia-smi --query-gpu=utilization.gpu,utilization.memory,power.draw,power.limit \
           --format=csv -l 5

# GPU frequency
nvidia-smi --query-gpu=clocks.current.graphics,clocks.max.graphics \
           --format=csv -l 5

# Set GPU power limit (example: 250W)
nvidia-smi -pl 250

# === Combined Monitoring ===
# All-in-one system monitoring
dstat -tcmdn --disk-util 5
```

## Appendix B: Power Savings Estimation Formula

For estimating power savings from DVFS:

```
P_dynamic = C × V² × f

Where:
  C = capacitance (constant for given hardware)
  V = voltage
  f = frequency

Since V scales roughly linearly with f:
  P_dynamic ∝ f³

Therefore:
  Reducing frequency by 20% → Power reduction ≈ 1 - 0.8³ = 49% of dynamic power
  Reducing frequency by 30% → Power reduction ≈ 1 - 0.7³ = 66% of dynamic power

But total server power = P_static + P_dynamic
  P_static ≈ 30-60% of total (varies by server)
  
Realistic savings:
  20% freq reduction → 15-25% total power savings (memory-bound)
  30% freq reduction → 20-35% total power savings (I/O-bound)
  
Note: These are theoretical maximums. Actual savings depend on:
  - Static vs dynamic power ratio of specific hardware
  - Workload sensitivity to frequency
  - Cooling overhead changes
  - Power supply efficiency curve
```

## Appendix C: Glossary

| Term | Definition |
|---|---|
| **DVFS** | Dynamic Voltage and Frequency Scaling — adjusting CPU voltage and clock speed |
| **IPC** | Instructions Per Cycle — measure of CPU efficiency |
| **LLC** | Last-Level Cache — shared cache closest to main memory |
| **TDP** | Thermal Design Power — maximum sustained power for a processor |
| **C-State** | CPU idle power state (C0=active, C1-C8=progressively deeper sleep) |
| **P-State** | CPU performance state (P0=max performance, Pn=min) |
| **RAPL** | Running Average Power Limit — Intel's power measurement/capping interface |
| **DCGM** | Data Center GPU Manager — NVIDIA's GPU monitoring/management tool |
| **EPB** | Energy Performance Bias — Intel hint register (0=performance, 15=power) |
| **Uncore** | CPU components outside cores: LLC, memory controller, interconnect |
| **Zombie Server** | Server that is powered on but performing no useful work |
| **SLA** | Service Level Agreement — performance guarantee |
| **Noisy Neighbor** | Co-located workload that degrades another's performance |

---

*This document is a living reference. Update as new research emerges and as ZON Radiance fleet data validates or refines the thresholds and strategies described here.*
