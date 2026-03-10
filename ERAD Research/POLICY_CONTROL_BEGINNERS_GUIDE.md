# Policy Control for Beginners Guide

## Moving from Direct Control to Autonomous Policy-Based Optimization

> **Audience**: Engineering team, architects, technical stakeholders  
> **Purpose**: Explore policy control as the future architecture for ZON Radiance  
> **Status**: DESIGN EXPLORATION — Options and tradeoffs for team discussion  
> **Last Updated**: March 5, 2026

---

## Table of Contents

1. [Direct Control vs Policy Control](#1-direct-control-vs-policy-control)
2. [Why Policy Control?](#2-why-policy-control)
3. [Four Decision Authority Models](#3-four-decision-authority-models)
4. [Policy Structure Options](#4-policy-structure-options)
5. [Three Temporal Architecture Options](#5-three-temporal-architecture-options)
6. [High-Level Workflow Designs](#6-high-level-workflow-designs)
7. [Migration Path](#7-migration-path)
8. [Recommendations](#8-recommendations)

---

## 1. Direct Control vs Policy Control

### The Current State: Direct Control

In the current ZON Radiance architecture, the **Local Optimizer directly commands** the probe:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DIRECT CONTROL (Current State)                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐                           ┌──────────────┐              │
│   │    Global    │                           │    Probe     │              │
│   │   Optimizer  │                           │  (Server A)  │              │
│   └──────┬───────┘                           └──────▲───────┘              │
│          │                                          │                       │
│          │ "Optimize servers                        │ "Set CPU governor     │
│          │  in Cluster 3"                          │  to powersave"        │
│          ▼                                          │                       │
│   ┌──────────────┐        EXPLICIT COMMAND         │                       │
│   │    Local     │─────────────────────────────────┘                       │
│   │   Optimizer  │                                                         │
│   │              │                                                         │
│   │ Decides:     │                                                         │
│   │ • WHAT to do │                                                         │
│   │ • WHEN to do │                                                         │
│   │ • HOW to do  │                                                         │
│   └──────────────┘                                                         │
│                                                                             │
│   The Local Optimizer makes ALL decisions and sends EXPLICIT commands.      │
│   The Probe is a passive executor — it does exactly what it's told.         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**How it works today:**
1. Local Optimizer evaluates server state
2. Local Optimizer decides: "Set CPU governor to powersave"
3. Local Optimizer sends explicit command to Probe via MCP
4. Probe executes command exactly as specified
5. Local Optimizer checks result, records learning

**The Probe's role:** Dumb executor. No decision-making. Does exactly what it's told.

---

### The Future State: Policy Control

In **Policy Control**, the optimizer sets **constraints and goals**, and something closer to the server makes real-time decisions within those bounds:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        POLICY CONTROL (Future State)                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐                                                         │
│   │    Global    │                                                         │
│   │   Optimizer  │                                                         │
│   └──────┬───────┘                                                         │
│          │                                                                  │
│          │ "Fleet policy: Reduce energy                                    │
│          │  20% while maintaining SLOs"                                    │
│          ▼                                                                  │
│   ┌──────────────┐                           ┌──────────────┐              │
│   │    Local     │        POLICY             │   Decision   │              │
│   │   Optimizer  │──────────────────────────▶│    Maker     │              │
│   │              │                           │  (on/near    │              │
│   │ Sets:        │   "Power budget: 200W     │   server)    │              │
│   │ • Constraints│    Latency SLO: <10ms     │              │              │
│   │ • Goals      │    Allowed actions: [...]"│ Decides:     │              │
│   │ • Boundaries │                           │ • WHAT to do │              │
│   └──────────────┘                           │ • WHEN to do │              │
│                                              │ • HOW to do  │              │
│                                              └──────┬───────┘              │
│                                                     │                       │
│                                                     │ ACTIONS               │
│                                                     ▼                       │
│                                              ┌──────────────┐              │
│                                              │    Probe     │              │
│                                              │  (Server A)  │              │
│                                              └──────────────┘              │
│                                                                             │
│   The Local Optimizer sets POLICIES (what's allowed, what's the goal).      │
│   A decision maker (probe, agent, or optimizer) acts AUTONOMOUSLY within    │
│   those bounds to achieve the goal.                                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**How it would work:**
1. Global Optimizer sets fleet-wide policy constraints
2. Local Optimizer refines policy for specific server context
3. Policy is deployed to decision-making entity
4. Decision maker continuously optimizes within policy bounds
5. System monitors for policy violations and goal achievement

**Key difference:** The optimizer says "stay within these bounds and achieve this goal" rather than "do this specific thing right now."

---

### Side-by-Side Comparison

| Aspect | Direct Control | Policy Control |
|--------|---------------|----------------|
| **Command style** | Imperative ("do X now") | Declarative ("maintain state Y") |
| **Decision location** | Centralized (Local Optimizer) | Distributed (closer to server) |
| **Latency** | High (round-trip to optimizer) | Low (local decisions) |
| **Adaptability** | Low (waits for next cycle) | High (continuous adjustment) |
| **Network dependency** | High (every decision needs network) | Low (operates within policy) |
| **Complexity** | Simple (one decision maker) | Complex (distributed logic) |
| **Auditability** | Easy (all decisions logged centrally) | Harder (decisions made locally) |
| **Failure mode** | Safe (no network = no changes) | Risky (local agent continues) |

---

## 2. Why Policy Control?

### Problems with Direct Control

| Problem | Impact |
|---------|--------|
| **Latency** | Round-trip to optimizer takes 100ms-1s; server state may have changed |
| **Scalability** | Optimizer becomes bottleneck as fleet grows |
| **Network dependency** | Network issues = optimization stops |
| **Reaction speed** | Can't respond to sub-second changes (thermal spikes, load bursts) |
| **Optimization frequency** | Limited by cycle time (typically 15-30 min) |

### Benefits of Policy Control

| Benefit | Description |
|---------|-------------|
| **Real-time response** | Local decisions in milliseconds, not seconds |
| **Resilience** | Continues optimizing even if network is down |
| **Scalability** | Optimizer load doesn't grow linearly with fleet size |
| **Continuous optimization** | Always adjusting, not just at cycle boundaries |
| **Edge intelligence** | Decisions made with freshest data |

### When Direct Control is Still Better

| Scenario | Why Direct Control Works |
|----------|--------------------------|
| **Initial deployment** | Simpler to implement and debug |
| **High-risk changes** | Central approval for dangerous operations |
| **Coordinated changes** | Fleet-wide changes need central orchestration |
| **Audit requirements** | Easier to prove exactly what was decided and why |

---

## 3. Four Decision Authority Models

The key architectural question: **Who makes real-time decisions within policy bounds?**

---

### Model A: Autonomous Probe

The probe itself has intelligence to make decisions within policy constraints.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     MODEL A: AUTONOMOUS PROBE                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐        Policy               ┌──────────────────────────┐│
│   │    Local     │    ─────────────────────▶   │       PROBE              ││
│   │   Optimizer  │    "power_budget: 200W      │                          ││
│   └──────────────┘     latency_slo: 10ms       │  ┌────────────────────┐  ││
│                        allowed_governors:      │  │  Policy Engine     │  ││
│                        [powersave, schedutil]" │  │  (embedded logic)  │  ││
│                                                │  │                    │  ││
│                                                │  │  IF power > 180W   │  ││
│                                                │  │  AND cpu < 30%     │  ││
│                                                │  │  THEN → powersave  │  ││
│                                                │  └────────┬───────────┘  ││
│                                                │           │              ││
│                                                │           ▼              ││
│                                                │  ┌────────────────────┐  ││
│                                                │  │  Actuators         │  ││
│                                                │  │  (cpufreq, nvidia) │  ││
│                                                │  └────────────────────┘  ││
│                                                └──────────────────────────┘│
│                                                                             │
│   Probe contains decision logic and acts autonomously within policy.        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Lowest latency** | Decisions in microseconds; no network round-trip |
| **Maximum resilience** | Works even if entire control plane is down |
| **Freshest data** | Decides based on real-time metrics, not stale samples |
| **Simplest network** | Only needs to receive policies, not constant commands |
| **Best for fast transients** | Can respond to thermal spikes, load bursts instantly |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Probe complexity** | Probe becomes much more complex; more code, more bugs |
| **Update challenges** | Policy engine updates require probe redeployment |
| **Limited intelligence** | Can't do sophisticated ML/AI reasoning on-probe |
| **Audit difficulty** | Decisions made locally are harder to log centrally |
| **Testing complexity** | Must test decision logic on every probe variant |
| **Resource consumption** | Decision engine uses server CPU/memory |

#### Best For

- Latency-critical environments (real-time systems)
- Unreliable network conditions
- Simple, well-defined policies
- Edge deployments with limited connectivity

---

### Model B: Local Agent on Server

A lightweight daemon/agent runs alongside the probe, interpreting policies.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     MODEL B: LOCAL AGENT                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐        Policy               ┌──────────────────────────┐│
│   │    Local     │    ─────────────────────▶   │    SERVER                ││
│   │   Optimizer  │                             │                          ││
│   └──────────────┘                             │  ┌────────────────────┐  ││
│                                                │  │   LOCAL AGENT      │  ││
│                                                │  │   (zon-agent)      │  ││
│                                                │  │                    │  ││
│                                                │  │  • Receives policy │  ││
│                                                │  │  • Monitors metrics│  ││
│                                                │  │  • Makes decisions │  ││
│                                                │  │  • Commands probe  │  ││
│                                                │  └────────┬───────────┘  ││
│                                                │           │              ││
│                                                │           │ local cmd    ││
│                                                │           ▼              ││
│                                                │  ┌────────────────────┐  ││
│                                                │  │      PROBE         │  ││
│                                                │  │  (passive executor)│  ││
│                                                │  └────────────────────┘  ││
│                                                └──────────────────────────┘│
│                                                                             │
│   Agent handles policy logic; Probe remains a simple executor.              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Separation of concerns** | Probe stays simple; agent handles policy |
| **Independent updates** | Can update agent without changing probe |
| **Local but sophisticated** | Agent can have more complex logic than embedded probe |
| **Low latency** | Local communication (IPC/localhost), no network |
| **Easier auditing** | Agent can log decisions locally, batch upload |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Two components to deploy** | Agent + Probe per server; more operational complexity |
| **Agent reliability** | What if agent crashes? Need supervisor, restarts |
| **Resource overhead** | Agent consumes additional server resources |
| **Coordination complexity** | Agent-probe communication protocol needed |
| **Still limited** | Agent on server can't easily coordinate across servers |

#### Best For

- Environments requiring probe simplicity
- When policy logic changes frequently
- When audit/logging requirements are strict
- Hybrid on-prem/cloud deployments

---

### Model C: Local Optimizer (Remote) with Policy Rules

The Local Optimizer still makes decisions, but based on declarative policy rules rather than imperative logic.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     MODEL C: POLICY-DRIVEN REMOTE OPTIMIZER                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐                                                         │
│   │    Global    │                                                         │
│   │   Optimizer  │                                                         │
│   └──────┬───────┘                                                         │
│          │ Fleet policies                                                   │
│          ▼                                                                  │
│   ┌──────────────┐                                                         │
│   │    Local     │                                                         │
│   │   Optimizer  │                                                         │
│   │              │                                                         │
│   │ ┌──────────────────────────────────────┐                              │
│   │ │         POLICY ENGINE                 │                              │
│   │ │                                       │                              │
│   │ │  Policy: "server-type: web"           │                              │
│   │ │    power_budget: 200W                 │                              │
│   │ │    latency_slo: 10ms                  │                              │
│   │ │    rules:                             │                              │
│   │ │      - IF idle_5min THEN powersave    │                              │
│   │ │      - IF latency > slo THEN boost    │                              │
│   │ │                                       │                              │
│   │ │  Evaluates rules → Generates commands │                              │
│   │ └──────────────────────────────────────┘                              │
│   └──────┬───────┘                                                         │
│          │ Commands (derived from policy)                                   │
│          ▼                                                                  │
│   ┌──────────────┐                                                         │
│   │    Probe     │                                                         │
│   └──────────────┘                                                         │
│                                                                             │
│   Optimizer uses policies to generate commands; still centralized but       │
│   policy-driven rather than hard-coded logic.                               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Minimal architecture change** | Same components, different decision logic |
| **Central visibility** | All decisions still made centrally, easy to audit |
| **Policy flexibility** | Change behavior by updating policies, not code |
| **Sophisticated reasoning** | Optimizer can use ML/AI, E-RAD learning |
| **Coordination** | Easy to coordinate across servers (optimizer sees fleet) |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Still has latency** | Round-trip to optimizer for every decision |
| **Network dependent** | No optimization if network is down |
| **Scalability limits** | Optimizer still processes every server |
| **Not truly autonomous** | Just a different way of programming the optimizer |
| **Reaction speed** | Still limited to optimization cycle frequency |

#### Best For

- Incremental migration from direct control
- When central coordination is critical
- When sophisticated AI/ML reasoning is needed
- When audit requirements demand central logging

---

### Model D: Hybrid (Tiered Decision-Making)

Different decisions at different levels based on urgency and complexity.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     MODEL D: HYBRID / TIERED                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   TIER 1: GLOBAL (Fleet-wide, strategic)                                    │
│   ┌──────────────┐                                                         │
│   │    Global    │  Decisions: Power budgets, maintenance windows,         │
│   │   Optimizer  │             fleet-wide policies, experiment design      │
│   └──────┬───────┘  Frequency: Hourly / Daily                               │
│          │                                                                  │
│   TIER 2: LOCAL OPTIMIZER (Server group, tactical)                          │
│   ┌──────┴───────┐                                                         │
│   │    Local     │  Decisions: Which optimization strategy, policy         │
│   │   Optimizer  │             selection, coordination across servers      │
│   └──────┬───────┘  Frequency: Every 5-15 minutes                          │
│          │                                                                  │
│   TIER 3: ON-SERVER (Individual server, operational)                        │
│   ┌──────┴───────┐                                                         │
│   │ Local Agent  │  Decisions: Moment-to-moment tuning within policy,      │
│   │  or Probe    │             thermal response, load adaptation           │
│   └──────────────┘  Frequency: Seconds / Sub-second                        │
│                                                                             │
│                                                                             │
│   DECISION ROUTING:                                                         │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │  Fast/Simple → Local (Tier 3)     "Power spiked, reduce frequency"  │  │
│   │  Medium      → Optimizer (Tier 2) "Server idle 5min, change mode"   │  │
│   │  Complex     → Global (Tier 1)    "Rebalance fleet power budget"    │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Best of all worlds** | Fast local response + sophisticated central reasoning |
| **Right-sized decisions** | Simple decisions local, complex decisions central |
| **Resilience** | Local tier continues if central is unavailable |
| **Scalable** | Distributes load appropriately |
| **Flexible** | Can tune which decisions go where |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Most complex** | Three tiers of decision logic to implement and test |
| **Coordination overhead** | Tiers must communicate, may conflict |
| **Debugging difficulty** | "Where was this decision made?" |
| **Policy complexity** | Policies must define decision boundaries |
| **More failure modes** | Each tier can fail independently |

#### Best For

- Large-scale deployments (1000+ servers)
- Mixed criticality environments
- When different response times are needed for different situations
- Production-ready, mature implementations

---

### Decision Authority Summary

| Model | Latency | Resilience | Complexity | Scalability | Auditability |
|-------|---------|------------|------------|-------------|--------------|
| **A: Autonomous Probe** | ⭐⭐⭐ Best | ⭐⭐⭐ Best | ⭐⭐ High | ⭐⭐⭐ Best | ⭐ Hardest |
| **B: Local Agent** | ⭐⭐⭐ Best | ⭐⭐⭐ Best | ⭐⭐ High | ⭐⭐⭐ Best | ⭐⭐ Medium |
| **C: Remote Optimizer** | ⭐ Worst | ⭐ Worst | ⭐⭐⭐ Low | ⭐ Worst | ⭐⭐⭐ Best |
| **D: Hybrid** | ⭐⭐ Good | ⭐⭐ Good | ⭐ Highest | ⭐⭐ Good | ⭐⭐ Medium |

---

## 4. Policy Structure Options

Regardless of where decisions are made, policies need a structure. Here are the options:

### Option 1: Constraint Envelope

Define boundaries within which the system must operate.

```yaml
# Constraint Envelope Policy
policy:
  name: "web-server-standard"
  version: 1
  
  constraints:
    power:
      min_watts: 100
      max_watts: 250
      target_watts: 180
    
    performance:
      latency_p99_ms: 10
      throughput_min_rps: 1000
    
    thermal:
      max_temp_celsius: 80
    
    stability:
      min_uptime_percent: 99.9
  
  allowed_actions:
    cpu:
      - governor: [powersave, schedutil, performance]
      - frequency_range: [1.2GHz, 3.8GHz]
    gpu:
      - power_limit_range: [100W, 300W]
```

**How it works**: The decision maker can take ANY action that keeps the system within all constraints.

**Pros**: Maximum flexibility; outcome-focused
**Cons**: Complex constraint solver needed; may thrash between states

---

### Option 2: Rule-Based Triggers

Define specific IF-THEN rules for state transitions.

```yaml
# Rule-Based Policy
policy:
  name: "web-server-rules"
  version: 1
  
  rules:
    - name: "idle-powersave"
      condition:
        cpu_percent: "< 20"
        duration_minutes: 5
      action:
        set_governor: "powersave"
      priority: 10
    
    - name: "load-performance"
      condition:
        cpu_percent: "> 70"
        OR:
          latency_p99_ms: "> 8"  # approaching SLO
      action:
        set_governor: "performance"
      priority: 20
    
    - name: "thermal-throttle"
      condition:
        temperature_celsius: "> 75"
      action:
        reduce_power_percent: 20
      priority: 100  # highest priority
```

**How it works**: Evaluate rules in priority order; first matching rule wins.

**Pros**: Predictable; easy to understand and audit; deterministic
**Cons**: May miss optimization opportunities; requires anticipating all scenarios

---

### Option 3: Goal-Oriented

Define high-level objectives and let the system figure out how to achieve them.

```yaml
# Goal-Oriented Policy
policy:
  name: "web-server-goals"
  version: 1
  
  objectives:
    primary:
      - type: "minimize"
        metric: "power_consumption"
        weight: 0.6
    
    constraints:  # hard limits that cannot be violated
      - metric: "latency_p99_ms"
        operator: "<="
        value: 10
      - metric: "error_rate_percent"
        operator: "<="
        value: 0.1
    
    secondary:
      - type: "minimize"
        metric: "temperature"
        weight: 0.2
      - type: "maximize"
        metric: "throughput"
        weight: 0.2
  
  optimization:
    algorithm: "gradient_descent"  # or "bayesian", "genetic"
    evaluation_window: "5m"
    exploration_rate: 0.1  # try new things 10% of the time
```

**How it works**: System continuously optimizes toward goals while respecting constraints.

**Pros**: Most flexible; finds non-obvious optimizations; adapts to changing conditions
**Cons**: Hardest to predict; may make surprising decisions; requires sophisticated optimizer

---

### Option 4: Tiered Policies (Hierarchical)

Global policies constrain local policies.

```yaml
# Global Policy (Fleet-wide)
global_policy:
  name: "datacenter-policy"
  
  fleet_constraints:
    total_power_budget_kw: 500
    maintenance_window: "02:00-06:00 UTC"
    
  server_type_defaults:
    web:
      power_budget_watts: 200
      latency_slo_ms: 10
    gpu:
      power_budget_watts: 500
      utilization_target: 0.8

---

# Local Policy (Per-server, must fit within global)
local_policy:
  server: "web-server-42"
  inherits: "global_policy.server_type_defaults.web"
  
  overrides:
    # Can be MORE restrictive than global, never less
    power_budget_watts: 180  # tighter than default 200
  
  local_rules:
    - name: "night-aggressive"
      condition:
        time: "02:00-06:00"  # during maintenance window
      action:
        enable_deep_sleep: true
```

**How it works**: Global sets boundaries, local refines within them.

**Pros**: Scalable; appropriate control at each level; prevents local policies from breaking fleet
**Cons**: Complex policy inheritance; potential for conflicts

---

### Policy Structure Comparison

| Structure | Flexibility | Predictability | Complexity | Best For |
|-----------|-------------|----------------|------------|----------|
| **Constraint Envelope** | ⭐⭐⭐ Highest | ⭐ Lowest | ⭐⭐ Medium | Autonomous systems |
| **Rule-Based** | ⭐ Lowest | ⭐⭐⭐ Highest | ⭐⭐⭐ Lowest | Audited environments |
| **Goal-Oriented** | ⭐⭐⭐ Highest | ⭐ Lowest | ⭐ Highest | ML-driven optimization |
| **Tiered/Hierarchical** | ⭐⭐ Medium | ⭐⭐ Medium | ⭐⭐ Medium | Large fleets |

---

## 5. Three Temporal Architecture Options

How should Temporal be used to manage policies? Here are three distinct approaches:

---

### Temporal Option 1: Policy Lifecycle Workflows

Use Temporal to manage the **lifecycle of policies** — creation, deployment, expiration, rollback.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│           TEMPORAL OPTION 1: POLICY LIFECYCLE MANAGEMENT                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    PolicyLifecycleWorkflow                           │  │
│   │                                                                      │  │
│   │  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐        │  │
│   │  │  CREATE  │──▶│  DEPLOY  │──▶│  ACTIVE  │──▶│  EXPIRE  │        │  │
│   │  │  Policy  │   │ to fleet │   │(running) │   │ /Rollback│        │  │
│   │  └──────────┘   └──────────┘   └────┬─────┘   └──────────┘        │  │
│   │                                      │                              │  │
│   │                              Signals:│                              │  │
│   │                              • update_policy                        │  │
│   │                              • pause_policy                         │  │
│   │                              • rollback_policy                      │  │
│   │                                      │                              │  │
│   │  Queries:                            │                              │  │
│   │  • get_policy_status                 │                              │  │
│   │  • get_affected_servers              │                              │  │
│   │  • get_policy_metrics                │                              │  │
│   │                                      ▼                              │  │
│   │                             ┌──────────────┐                        │  │
│   │                             │   HISTORY    │                        │  │
│   │                             │ (all changes │                        │  │
│   │                             │  preserved)  │                        │  │
│   │                             └──────────────┘                        │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   Workflow Responsibilities:                                                │
│   • Create policy from template or custom definition                       │
│   • Validate policy against global constraints                              │
│   • Deploy policy to target servers (via Local Optimizers)                  │
│   • Track policy state and handle updates via Signals                       │
│   • Expire policies on schedule or trigger                                  │
│   • Rollback to previous policy version on failure                          │
│   • Maintain complete audit history via Temporal's event log                │
│                                                                             │
│   Decision-making: EXTERNAL (not in Temporal)                               │
│   Temporal just manages policy objects, not real-time decisions.            │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Workflow Code Sketch

```python
@workflow.defn
class PolicyLifecycleWorkflow:
    """
    Manages the lifecycle of a single policy.
    One workflow instance per policy.
    """
    
    def __init__(self):
        self.policy = None
        self.state = "pending"
        self.deployed_servers = []
    
    @workflow.run
    async def run(self, policy_definition: PolicyDefinition) -> PolicyResult:
        # 1. Validate policy
        self.policy = await workflow.execute_activity(
            validate_policy,
            policy_definition,
            start_to_close_timeout=timedelta(minutes=1),
        )
        self.state = "validated"
        
        # 2. Deploy to target servers
        self.deployed_servers = await workflow.execute_activity(
            deploy_policy_to_fleet,
            self.policy,
            start_to_close_timeout=timedelta(minutes=5),
        )
        self.state = "active"
        
        # 3. Wait for policy duration or signal
        try:
            await workflow.wait_condition(
                lambda: self.state in ["expired", "rolled_back"],
                timeout=self.policy.duration,
            )
        except asyncio.TimeoutError:
            self.state = "expired"
        
        # 4. Cleanup
        await workflow.execute_activity(
            remove_policy_from_fleet,
            self.policy.id,
            self.deployed_servers,
        )
        
        return PolicyResult(
            policy_id=self.policy.id,
            final_state=self.state,
            servers_affected=len(self.deployed_servers),
        )
    
    @workflow.signal
    async def update_policy(self, new_definition: PolicyDefinition):
        """Update policy parameters without full redeployment."""
        self.policy = await workflow.execute_activity(
            update_policy_in_place,
            self.policy.id,
            new_definition,
        )
    
    @workflow.signal
    async def rollback_policy(self):
        """Immediately rollback to previous policy."""
        await workflow.execute_activity(
            rollback_to_previous,
            self.policy.id,
            self.deployed_servers,
        )
        self.state = "rolled_back"
    
    @workflow.query
    def get_status(self) -> PolicyStatus:
        return PolicyStatus(
            policy_id=self.policy.id if self.policy else None,
            state=self.state,
            servers=self.deployed_servers,
        )
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Clear separation** | Temporal handles lifecycle, something else handles decisions |
| **Strong audit trail** | Every policy change in Temporal history |
| **Durable state** | Policy state survives crashes, restarts |
| **Easy rollback** | Signal to rollback, Temporal ensures it happens |
| **Versioning** | Natural policy versioning via workflow history |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Not real-time** | Doesn't help with moment-to-moment decisions |
| **Separate decision system needed** | Still need something to act on policies |
| **Overhead for simple policies** | Workflow per policy may be overkill |

---

### Temporal Option 2: Continuous Enforcement Workflows

Use Temporal for **continuous monitoring and enforcement** — long-running workflows that watch for policy violations.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│           TEMPORAL OPTION 2: CONTINUOUS ENFORCEMENT                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │              PolicyEnforcementWorkflow (per server)                  │  │
│   │                                                                      │  │
│   │   ┌────────────────────────────────────────────────────────────┐    │  │
│   │   │                    INFINITE LOOP                            │    │  │
│   │   │                 (via continue_as_new)                       │    │  │
│   │   │                                                             │    │  │
│   │   │   ┌──────────┐   ┌──────────┐   ┌──────────┐              │    │  │
│   │   │   │ COLLECT  │──▶│ EVALUATE │──▶│   ACT    │              │    │  │
│   │   │   │ metrics  │   │ policy   │   │ if needed│              │    │  │
│   │   │   └──────────┘   └────┬─────┘   └──────────┘              │    │  │
│   │   │                       │                                    │    │  │
│   │   │                       │ Violation?                         │    │  │
│   │   │                       ▼                                    │    │  │
│   │   │              ┌──────────────────┐                          │    │  │
│   │   │              │  ENFORCE ACTION  │                          │    │  │
│   │   │              │  (bring back to  │                          │    │  │
│   │   │              │   compliance)    │                          │    │  │
│   │   │              └──────────────────┘                          │    │  │
│   │   │                       │                                    │    │  │
│   │   │                       │ Sleep 10s                          │    │  │
│   │   │                       ▼                                    │    │  │
│   │   │               continue_as_new()                            │    │  │
│   │   │                                                             │    │  │
│   │   └────────────────────────────────────────────────────────────┘    │  │
│   │                                                                      │  │
│   │   Signals: update_policy, pause_enforcement, resume                  │  │
│   │   Queries: get_compliance_status, get_violation_history              │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   Workflow Responsibilities:                                                │
│   • Continuously monitor server against policy                              │
│   • Detect violations in near-real-time (10-30s cycles)                    │
│   • Take corrective action to restore compliance                            │
│   • Track violation history for learning                                    │
│   • Accept policy updates via Signals                                       │
│                                                                             │
│   Decision-making: IN TEMPORAL (workflow makes enforcement decisions)       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Workflow Code Sketch

```python
@workflow.defn
class PolicyEnforcementWorkflow:
    """
    Continuously enforces policy on a single server.
    Uses continue_as_new for infinite execution.
    """
    
    def __init__(self):
        self.policy = None
        self.paused = False
        self.violation_count = 0
    
    @workflow.run
    async def run(self, input: EnforcementInput) -> None:
        self.policy = input.policy
        self.violation_count = input.violation_count or 0
        
        iterations = 0
        max_iterations = 1000  # continue_as_new after this many
        
        while iterations < max_iterations and not self.paused:
            # 1. Collect current metrics
            metrics = await workflow.execute_activity(
                collect_server_metrics,
                input.hostname,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            # 2. Evaluate against policy
            violations = evaluate_policy(self.policy, metrics)
            
            # 3. If violations, take action
            if violations:
                self.violation_count += 1
                await workflow.execute_activity(
                    enforce_policy_compliance,
                    EnforceInput(
                        hostname=input.hostname,
                        violations=violations,
                        policy=self.policy,
                    ),
                    start_to_close_timeout=timedelta(minutes=2),
                )
            
            # 4. Sleep before next check
            await workflow.sleep(timedelta(seconds=10))
            iterations += 1
        
        # Continue as new to avoid history buildup
        if not self.paused:
            workflow.continue_as_new(
                EnforcementInput(
                    hostname=input.hostname,
                    policy=self.policy,
                    violation_count=self.violation_count,
                )
            )
    
    @workflow.signal
    async def update_policy(self, new_policy: Policy):
        self.policy = new_policy
    
    @workflow.signal
    async def pause_enforcement(self):
        self.paused = True
    
    @workflow.query
    def get_status(self) -> EnforcementStatus:
        return EnforcementStatus(
            policy_id=self.policy.id,
            paused=self.paused,
            violation_count=self.violation_count,
        )
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Durable enforcement** | Enforcement continues across restarts, crashes |
| **Built-in history** | Temporal tracks all enforcement actions |
| **Signal-based updates** | Update policy without restarting enforcement |
| **Retry semantics** | Activities automatically retry on failure |
| **Coordinated enforcement** | Can coordinate across servers via parent workflow |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Workflow per server** | 1000 servers = 1000 workflows (may be heavy) |
| **10-30s latency** | Not suitable for sub-second response |
| **Temporal load** | Continuous polling creates significant Temporal traffic |
| **History growth** | Must use continue_as_new to manage history size |
| **Cost** | More Temporal resources for continuous workflows |

---

### Temporal Option 3: Event-Driven Policy Reactions

Use Temporal to **react to events** — violations, threshold crossings, or scheduled evaluations.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│           TEMPORAL OPTION 3: EVENT-DRIVEN REACTIONS                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   External Event Sources              Temporal Workflows                    │
│   ─────────────────────               ─────────────────────                 │
│                                                                             │
│   ┌──────────────┐                   ┌─────────────────────────────────┐   │
│   │    Probe     │                   │   PolicyViolationWorkflow       │   │
│   │  (streaming  │───────────────────▶  • Triggered by violation event │   │
│   │   metrics)   │  Violation!       │  • Diagnoses root cause         │   │
│   └──────────────┘                   │  • Takes corrective action      │   │
│                                      │  • Notifies if unresolved       │   │
│   ┌──────────────┐                   └─────────────────────────────────┘   │
│   │   External   │                                                         │
│   │  Monitoring  │───────────────────▶ ┌─────────────────────────────────┐ │
│   │  (Prometheus)│  Threshold alert  │ │   ThresholdResponseWorkflow     │ │
│   └──────────────┘                   │ │  • Triggered by alert           │ │
│                                      │ │  • Evaluates severity           │ │
│   ┌──────────────┐                   │ │  • Escalates or auto-resolves   │ │
│   │   Scheduler  │                   │ └─────────────────────────────────┘ │
│   │  (cron/      │───────────────────▶                                     │
│   │   Temporal)  │  Every 15 min     │ ┌─────────────────────────────────┐ │
│   └──────────────┘                   │ │   ScheduledPolicyReviewWorkflow │ │
│                                      │ │  • Periodic policy evaluation   │ │
│                                      │ │  • Checks if goals are met      │ │
│                                      │ │  • Adjusts policies if needed   │ │
│                                      │ └─────────────────────────────────┘ │
│                                                                             │
│   Workflow Responsibilities:                                                │
│   • React to specific events (not continuous polling)                       │
│   • Handle each event as a discrete workflow execution                      │
│   • Coordinate multi-step responses (diagnose → act → verify)               │
│   • Scale naturally with event volume                                       │
│                                                                             │
│   Decision-making: HYBRID (events trigger, workflows decide response)       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Workflow Code Sketch

```python
@workflow.defn
class PolicyViolationWorkflow:
    """
    Handles a single policy violation event.
    Triggered by external system when violation detected.
    """
    
    @workflow.run
    async def run(self, violation: ViolationEvent) -> ViolationResponse:
        # 1. Get context
        server_state = await workflow.execute_activity(
            get_server_state,
            violation.hostname,
        )
        policy = await workflow.execute_activity(
            get_active_policy,
            violation.hostname,
        )
        
        # 2. Diagnose - why did violation occur?
        diagnosis = await workflow.execute_activity(
            diagnose_violation,
            DiagnoseInput(
                violation=violation,
                server_state=server_state,
                policy=policy,
            ),
        )
        
        # 3. Determine response
        if diagnosis.auto_recoverable:
            # Take corrective action
            await workflow.execute_activity(
                apply_correction,
                CorrectionInput(
                    hostname=violation.hostname,
                    action=diagnosis.recommended_action,
                ),
            )
            
            # Verify fix
            await workflow.sleep(timedelta(seconds=30))
            verified = await workflow.execute_activity(
                verify_compliance,
                violation.hostname,
            )
            
            if not verified:
                # Escalate
                await workflow.execute_activity(
                    escalate_violation,
                    violation,
                )
        else:
            # Cannot auto-recover, escalate immediately
            await workflow.execute_activity(
                escalate_violation,
                violation,
            )
        
        # 4. Record for learning
        await workflow.execute_activity(
            record_violation_outcome,
            RecordInput(
                violation=violation,
                diagnosis=diagnosis,
                resolved=verified if diagnosis.auto_recoverable else False,
            ),
        )
        
        return ViolationResponse(...)


@workflow.defn
class ScheduledPolicyReviewWorkflow:
    """
    Periodically reviews policy effectiveness.
    Scheduled via Temporal schedules (cron).
    """
    
    @workflow.run
    async def run(self, input: ReviewInput) -> ReviewResult:
        # 1. Get all servers under this policy
        servers = await workflow.execute_activity(
            get_servers_with_policy,
            input.policy_id,
        )
        
        # 2. Evaluate policy effectiveness
        results = []
        for server in servers:
            metrics = await workflow.execute_activity(
                get_server_metrics_window,
                GetMetricsInput(
                    hostname=server,
                    window_hours=24,
                ),
            )
            results.append(evaluate_policy_effectiveness(metrics, input.policy))
        
        # 3. Aggregate results
        summary = aggregate_effectiveness(results)
        
        # 4. Recommend adjustments if needed
        if summary.effectiveness < 0.8:  # Less than 80% effective
            recommendations = await workflow.execute_activity(
                generate_policy_recommendations,
                summary,
            )
            
            # Could auto-adjust or flag for human review
            if input.auto_adjust and recommendations.confidence > 0.9:
                await workflow.execute_child_workflow(
                    PolicyLifecycleWorkflow.run,
                    recommendations.new_policy,
                )
        
        return ReviewResult(
            policy_id=input.policy_id,
            effectiveness=summary.effectiveness,
            servers_evaluated=len(servers),
            recommendations=recommendations if summary.effectiveness < 0.8 else None,
        )
```

#### Pros

| Advantage | Detail |
|-----------|--------|
| **Efficient** | Workflows only run when needed (events occur) |
| **Scalable** | Handles varying event volumes naturally |
| **Lower Temporal load** | Not continuously polling |
| **Clear triggers** | Easy to understand what causes each workflow |
| **Composable** | Different workflow types for different events |

#### Cons

| Disadvantage | Detail |
|--------------|--------|
| **Requires external trigger** | Something must detect events and start workflows |
| **Latency to first action** | Workflow startup adds latency vs. continuous |
| **Event ordering** | Must handle out-of-order events carefully |
| **Gap in coverage** | If event source fails, violations may be missed |

---

### Temporal Architecture Comparison

| Aspect | Option 1: Lifecycle | Option 2: Continuous | Option 3: Event-Driven |
|--------|--------------------|--------------------|----------------------|
| **Temporal load** | Low | High | Medium |
| **Response latency** | N/A (not real-time) | 10-30 seconds | Event delay + startup |
| **Scalability** | Excellent | Challenging | Good |
| **Complexity** | Low | Medium | Medium |
| **Coverage** | Lifecycle only | Complete | Event-dependent |
| **Best for** | Policy management | Continuous compliance | Reactive systems |

### Recommended: Combine Options

**The best architecture likely combines all three:**

1. **Option 1 (Lifecycle)** — For policy CRUD operations
2. **Option 3 (Event-Driven)** — For violation response and scheduled review
3. **Local enforcement** — For real-time decisions (not in Temporal)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      RECOMMENDED: COMBINED ARCHITECTURE                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   TEMPORAL (Control Plane)                                                  │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   PolicyLifecycleWorkflow        PolicyViolationWorkflow            │  │
│   │   • Create/update/expire         • React to violations              │  │
│   │   • Deploy to fleet              • Diagnose and correct             │  │
│   │                                                                      │  │
│   │   ScheduledReviewWorkflow        GlobalCoordinationWorkflow         │  │
│   │   • Periodic evaluation          • Fleet-wide adjustments           │  │
│   │   • Policy tuning                • Power budget rebalancing         │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                      │                                      │
│                                      │ Policies deployed                    │
│                                      ▼                                      │
│   LOCAL (Data Plane) — NOT in Temporal                                      │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   On each server:                                                    │  │
│   │   ┌────────────────┐         ┌────────────────┐                     │  │
│   │   │  Local Agent   │ ──────▶ │     Probe      │                     │  │
│   │   │  (real-time    │         │  (actuator)    │                     │  │
│   │   │   decisions)   │         │                │                     │  │
│   │   └────────────────┘         └────────────────┘                     │  │
│   │                                      │                               │  │
│   │                                      │ Violation event               │  │
│   │                                      ▼                               │  │
│   │                              Event Router → Temporal                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   Temporal handles: Policy lifecycle, violation response, coordination      │
│   Local handles: Real-time decisions within policy bounds                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. High-Level Workflow Designs

### Workflow 1: Policy Deployment

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      POLICY DEPLOYMENT WORKFLOW                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   Trigger: Admin creates new policy via GUI or API                          │
│                                                                             │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐              │
│   │ VALIDATE │──▶│  SELECT  │──▶│  DEPLOY  │──▶│  VERIFY  │              │
│   │  policy  │   │ targets  │   │  (staged)│   │ rollout  │              │
│   └──────────┘   └──────────┘   └──────────┘   └──────────┘              │
│        │              │              │              │                       │
│        ▼              ▼              ▼              ▼                       │
│   Check against  Query servers   Deploy to     Monitor for                 │
│   global         matching        10% first,    errors, then                │
│   constraints    criteria        then 50%,     100%                        │
│                                  then 100%                                  │
│                                                                             │
│   On failure at any stage: Rollback deployed, alert admin                  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Workflow 2: Violation Response

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      VIOLATION RESPONSE WORKFLOW                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   Trigger: Local agent/probe reports policy violation                       │
│                                                                             │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐              │
│   │ DIAGNOSE │──▶│ CLASSIFY │──▶│   ACT    │──▶│  RECORD  │              │
│   │          │   │ severity │   │          │   │ learning │              │
│   └──────────┘   └──────────┘   └──────────┘   └──────────┘              │
│        │              │              │              │                       │
│        ▼              ▼              ▼              ▼                       │
│   Why violated?  Low: Auto-fix  Apply fix,    Update E-RAD                 │
│   Transient or   Med: Fix+log   wait, verify  effectiveness               │
│   persistent?    High: Escalate              scores                        │
│                                                                             │
│   If unresolved after 3 attempts: Escalate to human + disable policy       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Workflow 3: Scheduled Policy Review

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      SCHEDULED POLICY REVIEW WORKFLOW                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   Trigger: Cron schedule (e.g., daily at 3 AM)                              │
│                                                                             │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐              │
│   │ COLLECT  │──▶│ EVALUATE │──▶│ RECOMMEND│──▶│  APPLY   │              │
│   │ metrics  │   │ vs goals │   │  changes │   │ or flag  │              │
│   └──────────┘   └──────────┘   └──────────┘   └──────────┘              │
│        │              │              │              │                       │
│        ▼              ▼              ▼              ▼                       │
│   Get 24h data   Did we meet    Generate       Auto-apply if              │
│   for all        energy/perf    improved       high confidence,           │
│   servers        goals?         policy         else flag for              │
│                                                human review                │
│                                                                             │
│   Outputs: Policy effectiveness report, recommended adjustments             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Workflow 4: Fleet Coordination

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      FLEET COORDINATION WORKFLOW                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   Trigger: Global constraint change or rebalancing needed                   │
│                                                                             │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐              │
│   │ ASSESS   │──▶│ COMPUTE  │──▶│ PROPAGATE│──▶│ VERIFY   │              │
│   │ fleet    │   │ new      │   │ to local │   │ fleet    │              │
│   │ state    │   │ budgets  │   │ policies │   │ compliance│             │
│   └──────────┘   └──────────┘   └──────────┘   └──────────┘              │
│        │              │              │              │                       │
│        ▼              ▼              ▼              ▼                       │
│   Sum current    Allocate 500kW  Update each    All servers               │
│   fleet power,   budget across   server's       within new                │
│   find over/     servers based   power budget   budgets?                  │
│   under-budget   on priority                                               │
│                                                                             │
│   Uses: Scatter-gather pattern to update all Local Optimizers              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Migration Path

### From Direct Control to Policy Control

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           MIGRATION PHASES                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   PHASE 1: Policy-Augmented Direct Control (Current + Policies)             │
│   ──────────────────────────────────────────────────────────────            │
│   • Keep existing direct control                                            │
│   • Add policy definitions as "documentation" of intent                     │
│   • Optimizer generates commands that comply with policies                  │
│   • Validate: commands match what policy would allow                        │
│   • Duration: 1-2 months                                                    │
│                                                                             │
│   PHASE 2: Shadow Mode (Policy decisions logged but not executed)           │
│   ──────────────────────────────────────────────────────────────            │
│   • Implement policy evaluation logic                                       │
│   • Run policy engine alongside direct control                              │
│   • Log what policy would decide vs what direct control decides             │
│   • Analyze divergence, tune policies                                       │
│   • Duration: 2-3 months                                                    │
│                                                                             │
│   PHASE 3: Hybrid (Some decisions policy-controlled)                        │
│   ──────────────────────────────────────────────────────────────            │
│   • Move safe, well-understood decisions to policy control                  │
│   • Keep complex/risky decisions in direct control                          │
│   • Example: Idle detection → policy; Thermal response → direct             │
│   • Duration: 3-6 months                                                    │
│                                                                             │
│   PHASE 4: Policy-Primary (Policy control default)                          │
│   ──────────────────────────────────────────────────────────────            │
│   • Policy control for most decisions                                       │
│   • Direct control only for special cases / overrides                       │
│   • Full local agent or autonomous probe deployment                         │
│   • Duration: Ongoing                                                       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Recommendations

### For ZON Radiance's Next Steps

#### Decision Authority: Start with Model D (Hybrid)

**Recommendation**: Begin with **hybrid/tiered** (Model D) because:
- Keeps existing Local Optimizer logic (lower risk)
- Adds local agent for fast response
- Allows incremental migration
- Provides fallback if local fails

#### Policy Structure: Start with Rule-Based + Constraints

**Recommendation**: Combine **rule-based triggers** with **constraint envelopes**:
- Rules for well-understood scenarios (predictable)
- Constraints as guardrails (prevent bad outcomes)
- Evolve toward goal-oriented as E-RAD matures

#### Temporal Architecture: Start with Options 1 + 3

**Recommendation**: Implement **lifecycle management** (Option 1) + **event-driven** (Option 3):
- Lifecycle workflows for policy CRUD
- Event-driven workflows for violations
- Keep real-time decisions local (not in Temporal)
- Add continuous enforcement (Option 2) only if needed

### Implementation Order

1. **Define policy schema** — What does a policy look like?
2. **Build PolicyLifecycleWorkflow** — Create, deploy, expire policies
3. **Build local policy agent** — Simple rule evaluator on server
4. **Build PolicyViolationWorkflow** — React to violations
5. **Build ScheduledReviewWorkflow** — Periodic evaluation
6. **Integrate with E-RAD** — Policies inform learning, learning tunes policies

---

## Summary

| Question | Recommendation |
|----------|---------------|
| **Who decides?** | Hybrid: Local agent for fast, Optimizer for complex |
| **Policy structure?** | Rules + Constraints, evolving to Goals |
| **Temporal role?** | Lifecycle + Event-driven (not continuous polling) |
| **Migration?** | Phased: Shadow mode → Hybrid → Policy-primary |

**Policy Control transforms ZON Radiance from a system that tells servers what to do into a system that tells servers what goals to achieve.**

---

*Document created March 5, 2026 — Design exploration for team discussion*
