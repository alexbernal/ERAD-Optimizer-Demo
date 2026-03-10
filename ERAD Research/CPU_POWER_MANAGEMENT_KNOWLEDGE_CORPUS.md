# CPU Power Management Knowledge Corpus
## For ZON Radiance — Server Energy Optimization Platform

**Version:** 1.0  
**Date:** 2026-03-05  
**Purpose:** Definitive reference for E-RAD learning system — CPU governors, P-states, C-states, frequency scaling, and energy-performance tradeoffs in production data center servers.  
**Classification:** Internal Knowledge Corpus — Optimization Intelligence

---

## Table of Contents

1. [Architecture Overview: CPU Power Management Stack](#1-architecture-overview-cpu-power-management-stack)
2. [Linux CPU Governors — Deep Reference](#2-linux-cpu-governors--deep-reference)
3. [Intel P-States and the intel_pstate Driver](#3-intel-p-states-and-the-intel_pstate-driver)
4. [AMD P-States and the amd-pstate Driver](#4-amd-p-states-and-the-amd-pstate-driver)
5. [C-States: Idle Power Optimization](#5-c-states-idle-power-optimization)
6. [Energy Performance Preference (EPP)](#6-energy-performance-preference-epp)
7. [Production Commands & Tools Reference](#7-production-commands--tools-reference)
8. [Server Optimization Decision Matrix](#8-server-optimization-decision-matrix)
9. [Quantified Energy Savings — Research & Case Studies](#9-quantified-energy-savings--research--case-studies)
10. [E-RAD Integration: Optimization Parameters](#10-e-rad-integration-optimization-parameters)
11. [References & Sources](#11-references--sources)

---

## 1. Architecture Overview: CPU Power Management Stack

### The Linux CPUFreq Subsystem

The Linux kernel's `cpufreq` subsystem is the central framework for CPU frequency and voltage scaling. It operates through three layers:

```
┌─────────────────────────────────────────────────────┐
│                   User Space                         │
│  cpupower tool / sysfs / tuned / Radiance Probe     │
├─────────────────────────────────────────────────────┤
│              CPUFreq Core (Kernel)                    │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │ Governor  │  │ Governor  │  │    Governor       │  │
│  │(schedutil)│  │(ondemand) │  │  (performance)    │  │
│  └─────┬────┘  └─────┬────┘  └────────┬─────────┘  │
│        └──────────────┼────────────────┘             │
│                       ▼                              │
│  ┌─────────────────────────────────────────────┐    │
│  │           Scaling Driver                      │    │
│  │  intel_pstate | amd-pstate | acpi-cpufreq    │    │
│  └──────────────────┬──────────────────────────┘    │
├─────────────────────┼───────────────────────────────┤
│                     ▼                                │
│              CPU Hardware                            │
│  P-states (frequency/voltage) + C-states (idle)     │
│  HWP (Hardware P-states) / CPPC                     │
└─────────────────────────────────────────────────────┘
```

**Key Relationships:**
- **Scaling Driver** = hardware interface (how to change frequency)
- **Governor** = policy algorithm (when to change frequency)
- **P-states** = operational performance points (frequency + voltage pairs)
- **C-states** = idle power states (what to turn off when idle)

### Scaling Drivers by Platform

| Driver | Platform | Mode | Notes |
|--------|----------|------|-------|
| `intel_pstate` | Intel Sandy Bridge+ | Active or Passive | Default for modern Intel. Active mode bypasses generic governors. |
| `amd-pstate` / `amd-pstate-epp` | AMD Zen 2+ | Active (EPP) or Passive (Guided) | Default for EPYC Turin (Linux 6.13+). Uses CPPC. |
| `acpi-cpufreq` | Generic x86 | Passive only | Legacy driver. Uses ACPI `_PSS` objects. Limited P-state range. |

**Critical distinction for Radiance probes:** When `intel_pstate` operates in **active mode**, the `scaling_driver` shows `intel_pstate` and only `performance` and `powersave` governors are available — but these are NOT the generic governors. Intel's `powersave` in active mode behaves like `schedutil` (proportional to utilization), not like the generic `powersave` (which locks to minimum frequency).

> **Source:** [Linux Kernel Documentation — intel_pstate](https://kernel.org/doc/html/v5.17/admin-guide/pm/intel_pstate.html): *"The powersave P-state selection algorithm provided by intel_pstate is not a counterpart of the generic powersave governor (roughly, it corresponds to the schedutil and ondemand governors)."*

---

## 2. Linux CPU Governors — Deep Reference

### 2.1 `performance` Governor

**Behavior:** Locks CPU to the highest available frequency at all times.

**When to use in data centers:**
- Latency-sensitive workloads (real-time trading, database OLTP, game servers)
- Benchmarking and performance validation
- Workloads where idle time is negligible (sustained high utilization >80%)
- When the "race to idle" strategy is optimal — finish fast, sleep deep

**Energy impact:** Highest power draw during idle periods. On underloaded servers, wastes 15-40W per CPU socket vs. dynamic governors.

**Server tradeoff:** On modern Intel/AMD with deep C-states, the performance governor can actually be energy-efficient for bursty workloads because the CPU completes work faster and enters deep C-states sooner. This is the "race to idle" principle.

```bash
# Set performance governor on all cores
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Or via cpupower
sudo cpupower frequency-set -g performance
```

### 2.2 `powersave` Governor (Generic)

**Behavior:** Locks CPU to the lowest available frequency at all times.

**⚠️ CRITICAL WARNING:** This is the **generic** `powersave` governor used with `acpi-cpufreq`. When `intel_pstate` is in active mode, the governor named "powersave" behaves completely differently (see Section 3).

**When to use in data centers:**
- Almost never for production servers
- Cold standby servers awaiting failover
- Development/staging environments during off-hours
- Servers being decommissioned but still online

**Energy impact:** Maximum power savings but severe performance degradation. CPU runs at minimum frequency regardless of load.

> **Research finding (EPFL, 2024):** The generic powersave governor can paradoxically *increase* total energy consumption for some workloads because tasks take much longer to complete, keeping the server active (and consuming baseline power) for extended periods. The paper introduces "GreenDVFS" as an alternative that identifies optimal frequencies per workload scenario.  
> **Source:** Huang, Costero & Atienza, "Is the powersave governor really saving power?", EPFL ESL, 2024.

### 2.3 `ondemand` Governor

**Behavior:** Rapidly scales frequency based on CPU utilization. Jumps to maximum frequency when load exceeds `up_threshold` (default: 95%), then gradually decreases.

**Tunable parameters:**
| Parameter | Default | Description |
|-----------|---------|-------------|
| `up_threshold` | 95 | CPU utilization % to trigger max frequency |
| `sampling_rate` | ~10ms | How often to check utilization |
| `sampling_down_factor` | 1 | Multiplier for sampling rate when at max freq |
| `ignore_nice_load` | 0 | Whether to ignore nice'd processes |
| `powersave_bias` | 0 | Bias toward lower frequencies (0-1000) |

**When to use in data centers:**
- General-purpose servers with variable workloads
- Web servers, application servers with request-based patterns
- When `schedutil` is not available (older kernels <4.7)

**Energy impact:** Good balance. Typically saves 10-25% power vs. `performance` on servers with 30-60% average utilization.

**Server tradeoff:** The jump-to-max behavior can cause unnecessary power spikes. The `powersave_bias` parameter can mitigate this but requires per-workload tuning.

```bash
# Set ondemand with custom threshold
sudo cpupower frequency-set -g ondemand
echo 80 | sudo tee /sys/devices/system/cpu/cpufreq/ondemand/up_threshold
echo 2 | sudo tee /sys/devices/system/cpu/cpufreq/ondemand/sampling_down_factor
```

### 2.4 `conservative` Governor

**Behavior:** Similar to `ondemand` but scales frequency incrementally (step by step) rather than jumping to maximum. Scales down gradually too.

**Tunable parameters:**
| Parameter | Default | Description |
|-----------|---------|-------------|
| `up_threshold` | 80 | Utilization % to step up frequency |
| `down_threshold` | 20 | Utilization % to step down frequency |
| `freq_step` | 5 | Frequency change step (% of max) |
| `sampling_rate` | ~10ms | Polling interval |

**When to use in data centers:**
- Workloads with gradual load changes (batch processing, ETL)
- Thermal-constrained environments where sudden frequency jumps cause thermal spikes
- Environments prioritizing power stability over response time

**Energy impact:** Slightly better than `ondemand` for steady-state workloads (5-10% additional savings) but worse latency for bursty workloads.

**Server tradeoff:** The gradual scaling means the CPU may be running at a suboptimal frequency during load transitions. Not recommended for latency-sensitive services.

### 2.5 `schedutil` Governor ⭐ RECOMMENDED FOR MOST SERVER WORKLOADS

**Behavior:** Scheduler-driven frequency scaling. Unlike `ondemand`/`conservative` which poll utilization on a timer, `schedutil` is invoked directly by the Linux scheduler when it makes scheduling decisions. It uses the scheduler's own utilization tracking (PELT — Per-Entity Load Tracking) to select frequencies.

**Key advantages over timer-based governors:**
1. **No polling overhead** — triggered by scheduler events, not timers
2. **Per-task awareness** — knows which tasks are running and their utilization history
3. **Lower latency** — reacts within the scheduler tick, not at a separate polling interval
4. **Better integration** — works with CFS bandwidth control, RT scheduling, and CPU capacity

**When to use in data centers:**
- **Default recommendation for Linux 4.7+ servers**
- Mixed workloads (web + batch + background)
- Containerized/Kubernetes environments where per-task tracking matters
- Virtualization hosts (KVM/QEMU) — better guest-aware scaling

**Energy impact:** Comparable to or better than `ondemand` with lower latency. Research shows `schedutil` achieves within 2-5% of `performance` governor throughput while saving 15-30% power on variable workloads.

> **Source:** Linux Kernel Documentation, [Schedutil](https://www.kernel.org/doc/html/v6.3/scheduler/schedutil.html): schedutil uses the Per-Entity Load Tracking (PELT) signals from the scheduler to drive frequency selection, making it inherently more responsive than polling-based governors.

**Configuration:**
```bash
# Set schedutil (requires kernel 4.7+ and passive mode for intel_pstate)
sudo cpupower frequency-set -g schedutil

# For intel_pstate, switch to passive mode first:
echo passive | sudo tee /sys/devices/system/cpu/intel_pstate/status
sudo cpupower frequency-set -g schedutil
```

### 2.6 `userspace` Governor

**Behavior:** Delegates frequency control entirely to a userspace process. The kernel does not make any frequency decisions.

**When to use in data centers:**
- **This is what Radiance should use for direct optimization control**
- Custom optimization algorithms (E-RAD)
- Research and experimentation
- When the optimization system has better workload knowledge than kernel heuristics

**Configuration:**
```bash
sudo cpupower frequency-set -g userspace
# Then set specific frequency (in KHz)
sudo cpupower frequency-set -f 2400000
# Or via sysfs
echo 2400000 | sudo tee /sys/devices/system/cpu/cpu0/cpufreq/scaling_setspeed
```

### Governor Comparison Matrix

| Governor | Scaling Strategy | Latency | Power Savings | Best For |
|----------|-----------------|---------|---------------|----------|
| `performance` | Static max | None | 0% (baseline) | Latency-critical, sustained load |
| `powersave` (generic) | Static min | Maximum | 40-60% | Cold standby only |
| `ondemand` | Reactive, jump-to-max | Medium (~10ms) | 10-25% | General purpose, older kernels |
| `conservative` | Reactive, gradual | High (~50ms) | 15-30% | Thermal-constrained, batch |
| `schedutil` | Scheduler-driven | Low (~1ms) | 15-30% | **Default recommendation** |
| `userspace` | External control | Depends | Depends | **E-RAD direct control** |

---

## 3. Intel P-States and the `intel_pstate` Driver

### 3.1 What Are P-States?

P-states (Performance States) are defined by ACPI as operational performance points combining a specific CPU frequency and voltage. Lower P-state numbers = higher performance:

| P-State | Description | Typical Behavior |
|---------|-------------|-----------------|
| P0 | Maximum performance | Highest frequency + voltage (includes turbo) |
| P1 | Maximum non-turbo | Highest guaranteed sustainable frequency |
| P2-Pn | Reduced performance | Progressively lower frequency + voltage |

**The power-frequency relationship is superlinear:** Power ∝ V² × f. Because voltage scales with frequency, reducing frequency by 20% can reduce power by ~50%.

> **Source:** [Thomas-Krenn Wiki — Processor P-states and C-states](https://www.thomas-krenn.com/en/wiki/Processor_P-states_and_C-states): *"P0 is the highest frequency (with the highest voltage). For Intel processors up to Haswell/Broadwell Architecture, the desired frequency is specified by the operating system by writing the desired values into special processor registers."*

### 3.2 intel_pstate Operation Modes

#### Active Mode (Default for HWP-capable processors)

```
scaling_driver = "intel_pstate"
Available governors: performance, powersave (ONLY these two)
```

In active mode, `intel_pstate` bypasses the generic CPUFreq governor layer entirely. The two "governors" available are actually internal P-state selection algorithms:

- **`performance`**: Sets EPP to 0 (maximum performance). Restricts P-state range to upper boundary. The processor's HWP logic focuses entirely on performance.
- **`powersave`**: Allows the processor's HWP logic to use the full P-state range with the EPP value set via sysfs. This is NOT the generic powersave — it dynamically scales based on utilization.

#### Passive Mode

```
scaling_driver = "intel_cpufreq"
Available governors: all generic governors (schedutil, ondemand, conservative, etc.)
```

In passive mode, `intel_pstate` acts as a regular CPUFreq driver, exposing the full P-state range to generic governors. This is required to use `schedutil` or `ondemand` with Intel processors.

```bash
# Switch to passive mode
echo passive | sudo tee /sys/devices/system/cpu/intel_pstate/status

# Verify
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
# Should show: intel_cpufreq

# Now all governors are available
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
# conservative ondemand userspace powersave performance schedutil
```

#### Switching Modes at Boot

```bash
# In /etc/default/grub, add to GRUB_CMDLINE_LINUX_DEFAULT:

# Force passive mode:
intel_pstate=passive

# Disable intel_pstate entirely (fall back to acpi-cpufreq):
intel_pstate=disable

# Disable HWP (Hardware P-states):
intel_pstate=no_hwp

# Force active mode:
intel_pstate=active

# Then: sudo update-grub && reboot
```

### 3.3 Turbo Boost Control

Turbo Boost allows the CPU to exceed its base frequency when thermal and power budgets allow. This is critical for server optimization:

```bash
# Check turbo status (0 = turbo enabled, 1 = turbo disabled)
cat /sys/devices/system/cpu/intel_pstate/no_turbo

# Disable turbo boost
echo 1 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo

# Enable turbo boost
echo 0 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo
```

**Server optimization insight:** Disabling turbo reduces maximum single-core performance but provides:
- More predictable power consumption (easier for capacity planning)
- Lower thermal output (reduced cooling requirements)
- More consistent performance (no thermal throttling cycles)
- Power savings of 10-30W per socket under load

> **Source:** Mark Callaghan, [Managing CPU frequency for AMD on Ubuntu 22.04](http://smalldatum.blogspot.com/2024/10/managing-cpu-frequency-for-amd-on.html): *"My solution is: (optional) cap the max frequency the CPU can use, disable turbo boost... expect your server to run fast and hot, then throttle the CPU, then repeat forever. That might be fine for a laptop but isn't good for [servers]."*

### 3.4 Global P-State Limits

```bash
# Set maximum performance percentage (0-100, relative to max turbo)
echo 80 | sudo tee /sys/devices/system/cpu/intel_pstate/max_perf_pct

# Set minimum performance percentage
echo 20 | sudo tee /sys/devices/system/cpu/intel_pstate/min_perf_pct

# Per-CPU frequency limits (in KHz)
echo 2400000 | sudo tee /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq
echo 800000 | sudo tee /sys/devices/system/cpu/cpu0/cpufreq/scaling_min_freq
```

### 3.5 Hardware P-States (HWP) / Speed Shift

Since Intel Skylake, the CPU itself can manage P-state transitions (Speed Shift Technology). The OS provides hints via EPP (Energy Performance Preference) but the hardware makes the final decision.

**HWP advantages:**
- Faster P-state transitions (~1ms vs ~10ms with OS-driven)
- Hardware has better visibility into actual power/thermal state
- Reduces OS overhead for frequency management

**HWP disadvantage for optimization systems:**
- Less direct control — the OS can only hint, not command
- EPP is a preference, not a guarantee

---

## 4. AMD P-States and the `amd-pstate` Driver

### 4.1 AMD CPPC (Collaborative Processor Performance Control)

AMD's modern approach uses CPPC, which provides finer-grained frequency management than legacy ACPI P-states. Instead of discrete P-state steps, CPPC allows continuous performance level specification.

### 4.2 amd-pstate Driver Modes

| Mode | Driver Name | Kernel Param | Description |
|------|-------------|-------------|-------------|
| **Active (EPP)** | `amd-pstate-epp` | `amd_pstate=active` | Hardware-autonomous, OS provides EPP hints. Default for EPYC Turin (Linux 6.13+). |
| **Guided** | `amd-pstate` | `amd_pstate=guided` | OS sets min/max performance bounds, hardware selects within range. |
| **Passive** | `amd-pstate` | `amd_pstate=passive` | OS drives frequency via generic governors. Full governor support. |

> **Source:** [Phoronix — Linux 6.13 PM Switches EPYC Turin To AMD P-State](https://www.phoronix.com/news/Linux-6.13-Power-Management): *"AMD EPYC 9005 'Turin' CPUs defaulting to the AMD P-State driver. AMD Ryzen CPUs since Zen 2 with ACPI CPPC support have long been using the AMD P-State driver by default while the AMD EPYC server processors have kept to using the ACPI CPUFreq driver."*

### 4.3 AMD EPP Configuration

```bash
# Check current EPP
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference

# Available preferences
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_available_preferences
# default performance balance_performance balance_power power

# Set EPP for all cores
echo balance_performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference

# Verify with cpupower
cpupower frequency-info
```

### 4.4 AMD Power Profiles (BIOS)

AMD EPYC processors support Power Profile Selection in BIOS:
- **Maximum Performance**: All cores at maximum frequency
- **Power Saving**: Aggressive frequency reduction
- **Efficiency Mode**: Balanced performance-per-watt optimization

> **Source:** [Phoronix — AMD EPYC P-State Efficiency Benchmarks](https://www.phoronix.com/review/amd-epyc-pstate-efficiency): *"For those wanting to pursue maximum power efficiency and running in the most optimal configuration for performance-per-Watt, AMD EPYC BIOS tunables as well as recent Linux kernel driver improvements can help in driving even greater efficiency."*

### 4.5 AMD Turbo Boost Control

```bash
# AMD uses a different sysfs path for boost control
cat /sys/devices/system/cpu/cpufreq/boost
# 1 = boost enabled, 0 = boost disabled

# Disable AMD turbo/boost
echo 0 | sudo tee /sys/devices/system/cpu/cpufreq/boost
```

### 4.6 Practical AMD Server Recommendation

Based on Red Hat's VM tuning case study (2025) for AMD EPYC:

> **Source:** [Red Hat Developer — VM tuning case study: Power & performance on AMD processors](https://developers.redhat.com/articles/2025/08/26/vm-tuning-case-study-balancing-power-and-performance-amd-processors): The study found that switching from `acpi-cpufreq` to `amd-pstate-epp` with `balance_performance` EPP yielded significant performance improvements with comparable or lower power consumption.

```bash
# Recommended AMD EPYC server configuration
# 1. Ensure amd-pstate is active
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
# Should show: amd-pstate-epp

# 2. Set balanced performance EPP
echo balance_performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference

# 3. If amd-pstate not active, enable via kernel param:
# GRUB_CMDLINE_LINUX_DEFAULT="amd_pstate=active"
```

---

## 5. C-States: Idle Power Optimization

### 5.1 C-State Hierarchy

C-states control what happens when a CPU core has no instructions to execute. Deeper C-states save more power but take longer to wake up:

| C-State | Name | What's Off | Power Savings | Wake Latency | Use Case |
|---------|------|-----------|---------------|-------------|----------|
| C0 | Active | Nothing (executing) | 0% (baseline) | 0 | Active processing |
| C1 | Halt | Core clock stopped | ~10% | ~1 μs | Very brief idle |
| C1E | Enhanced Halt | + reduced voltage | ~15% | ~2 μs | Short idle |
| C3 | Sleep | + L1/L2 flushed, clocks off | ~30% | ~50 μs | Medium idle |
| C6 | Deep Sleep | + core state saved, power gated | ~60% | ~100 μs | Extended idle |
| C7 | Deeper Sleep | + LLC may be flushed | ~70% | ~150 μs | Long idle |
| C8 | Deepest Sleep | + LLC must be flushed | ~80% | ~200 μs | Very long idle |

> **Source:** [Thomas-Krenn Wiki — Processor P-states and C-states](https://www.thomas-krenn.com/en/wiki/Processor_P-states_and_C-states) and [Intel Xeon E3-1200 v5 Datasheet, Chapter 4: Power Management](https://www.intel.com/content/dam/www/public/us/en/documents/datasheets/xeon-e3-1200v5-vol-1-datasheet.pdf)

### 5.2 Core C-States vs. Package C-States

- **Core C-states (CC-states):** Per-core idle states. Each core can independently enter different C-states.
- **Package C-states (PC-states):** Whole-package idle states. The package can only enter a PC-state when ALL cores are in sufficiently deep CC-states.

**Implication for server optimization:** A single active core prevents the entire package from entering deep PC-states. Workload consolidation (pinning tasks to fewer cores) enables deeper package C-states on the remaining cores.

### 5.3 C-State Control Commands

```bash
# View available C-states and their latencies
cpupower idle-info

# Example output:
# CPUidle driver: intel_idle
# CPUidle governor: menu
# Analyzing CPU 0:
#   Number of idle states: 4
#   Available idle states: POLL C1 C1E C6
#   POLL: latency:0, usage:12345, duration:0.00
#   C1:   latency:2, usage:67890, duration:5.00
#   C1E:  latency:10, usage:45678, duration:20.00
#   C6:   latency:133, usage:23456, duration:500.00

# Disable a specific C-state (e.g., disable C6 on all CPUs)
sudo cpupower idle-set -d 3  # Disable state index 3

# Enable a specific C-state
sudo cpupower idle-set -e 3

# Disable all C-states deeper than C1 via kernel parameter
# GRUB_CMDLINE_LINUX_DEFAULT="intel_idle.max_cstate=1 processor.max_cstate=1"

# Check current C-state residency
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/time
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage
```

### 5.4 C-State Optimization for Servers

**Latency-sensitive workloads (databases, trading):**
```bash
# Limit to C1 only — minimal wake latency
# In /etc/default/grub:
GRUB_CMDLINE_LINUX_DEFAULT="intel_idle.max_cstate=1 processor.max_cstate=1"
# Or at runtime:
sudo cpupower idle-set -D 10  # Disable states with latency > 10μs
```

**Throughput workloads (batch, analytics):**
```bash
# Allow deep C-states — maximize idle power savings
# Default behavior, no changes needed
# Verify deep states are available:
cpupower idle-info
```

**Network-intensive workloads:**
```bash
# C-states can increase network latency (NIC interrupt wake time)
# Intel recommends limiting C-states for high-throughput networking:
# Source: Intel Ethernet 800 Series Linux Performance Tuning Guide
GRUB_CMDLINE_LINUX_DEFAULT="intel_idle.max_cstate=2"
```

> **Source:** [Intel Ethernet 800 Series Linux Performance Tuning Guide](https://edc.intel.com/content/www/us/en/design/products/ethernet/perf-tuning-guide-800-series-linux/): CPU Package C-State Control section recommends limiting C-states for latency-sensitive networking workloads.

---

## 6. Energy Performance Preference (EPP)

### 6.1 What Is EPP?

EPP is a hardware-level hint that tells the CPU's internal power management logic how to balance performance vs. energy efficiency. It's available on Intel (Skylake+) and AMD (Zen 2+) processors with HWP/CPPC support.

### 6.2 EPP Values

| Named Preference | Numeric Value (Intel) | Behavior |
|-----------------|----------------------|----------|
| `performance` | 0 | Maximum performance, ignore power |
| `balance_performance` | 128 | Lean toward performance |
| `balance_power` | 192 | Lean toward power savings |
| `power` | 255 | Maximum power savings |
| `default` | Platform-specific | BIOS/firmware default |

> **Source:** [Ubuntu Server Documentation — CPU Power States](https://documentation.ubuntu.com/server/explanation/performance/perf-p-states/): *"In general, lower EPP values tell a processor to favor performance while higher values tell it to favor lower power consumption."*

### 6.3 EPP Configuration

```bash
# Check current EPP for all cores
for cpu in /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference; do
    echo "$(dirname $cpu | xargs basename): $(cat $cpu)"
done

# Set EPP for all cores
echo balance_performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference

# Set numeric EPP value (Intel, 0-255)
echo 100 | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference

# Available preferences
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_available_preferences
```

### 6.4 EPP Caveats

1. **EPP is a hint, not a command.** The hardware may not honor it precisely.
2. **EPP interacts with the governor.** In `intel_pstate` active mode with `performance` governor, EPP is forced to 0 regardless of sysfs setting.
3. **EPP effects vary by CPU model.** The same EPP value may produce different behavior on different processor generations.
4. **Task migration can cause inconsistency.** If different cores have different EPP values, tasks migrated between them will experience different power/performance profiles.

---

## 7. Production Commands & Tools Reference

### 7.1 Essential sysfs Paths

```bash
# ─── Per-CPU Frequency Control ───
/sys/devices/system/cpu/cpu<N>/cpufreq/
├── scaling_driver              # Current driver (intel_pstate, amd-pstate-epp, acpi-cpufreq)
├── scaling_governor            # Current governor
├── scaling_available_governors # Available governors
├── scaling_cur_freq            # Current frequency (KHz)
├── scaling_min_freq            # Minimum allowed frequency (KHz)
├── scaling_max_freq            # Maximum allowed frequency (KHz)
├── cpuinfo_min_freq            # Hardware minimum frequency (KHz)
├── cpuinfo_max_freq            # Hardware maximum frequency (KHz)
├── cpuinfo_transition_latency  # Frequency transition time (ns)
├── energy_performance_preference        # EPP setting (if HWP/CPPC)
├── energy_performance_available_preferences  # Available EPP values
└── scaling_setspeed            # Set frequency (userspace governor only)

# ─── Intel P-State Global Controls ───
/sys/devices/system/cpu/intel_pstate/
├── status          # active | passive | off
├── no_turbo        # 0=turbo on, 1=turbo off
├── max_perf_pct    # Max performance % (0-100)
├── min_perf_pct    # Min performance % (0-100)
├── num_pstates     # Number of available P-states
├── turbo_pct       # Turbo range as % of total range
└── hwp_dynamic_boost  # Dynamic boost for I/O-bound tasks

# ─── AMD P-State Global Controls ───
/sys/devices/system/cpu/amd_pstate/
├── status          # active | guided | passive | disable
└── prefcore        # Preferred core ranking

# ─── AMD Boost Control ───
/sys/devices/system/cpu/cpufreq/boost  # 0=off, 1=on

# ─── C-State Information ───
/sys/devices/system/cpu/cpu<N>/cpuidle/
├── state<M>/
│   ├── name        # C-state name (C1, C1E, C6, etc.)
│   ├── latency     # Exit latency (μs)
│   ├── usage       # Number of times entered
│   ├── time        # Total time spent (μs)
│   ├── disable     # 0=enabled, 1=disabled
│   └── residency   # Minimum residency time (μs)
```

### 7.2 cpupower Tool Reference

```bash
# ─── Installation ───
sudo apt install linux-tools-common linux-tools-$(uname -r)  # Ubuntu/Debian
sudo dnf install kernel-tools                                  # RHEL/Fedora

# ─── Frequency Information ───
cpupower frequency-info                    # Current CPU frequency info
cpupower frequency-info -p                 # Current policy
cpupower frequency-info -d                 # Current driver
cpupower frequency-info -g                 # Current governor
cpupower frequency-info -f                 # Current frequency

# ─── Set Governor ───
sudo cpupower frequency-set -g schedutil   # Set governor
sudo cpupower frequency-set -g performance
sudo cpupower frequency-set -g ondemand

# ─── Set Frequency Limits ───
sudo cpupower frequency-set -d 1200MHz     # Set minimum frequency
sudo cpupower frequency-set -u 2400MHz     # Set maximum frequency
sudo cpupower frequency-set -f 2000MHz     # Set exact frequency (userspace only)

# ─── Idle State Control ───
cpupower idle-info                         # Show C-state info
sudo cpupower idle-set -d 3               # Disable C-state index 3
sudo cpupower idle-set -e 3               # Enable C-state index 3
sudo cpupower idle-set -D 100             # Disable states with latency > 100μs

# ─── Monitor ───
cpupower monitor                           # Real-time frequency/C-state monitoring
cpupower monitor -m Mperf                  # Monitor specific module

# ─── Per-CPU Operations ───
sudo cpupower -c 0-7 frequency-set -g performance  # Set governor for CPUs 0-7
sudo cpupower -c all frequency-info                 # Info for all CPUs
```

### 7.3 turbostat — Intel Power Monitoring

```bash
# Installation
sudo apt install linux-tools-$(uname -r)

# Basic monitoring (requires root)
sudo turbostat --interval 2

# Key columns:
# Avg_MHz  — Average frequency across interval
# Busy%    — CPU utilization
# Bzy_MHz  — Frequency while busy
# TSC_MHz  — Time Stamp Counter frequency (base)
# PkgWatt  — Package power consumption (Watts)
# CorWatt  — Core power consumption (Watts)
# C1%, C3%, C6% — Time spent in each C-state

# Monitor specific CPUs
sudo turbostat --cpu 0,1,2,3 --interval 1

# Output to file for analysis
sudo turbostat --interval 5 --out /tmp/turbostat.log &
```

### 7.4 Persistent Configuration

#### Using systemd (Recommended)

```bash
# Create /etc/systemd/system/cpu-governor.service
[Unit]
Description=Set CPU Governor
After=multi-user.target

[Service]
Type=oneshot
ExecStart=/usr/bin/cpupower frequency-set -g schedutil
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable cpu-governor.service
```

#### Using TuneD (RHEL/CentOS)

```bash
# Install tuned
sudo dnf install tuned

# Available profiles
tuned-adm list

# Key server profiles:
# throughput-performance  — Max throughput, performance governor
# latency-performance     — Min latency, performance governor, C-states limited
# balanced                — Balance of power and performance
# powersave               — Maximum power savings

# Set profile
sudo tuned-adm profile throughput-performance

# Verify
tuned-adm active
```

#### Using GRUB Kernel Parameters

```bash
# /etc/default/grub — GRUB_CMDLINE_LINUX_DEFAULT additions:

# Intel P-state control
intel_pstate=passive          # Use passive mode (enables all governors)
intel_pstate=disable          # Disable intel_pstate, use acpi-cpufreq
intel_pstate=no_hwp           # Disable Hardware P-states

# AMD P-state control
amd_pstate=active             # Use active (EPP) mode
amd_pstate=guided             # Use guided mode
amd_pstate=passive            # Use passive mode

# C-state limits
intel_idle.max_cstate=2       # Limit Intel idle driver C-states
processor.max_cstate=2        # Limit ACPI processor C-states
idle=poll                     # Disable C-states entirely (extreme latency)

# After editing:
sudo update-grub && sudo reboot
```

### 7.5 Monitoring Script for Radiance Probes

```bash
#!/bin/bash
# cpu_power_snapshot.sh — Collect CPU power state for Radiance probe
# Usage: ./cpu_power_snapshot.sh [output_file]

OUTPUT=${1:-/tmp/cpu_power_snapshot.json}

echo "{" > "$OUTPUT"
echo '  "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",' >> "$OUTPUT"

# Scaling driver
DRIVER=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver 2>/dev/null || echo "unknown")
echo '  "scaling_driver": "'$DRIVER'",' >> "$OUTPUT"

# Governor
GOV=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || echo "unknown")
echo '  "governor": "'$GOV'",' >> "$OUTPUT"

# Frequencies (KHz)
CUR=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq 2>/dev/null || echo "0")
MIN=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_min_freq 2>/dev/null || echo "0")
MAX=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq 2>/dev/null || echo "0")
echo '  "cur_freq_khz": '$CUR',' >> "$OUTPUT"
echo '  "min_freq_khz": '$MIN',' >> "$OUTPUT"
echo '  "max_freq_khz": '$MAX',' >> "$OUTPUT"

# EPP
EPP=$(cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference 2>/dev/null || echo "n/a")
echo '  "epp": "'$EPP'",' >> "$OUTPUT"

# Turbo
if [ -f /sys/devices/system/cpu/intel_pstate/no_turbo ]; then
    NO_TURBO=$(cat /sys/devices/system/cpu/intel_pstate/no_turbo)
    TURBO=$([[ "$NO_TURBO" == "0" ]] && echo "true" || echo "false")
elif [ -f /sys/devices/system/cpu/cpufreq/boost ]; then
    BOOST=$(cat /sys/devices/system/cpu/cpufreq/boost)
    TURBO=$([[ "$BOOST" == "1" ]] && echo "true" || echo "false")
else
    TURBO="unknown"
fi
echo '  "turbo_enabled": '$TURBO',' >> "$OUTPUT"

# C-state residency
echo '  "cstates": [' >> "$OUTPUT"
FIRST=true
for state_dir in /sys/devices/system/cpu/cpu0/cpuidle/state*/; do
    if [ -d "$state_dir" ]; then
        NAME=$(cat "${state_dir}name" 2>/dev/null || echo "unknown")
        USAGE=$(cat "${state_dir}usage" 2>/dev/null || echo "0")
        TIME=$(cat "${state_dir}time" 2>/dev/null || echo "0")
        LATENCY=$(cat "${state_dir}latency" 2>/dev/null || echo "0")
        DISABLED=$(cat "${state_dir}disable" 2>/dev/null || echo "0")
        if [ "$FIRST" = true ]; then FIRST=false; else echo ',' >> "$OUTPUT"; fi
        echo -n '    {"name":"'$NAME'","usage":'$USAGE',"time_us":'$TIME',"latency_us":'$LATENCY',"disabled":'$DISABLED'}' >> "$OUTPUT"
    fi
done
echo '' >> "$OUTPUT"
echo '  ],' >> "$OUTPUT"

# CPU count
CPU_COUNT=$(nproc)
echo '  "cpu_count": '$CPU_COUNT >> "$OUTPUT"
echo "}" >> "$OUTPUT"

echo "Snapshot written to $OUTPUT"
```

---

## 8. Server Optimization Decision Matrix

### 8.1 Workload-Based Governor Selection

```
                    ┌─────────────────────────────────────┐
                    │     What is the workload type?       │
                    └──────────────┬──────────────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              ▼                    ▼                    ▼
     Latency-Critical      Mixed/Variable         Batch/Throughput
     (DB, trading, RT)     (web, API, k8s)        (analytics, CI)
              │                    │                    │
              ▼                    ▼                    ▼
     ┌────────────┐      ┌──────────────┐     ┌──────────────┐
     │ performance │      │  schedutil   │     │ conservative │
     │ or          │      │  (preferred) │     │ or           │
     │ EPP=perf    │      │  or          │     │ schedutil    │
     │ C-state≤C1  │      │  ondemand    │     │ + deep       │
     └────────────┘      │  EPP=bal_perf │     │ C-states     │
                          └──────────────┘     └──────────────┘
```

### 8.2 E-RAD Optimization Levers

For the Radiance optimization system, these are the controllable parameters ordered by impact:

| Lever | Impact | Latency Risk | Reversibility | Control Method |
|-------|--------|-------------|---------------|----------------|
| **Governor selection** | High | Medium | Instant | sysfs write |
| **EPP setting** | High | Low | Instant | sysfs write |
| **Turbo boost on/off** | High | Low | Instant | sysfs write |
| **Max frequency cap** | High | Medium | Instant | sysfs write |
| **C-state depth limit** | Medium | Low (reduces latency) | Instant | sysfs write or cpupower |
| **Min frequency floor** | Medium | None | Instant | sysfs write |
| **Per-core governor** | Low-Medium | Low | Instant | sysfs write per core |
| **Scaling driver mode** | High | High | Requires reboot | Kernel param |

### 8.3 Optimization Profiles for Radiance

#### Profile: Maximum Performance
```bash
cpupower frequency-set -g performance
echo 0 | tee /sys/devices/system/cpu/intel_pstate/no_turbo  # Enable turbo
echo 100 | tee /sys/devices/system/cpu/intel_pstate/max_perf_pct
echo performance | tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference
cpupower idle-set -D 10  # Limit C-states to C1
```

#### Profile: Balanced (Recommended Default)
```bash
cpupower frequency-set -g schedutil  # Or powersave on intel_pstate active
echo 0 | tee /sys/devices/system/cpu/intel_pstate/no_turbo  # Turbo on
echo 100 | tee /sys/devices/system/cpu/intel_pstate/max_perf_pct
echo balance_performance | tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference
# Allow all C-states (default)
```

#### Profile: Power Saving
```bash
cpupower frequency-set -g schedutil  # Or powersave on intel_pstate active
echo 1 | tee /sys/devices/system/cpu/intel_pstate/no_turbo  # Turbo off
echo 80 | tee /sys/devices/system/cpu/intel_pstate/max_perf_pct
echo balance_power | tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference
# Allow all C-states (default)
```

#### Profile: Aggressive Power Saving
```bash
cpupower frequency-set -g schedutil
echo 1 | tee /sys/devices/system/cpu/intel_pstate/no_turbo  # Turbo off
echo 60 | tee /sys/devices/system/cpu/intel_pstate/max_perf_pct
echo power | tee /sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference
# Allow all C-states including deepest
```

---

## 9. Quantified Energy Savings — Research & Case Studies

### 9.1 Academic Research Summary

#### DVFS Power Savings in Data Centers

| Study | Finding | Savings |
|-------|---------|---------|
| Krzywda et al., "Power-Performance Tradeoffs in Data Center Servers" (Umeå University, 2019) | DVFS rarely reduces power of underloaded servers by more than 5%, but can limit max power of saturated servers by up to 20% | 5-20% depending on load |
| Kuehn & Mashaly, "DVFS-Power Management of Data Center Server Clusters" (Stuttgart, 2019) | DVFS on job level can guarantee SLA while reducing energy; V and f cannot be changed independently | 10-30% with SLA compliance |
| Huang et al., "Is the powersave governor really saving power?" (EPFL, 2024) | Existing Linux governors often fall into non-optimal DVFS strategies for cloud workloads; CPU load metrics mislead | GreenDVFS: 15-25% better than default |
| Rattanaopas, "Energy-Efficient Per-Core DVFS for VM Management" (ECTI-CIT, 2025) | Per-core DVFS governor outperforms Conservative, OnDemand, and Performance governors for parallel workloads | Superior energy/Giga-instruction ratio |
| Jelvani et al., "How to Increase Energy Efficiency with a Single Linux Command" (Rutgers, 2025) | Simple governor/EPP changes can significantly improve energy efficiency | Measurable with single command |

> **Source:** Krzywda et al., [Power-Performance Tradeoffs in Data Center Servers: DVFS, CPU pinning, Horizontal, and Vertical Scaling](https://arxiv.org/pdf/1903.05488): *"DVFS rarely reduces the power consumption of underloaded servers by more than 5%, but it can be used to limit the maximal power consumption of a saturated server by up to 20% (at a cost of performance degradation)."*

#### Energy-Proportional Computing

The foundational concept from Barroso & Hölzle (Google, 2007): An ideal energy-proportional system should consume power proportional to its utilization. Real servers consume 50-60% of peak power even when idle.

> **Source:** Sen & Wood, [Energy-Proportional Computing: A New Definition](https://research.cs.wisc.edu/multifacet/papers/ieeecomputer17_ep_new.pdf) (University of Wisconsin): *"Peak energy efficiency occurs at peak utilization and drops quickly as utilization decreases."*

**Implication for Radiance:** The gap between idle power and proportional power is the optimization opportunity. DVFS + C-states can narrow this gap by 15-40%.

### 9.2 Industry Case Studies

#### Google Data Centers
- Google uses demand response to shift non-urgent compute tasks during grid stress
- Power oversubscription with priority-aware capping allows 20-40% more servers per power budget
- Custom power management integrated with workload scheduling

> **Source:** [Google Cloud Blog — Using demand response to reduce data center power consumption](https://cloud.google.com/blog/products/infrastructure/using-demand-response-to-reduce-data-center-power-consumption) and Sakalkar et al., [Data Center Power Oversubscription with a Medium Voltage Power Plane](https://storage.googleapis.com/gweb-research2023-media/pubtools/5505.pdf)

#### Proxmox/Homelab Community
Real-world finding: Switching from `intel_pstate` to `acpi-cpufreq` with `powersave` governor on virtualization hosts reduced CPU temperature by ~10°C and power consumption noticeably, with minimal performance impact for typical VM workloads.

> **Source:** [Proxmox Forum — Fix always high CPU frequency](https://forum.proxmox.com/threads/fix-always-high-cpu-frequency-in-proxmox-host.84270/): *"I replaced the intel_pstate with acpi-cpufreq drive... great improvement, lower CPU voltage, lower temperature, yet not much noticeable performance impact."*

#### AMD EPYC 9005 (Turin) with amd-pstate
Phoronix benchmarks (2025) showed that using `amd-pstate-epp` with power profiles on 5th Gen EPYC achieved excellent performance-per-watt, with the `balance_performance` EPP providing near-maximum throughput at significantly reduced power.

> **Source:** [Phoronix — Excellent Power Efficiency With 5th Gen AMD EPYC Using amd-pstate & Power Profiles](https://www.phoronix.com/review/amd-epyc-pstate-efficiency)

#### SUSE Optimization Guide for AMD EPYC 9005
SUSE's best practices document for AMD EPYC 9005 with SLES 15 SP6 provides detailed tuning guidance for computational workloads, including governor selection, NUMA-aware scheduling, and power profile configuration.

> **Source:** [SUSE — Optimizing Linux for AMD EPYC 9005 Series Processors](https://documentation.suse.com/sbp/tuning-performance/html/SBP-AMD-EPYC-5-SLES15SP6/index.html)

### 9.3 Quantified Savings Summary

| Optimization | Typical Power Savings | Performance Impact | Complexity |
|-------------|----------------------|-------------------|------------|
| `performance` → `schedutil` | 15-30% at <50% util | <5% throughput loss | Low |
| Disable turbo boost | 10-30W per socket | 10-25% single-thread loss | Low |
| Cap max frequency to 80% | 20-35% power reduction | 10-20% throughput loss | Low |
| EPP `performance` → `balance_performance` | 10-20% | <5% | Low |
| EPP `performance` → `power` | 25-40% | 15-30% | Low |
| Enable deep C-states (C6+) | 30-60% idle power | +100-200μs wake latency | Medium |
| Workload consolidation + C-states | 40-60% total | Depends on consolidation | High |
| Full DVFS optimization (E-RAD) | 20-45% total | SLA-aware, <5% | High |

---

## 10. E-RAD Integration: Optimization Parameters

### 10.1 Probe Data Collection Requirements

The Radiance probe should collect the following CPU power management data at regular intervals:

```json
{
  "cpu_power_state": {
    "scaling_driver": "intel_pstate | amd-pstate-epp | acpi-cpufreq",
    "driver_mode": "active | passive | guided",
    "governor": "performance | powersave | schedutil | ondemand | conservative | userspace",
    "epp": "performance | balance_performance | balance_power | power | <numeric>",
    "turbo_enabled": true,
    "max_perf_pct": 100,
    "min_perf_pct": 0,
    "per_cpu": [
      {
        "cpu_id": 0,
        "cur_freq_khz": 2400000,
        "min_freq_khz": 800000,
        "max_freq_khz": 3600000,
        "governor": "schedutil",
        "epp": "balance_performance"
      }
    ],
    "cstate_config": {
      "max_cstate": 6,
      "disabled_states": [],
      "residency": {
        "C0_pct": 45.2,
        "C1_pct": 10.3,
        "C1E_pct": 15.1,
        "C6_pct": 29.4
      }
    }
  }
}
```

### 10.2 Optimization Actions Available to E-RAD

| Action | sysfs Path | Value Range | Latency | Risk |
|--------|-----------|-------------|---------|------|
| Set governor | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor` | Governor name | <1ms | Low |
| Set EPP | `/sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference` | Named or 0-255 | <1ms | Low |
| Toggle turbo | `/sys/devices/system/cpu/intel_pstate/no_turbo` or `.../cpufreq/boost` | 0 or 1 | <1ms | Medium |
| Set max freq | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_max_freq` | KHz value | <1ms | Medium |
| Set min freq | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_min_freq` | KHz value | <1ms | Low |
| Set max perf % | `/sys/devices/system/cpu/intel_pstate/max_perf_pct` | 0-100 | <1ms | Medium |
| Disable C-state | `/sys/devices/system/cpu/cpu*/cpuidle/state*/disable` | 0 or 1 | <1ms | Medium |
| Set exact freq | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_setspeed` | KHz (userspace only) | <1ms | High |

### 10.3 Safety Constraints for E-RAD

1. **Never set min_freq > max_freq** — kernel will reject the write
2. **Never disable all C-states** — CPU will poll-wait, consuming maximum power
3. **Governor changes reset frequency limits** — re-apply limits after governor change
4. **intel_pstate active mode limits governor choices** — only `performance` and `powersave`
5. **Turbo disable is global** — affects all cores simultaneously
6. **EPP changes may not take effect immediately** — hardware applies asynchronously
7. **Some changes require root** — probe must have appropriate privileges
8. **Frequency limits are bounded by hardware** — cannot exceed `cpuinfo_max_freq` or go below `cpuinfo_min_freq`

### 10.4 Recommended E-RAD Optimization Strategy

```
Phase 1: Observe (first 5 minutes)
  → Collect baseline: current governor, EPP, frequencies, C-state residency
  → Measure: power consumption, CPU utilization pattern, latency metrics

Phase 2: Classify Workload
  → Latency-sensitive: high interrupt rate, low avg utilization, bursty
  → Throughput: sustained high utilization, batch patterns
  → Mixed: variable utilization, multiple workload types
  → Idle: <10% utilization sustained

Phase 3: Apply Optimization (graduated)
  Step 1: Set appropriate EPP (lowest risk, highest impact)
  Step 2: Adjust governor if needed
  Step 3: Tune turbo boost based on thermal/power budget
  Step 4: Adjust frequency caps if power budget requires
  Step 5: Tune C-states based on latency requirements

Phase 4: Monitor & Adjust
  → Continuously monitor power, performance, thermals
  → Roll back if SLA violations detected
  → Learn from outcomes to improve future decisions
```

---

## 11. References & Sources

### Linux Kernel Documentation
1. [intel_pstate CPU Performance Scaling Driver](https://kernel.org/doc/html/v5.17/admin-guide/pm/intel_pstate.html) — Official kernel docs
2. [CPU Performance Scaling (CPUFreq)](https://kernel.org/doc/html/latest/admin-guide/pm/cpufreq.html) — Generic CPUFreq framework
3. [amd-pstate CPU Performance Scaling Driver](https://www.kernel.org/doc/html/v5.19/admin-guide/pm/amd-pstate.html) — AMD CPPC driver
4. [Schedutil Governor](https://www.kernel.org/doc/html/v6.3/scheduler/schedutil.html) — Scheduler-driven frequency scaling

### Distribution Documentation
5. [Ubuntu Server — CPU Power States](https://documentation.ubuntu.com/server/explanation/performance/perf-p-states/) — Ubuntu EPP and governor guide
6. [Ubuntu Server — cpupower Tool](https://ubuntu-server.qubitpi.org/en/latest/explanation/performance/perf-tune-cpupower/) — cpupower usage
7. [Red Hat Enterprise Linux 8 — Tuning CPU Frequency](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/8/html/monitoring_and_managing_system_status_and_performance/tuning-cpu-frequency-to-optimize-energy-consumption) — RHEL cpupower guide
8. [Clear Linux — CPU Power and Performance](https://www.clearlinux.org/clear-linux-documentation/guides/maintenance/cpu-performance.html) — Clear Linux power guide
9. [SUSE — Optimizing Linux for AMD EPYC 9005](https://documentation.suse.com/sbp/tuning-performance/html/SBP-AMD-EPYC-5-SLES15SP6/index.html) — SUSE best practices

### Hardware References
10. [Thomas-Krenn Wiki — Processor P-states and C-states](https://www.thomas-krenn.com/en/wiki/Processor_P-states_and_C-states) — P-state/C-state overview
11. [Thomas-Krenn Wiki — Setting of CPU Governor under Linux](https://www.thomas-krenn.com/en/wiki/Setting_of_CPU_Governor_under_Linux) — Governor configuration
12. [Intel Ethernet 800 Series — Linux Performance Tuning Guide](https://edc.intel.com/content/www/us/en/design/products/ethernet/perf-tuning-guide-800-series-linux/) — C-state impact on networking
13. [Lenovo Press — Using Cpufreq on Linux Servers to Manage Power Consumption](https://lenovopress.lenovo.com/lp0826.pdf) — Server-specific cpufreq guide

### Academic Papers
14. Krzywda et al., "Power-Performance Tradeoffs in Data Center Servers: DVFS, CPU pinning, Horizontal, and Vertical Scaling" — [arXiv:1903.05488](https://arxiv.org/pdf/1903.05488)
15. Kuehn & Mashaly, "DVFS-Power Management and Performance Engineering of Data Center Server Clusters" — [WONS 2019](https://dl.ifip.org/db/conf/wons/wons2019/141.pdf)
16. Huang, Costero & Atienza, "Is the powersave governor really saving power?" — EPFL ESL, 2024
17. Jelvani, Martin & Nagarakatte, "How to Increase Energy Efficiency with a Single Linux Command" — [Rutgers DCS-TR-760](https://scholarship.libraries.rutgers.edu/esploro/outputs/technicalDocumentation/How-to-Increase-Energy-Efficiency-with/991032192741904646)
18. Sen & Wood, "Energy-Proportional Computing: A New Definition" — [UW-Madison](https://research.cs.wisc.edu/multifacet/papers/ieeecomputer17_ep_new.pdf)
19. Papadimitriou et al., "Adaptive Voltage/Frequency Scaling and Core Allocation for Balanced Energy and Performance on Multicore CPUs" — [HPCA 2019](https://www.ceid.upatras.gr/webpages/faculty/gpapad/assets/papers/hpca2019_papadimitriou.pdf)
20. Rattanaopas, "Energy-Efficient Per-Core DVFS for Virtual Machine Management in Cloud Data Centers" — [ECTI-CIT 2025](https://ph01.tci-thaijo.org/index.php/ecticit/article/view/258820)

### Industry & Case Studies
21. [Google Cloud — Using demand response to reduce data center power consumption](https://cloud.google.com/blog/products/infrastructure/using-demand-response-to-reduce-data-center-power-consumption)
22. [Google — Data Center Power Oversubscription](https://storage.googleapis.com/gweb-research2023-media/pubtools/5505.pdf)
23. [Phoronix — AMD EPYC P-State Efficiency Benchmarks](https://www.phoronix.com/review/amd-epyc-pstate-efficiency)
24. [Phoronix — Linux 6.13 PM: EPYC Turin to AMD P-State](https://www.phoronix.com/news/Linux-6.13-Power-Management)
25. [Red Hat Developer — VM tuning case study: AMD processors](https://developers.redhat.com/articles/2025/08/26/vm-tuning-case-study-balancing-power-and-performance-amd-processors)
26. [Proxmox Forum — Fix always high CPU frequency](https://forum.proxmox.com/threads/fix-always-high-cpu-frequency-in-proxmox-host.84270/)
27. Mark Callaghan, [Managing CPU frequency for AMD on Ubuntu 22.04](http://smalldatum.blogspot.com/2024/10/managing-cpu-frequency-for-amd-on.html)

### Open Source Tools
28. [auto-cpufreq](https://github.com/AdnanHodzic/auto-cpufreq) — Automatic CPU frequency/governor optimizer
29. [TLP](https://github.com/linrunner/TLP) — Advanced power management for Linux
30. [Intel LKVS — intel_pstate tests](https://github.com/intel/lkvs/blob/main/BM/pstate/intel_pstate_tests.sh) — Intel's own P-state test suite

---

*Document generated for ZON Radiance E-RAD Knowledge Corpus. This is a living document — update as kernel versions, hardware platforms, and research findings evolve.*
