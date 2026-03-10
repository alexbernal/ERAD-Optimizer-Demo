# Server Optimization: Complete Beginner's Guide

**A deep dive into how ZON Radiance automatically optimizes servers for energy efficiency**

---

## Table of Contents

1. [What is Server Optimization?](#1-what-is-server-optimization)
2. [Why Optimize Servers?](#2-why-optimize-servers)
3. [The Three-Tier Optimization Model](#3-the-three-tier-optimization-model)
4. [The 4-Step Optimization Cycle](#4-the-4-step-optimization-cycle)
5. [Understanding Optimization Ideas](#5-understanding-optimization-ideas)
6. [Understanding Optimization Objects](#6-understanding-optimization-objects)
7. [Understanding Optimization Instances](#7-understanding-optimization-instances)
8. [How the Optimizer Makes Decisions](#8-how-the-optimizer-makes-decisions)
9. [Closed-Loop Learning](#9-closed-loop-learning)
10. [Database Tables Explained](#10-database-tables-explained)
11. [Real-World Scenarios](#11-real-world-scenarios)
12. [The Dashboard](#12-the-dashboard)
13. [Configuration and Environment](#13-configuration-and-environment)
14. [Troubleshooting](#14-troubleshooting)
15. [Advanced Topics](#15-advanced-topics)

---

## 1. What is Server Optimization?

**Server optimization is the process of automatically adjusting server settings to reduce energy consumption while maintaining performance.**

Think of it like a smart thermostat for your data center. Just as a thermostat adjusts temperature based on occupancy and time of day, the optimizer adjusts server power settings based on workload and usage patterns.

### What Gets Optimized?

| Category | Examples | Impact |
|----------|----------|--------|
| **CPU** | Governor mode (performance/powersave), frequency scaling | 10-40% power reduction |
| **GPU** | Power limits, clock speeds | 15-50% power reduction |
| **Power** | Power profiles, C-states | 5-20% power reduction |
| **Memory** | Refresh rates, power modes | 2-5% power reduction |
| **System** | Fan curves, sleep states | Varies |

### Key Principle

**The right optimization at the right time.**

- Idle server? → Aggressive power saving
- High load? → Maximum performance
- Mixed workload? → Balanced approach

---

## 2. Why Optimize Servers?

### The Problem

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   TYPICAL DATA CENTER WITHOUT OPTIMIZATION                         │
│                                                                     │
│   Server #1: [████████████████████] 5% CPU usage → 400W power      │
│   Server #2: [██████████████████░░] 85% CPU usage → 450W power     │
│   Server #3: [████████████████████] 3% CPU usage → 380W power      │
│   Server #4: [████████░░░░░░░░░░░░] 40% CPU usage → 420W power     │
│                                                                     │
│   Notice: Server #1 uses almost the same power as Server #2,       │
│   even though Server #1 is IDLE!                                   │
│                                                                     │
│   Why? Servers ship with "performance" mode by default.            │
│   They run at full speed even when doing nothing.                  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### The Solution

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   SAME DATA CENTER WITH ZON RADIANCE OPTIMIZATION                  │
│                                                                     │
│   Server #1: [████████████████████] 5% CPU → 240W (powersave)      │
│   Server #2: [██████████████████░░] 85% CPU → 450W (performance)   │
│   Server #3: [████████████████████] 3% CPU → 220W (powersave)      │
│   Server #4: [████████░░░░░░░░░░░░] 40% CPU → 320W (balanced)      │
│                                                                     │
│   Each server now uses power appropriate to its workload.          │
│                                                                     │
│   Savings:                                                          │
│   • Server #1: 160W saved (40% reduction)                          │
│   • Server #3: 160W saved (42% reduction)                          │
│   • Server #4: 100W saved (24% reduction)                          │
│   • Total: 420W continuous = 10 kWh/day = $45/month                │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### The Math

| Metric | Unoptimized | Optimized | Savings |
|--------|-------------|-----------|---------|
| Power per idle server | 400W | 250W | 150W |
| 100 idle servers × 24h | 960 kWh/day | 600 kWh/day | 360 kWh/day |
| Monthly cost ($0.15/kWh) | $4,320 | $2,700 | **$1,620** |
| Annual savings | - | - | **$19,440** |

---

## 3. The Three-Tier Optimization Model

ZON Radiance uses a three-tier model to organize optimizations:

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                    OPTIMIZATION HIERARCHY                           │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────────┐  │
│   │                  TIER 1: OPTIMIZATION IDEAS                  │  │
│   │                                                              │  │
│   │  "A catalog of WHAT can be done"                            │  │
│   │                                                              │  │
│   │  Examples:                                                   │  │
│   │  • cpu_set_governor - Change CPU scaling mode               │  │
│   │  • gpu_set_power_limit - Cap GPU power draw                 │  │
│   │  • enable_c_states - Allow deeper CPU sleep                 │  │
│   │                                                              │  │
│   │  Properties:                                                 │  │
│   │  • Global (not tied to any server)                          │  │
│   │  • Long-lived (persists forever)                            │  │
│   │  • Created by admins or auto-discovered                     │  │
│   │                                                              │  │
│   └─────────────────────────────────────────────────────────────┘  │
│                              │                                      │
│                              ▼                                      │
│   ┌─────────────────────────────────────────────────────────────┐  │
│   │                TIER 2: OPTIMIZATION OBJECTS                  │  │
│   │                                                              │  │
│   │  "A specific optimization with HOW to do it"                │  │
│   │                                                              │  │
│   │  Examples:                                                   │  │
│   │  • "Set bizon1 CPU to powersave mode"                       │  │
│   │  • "Limit bizon2 GPU to 200W"                               │  │
│   │  • "Enable C6 sleep states on all servers"                  │  │
│   │                                                              │  │
│   │  Properties:                                                 │  │
│   │  • Links to a parent idea                                   │  │
│   │  • Contains specific parameters                             │  │
│   │  • May target a specific server or be a template            │  │
│   │                                                              │  │
│   └─────────────────────────────────────────────────────────────┘  │
│                              │                                      │
│                              ▼                                      │
│   ┌─────────────────────────────────────────────────────────────┐  │
│   │               TIER 3: OPTIMIZATION INSTANCES                 │  │
│   │                                                              │  │
│   │  "A record of WHEN and WHERE it was applied"                │  │
│   │                                                              │  │
│   │  Examples:                                                   │  │
│   │  • "bizon1 powersave applied at 2026-03-05 09:00"          │  │
│   │  • "bizon1 powersave verified at 2026-03-05 09:01"         │  │
│   │  • "bizon2 GPU limit failed at 2026-03-05 10:30"           │  │
│   │                                                              │  │
│   │  Properties:                                                 │  │
│   │  • Always tied to ONE server                                │  │
│   │  • Has a state machine (pending → applied → verified)       │  │
│   │  • Records success/failure and metrics                      │  │
│   │                                                              │  │
│   └─────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Why Three Tiers?

| Tier | Purpose | Example |
|------|---------|---------|
| **Idea** | Define WHAT optimizations exist | "CPU governor change" |
| **Object** | Define HOW to apply it | "Set to powersave on bizon1" |
| **Instance** | Track WHEN it was applied | "Applied 2026-03-05, verified, saved 38%" |

This separation allows:
- Reusable optimization definitions (ideas)
- Specific configurations per server (objects)
- Complete audit trail (instances)
- Learning from outcomes (effectiveness scores)

---

## 4. The 4-Step Optimization Cycle

Every optimization follows this cycle:

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                    THE 4-STEP OPTIMIZATION CYCLE                    │
│                                                                     │
│                                                                     │
│         ┌─────────────┐                      ┌─────────────┐        │
│         │             │                      │             │        │
│         │  1. EVALUATE│──────────────────────│  2. SELECT  │        │
│         │             │                      │             │        │
│         │ Query real  │                      │ Pick best   │        │
│         │ metrics from│     What's the       │ optimization│        │
│         │ database    │     current state?   │ for this    │        │
│         │             │                      │ situation   │        │
│         └──────┬──────┘                      └──────┬──────┘        │
│                │                                    │               │
│                │                                    │               │
│                │      ┌──────────────────┐         │               │
│                │      │                  │         │               │
│                └──────│   LOCAL          │─────────┘               │
│                       │   OPTIMIZER      │                          │
│                ┌──────│   WORKFLOW       │─────────┐               │
│                │      │                  │         │               │
│                │      └──────────────────┘         │               │
│                │                                    │               │
│                │                                    │               │
│         ┌──────▼──────┐                      ┌──────▼──────┐        │
│         │             │                      │             │        │
│         │  4. RECORD  │◀─────────────────────│  3. EXECUTE │        │
│         │             │                      │             │        │
│         │ Update stats│    Did it work?      │ Send command│        │
│         │ and learn   │    Save result.      │ to probe    │        │
│         │ from outcome│                      │ via MCP     │        │
│         │             │                      │             │        │
│         └─────────────┘                      └─────────────┘        │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Breakdown

#### Step 1: EVALUATE
**"What is the current state of this server?"**

```python
# The optimizer queries real metrics from the database
metrics = {
    "cpu_percent": 5.2,      # CPU is nearly idle
    "mem_percent": 45.0,     # Memory half used
    "gpu_percent": 0.0,      # No GPU activity
    "power_watts": 420.0,    # HIGH power for idle!
    "cpu_temp_c": 55.0,      # Cool temperature
    "workload_class": "idle" # Classified as idle
}
```

#### Step 2: SELECT
**"Based on the state, what optimization should we apply?"**

```python
# Selection rules (simplified):
if cpu_temp > 80:
    # Safety first - cool down
    select("cpu_set_governor", params={"governor": "powersave"})
    
elif cpu_percent < 20 and power_watts > 300:
    # Idle but high power - optimize!
    select("cpu_set_governor", params={"governor": "powersave"})
    
elif gpu_percent > 0 and gpu_percent < 30:
    # Low GPU activity - reduce power limit
    select("gpu_set_power_limit", params={"limit_watts": 200})
    
else:
    # No optimization needed
    return None
```

#### Step 3: EXECUTE
**"Apply the optimization via the probe."**

```json
// MCP Request sent to probe
{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
        "name": "cpu_set_governor",
        "arguments": {
            "governor": "powersave"
        }
    }
}

// Probe Response
{
    "result": {
        "success": true,
        "message": "CPU governor set to powersave",
        "affected_cpus": 32
    }
}
```

#### Step 4: RECORD
**"Save the result and update learning statistics."**

```sql
-- Update instance state
UPDATE optimization_instances 
SET state = 'verified',
    verified_at = NOW(),
    result_summary = '{"success": true, "power_before": 420, "power_after": 260}'
WHERE id = 'instance-uuid';

-- Update idea effectiveness (learning!)
UPDATE optimization_ideas
SET success_count = success_count + 1,
    total_applications = total_applications + 1,
    effectiveness_score = (success_count + 1) / (total_applications + 2)
WHERE id = 'idea-uuid';
```

---

## 5. Understanding Optimization Ideas

An **optimization idea** is a template that defines what optimization can be done.

### Example Ideas

| Name | Category | Tool | Safety | Expected Savings |
|------|----------|------|--------|------------------|
| CPU Powersave Mode | cpu | cpu_set_governor | safe | 30% |
| GPU Power Limit 200W | gpu | gpu_set_power_limit | moderate | 25% |
| Enable C6 States | power | enable_c_states | moderate | 15% |
| Fan Curve - Silent | system | set_fan_curve | safe | 5% |

### Idea Properties

```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "CPU Powersave Mode",
    "description": "Switch CPU to powersave governor for idle workloads",
    "category": "cpu",
    "tool_name": "cpu_set_governor",
    "default_params": {"governor": "powersave"},
    "safety_level": "safe",
    "expected_energy_savings_pct": 30.0,
    "requires_reboot": false,
    "auto_rollback_capable": true,
    
    // Learning statistics
    "success_count": 45,
    "failure_count": 3,
    "total_applications": 48,
    "effectiveness_score": 0.9375,
    "avg_energy_savings_actual": 28.5
}
```

### Safety Levels

| Level | Description | When Used |
|-------|-------------|-----------|
| **safe** | No risk of degradation | Idle servers, conservative changes |
| **moderate** | Slight risk, easily reversible | Most optimizations |
| **aggressive** | May impact performance | Only with explicit approval |

---

## 6. Understanding Optimization Objects

An **optimization object** is a concrete optimization with specific parameters, derived from an idea.

### Example Objects

```json
// Object derived from "CPU Powersave Mode" idea
{
    "id": "660e8400-e29b-41d4-a716-446655440001",
    "idea_id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Set bizon1 CPU to powersave",
    "parameters": {"governor": "powersave"},
    "source": "local_optimizer",
    "source_id": "bizon1-sandbox",
    "target_hostname": "bizon1-sandbox",
    "is_template": false,
    "is_validated": false,
    
    // Statistics
    "times_applied": 12,
    "success_count": 11,
    "failure_count": 1,
    "avg_energy_savings_pct": 32.5
}
```

### Object Sources

| Source | Description |
|--------|-------------|
| `local_optimizer` | Created by the per-server optimizer workflow |
| `global_optimizer` | Created by the fleet-wide optimizer |
| `admin` | Manually created by administrator |
| `ao_server` | Suggested by the A/O analysis server |
| `experiment` | Created during A/B testing |

---

## 7. Understanding Optimization Instances

An **optimization instance** tracks a single application of an optimization to a specific server.

### Instance States

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                    OPTIMIZATION INSTANCE STATE MACHINE              │
│                                                                     │
│                                                                     │
│   ┌─────────┐                                                       │
│   │ PENDING │  ─────────────────────────────────────────────────┐  │
│   └────┬────┘       (Instance created, waiting to execute)      │  │
│        │                                                         │  │
│        ▼                                                         │  │
│   ┌──────────┐                                                   │  │
│   │ APPLYING │  ──────────────────────────────────────────────┐ │  │
│   └────┬─────┘       (Command sent to probe)                  │ │  │
│        │                                                       │ │  │
│        ├──────── Success ─────────┐                           │ │  │
│        │                          │                           │ │  │
│        │                          ▼                           │ │  │
│        │                    ┌─────────┐                       │ │  │
│        │                    │ APPLIED │                       │ │  │
│        │                    └────┬────┘                       │ │  │
│        │                         │                            │ │  │
│        │                         ▼                            │ │  │
│        │                   ┌───────────┐                      │ │  │
│        │                   │ VERIFYING │                      │ │  │
│        │                   └─────┬─────┘                      │ │  │
│        │                         │                            │ │  │
│        │           ┌─────────────┼─────────────┐              │ │  │
│        │           │             │             │              │ │  │
│        │           ▼             ▼             ▼              │ │  │
│        │     ┌──────────┐  ┌──────────┐  ┌─────────────┐      │ │  │
│        │     │ VERIFIED │  │  FAILED  │  │ ROLLED_BACK │      │ │  │
│        │     │    ✓     │  │    ✗     │  │      ↩      │      │ │  │
│        │     └──────────┘  └──────────┘  └─────────────┘      │ │  │
│        │                         ▲                            │ │  │
│        │                         │                            │ │  │
│        └──────── Failure ────────┘                            │ │  │
│                                                                │ │  │
│   Legend:                                                      │ │  │
│   • VERIFIED: Optimization worked, permanent                  │ │  │
│   • FAILED: Optimization failed to apply                      │ │  │
│   • ROLLED_BACK: Was applied but reverted (safety/manual)     │ │  │
│                                                                │ │  │
└─────────────────────────────────────────────────────────────────────┘
```

### Example Instance

```json
{
    "id": "770e8400-e29b-41d4-a716-446655440002",
    "object_id": "660e8400-e29b-41d4-a716-446655440001",
    "hostname": "bizon1-sandbox",
    "state": "verified",
    
    // Timestamps
    "created_at": "2026-03-05T09:00:00Z",
    "applied_at": "2026-03-05T09:00:05Z",
    "verified_at": "2026-03-05T09:00:10Z",
    
    // Before/after metrics
    "power_before_watts": 420.0,
    "power_after_watts": 260.0,
    "energy_saved_pct": 38.1,
    
    // Result
    "result_summary": {
        "success": true,
        "message": "CPU governor set to powersave",
        "affected_cpus": 32
    }
}
```

---

## 8. How the Optimizer Makes Decisions

### Decision Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                      OPTIMIZER DECISION FLOW                        │
│                                                                     │
│                                                                     │
│   ┌─────────────────┐                                               │
│   │ Get System State│                                               │
│   │ from Database   │                                               │
│   └────────┬────────┘                                               │
│            │                                                        │
│            ▼                                                        │
│   ┌─────────────────┐                                               │
│   │ Get Applicable  │                                               │
│   │ Ideas           │◀──── Filtered by safety level & category     │
│   └────────┬────────┘                                               │
│            │                                                        │
│            ▼                                                        │
│   ┌─────────────────┐                                               │
│   │ Sort by         │                                               │
│   │ Effectiveness   │◀──── Ideas with higher scores first          │
│   └────────┬────────┘                                               │
│            │                                                        │
│            ▼                                                        │
│   ┌─────────────────┐                                               │
│   │ Check A/O Server│                                               │
│   │ Suggestions     │◀──── May override with smarter suggestion    │
│   └────────┬────────┘                                               │
│            │                                                        │
│            ▼                                                        │
│   ┌─────────────────────────────────────────────────────────────┐  │
│   │                  RULE-BASED SELECTION                        │  │
│   │                                                              │  │
│   │  Priority 1: Safety                                         │  │
│   │  ─────────────────────                                      │  │
│   │  IF cpu_temp > 80°C THEN                                    │  │
│   │      → Force powersave (prevent damage)                     │  │
│   │                                                              │  │
│   │  Priority 2: Idle Optimization                              │  │
│   │  ──────────────────────────                                 │  │
│   │  IF cpu_usage < 20% AND power > 300W THEN                   │  │
│   │      → Apply power saving (biggest opportunity)             │  │
│   │                                                              │  │
│   │  Priority 3: GPU Optimization                               │  │
│   │  ─────────────────────────                                  │  │
│   │  IF gpu_usage > 0 AND gpu_usage < 30% THEN                  │  │
│   │      → Reduce GPU power limit                               │  │
│   │                                                              │  │
│   │  Priority 4: High Power                                     │  │
│   │  ─────────────────────                                      │  │
│   │  IF power > 300W THEN                                       │  │
│   │      → Apply general power optimization                     │  │
│   │                                                              │  │
│   │  Default: No action needed                                  │  │
│   │                                                              │  │
│   └─────────────────────────────────────────────────────────────┘  │
│            │                                                        │
│            ▼                                                        │
│   ┌─────────────────┐                                               │
│   │ Create Object & │                                               │
│   │ Instance        │                                               │
│   └────────┬────────┘                                               │
│            │                                                        │
│            ▼                                                        │
│   ┌─────────────────┐                                               │
│   │ Execute via     │                                               │
│   │ Probe MCP       │                                               │
│   └─────────────────┘                                               │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Selection Criteria

| Factor | Weight | Description |
|--------|--------|-------------|
| Safety | Highest | Never compromise safety for savings |
| Effectiveness Score | High | Prefer optimizations that worked before |
| Expected Savings | Medium | Bigger savings are preferred |
| Recent Success | Medium | Recently successful optimizations are preferred |

---

## 9. Closed-Loop Learning

**The optimizer learns from every optimization it applies.**

### How Learning Works

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                      CLOSED-LOOP LEARNING                           │
│                                                                     │
│                                                                     │
│   Day 1: New Optimization Idea                                      │
│   ─────────────────────────────                                     │
│                                                                     │
│   effectiveness_score = 0.50  (neutral - no data yet)              │
│                                                                     │
│                                                                     │
│   Day 2: Applied 5 times, 4 succeeded                               │
│   ─────────────────────────────────────                             │
│                                                                     │
│   effectiveness_score = (4 + 1) / (5 + 2) = 0.71                   │
│                                                                     │
│   ↑ Score increased! This optimization is working.                 │
│                                                                     │
│                                                                     │
│   Day 10: Applied 50 times, 45 succeeded                            │
│   ──────────────────────────────────────                            │
│                                                                     │
│   effectiveness_score = (45 + 1) / (50 + 2) = 0.88                 │
│                                                                     │
│   ↑ High confidence! Optimizer prefers this idea.                  │
│                                                                     │
│                                                                     │
│   Day 15: Bad firmware update causes failures                       │
│   ───────────────────────────────────────────                       │
│                                                                     │
│   New stats: 50 success, 15 failures (65 total)                    │
│   effectiveness_score = (50 + 1) / (65 + 2) = 0.76                 │
│                                                                     │
│   ↓ Score dropped! Optimizer now prefers other ideas.              │
│                                                                     │
│                                                                     │
│   Day 20: Firmware fixed, successes resume                          │
│   ────────────────────────────────────────                          │
│                                                                     │
│   New stats: 80 success, 15 failures (95 total)                    │
│   effectiveness_score = (80 + 1) / (95 + 2) = 0.84                 │
│                                                                     │
│   ↑ Score recovering! Trust is rebuilding.                         │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### The Effectiveness Formula

```
effectiveness_score = (success_count + 1) / (total_applications + 2)
```

This is a **Bayesian-smoothed success rate**:
- The `+1` and `+2` prevent extreme scores with little data
- New ideas start at 0.50 (50%)
- Requires many applications to reach very high or very low scores

### How Effectiveness Affects Selection

When multiple optimizations could apply:

| Idea | Effectiveness | Selection Priority |
|------|---------------|-------------------|
| CPU Powersave | 0.92 | **1st (preferred)** |
| CPU C-States | 0.78 | 2nd |
| CPU Performance | 0.45 | 3rd |
| Untested Idea | 0.50 | 4th |

---

## 10. Database Tables Explained

### Table Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                    OPTIMIZER DATABASE SCHEMA                        │
│                                                                     │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐    │
│   │                   optimization_ideas                       │    │
│   │                                                            │    │
│   │   • Catalog of all optimization types                     │    │
│   │   • Global (not server-specific)                          │    │
│   │   • Tracks effectiveness for learning                     │    │
│   │                                                            │    │
│   └───────────────────────┬───────────────────────────────────┘    │
│                           │                                         │
│                           │ idea_id                                 │
│                           ▼                                         │
│   ┌───────────────────────────────────────────────────────────┐    │
│   │                  optimization_objects                      │    │
│   │                                                            │    │
│   │   • Concrete optimizations with parameters                │    │
│   │   • May be templates or server-specific                   │    │
│   │   • Tracks application statistics                         │    │
│   │                                                            │    │
│   └───────────────────────┬───────────────────────────────────┘    │
│                           │                                         │
│                           │ object_id                               │
│                           ▼                                         │
│   ┌───────────────────────────────────────────────────────────┐    │
│   │                 optimization_instances                     │    │
│   │                                                            │    │
│   │   • One record per application                            │    │
│   │   • Tracks state machine (pending → verified)             │    │
│   │   • Records before/after metrics                          │    │
│   │                                                            │    │
│   └───────────────────────────────────────────────────────────┘    │
│                                                                     │
│                                                                     │
│   Supporting Tables:                                                │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐    │
│   │                    local_optimizer                         │    │
│   │                                                            │    │
│   │   • One record per server                                 │    │
│   │   • Tracks last optimization time                         │    │
│   │   • Configuration for per-server behavior                 │    │
│   │                                                            │    │
│   └───────────────────────────────────────────────────────────┘    │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐    │
│   │                    server_metrics                          │    │
│   │                                                            │    │
│   │   • Real-time metrics from probes                         │    │
│   │   • CPU, memory, power, temperature, GPU                  │    │
│   │   • Used by evaluate_system_state activity                │    │
│   │                                                            │    │
│   └───────────────────────────────────────────────────────────┘    │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Sandbox vs Production Tables

The optimizer supports two modes:

| Mode | Table Prefix | Use Case |
|------|--------------|----------|
| **sandbox** | `sandbox_` | Development, testing, safe experimentation |
| **production** | (none) | Live production systems |

Set via environment variable:
```bash
OPTIMIZER_ENV=sandbox    # Uses sandbox_optimization_ideas, etc.
OPTIMIZER_ENV=production # Uses optimization_ideas, etc.
```

---

## 11. Real-World Scenarios

### Scenario 1: Idle Server Optimization

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   SCENARIO: bizon1 is idle but using high power                    │
│                                                                     │
│                                                                     │
│   Current State:                                                    │
│   • CPU: 5%           ← Idle                                       │
│   • Memory: 40%       ← Normal                                     │
│   • GPU: 0%           ← Not in use                                 │
│   • Power: 420W       ← HIGH for idle!                             │
│   • Governor: performance                                          │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Optimizer Decision:                                               │
│   1. EVALUATE: cpu_usage=5% < 20%, power=420W > 300W              │
│   2. SELECT: "CPU Powersave Mode" (effectiveness=0.92)            │
│   3. EXECUTE: cpu_set_governor(governor="powersave")              │
│   4. RECORD: state=verified, power_before=420W, power_after=260W  │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Result:                                                           │
│   • Power reduced from 420W to 260W                                │
│   • Savings: 160W (38%)                                            │
│   • Performance: Unchanged (server was idle)                       │
│   • Effectiveness score: Updated from 0.92 to 0.93                │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Scenario 2: High Temperature Safety

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   SCENARIO: bizon2 CPU temperature is critical                     │
│                                                                     │
│                                                                     │
│   Current State:                                                    │
│   • CPU: 85%          ← High workload                              │
│   • CPU Temp: 92°C    ← CRITICAL!                                  │
│   • Memory: 70%       ← Normal                                     │
│   • Power: 480W       ← Expected for high load                     │
│   • Governor: performance                                          │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Optimizer Decision:                                               │
│   1. EVALUATE: cpu_temp=92°C > 80°C threshold                      │
│   2. SELECT: "CPU Powersave Mode" (SAFETY OVERRIDE)               │
│   3. EXECUTE: cpu_set_governor(governor="powersave")              │
│   4. RECORD: state=verified, reason="thermal_protection"          │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Result:                                                           │
│   • CPU frequency reduced automatically                            │
│   • Temperature drops to 78°C                                      │
│   • Some performance impact (acceptable for safety)                │
│   • Note: Once temp normalizes, may restore performance mode       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Scenario 3: GPU Optimization

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   SCENARIO: bizon3 GPU is underutilized                            │
│                                                                     │
│                                                                     │
│   Current State:                                                    │
│   • CPU: 30%          ← Light workload                             │
│   • GPU: 15%          ← Underutilized                              │
│   • GPU Power: 300W   ← Full power limit                           │
│   • Total Power: 520W                                              │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Optimizer Decision:                                               │
│   1. EVALUATE: gpu_usage=15% > 0 AND < 30%                        │
│   2. SELECT: "GPU Power Limit 200W" (effectiveness=0.78)          │
│   3. EXECUTE: gpu_set_power_limit(limit_watts=200)                │
│   4. RECORD: state=verified, gpu_power_before=300W, after=200W    │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Result:                                                           │
│   • GPU power capped at 200W                                       │
│   • Total power reduced to 420W                                    │
│   • Savings: 100W (19%)                                            │
│   • Performance: Unchanged (GPU had headroom)                      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Scenario 4: Failed Optimization

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   SCENARIO: Optimization fails due to permissions                  │
│                                                                     │
│                                                                     │
│   Current State:                                                    │
│   • Server: bizon4-new (newly onboarded)                           │
│   • CPU: 10%                                                       │
│   • Power: 380W                                                    │
│   • Governor: performance                                          │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Optimizer Attempt:                                                │
│   1. EVALUATE: cpu_usage=10% < 20%                                 │
│   2. SELECT: "CPU Powersave Mode"                                  │
│   3. EXECUTE: cpu_set_governor(governor="powersave")              │
│                                                                     │
│   Probe Response:                                                   │
│   {                                                                 │
│     "success": false,                                              │
│     "error": "Permission denied: /sys/devices/system/cpu/..."     │
│   }                                                                 │
│                                                                     │
│   4. RECORD: state=failed, error="Permission denied"              │
│                                                                     │
│   ─────────────────────────────────────────────────────────────    │
│                                                                     │
│   Result:                                                           │
│   • Optimization NOT applied                                       │
│   • Instance marked as "failed"                                    │
│   • Effectiveness score slightly decreased (0.92 → 0.91)          │
│   • Alert raised for admin to fix permissions                      │
│                                                                     │
│   Resolution:                                                       │
│   Admin runs: sudo chmod +w /sys/devices/system/cpu/*/cpufreq/*   │
│   Next optimization attempt will succeed.                          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 12. The Dashboard

The Optimizers Dashboard provides visibility into all optimization activity.

### Dashboard Sections

#### 1. Summary Cards
Shows high-level metrics at a glance:

| Metric | Description |
|--------|-------------|
| Total Optimizations | Number of optimization instances applied |
| Success Rate | Percentage of verified vs failed optimizations |
| Avg Effectiveness | Average effectiveness score across all ideas |
| Active Optimizers | Number of servers with optimization enabled |

#### 2. Recent Optimizations Table
Lists the last 20 optimization instances:

| Time | Hostname | Optimization | State | Result |
|------|----------|--------------|-------|--------|
| 5 min ago | bizon1-sandbox | CPU Powersave | ✅ verified | 38% savings |
| 12 min ago | bizon2-sandbox | GPU Limit | ✅ verified | 25% savings |
| 1 hour ago | bizon3-sandbox | C-States | ❌ failed | Permission denied |

#### 3. Effectiveness Leaderboard
Shows optimization ideas ranked by effectiveness:

| Rank | Name | Category | Effectiveness | Success/Total |
|------|------|----------|---------------|---------------|
| 1 | CPU Powersave | cpu | 🟢 93% | 45/48 |
| 2 | GPU Limit 200W | gpu | 🟢 78% | 15/19 |
| 3 | Enable C-States | power | 🟡 65% | 8/12 |
| 4 | New Idea | system | 🔴 40% | 2/5 |

#### 4. Optimizer Status Grid
Shows the health of each server's optimizer:

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  bizon1     │  │  bizon2     │  │  bizon3     │
│  🟢 Active  │  │  🟡 Stale   │  │  ⚪ Never   │
│  Last: 5m   │  │  Last: 2h   │  │  Last: -    │
│  Total: 12  │  │  Total: 8   │  │  Total: 0   │
└─────────────┘  └─────────────┘  └─────────────┘
```

---

## 13. Configuration and Environment

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPTIMIZER_ENV` | `sandbox` | `sandbox` or `production` - selects table prefix |
| `SUPABASE_URL` | (required) | Supabase project URL |
| `SUPABASE_SERVICE_KEY` | (required) | Supabase service role key |
| `AO_SERVER_URL` | `http://localhost:8765` | A/O Server URL for suggestions |
| `OPTIMIZATION_TIMEOUT_SECONDS` | `120` | Timeout for probe commands |

### Example .env File

```bash
# Optimizer Configuration
OPTIMIZER_ENV=sandbox

# Supabase Connection
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=eyJ...your-service-key...

# A/O Server (optional)
AO_SERVER_URL=http://localhost:8765

# Timeouts
OPTIMIZATION_TIMEOUT_SECONDS=120
SUPABASE_ACTIVITY_TIMEOUT_SECONDS=10
```

### Safety Level Configuration

Configure which safety levels are allowed:

```python
# In workflow configuration
safety_level = "moderate"  # Options: "safe", "moderate", "aggressive"

# "safe" - Only safe optimizations (reversible, no risk)
# "moderate" - Safe + moderate risk (default)
# "aggressive" - All optimizations (requires explicit approval)
```

---

## 14. Troubleshooting

### Common Issues

#### Issue: "No metrics found for hostname"

**Symptom:** Optimization fails with "No metrics found"

**Cause:** Probe is not collecting metrics, or hostname doesn't match

**Solution:**
```sql
-- Check if metrics exist
SELECT host, COUNT(*), MAX(ts) as latest
FROM sandbox_server_metrics
WHERE host LIKE '%bizon%'
GROUP BY host;

-- If empty, verify probe is running and collecting
```

#### Issue: "Permission denied" on optimization

**Symptom:** Optimization fails with permission error

**Cause:** Probe doesn't have permission to change system settings

**Solution:**
```bash
# On the server, grant permissions
sudo chmod +w /sys/devices/system/cpu/*/cpufreq/scaling_governor
# Or run probe with elevated privileges
```

#### Issue: Low effectiveness score

**Symptom:** An optimization's effectiveness keeps dropping

**Cause:** The optimization is failing frequently

**Solution:**
```sql
-- Check recent failures
SELECT i.*, o.name 
FROM sandbox_optimization_instances i
JOIN sandbox_optimization_objects o ON i.object_id = o.id
WHERE i.state = 'failed'
ORDER BY i.created_at DESC
LIMIT 10;

-- Look at error messages to identify pattern
```

#### Issue: Optimizer not running

**Symptom:** No optimizations being applied

**Cause:** Worker not running or not connected to Temporal

**Solution:**
```bash
# Check worker process
ps aux | grep "src.worker.main"

# Check Temporal UI for running workers
open http://localhost:8080

# Restart worker if needed
cd orchestrator/event-router
python -m src.worker.main
```

### Diagnostic Queries

```sql
-- Recent optimization activity
SELECT 
    i.hostname,
    i.state,
    i.created_at,
    o.name as optimization_name,
    i.result_summary
FROM sandbox_optimization_instances i
JOIN sandbox_optimization_objects o ON i.object_id = o.id
ORDER BY i.created_at DESC
LIMIT 20;

-- Effectiveness scores
SELECT 
    name,
    category,
    effectiveness_score,
    success_count,
    failure_count,
    total_applications
FROM sandbox_optimization_ideas
WHERE is_active = true
ORDER BY effectiveness_score DESC;

-- Optimizer health
SELECT 
    hostname,
    enabled,
    last_optimization_at,
    total_optimizations,
    CASE 
        WHEN last_optimization_at > NOW() - INTERVAL '1 hour' THEN 'active'
        WHEN last_optimization_at IS NOT NULL THEN 'stale'
        ELSE 'never'
    END as status
FROM sandbox_local_optimizer;
```

---

## 15. Advanced Topics

### A/O Server Integration

The A/O (Analysis & Optimization) Server provides intelligent suggestions:

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                    A/O SERVER INTEGRATION                           │
│                                                                     │
│                                                                     │
│   Optimizer Workflow                                                │
│         │                                                           │
│         │ 1. Get current system state                              │
│         ▼                                                           │
│   ┌───────────────┐                                                │
│   │ A/O Server    │                                                │
│   │               │                                                │
│   │ • Analyzes    │◀─── 2. Request suggestions for hostname       │
│   │   metrics     │                                                │
│   │ • Clusters    │───▶ 3. Return prioritized suggestions         │
│   │   similar     │                                                │
│   │   servers     │                                                │
│   │ • Suggests    │                                                │
│   │   optimizations│                                               │
│   └───────────────┘                                                │
│         │                                                           │
│         ▼                                                           │
│   4. Optimizer considers A/O suggestions                           │
│      alongside rule-based selection                                │
│         │                                                           │
│         ▼                                                           │
│   5. Best optimization selected and executed                       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Global Optimizer (Fleet-Wide)

For data centers with many servers:

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                      GLOBAL OPTIMIZER                               │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐    │
│   │                    Global Optimizer                        │    │
│   │                                                            │    │
│   │   • Manages multiple servers as a fleet                   │    │
│   │   • Coordinates optimizations across servers              │    │
│   │   • Balances workload and power across the fleet         │    │
│   │                                                            │    │
│   └─────────────────────────┬─────────────────────────────────┘    │
│                             │                                       │
│                Scatter (parallel)                                   │
│                             │                                       │
│         ┌──────────────┬────┴────┬──────────────┐                  │
│         ▼              ▼         ▼              ▼                  │
│   ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐      │
│   │ Local Opt │  │ Local Opt │  │ Local Opt │  │ Local Opt │      │
│   │  bizon1   │  │  bizon2   │  │  bizon3   │  │  bizon4   │      │
│   └───────────┘  └───────────┘  └───────────┘  └───────────┘      │
│         │              │              │              │              │
│         └──────────────┴──────┬───────┴──────────────┘              │
│                               │                                     │
│                       Gather (results)                              │
│                               │                                     │
│                               ▼                                     │
│                    ┌───────────────────┐                           │
│                    │ Aggregate Results │                           │
│                    │ • Total savings   │                           │
│                    │ • Success rate    │                           │
│                    │ • Recommendations │                           │
│                    └───────────────────┘                           │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Scheduler Workflow

Automatic optimization on a schedule:

```python
# Scheduler runs every 30 minutes (configurable)
# For each enabled local optimizer:
#   1. Check if optimization is due
#   2. Trigger local optimizer workflow
#   3. Record result

# Configuration in local_optimizer table:
{
    "hostname": "bizon1-sandbox",
    "enabled": true,
    "optimization_interval_minutes": 30,
    "last_optimization_at": "2026-03-05T09:00:00Z"
}
```

### A/B Testing (Experiments)

Test new optimizations safely:

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│                    A/B EXPERIMENT WORKFLOW                          │
│                                                                     │
│   1. Create Experiment                                              │
│      • Control: Current behavior (no change)                       │
│      • Treatment: New optimization                                 │
│      • Split: 50/50 across similar servers                        │
│                                                                     │
│   2. Run for Duration                                               │
│      • Collect metrics from both groups                            │
│      • Track power, performance, failures                          │
│                                                                     │
│   3. Analyze Results                                                │
│      • Statistical significance testing                            │
│      • Compare energy savings                                      │
│      • Check for regressions                                       │
│                                                                     │
│   4. Decision                                                       │
│      • If treatment wins: Roll out to all servers                  │
│      • If control wins: Discard treatment                          │
│      • If inconclusive: Extend experiment                          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Summary

ZON Radiance's server optimization system:

1. **Monitors** servers via probes collecting real-time metrics
2. **Evaluates** system state using the latest data from the database
3. **Selects** the best optimization based on rules and learned effectiveness
4. **Executes** optimizations via MCP commands to probes
5. **Records** results and updates learning statistics
6. **Learns** from outcomes to improve future decisions

The result: **Automatic energy savings with zero manual intervention**, while maintaining performance and safety.

---

**Next Steps:**
- Review the [ENERGY_ASI_BUILD_PLAN.md](./ENERGY_ASI_BUILD_PLAN.md) for implementation details
- Check the [ZON_RADIANCE_BEGINNERS_GUIDE.md](./ZON_RADIANCE_BEGINNERS_GUIDE.md) for the full system overview
- Access the Optimizers Dashboard at http://localhost:3000/optimizers

---

*Last updated: March 5, 2026*
