# Server Optimization Knowledge Corpus

## The Definitive Reference for ZON Radiance Energy Optimization

> **Purpose**: Comprehensive knowledge base for E-RAD learning and optimizer decision-making  
> **Version**: 1.0  
> **Last Updated**: March 5, 2026  
> **Status**: ACTIVE  
> **Sources**: Academic research, industry standards, vendor documentation, production case studies

---

## Table of Contents

1. [CPU Power Management](#1-cpu-power-management)
2. [GPU Power Management](#2-gpu-power-management)
3. [Data Center Energy Efficiency Standards](#3-data-center-energy-efficiency-standards)
4. [Workload Classification & Detection](#4-workload-classification--detection)
5. [A/B Testing & Statistical Validation](#5-ab-testing--statistical-validation)
6. [Optimization Decision Framework](#6-optimization-decision-framework)
7. [Quick Reference Tables](#7-quick-reference-tables)

---

# 1. CPU Power Management

## 1.1 Linux CPU Governors

CPU governors control how the processor scales frequency based on demand.

### Available Governors

| Governor | Behavior | Best For | Energy Savings |
|----------|----------|----------|----------------|
| **performance** | Always max frequency | Latency-critical workloads | 0% (baseline) |
| **powersave** | Always min frequency | Idle/low-utilization servers | 15-40% |
| **ondemand** | Scales up quickly, down slowly | General purpose | 10-20% |
| **conservative** | Scales up/down gradually | Steady workloads | 15-25% |
| **schedutil** | Kernel scheduler-driven (modern) | Modern kernels (4.7+) | 10-20% |

### Governor Selection Decision Tree

```
                    ┌─────────────────────────────────┐
                    │ Is latency-critical (SLO < 10ms)?│
                    └───────────────┬─────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                   YES                             NO
                    │                               │
                    ▼                               ▼
            ┌───────────────┐           ┌─────────────────────────┐
            │  performance  │           │ Is CPU utilization < 20%?│
            └───────────────┘           └───────────────┬─────────┘
                                                        │
                                        ┌───────────────┴───────────────┐
                                        │                               │
                                       YES                             NO
                                        │                               │
                                        ▼                               ▼
                                ┌───────────────┐           ┌─────────────────────┐
                                │   powersave   │           │ Is workload steady? │
                                └───────────────┘           └───────────┬─────────┘
                                                                        │
                                                        ┌───────────────┴───────────────┐
                                                        │                               │
                                                       YES                             NO
                                                        │                               │
                                                        ▼                               ▼
                                                ┌───────────────┐               ┌───────────────┐
                                                │ conservative  │               │   schedutil   │
                                                └───────────────┘               └───────────────┘
```

### Commands

```bash
# Check current governor
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor

# Set governor for all CPUs
for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    echo "powersave" > $cpu
done

# Using cpupower (recommended)
cpupower frequency-set -g powersave

# Check available governors
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
```

### E-RAD Integration

| Metric | Threshold | Recommended Governor |
|--------|-----------|---------------------|
| CPU utilization | < 10% | powersave |
| CPU utilization | 10-50% | schedutil |
| CPU utilization | > 50% + steady | conservative |
| CPU utilization | > 50% + bursty | schedutil |
| Latency-critical | Any | performance |

---

## 1.2 P-States and C-States

### P-States (Performance States)

P-states control CPU frequency and voltage while the CPU is active.

| P-State | Meaning | Frequency | Power |
|---------|---------|-----------|-------|
| P0 | Maximum performance | Max | Highest |
| P1 | Slightly reduced | 90% max | High |
| P2-Pn | Progressively reduced | Decreasing | Decreasing |

**Intel P-State Driver** (intel_pstate):
```bash
# Check if intel_pstate is active
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver

# Set maximum frequency percentage (EPP - Energy Performance Preference)
echo 50 > /sys/devices/system/cpu/intel_pstate/max_perf_pct

# Energy Performance Bias (0=performance, 15=power saving)
# Available values: performance, balance_performance, balance_power, power
echo "balance_power" > /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference
```

### C-States (Idle States)

C-states control power consumption when CPU cores are idle.

| C-State | Name | Description | Wake Latency | Power Savings |
|---------|------|-------------|--------------|---------------|
| C0 | Active | CPU executing | 0 | 0% |
| C1 | Halt | Clock stopped | ~1 μs | 30% |
| C1E | Enhanced Halt | Reduced voltage | ~10 μs | 40% |
| C3 | Sleep | L1/L2 flushed | ~100 μs | 60% |
| C6 | Deep Sleep | State saved, power gated | ~200 μs | 80% |
| C7+ | Deeper states | Maximum savings | ~300+ μs | 85%+ |

**C-State Management**:
```bash
# Check available C-states
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name

# Disable a specific C-state (e.g., C6)
echo 1 > /sys/devices/system/cpu/cpu0/cpuidle/state4/disable

# Check current C-state usage
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage

# Kernel parameter to limit C-states
# Add to GRUB: intel_idle.max_cstate=2
```

### E-RAD C-State Guidance

| Workload Type | Recommended C-States | Rationale |
|---------------|---------------------|-----------|
| Latency-critical (<1ms) | C0-C1 only | Minimize wake latency |
| Web servers (<10ms SLO) | C0-C3 | Balance latency/power |
| Batch processing | All (C0-C7+) | Maximum savings |
| Idle servers | All (C0-C7+) | Maximum savings |

---

## 1.3 Quantified Energy Savings

### Research-Backed Numbers

| Optimization | Typical Savings | Source |
|--------------|-----------------|--------|
| powersave on idle servers | 15-40% | Multiple studies |
| schedutil vs ondemand | 5-10% | Linux kernel benchmarks |
| Deeper C-states enabled | 10-30% | Intel documentation |
| DVFS (Dynamic Voltage/Frequency) | 20-50% | Academic literature |
| Combined CPU optimizations | 25-50% | Google/Facebook case studies |

### Production Case Studies

**Google (2014)**:
- Implemented server-level power capping
- Achieved 15% power reduction with <2% performance impact
- Used predictive models to anticipate load

**Facebook (2016)**:
- Autoscale + DVFS combination
- 10-20% power savings during low-traffic periods
- Per-server power budgets

---

# 2. GPU Power Management

## 2.1 NVIDIA GPU Management

### Power Limit Control

```bash
# Check current power limit
nvidia-smi -q -d POWER

# Set power limit (in watts) - requires root
nvidia-smi -pl 200  # Set to 200W

# Set power limit for specific GPU
nvidia-smi -i 0 -pl 200

# Query supported power range
nvidia-smi -q -d POWER | grep "Power Limit"
```

### Power Limit Guidelines

| GPU State | Recommended Power Limit | Expected Impact |
|-----------|------------------------|-----------------|
| Idle (0-10% util) | 50-60% of TDP | 40-50% power savings |
| Light load (10-50%) | 70-80% of TDP | 20-30% power savings |
| Heavy load (50-90%) | 90-100% of TDP | Minimal savings |
| Full load (>90%) | 100% of TDP | Don't limit |

### Persistence Mode

```bash
# Enable persistence mode (recommended for servers)
nvidia-smi -pm 1

# Check persistence mode status
nvidia-smi -q | grep "Persistence Mode"
```

**Why Persistence Mode Matters**:
- Without: GPU driver unloads between jobs → high restart latency
- With: Driver stays loaded → faster job starts, stable power management
- **Always enable for production servers**

### Clock Management

```bash
# Lock clocks to specific frequency (for consistent performance)
nvidia-smi -lgc 1200,1200  # Lock to 1200 MHz

# Reset to default (auto-scaling)
nvidia-smi -rgc

# Application clock settings
nvidia-smi -ac 5001,1590  # Set memory,graphics clocks

# Query available clocks
nvidia-smi -q -d SUPPORTED_CLOCKS
```

### E-RAD GPU Optimization Matrix

| GPU Utilization | Memory Bandwidth | Recommended Action | Expected Savings |
|-----------------|------------------|-------------------|------------------|
| <10% | <10% | Power limit to 50% TDP | 40-50% |
| 10-30% | Any | Power limit to 70% TDP | 20-30% |
| 30-70% | <50% | Power limit to 85% TDP | 10-15% |
| >70% | Any | No limit | 0% |

---

## 2.2 AMD GPU Management (ROCm)

```bash
# List GPUs
rocm-smi -a

# Set power cap (in watts)
rocm-smi --setpoweroverdrive 200

# Check current power
rocm-smi --showpower

# Set fan speed (percentage)
rocm-smi --setfan 70

# Reset to defaults
rocm-smi --resetfans
rocm-smi --resetpoweroverdrive
```

---

## 2.3 GPU Power Capping Research

### Key Findings

**MIT Study (2021)** - Power Capping for DNN Training:
- 20% power reduction possible with <5% training time increase
- Sweet spot at 80-90% of TDP for most workloads
- Memory-bound workloads more tolerant of power capping

**NVIDIA Research (2020)** - Data Center GPU Efficiency:
- 30W reduction per GPU with minimal performance impact
- Persistence mode essential for consistent measurements
- Temperature affects power efficiency (cooler = more efficient)

### Safe Power Capping Rules

```
IF gpu_utilization < 20% AND gpu_memory_used < 20%:
    SAFE to reduce power limit to 50-60%
    
ELIF gpu_utilization < 50% OR gpu_memory_bandwidth < 50%:
    SAFE to reduce power limit to 70-80%
    
ELIF training_job AND not_final_epoch:
    CAUTIOUS reduction to 85-90%
    
ELSE:
    DO NOT reduce power limit
```

---

# 3. Data Center Energy Efficiency Standards

## 3.1 PUE (Power Usage Effectiveness)

### Definition

```
PUE = Total Facility Energy / IT Equipment Energy
```

| PUE Value | Rating | Industry Position |
|-----------|--------|-------------------|
| 3.0+ | Poor | Legacy data centers |
| 2.0-2.5 | Average | Typical enterprise |
| 1.5-2.0 | Good | Modern facilities |
| 1.2-1.5 | Excellent | Best-in-class |
| 1.0-1.2 | World-class | Hyperscalers (Google, Facebook) |

### What ZON Radiance Impacts

ZON Radiance primarily affects **IT Equipment Energy** (the denominator):

```
PUE = (Cooling + Power Distribution + Lighting + IT Equipment) / IT Equipment

If IT Equipment goes DOWN, PUE goes UP (worse).
If IT Equipment stays same but does MORE work, effective PUE improves.
```

**Key Insight**: ZON Radiance improves **energy efficiency** (work per watt), not raw PUE.

### Metrics ZON Radiance Tracks

| Metric | Definition | Target |
|--------|------------|--------|
| Energy Efficiency | Useful work / Energy consumed | Maximize |
| Power Proportionality | Power scales with utilization | Achieve |
| Carbon Intensity | kg CO2 / kWh | Minimize |
| Savings Rate | % energy reduction vs baseline | 15-25% |

---

## 3.2 Industry Standards

### EPA ENERGY STAR for Data Centers

Requirements:
- PUE ≤ 1.5 (or top 25% of facilities)
- Power metering at rack level
- Documented efficiency practices
- Annual reporting

### The Green Grid

Best practices:
- Measure PUE monthly minimum
- Track partial PUE (pPUE) by area
- Implement hot/cold aisle containment
- Optimize airflow management

### EU Code of Conduct for Data Centre Energy Efficiency

Voluntary requirements:
- IT equipment efficiency targets
- Power management policies required
- Monitoring and reporting obligations
- Renewable energy commitments

---

## 3.3 Hyperscaler Case Studies

### Google

- PUE: 1.10 (average across fleet)
- Techniques:
  - Machine learning for cooling optimization (40% reduction)
  - Server-level power capping
  - Custom-designed efficient servers
  - Free cooling where possible

### Microsoft Azure

- PUE: 1.12 (newest facilities)
- Techniques:
  - Underwater data centers (Project Natick)
  - AI-driven cooling
  - Hydrogen fuel cells for backup

### Meta (Facebook)

- PUE: 1.10 (Prineville)
- Techniques:
  - Open Compute Project hardware
  - Evaporative cooling
  - Custom power distribution

---

# 4. Workload Classification & Detection

## 4.1 Workload Taxonomy

### Primary Classifications

| Type | Characteristics | Detection Signals |
|------|-----------------|-------------------|
| **CPU-bound** | High CPU, low I/O wait | CPU% > 70%, iowait < 5% |
| **Memory-bound** | High memory bandwidth | Memory bandwidth > 60%, CPU stalls |
| **I/O-bound** | High disk/network I/O | iowait > 20%, low CPU% |
| **GPU-bound** | High GPU utilization | GPU% > 70% |
| **Idle** | Low everything | CPU < 10%, no active processes |

### Detailed Classification Matrix

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      WORKLOAD CLASSIFICATION MATRIX                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  CPU Utilization                                                            │
│       │                                                                     │
│  HIGH │  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐              │
│  >70% │  │ CPU-BOUND   │   │  BALANCED   │   │  GPU-BOUND  │              │
│       │  │             │   │  COMPUTE    │   │  + CPU      │              │
│       │  │ Optimize:   │   │             │   │             │              │
│       │  │ P-states    │   │ Optimize:   │   │ Optimize:   │              │
│       │  │ careful     │   │ Both CPU    │   │ GPU power   │              │
│       │  └─────────────┘   │ and GPU     │   │ primarily   │              │
│       │                    └─────────────┘   └─────────────┘              │
│  MED  │  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐              │
│ 20-70%│  │ MEMORY or   │   │  MIXED      │   │  GPU-BOUND  │              │
│       │  │ I/O BOUND   │   │  WORKLOAD   │   │             │              │
│       │  │             │   │             │   │ Optimize:   │              │
│       │  │ Check iowait│   │ Apply       │   │ GPU power   │              │
│       │  │ & mem BW    │   │ conservative│   │ limit safe  │              │
│       │  └─────────────┘   │ settings    │   └─────────────┘              │
│       │                    └─────────────┘                                 │
│  LOW  │  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐              │
│  <20% │  │    IDLE     │   │  GPU-ONLY   │   │ GPU-BOUND   │              │
│       │  │             │   │  WORKLOAD   │   │ (light)     │              │
│       │  │ Optimize:   │   │             │   │             │              │
│       │  │ Aggressive  │   │ Optimize:   │   │ Optimize:   │              │
│       │  │ power save  │   │ CPU to min  │   │ Reduce GPU  │              │
│       │  └─────────────┘   │ GPU active  │   │ power limit │              │
│       │                    └─────────────┘   └─────────────┘              │
│       └─────────────────────────────────────────────────────────────────── │
│                 LOW              MEDIUM              HIGH                   │
│                <30%             30-70%              >70%                    │
│                         GPU Utilization                                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 4.2 Detection Methods

### Metric Thresholds

```python
def classify_workload(metrics):
    cpu = metrics['cpu_percent']
    gpu = metrics['gpu_percent'] or 0
    iowait = metrics['iowait_percent']
    mem_bw = metrics['memory_bandwidth_percent']
    
    # Idle detection (highest priority)
    if cpu < 10 and gpu < 10:
        return 'IDLE'
    
    # GPU-bound detection
    if gpu > 70:
        return 'GPU_BOUND'
    
    # CPU-bound detection
    if cpu > 70 and iowait < 5:
        return 'CPU_BOUND'
    
    # I/O-bound detection
    if iowait > 20:
        return 'IO_BOUND'
    
    # Memory-bound detection
    if mem_bw > 60 and cpu < 70:
        return 'MEMORY_BOUND'
    
    # Default
    return 'MIXED'
```

### Time-of-Day Patterns

| Time Window | Typical Pattern | Optimization Opportunity |
|-------------|-----------------|-------------------------|
| 00:00-06:00 | Batch jobs, low interactive | Aggressive power saving |
| 06:00-09:00 | Ramp up | Prepare for load |
| 09:00-12:00 | Peak morning | Performance priority |
| 12:00-14:00 | Slight dip | Moderate savings possible |
| 14:00-18:00 | Sustained high | Performance priority |
| 18:00-22:00 | Wind down | Increasing savings |
| 22:00-00:00 | Night processing | Batch optimization |

---

## 4.3 Optimization Strategies by Workload

### CPU-Bound Workloads

```
Recommendations:
- Governor: schedutil or conservative (NOT powersave)
- P-states: Allow full range
- C-states: Limit to C1/C1E (minimize wake latency)
- Expected savings: 5-15%

Commands:
cpupower frequency-set -g schedutil
echo 2 > /sys/devices/system/cpu/cpu*/cpuidle/state3/disable
```

### GPU-Bound Workloads

```
Recommendations:
- CPU: Can use powersave (CPU not bottleneck)
- GPU: Active management based on utilization
- Power limit: Dynamic based on GPU%

Commands:
cpupower frequency-set -g powersave
nvidia-smi -pl $(calculate_optimal_power_limit)
```

### Idle Servers

```
Recommendations:
- Governor: powersave
- C-states: Enable all (C6+)
- GPU: Power limit to 50% TDP
- Expected savings: 30-50%

Commands:
cpupower frequency-set -g powersave
nvidia-smi -pl 100  # Assuming 200W TDP
```

### I/O-Bound Workloads

```
Recommendations:
- Governor: powersave (CPU waiting on I/O anyway)
- C-states: Enable deep states
- Focus: I/O scheduler optimization instead

Commands:
cpupower frequency-set -g powersave
echo mq-deadline > /sys/block/sda/queue/scheduler
```

---

# 5. A/B Testing & Statistical Validation

## 5.1 Experiment Design

### Infrastructure A/B Testing vs Web A/B Testing

| Aspect | Web A/B | Infrastructure A/B |
|--------|---------|-------------------|
| Sample size | Millions of users | Tens of servers |
| Measurement | Click rates | Power, performance |
| Duration | Days | Hours to days |
| Noise sources | User behavior | Workload variation |
| Rollback cost | Low | Medium-high |

### Experiment Structure

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         A/B EXPERIMENT STRUCTURE                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  PHASE 1: BASELINE COLLECTION (5-15 minutes)                                │
│  ─────────────────────────────────────────────                              │
│  • Measure: Power (W), CPU%, Latency (ms), Throughput                       │
│  • Both control and treatment groups measured                               │
│  • Establish pre-experiment similarity                                       │
│                                                                             │
│  PHASE 2: APPLY TREATMENT                                                   │
│  ─────────────────────────────                                              │
│  • Apply optimization to treatment group only                               │
│  • Control group unchanged                                                  │
│  • Wait for stabilization (1-2 minutes)                                     │
│                                                                             │
│  PHASE 3: TREATMENT COLLECTION (5-15 minutes)                               │
│  ─────────────────────────────────────────────                              │
│  • Measure same metrics on both groups                                      │
│  • Ensure sufficient samples for statistical power                          │
│                                                                             │
│  PHASE 4: STATISTICAL ANALYSIS                                              │
│  ──────────────────────────────                                             │
│  • Compare treatment vs control                                             │
│  • Calculate effect size and p-value                                        │
│  • Make decision                                                            │
│                                                                             │
│  PHASE 5: DECISION & ROLLOUT                                                │
│  ─────────────────────────────                                              │
│  • Winner: Roll out to all similar servers                                  │
│  • No winner: Revert treatment group, record learning                       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 5.2 Statistical Methods

### Welch's t-test (Primary Method)

For comparing means when variances may differ:

```
t = (x̄₁ - x̄₂) / √(s₁²/n₁ + s₂²/n₂)

Where:
- x̄₁, x̄₂ = sample means
- s₁², s₂² = sample variances
- n₁, n₂ = sample sizes
```

**Python Implementation**:
```python
from scipy import stats

def compare_groups(control, treatment):
    t_stat, p_value = stats.ttest_ind(control, treatment, equal_var=False)
    effect_size = (treatment.mean() - control.mean()) / control.std()
    
    return {
        't_statistic': t_stat,
        'p_value': p_value,
        'effect_size': effect_size,
        'significant': p_value < 0.05
    }
```

### Decision Criteria

| p-value | Effect Size (Cohen's d) | Decision |
|---------|------------------------|----------|
| < 0.05 | > 0.2 (small) | Significant, consider rollout |
| < 0.05 | > 0.5 (medium) | Significant, recommend rollout |
| < 0.05 | > 0.8 (large) | Highly significant, strong rollout |
| ≥ 0.05 | Any | Not significant, do not rollout |

### Minimum Sample Sizes

For detecting a 10% power reduction with 80% statistical power:

| Variance (CV) | Minimum Samples per Group |
|---------------|---------------------------|
| Low (10%) | 16 measurements |
| Medium (20%) | 64 measurements |
| High (30%) | 144 measurements |

**Rule of Thumb**: Collect at least **5 minutes of 1-second samples** (300 samples) per group.

---

## 5.3 Handling Confounding Variables

### Time-of-Day Effects

**Problem**: Workload varies by time, confounding power measurements.

**Solution**: 
1. Run experiments at same time of day
2. Use paired measurements (same time windows)
3. Normalize by utilization

### Workload Variation

**Problem**: Different workloads running during measurement.

**Solution**:
1. Ensure control and treatment have similar workload
2. Use covariate adjustment (ANCOVA)
3. Block by workload type

### Temperature Effects

**Problem**: Power consumption varies with temperature.

**Solution**:
1. Include temperature as covariate
2. Ensure similar ambient conditions
3. Wait for thermal equilibrium after changes

---

## 5.4 Sequential Testing (Optional)

For faster decisions when effect is large:

```python
def sequential_test(samples_control, samples_treatment, alpha=0.05, beta=0.2):
    """
    O'Brien-Fleming stopping boundaries for sequential testing.
    Allows early stopping if effect is clearly significant.
    """
    # Simplified: actual boundaries depend on number of looks
    interim_results = compare_groups(samples_control, samples_treatment)
    
    # Very conservative early stopping (p < 0.001)
    if interim_results['p_value'] < 0.001:
        return 'STOP_SIGNIFICANT'
    
    # Clear no-effect (p > 0.5 with large sample)
    if interim_results['p_value'] > 0.5 and len(samples_control) > 100:
        return 'STOP_NOT_SIGNIFICANT'
    
    return 'CONTINUE'
```

---

# 6. Optimization Decision Framework

## 6.1 E-RAD Decision Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     E-RAD OPTIMIZATION DECISION FLOW                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  INPUT: Server metrics (CPU%, GPU%, memory, power, temperature)             │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ STEP 1: CLASSIFY WORKLOAD                                            │   │
│  │ → Idle / CPU-bound / GPU-bound / I/O-bound / Mixed                   │   │
│  └───────────────────────────────────┬─────────────────────────────────┘   │
│                                      │                                      │
│  ┌───────────────────────────────────▼─────────────────────────────────┐   │
│  │ STEP 2: QUERY E-RAD EFFECTIVENESS SCORES                             │   │
│  │ → For this workload type, what has worked before?                    │   │
│  │ → What should we avoid? (failure registry)                           │   │
│  └───────────────────────────────────┬─────────────────────────────────┘   │
│                                      │                                      │
│  ┌───────────────────────────────────▼─────────────────────────────────┐   │
│  │ STEP 3: RANK AVAILABLE OPTIMIZATIONS                                 │   │
│  │ → Score = effectiveness × (1 - failure_risk)                         │   │
│  │ → Filter by safety constraints                                       │   │
│  └───────────────────────────────────┬─────────────────────────────────┘   │
│                                      │                                      │
│  ┌───────────────────────────────────▼─────────────────────────────────┐   │
│  │ STEP 4: SELECT TOP OPTION OR EXPERIMENT                              │   │
│  │ → High confidence (>80%): Apply directly                             │   │
│  │ → Medium confidence (50-80%): Run A/B experiment                     │   │
│  │ → Low confidence (<50%): Skip or explore cautiously                  │   │
│  └───────────────────────────────────┬─────────────────────────────────┘   │
│                                      │                                      │
│  ┌───────────────────────────────────▼─────────────────────────────────┐   │
│  │ STEP 5: EXECUTE AND RECORD                                           │   │
│  │ → Apply optimization via Probe MCP                                   │   │
│  │ → Measure outcome                                                    │   │
│  │ → Update E-RAD effectiveness scores                                  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  OUTPUT: Optimization applied (or not) + Learning recorded                  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6.2 Safety Constraints

### Hard Constraints (Never Violate)

| Constraint | Rule | Rationale |
|------------|------|-----------|
| Temperature | Don't optimize if temp > 85°C | Risk of thermal throttling/damage |
| Performance | Don't reduce power if SLO violation active | Fix performance first |
| Stability | Don't change if server unstable | Avoid cascading failures |
| Frequency | Max 1 optimization per 15 minutes | Allow stabilization |

### Soft Constraints (Prefer to Follow)

| Constraint | Rule | Flexibility |
|------------|------|-------------|
| Business hours | Conservative during peak | Can override if clearly safe |
| Recent changes | Wait 30 min after any change | Can override for rollback |
| Cluster coordination | Don't optimize >10% of cluster at once | Can override for urgent |

---

## 6.3 Rollback Strategy

```python
def apply_optimization_with_rollback(server, optimization, timeout_seconds=300):
    """
    Apply optimization with automatic rollback on failure.
    """
    # 1. Record baseline state
    baseline = record_current_state(server)
    
    # 2. Apply optimization
    apply_optimization(server, optimization)
    
    # 3. Monitor for timeout period
    start = time.time()
    while time.time() - start < timeout_seconds:
        current = get_current_metrics(server)
        
        # Check for immediate failures
        if current['errors'] > baseline['errors'] * 2:
            rollback(server, baseline)
            record_failure(optimization, 'error_spike')
            return False
        
        # Check for performance degradation
        if current['latency_p99'] > baseline['latency_p99'] * 1.5:
            rollback(server, baseline)
            record_failure(optimization, 'latency_degradation')
            return False
        
        time.sleep(10)
    
    # 4. Success - record learning
    record_success(optimization, baseline, current)
    return True
```

---

# 7. Quick Reference Tables

## 7.1 CPU Governor Quick Reference

| Situation | Governor | Command |
|-----------|----------|---------|
| Idle server | powersave | `cpupower frequency-set -g powersave` |
| Web server (SLO <10ms) | performance | `cpupower frequency-set -g performance` |
| Batch processing | schedutil | `cpupower frequency-set -g schedutil` |
| Mixed workload | schedutil | `cpupower frequency-set -g schedutil` |
| Database server | conservative | `cpupower frequency-set -g conservative` |

## 7.2 GPU Power Limit Quick Reference

| GPU Utilization | Recommended Power Limit | nvidia-smi Command |
|-----------------|------------------------|-------------------|
| <10% (idle) | 50% TDP | `nvidia-smi -pl <TDP*0.5>` |
| 10-30% | 70% TDP | `nvidia-smi -pl <TDP*0.7>` |
| 30-70% | 85% TDP | `nvidia-smi -pl <TDP*0.85>` |
| >70% | 100% TDP | `nvidia-smi -pl <TDP>` |

## 7.3 Expected Energy Savings

| Optimization | Typical Savings | Confidence |
|--------------|-----------------|------------|
| powersave on idle | 15-40% | High |
| GPU power limit (idle GPU) | 30-50% | High |
| Deep C-states | 10-30% | Medium |
| Combined optimizations | 25-50% | Medium |
| Night mode (aggressive) | 30-60% | High |

## 7.4 Risk Assessment Quick Reference

| Risk Level | When to Apply | Requires Experiment |
|------------|---------------|---------------------|
| LOW | E-RAD confidence >80%, proven strategy | No |
| MEDIUM | E-RAD confidence 50-80% | Recommended |
| HIGH | E-RAD confidence <50% or new strategy | Required |
| CRITICAL | Untested on this server type | Required + approval |

---

# Appendix A: Commands Cheatsheet

## CPU

```bash
# View current settings
cpupower frequency-info
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq

# Change governor
cpupower frequency-set -g <governor>

# Set frequency limits
cpupower frequency-set -d <min_freq> -u <max_freq>

# C-state control
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name
echo 1 > /sys/devices/system/cpu/cpu0/cpuidle/state<N>/disable
```

## GPU (NVIDIA)

```bash
# Status
nvidia-smi
nvidia-smi -q -d POWER

# Power management
nvidia-smi -pl <watts>
nvidia-smi -pm 1

# Clock control
nvidia-smi -lgc <min>,<max>
nvidia-smi -rgc

# Per-GPU
nvidia-smi -i <gpu_id> -pl <watts>
```

## Monitoring

```bash
# CPU power (Intel RAPL)
cat /sys/class/powercap/intel-rapl/intel-rapl:0/energy_uj

# System power (if available)
ipmitool sensor reading "System Power"

# Temperature
sensors
cat /sys/class/thermal/thermal_zone*/temp
```

---

# Appendix B: Glossary

| Term | Definition |
|------|------------|
| **C-state** | CPU idle state; deeper states = more power savings, higher wake latency |
| **P-state** | CPU performance state; controls frequency/voltage while active |
| **Governor** | Linux kernel policy for CPU frequency scaling |
| **DVFS** | Dynamic Voltage and Frequency Scaling |
| **PUE** | Power Usage Effectiveness; ratio of total facility power to IT power |
| **TDP** | Thermal Design Power; maximum sustained power a chip is designed for |
| **EPP** | Energy Performance Preference; Intel P-state tuning parameter |
| **RAPL** | Running Average Power Limit; Intel power monitoring/capping interface |

---

*This knowledge corpus is maintained by the ZON Radiance engineering team and updated as new research and production experience becomes available.*

**Document History**
- 2026-03-05 v1.0: Initial comprehensive corpus created
