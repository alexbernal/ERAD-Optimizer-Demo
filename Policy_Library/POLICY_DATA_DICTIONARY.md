# ERAD Policy Library — Data Dictionary

**Version**: 1.0  
**Date**: March 2026  
**Purpose**: Human-readable reference for understanding ERAD base policies, their structure, and configuration

---

## Quick Reference

| Term | Meaning |
|------|---------|
| **Policy** | A set of optimization actions for a specific (hardware × state × goal) combination |
| **State** | Server workload classification (deep_idle, light, moderate, heavy, burst) |
| **Goal** | Optimization objective (power_efficiency, performance, carbon, cost, latency) |
| **Action** | A specific optimization command (set_governor, set_power_limit, etc.) |
| **Hardware Profile** | Server hardware definition with TDP, idle power, and capabilities |

---

## Policy File Structure

Each policy file is a JSON document following this structure:

```
{hardware_category}/{hardware_profile}/{state}_{goal}.json
```

**Example**: `cpu_general/dell_poweredge_r760/deep_idle_power_efficiency.json`

---

## 1. States (5 Total)

States represent the server's current workload intensity, derived from K-Means clustering.

### State Definitions

| State | CPU Range | Power Signature | Typical Scenarios |
|-------|-----------|-----------------|-------------------|
| **deep_idle** | < 3% | < idle_power × 1.1 | Overnight, maintenance windows, standby |
| **light** | 3-15% | idle × 1.1 to idle × 1.3 | Background tasks, monitoring, low traffic |
| **moderate** | 15-50% | idle × 1.3 to TDP × 0.5 | Normal business hours, typical workloads |
| **heavy** | 50-85% | TDP × 0.5 to TDP × 0.85 | High utilization, batch processing |
| **burst** | > 85% | > TDP × 0.85 | Peak demand, ML training, urgent jobs |

### State Characteristics

```
DEEP_IDLE    ████░░░░░░░░░░░░░░░░  Very aggressive power saving OK
LIGHT        ████████░░░░░░░░░░░░  Moderate power saving, low latency risk
MODERATE     ████████████░░░░░░░░  Balanced approach
HEAVY        ████████████████░░░░  Performance-biased, careful optimizations
BURST        ████████████████████  Maximum performance, minimal restrictions
```

---

## 2. Optimization Goals (5 Total)

Goals define WHAT we're optimizing FOR. Each customer selects their primary goal.

### Goal Definitions

| Goal | Primary Metric | Constraints | Typical Customer |
|------|----------------|-------------|------------------|
| **power_efficiency** | Watts saved | Latency ≤ 110% baseline | Cost-conscious datacenters |
| **performance** | Throughput / Latency | Power ≤ budget | HFT, real-time applications |
| **carbon_reduction** | kg CO₂ saved | Performance ≥ 90% baseline | ESG-focused enterprises |
| **cost_optimization** | $ saved | SLA compliance | Cloud providers, colocation |
| **latency_slo** | SLO compliance % | Power ≤ 120% budget | SaaS, API providers |

### Goal Priority Order

```yaml
power_efficiency:  powersave → schedutil → conservative → performance
performance:       performance → schedutil → conservative → powersave
carbon_reduction:  powersave → schedutil → conservative → performance
cost_optimization: powersave → schedutil → conservative → performance
latency_slo:       performance → schedutil → conservative → powersave
```

---

## 3. Actions (Optimization Commands)

Actions are the actual optimization commands sent to the server.

### Available Actions

| Action | What It Does | Parameters | Impact |
|--------|--------------|------------|--------|
| **set_power_limit** | Cap maximum power draw | `value_watts`, `method` | 10-40% power reduction |
| **set_governor** | Control CPU frequency scaling | `value` (governor name) | 15-30% power in powersave |
| **set_c_state** | Control CPU sleep states | `value` (C0-C6) | 5-15% power, latency tradeoff |
| **set_gpu_power_limit** | Cap GPU power | `value_percent` | 10-25% GPU power reduction |
| **set_gpu_clock** | Control GPU clock speed | `value_mhz` | Performance/power tradeoff |
| **vendor_power_cap** | Hardware-level power cap | `tool`, `enabled` | Vendor-specific optimization |

### CPU Governor Options

| Governor | Behavior | Best For |
|----------|----------|----------|
| `performance` | Maximum frequency always | Burst, latency_slo |
| `powersave` | Minimum frequency always | Deep_idle, light |
| `schedutil` | Kernel scheduler decides | Moderate, heavy |
| `conservative` | Gradual frequency changes | Smooth transitions |
| `ondemand` | Aggressive scaling (legacy) | Older systems |

### C-State Levels

| C-State | Wake Latency | Power Savings | Description |
|---------|-------------|---------------|-------------|
| C0 | 0 μs | 0% | Active, full power |
| C1 | ~1 μs | 10% | Halt, quick wake |
| C1E | ~10 μs | 20% | Enhanced halt |
| C3 | ~50 μs | 40% | Sleep, cache retained |
| C6 | ~100 μs | 60% | Deep sleep, minimal power |
| C8+ | ~200+ μs | 70%+ | Deepest sleep (if available) |

---

## 4. Policy Fields Reference

### Required Fields

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `policy_id` | string | Unique ID: `{profile}__{state}__{goal}__v{version}` | `dell_poweredge_r760__deep_idle__power_efficiency__v1` |
| `version` | integer | Policy version (starts at 1) | `1` |
| `hardware_profile` | string | Reference to hardware profile | `dell_poweredge_r760` |
| `state` | string | Server state this applies to | `deep_idle` |
| `goal` | string | Optimization goal | `power_efficiency` |
| `actions` | object | Map of action configurations | See below |
| `effectiveness_scores` | object | Learned effectiveness per action (0-1) | `{"set_governor": 0.85}` |
| `source` | object | Where this policy came from | See below |

### Action Configuration

```json
"set_governor": {
  "value": "powersave",     // The value to set
  "enabled": true,          // Whether to apply this action
  "priority": 2,            // Order of execution (lower = first)
  "condition": "cpu < 5%",  // Optional: when to apply
  "note": "Safe for idle"   // Optional: human note
}
```

### Source Types

| Source Type | Description | Trust Level |
|-------------|-------------|-------------|
| `industry_standard` | Based on Intel/AMD/vendor recommendations | High (0.8-0.9) |
| `zon_universal` | Learned from ZON Master DB cross-customer data | High (0.7-0.9) |
| `local_experiment` | Proven via local A/B testing | Medium-High (0.6-0.85) |
| `manual` | Manually configured by operator | Variable |

---

## 5. Hardware Profiles

Hardware profiles define server capabilities and constraints.

### Profile Categories

| Category | Example Hardware | Key Characteristics |
|----------|-----------------|---------------------|
| `cpu_general` | Dell R760, HPE DL380 | Balanced CPU servers, moderate TDP |
| `amd_epyc` | Dell R7625, HPE DL385 | AMD-specific optimizations, EPYC features |
| `gpu_training` | DGX H100, Dell XE9680 | High GPU count, massive TDP (2-10kW) |
| `gpu_inference` | DGX Station, L40S servers | Optimized for inference, lower latency |
| `edge_compact` | Dell R360, HPE DL20 | Small form factor, limited power budget |
| `storage_nvme` | Dell R760xd2 | NVMe-heavy, storage I/O focused |
| `storage_hdd` | HPE DL380 LFF | HDD arrays, different power profile |

### Profile Fields

| Field | Description | Example |
|-------|-------------|---------|
| `profile_id` | Unique identifier | `dell_poweredge_r760` |
| `vendor` | Server manufacturer | `dell` |
| `model` | Model name | `PowerEdge R760` |
| `cpu.tdp_watts` | CPU thermal design power | `350` |
| `power.idle_power_watts` | Power at idle | `150` |
| `power.max_power_watts` | Maximum power draw | `800` |
| `power_management.*` | Available PM features | governors, c-states, RAPL |
| `gpu.*` | GPU specifications (if present) | count, model, TDP |

---

## 6. Effectiveness Scores

Effectiveness scores are learned values (0.0-1.0) that indicate how well each action works for this specific context.

### Score Interpretation

| Score Range | Meaning | Action |
|-------------|---------|--------|
| 0.9-1.0 | Highly effective | Use confidently |
| 0.7-0.9 | Effective | Use as primary |
| 0.5-0.7 | Moderate | Use with monitoring |
| 0.3-0.5 | Marginal | Consider alternatives |
| 0.0-0.3 | Ineffective | Avoid or investigate |

### Score Updates

Scores are updated through:
1. **Local Experiments**: A/B testing on customer servers
2. **ZON Master Learning**: Cross-customer pattern synthesis
3. **Failure Analysis**: Degraded after rollbacks/failures

---

## 7. Avoid List

The `avoid_list` contains actions that should NOT be applied for this policy, learned from failures.

### Avoid List Entry Format

```json
"avoid_list": [
  "set_c_state:C6",           // Specific action:value
  "set_gpu_power_limit:50",   // Caused issues at this level
  "set_governor:performance"  // Wrong for this state/goal
]
```

### Why Actions Get Avoided

1. **Rollback Triggered**: Action caused performance/latency violation
2. **Hardware Incompatibility**: Action not supported on this hardware
3. **Cross-Customer Learning**: ZON Master identified pattern of failures

---

## 8. Policy Parameters

Additional configuration controlling HOW policies are applied.

### Common Parameters

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `min_hold_time_seconds` | Minimum time before policy change | 120 | 30-3600 |
| `ramp_rate` | Speed of applying changes | `gradual` | immediate, fast, moderate, gradual, very_slow |
| `expected_power_reduction_percent` | Predicted savings | varies | 0-60% |

### Ramp Rate Settings

| Rate | Meaning | Use When |
|------|---------|----------|
| `immediate` | Apply instantly | Emergency, performance burst |
| `fast` | Within seconds | Quick response needed |
| `moderate` | 30-60 seconds | Normal transitions |
| `gradual` | 1-5 minutes | Safe, predictable |
| `very_slow` | 5-15 minutes | Ultra-conservative |

---

## 9. Example Policy Walkthrough

Let's examine a complete policy:

```json
{
  "policy_id": "dell_poweredge_r760__deep_idle__power_efficiency__v1",
  "version": 1,
  "hardware_profile": "dell_poweredge_r760",
  "state": "deep_idle",
  "goal": "power_efficiency",
  "description": "Power Efficiency for Dell R760 in deep idle (< 3% CPU)",
  
  "actions": {
    "set_power_limit": {
      "value_watts": 165,
      "formula": "idle_power * 1.1",
      "enabled": true,
      "priority": 1,
      "method": "rapl"
    },
    "set_governor": {
      "value": "powersave",
      "enabled": true,
      "priority": 2
    },
    "set_c_state": {
      "value": "C6",
      "enabled": true,
      "priority": 3
    },
    "vendor_power_cap": {
      "tool": "Dell iDRAC",
      "enabled": true,
      "priority": 10,
      "note": "Hardware-level power capping"
    }
  },
  
  "effectiveness_scores": {
    "set_power_limit": 0.80,
    "set_governor": 0.75,
    "set_c_state": 0.85,
    "vendor_power_cap": 0.75
  },
  
  "avoid_list": [],
  
  "parameters": {
    "min_hold_time_seconds": 120,
    "ramp_rate": "gradual",
    "expected_power_reduction_percent": 35
  },
  
  "source": {
    "type": "industry_standard",
    "version": "v1.0",
    "references": ["Intel Power Guide", "Dell Technical Specs"]
  }
}
```

### Interpretation

1. **When Applied**: Server is in `deep_idle` state (< 3% CPU)
2. **Goal**: Minimize power (`power_efficiency`)
3. **Actions**:
   - First (priority 1): Set RAPL power limit to 165W (idle + 10%)
   - Second (priority 2): Switch to `powersave` governor
   - Third (priority 3): Enable C6 deep sleep
   - Last (priority 10): Optional iDRAC hardware cap
4. **Effectiveness**: C-state most effective (0.85), others good (0.75-0.80)
5. **Expected Result**: ~35% power reduction
6. **Safety**: 2-minute minimum hold, gradual ramp

---

## 10. Policy Matrix Overview

Total policies in library: **1,250** (50 profiles × 5 states × 5 goals)

### By Category

| Category | Profiles | Policies |
|----------|----------|----------|
| cpu_general | 15 | 375 |
| amd_epyc | 8 | 200 |
| gpu_training | 10 | 250 |
| gpu_inference | 7 | 175 |
| edge_compact | 5 | 125 |
| storage_nvme | 2 | 50 |
| storage_hdd | 3 | 75 |

### Expected Savings by State (power_efficiency goal)

| State | Expected Savings | Confidence |
|-------|-----------------|------------|
| deep_idle | 30-40% | High |
| light | 20-30% | High |
| moderate | 10-20% | Medium-High |
| heavy | 5-15% | Medium |
| burst | 0-5% | Low (performance priority) |

---

## 11. Temporal Integration

Policies are distributed via Temporal Signals to server workflows.

### Signal Flow

```
Policy Library ──► PolicyUpdate Signal ──► Server Optimizer Workflow
                        │
                        ├── policy_version
                        ├── goal
                        ├── allowed_actions
                        ├── effectiveness_scores
                        └── avoid_list
```

### Sync Metadata

The `_index/sync_metadata.json` file tracks:
- Last sync timestamp
- Policy counts
- Temporal-compatible checksums

---

## 12. Version History

| Version | Date | Changes |
|---------|------|---------|
| v1.0 | 2026-03-09 | Initial policy library with 1,250 policies |

---

*This dictionary provides a human-readable reference to the ERAD Policy Library structure and contents.*
*For technical schema validation, see `_schema/policy.schema.json`.*
