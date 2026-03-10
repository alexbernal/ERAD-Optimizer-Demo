# A/O Server Beginner's Guide

**The Analysis & Optimization Intelligence Layer for ZON Radiance**

---

## Document Information

| Field | Value |
|-------|-------|
| Version | 1.0 |
| Status | Official Reference |
| Target Audience | Engineers new to ZON Radiance, Data Center Operations |
| Prerequisites | Basic understanding of ZON Radiance architecture |
| Related Documents | ERAD_BEGINNERS_GUIDE.md, SERVER_OPTIMIZATION_KNOWLEDGE_CORPUS.md |

---

## Table of Contents

1. [What is A/O Server?](#1-what-is-ao-server)
2. [Where A/O Server Fits in ZON Radiance](#2-where-ao-server-fits-in-zon-radiance)
3. [The Five Core Capabilities](#3-the-five-core-capabilities)
4. [Understanding Global Clustering](#4-understanding-global-clustering)
5. [A/B Experiment System](#5-ab-experiment-system)
6. [Trend Analysis](#6-trend-analysis)
7. [Anomaly Detection](#7-anomaly-detection)
8. [Optimization Suggestions](#8-optimization-suggestions)
9. [MCP Tools Reference](#9-mcp-tools-reference)
10. [Database Tables](#10-database-tables)
11. [How A/O Server Connects to E-RAD](#11-how-ao-server-connects-to-e-rad)
12. [Getting Started](#12-getting-started)

---

## 1. What is A/O Server?

### The Short Answer

**A/O Server** (Analysis & Optimization Server) is the **intelligence layer** that observes your entire data center fleet, runs experiments, detects anomalies, and provides data-driven optimization recommendations.

Think of it as the **observatory and research lab** for your data center—it watches everything, runs controlled experiments, and tells you what actually works.

### The Key Principle

> **A/O Server is read-only for system state. It observes, analyzes, and suggests. It never directly changes anything.**

This separation is crucial:
- **A/O Server** = Analyzes and recommends
- **Orchestrator Kernel** = Decides and orchestrates
- **Local Optimizers/Probes** = Execute changes

### Why This Separation Matters

1. **Safety**: Analysis cannot accidentally break production systems
2. **Auditability**: Clear separation between "who recommended" and "who executed"
3. **Flexibility**: Different teams can manage analysis vs. operations
4. **Scalability**: Analysis can scale independently of execution

### What A/O Server Does NOT Do

- ❌ Directly change CPU governors
- ❌ Modify power settings
- ❌ Execute commands on servers
- ❌ Make changes without Orchestrator Kernel approval

### What A/O Server DOES Do

- ✅ Aggregate metrics from all probes
- ✅ Build global cluster views
- ✅ Track and analyze A/B experiments
- ✅ Detect trends and anomalies
- ✅ Provide data-driven recommendations
- ✅ Calculate statistical significance of optimizations

---

## 2. Where A/O Server Fits in ZON Radiance

### The Three-Tier Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     ORCHESTRATOR KERNEL (OK)                        │
│                 "The Brain - Decides What to Do"                    │
│                                                                     │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐            │
│   │  LightRAG   │    │  A/O Server │    │   AgentOne  │            │
│   │  (Domain    │    │  (Analysis  │    │  (Action    │            │
│   │  Knowledge) │    │  & Insights)│    │  Execution) │            │
│   └─────────────┘    └─────────────┘    └─────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                │ Commands via MCP
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       LOCAL OPTIMIZERS                              │
│              "The Hands - Execute on Each Server"                   │
│                                                                     │
│   ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐   │
│   │ vsf-worker │  │ vsf-worker │  │  bizon1    │  │    ...     │   │
│   │     -1     │  │     -2     │  │            │  │            │   │
│   └────────────┘  └────────────┘  └────────────┘  └────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                │ Metrics via Probes
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          SUPABASE                                   │
│                   "The Shared Data Layer"                           │
│                                                                     │
│   server_metrics │ system_state_clusters │ auto_experimenter_results│
└─────────────────────────────────────────────────────────────────────┘
                                ▲
                                │ Reads/Writes
                                │
┌─────────────────────────────────────────────────────────────────────┐
│                         A/O SERVER                                  │
│              "The Observatory - Watches Everything"                 │
│                                                                     │
│   • Reads metrics from all probes                                   │
│   • Builds global clusters from local clusters                      │
│   • Tracks experiments and calculates statistics                    │
│   • Provides recommendations via MCP tools                          │
└─────────────────────────────────────────────────────────────────────┘
```

### Data Flow Summary

1. **Probes** collect metrics from servers → write to `server_metrics` table
2. **Probes** run local clustering → write to `system_state_clusters` (type='local')
3. **A/O Server** reads local clusters → creates global meta-clusters
4. **A/O Server** tracks experiments → calculates statistical results
5. **Orchestrator Kernel** queries A/O Server via MCP → gets recommendations
6. **Orchestrator Kernel** decides to act → commands Local Optimizers via AgentOne

### The MCP Interface

A/O Server exposes **20+ tools** via MCP (Model Context Protocol) that the Orchestrator Kernel can call:

```
┌──────────────────────────────────────────┐
│          Orchestrator Kernel             │
│                                          │
│  "What optimization should I try next?"  │
│                                          │
└─────────────────┬────────────────────────┘
                  │
                  │ MCP Call: get_optimization_suggestion()
                  ▼
┌──────────────────────────────────────────┐
│             A/O Server                   │
│                                          │
│  "Based on 47 past experiments,          │
│   cpu_governor=powersave has 67%         │
│   success rate for idle clusters.        │
│   Recommendation: Try it on vsf-worker-2"│
│                                          │
└──────────────────────────────────────────┘
```

---

## 3. The Five Core Capabilities

A/O Server provides five interconnected capabilities:

### Capability Map

```
                    ┌────────────────────┐
                    │  GLOBAL CLUSTERING │
                    │  "See the Forest"  │
                    └─────────┬──────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼
    ┌─────────────────┐ ┌───────────┐ ┌─────────────────┐
    │ TREND ANALYSIS  │ │ ANOMALY   │ │   EXPERIMENT    │
    │ "Spot Patterns" │ │ DETECTION │ │    TRACKING     │
    └────────┬────────┘ │ "Find     │ │ "Prove What     │
             │          │  Outliers"│ │     Works"      │
             │          └─────┬─────┘ └────────┬────────┘
             │                │                │
             └────────────────┼────────────────┘
                              │
                              ▼
                 ┌────────────────────────┐
                 │ OPTIMIZATION SUGGESTIONS│
                 │  "Recommend Actions"    │
                 └────────────────────────┘
```

| Capability | Purpose | Key Question Answered |
|------------|---------|----------------------|
| **Global Clustering** | Aggregate local clusters into fleet-wide view | "What behavioral groups exist across all servers?" |
| **Experiment Tracking** | Run and analyze A/B tests | "Did this optimization actually improve things?" |
| **Trend Analysis** | Detect patterns over time | "Is power consumption trending up or down?" |
| **Anomaly Detection** | Find unusual behavior | "Which servers are behaving abnormally?" |
| **Optimization Suggestions** | Data-driven recommendations | "What should we try next?" |

---

## 4. Understanding Global Clustering

### What is Global Clustering?

**Local clustering** happens at each probe—grouping workload states on individual servers.

**Global clustering** aggregates these local clusters across your entire fleet to create **meta-clusters**—fleet-wide behavioral groups.

### Why Global Clustering Matters

```
LOCAL VIEW (Single Server):
┌─────────────────────────┐
│    vsf-worker-1         │
│  ┌───┐ ┌───┐ ┌───┐      │
│  │ A │ │ B │ │ C │      │  3 local clusters
│  └───┘ └───┘ └───┘      │
└─────────────────────────┘

GLOBAL VIEW (Fleet-Wide):
┌─────────────────────────────────────────────────────────────┐
│                    ENTIRE FLEET                              │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  GLOBAL CLUSTER "Idle-Light"                          │  │
│  │  ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐             │  │
│  │  │worker1│ │worker2│ │worker3│ │bizon1 │  All have   │  │
│  │  │Cluster│ │Cluster│ │Cluster│ │Cluster│  similar    │  │
│  │  │   A   │ │   A   │ │   B   │ │   A   │  behavior   │  │
│  │  └───────┘ └───────┘ └───────┘ └───────┘             │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  GLOBAL CLUSTER "High-Compute"                        │  │
│  │  ┌───────┐ ┌───────┐                                  │  │
│  │  │worker1│ │worker4│  Different local clusters,      │  │
│  │  │Cluster│ │Cluster│  similar global behavior        │  │
│  │  │   C   │ │   B   │                                  │  │
│  │  └───────┘ └───────┘                                  │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### The Clustering Algorithm

A/O Server uses **Hierarchical Agglomerative Clustering** with Ward's method:

```python
# Simplified from global_clusterer.py
from sklearn.cluster import AgglomerativeClustering

clustering = AgglomerativeClustering(
    n_clusters=None,           # Auto-determine
    distance_threshold=0.5,    # Configurable
    linkage="ward"             # Minimize within-cluster variance
)
```

### Global Clustering Schedule

By default, global clustering runs **every 60 minutes** (configurable via `CLUSTERING_INTERVAL_MINUTES`).

### MCP Tools for Clustering

| Tool | Purpose |
|------|---------|
| `get_local_clusters(host?)` | Get local clusters (all or specific host) |
| `get_global_clusters()` | Get all global meta-clusters |
| `get_host_metrics_summary(host, hours)` | Get metrics summary for a host |

---

## 5. A/B Experiment System

### The Problem Experiments Solve

How do you know if an optimization actually works? Anecdotes aren't enough. You need **statistical proof**.

### The A/B Testing Approach

```
BEFORE (Guessing):
  "I think powersave governor helps... let me try it..."
  
AFTER (Scientific):
  "Experiment #521 shows powersave reduced power by 12.3%
   with p-value 0.003 (statistically significant at α=0.05)"
```

### The Experiment Lifecycle

```
┌─────────────────────────────────────────────────────────────────┐
│                    A/B EXPERIMENT FLOW                          │
└─────────────────────────────────────────────────────────────────┘

PHASE 1: CREATE
┌──────────────────────────────────────────────────────────────────┐
│  Orchestrator Kernel calls: create_experiment()                  │
│                                                                  │
│  Hypothesis: "Powersave governor reduces power by 10%"           │
│  Target Host: vsf-worker-1 (treatment)                           │
│  Control Host: vsf-worker-2 (unchanged)                          │
│  Optimization: cpu_governor = "powersave"                        │
│  Duration: 30 minutes baseline, 30 minutes treatment             │
└──────────────────────────────────────────────────────────────────┘
                            │
                            ▼
PHASE 2: BASELINE COLLECTION
┌──────────────────────────────────────────────────────────────────┐
│  Orchestrator Kernel calls: start_experiment(id)                 │
│                                                                  │
│  A/O Server captures baseline metrics from both hosts:           │
│  • CPU utilization                                               │
│  • Power consumption (watts)                                     │
│  • Memory usage                                                  │
│                                                                  │
│  Duration: 30 minutes (default)                                  │
│  Purpose: Establish "normal" behavior before any changes         │
└──────────────────────────────────────────────────────────────────┘
                            │
                            ▼
PHASE 3: APPLY TREATMENT
┌──────────────────────────────────────────────────────────────────┐
│  Orchestrator Kernel applies optimization via AgentOne → Probe   │
│                                                                  │
│  Then calls: apply_treatment(id)                                 │
│                                                                  │
│  A/O Server marks: "Treatment phase started"                     │
│  (A/O Server doesn't apply the change—OK does via AgentOne)      │
└──────────────────────────────────────────────────────────────────┘
                            │
                            ▼
PHASE 4: TREATMENT COLLECTION
┌──────────────────────────────────────────────────────────────────┐
│  Wait for treatment duration (30 minutes)                        │
│                                                                  │
│  A/O Server continues collecting metrics from both hosts         │
│  Target host: Running with optimization                          │
│  Control host: Running without optimization (baseline)           │
└──────────────────────────────────────────────────────────────────┘
                            │
                            ▼
PHASE 5: STATISTICAL ANALYSIS
┌──────────────────────────────────────────────────────────────────┐
│  Orchestrator Kernel calls: complete_experiment(id)              │
│                                                                  │
│  A/O Server runs t-test comparing:                               │
│  • Baseline metrics vs. Treatment metrics                        │
│                                                                  │
│  Calculates:                                                     │
│  • p-value (statistical significance)                            │
│  • Effect size (how big is the difference)                       │
│  • Confidence intervals                                          │
│                                                                  │
│  Determines winner: "treatment", "baseline", or "no_difference"  │
└──────────────────────────────────────────────────────────────────┘
                            │
                            ▼
PHASE 6: RESULTS STORED
┌──────────────────────────────────────────────────────────────────┐
│  Results saved to auto_experimenter_results table:               │
│                                                                  │
│  {                                                               │
│    "winner": "treatment",                                        │
│    "statistical_results": {                                      │
│      "power_watts": {                                            │
│        "p_value": 0.003,                                         │
│        "significant": true,                                      │
│        "mean_diff": -3.2,                                        │
│        "effect_size": 0.45                                       │
│      }                                                           │
│    },                                                            │
│    "hypothesis_verified": true                                   │
│  }                                                               │
│                                                                  │
│  Future calls to get_optimization_suggestion() use this data!    │
└──────────────────────────────────────────────────────────────────┘
```

### Real Example: Validated E2E Flow

From the A/O Server README (tested 2026-01-09):

```
✅ Orchestrator Kernel queries should_run_experiment() → "untested optimizations"
✅ Orchestrator Kernel creates experiment 521 (cpu_governor powersave)
✅ Baseline captured (6 samples, 28.58W)
✅ Treatment phase marked
✅ Treatment captured (16 samples, 28.30W)  
✅ t-test ran (p=0.166)
✅ Winner: no_difference (p > 0.05 threshold)
```

### MCP Tools for Experiments

| Tool | Purpose |
|------|---------|
| `create_experiment(...)` | Create a new A/B experiment |
| `start_experiment(id)` | Begin baseline data collection |
| `apply_treatment(id)` | Mark treatment as applied |
| `complete_experiment(id)` | Run t-test and determine winner |
| `get_experiments(status?, limit?)` | List experiments |
| `record_optimization_change(...)` | Record that an optimization was applied |
| `get_experiment_recommendations()` | Get rule-based recommendations |
| `log_experiment_event(...)` | Log events during experiment execution |
| `get_experiment_events(id)` | Get all logged events for an experiment |

### Understanding Statistical Results

```
┌────────────────────────────────────────────────────────────────┐
│                    T-TEST RESULTS EXPLAINED                    │
└────────────────────────────────────────────────────────────────┘

p-value:
  • < 0.05: Statistically significant (we're confident the difference is real)
  • > 0.05: Not significant (difference might be random noise)

mean_diff:
  • Negative: Treatment is BETTER (lower power, CPU, etc.)
  • Positive: Treatment is WORSE (higher values)
  • Near zero: No meaningful difference

effect_size (Cohen's d):
  • 0.2: Small effect
  • 0.5: Medium effect
  • 0.8: Large effect

Example interpretation:
  "power_watts": {
    "p_value": 0.003,        ← Highly significant
    "significant": true,
    "mean_diff": -3.2,       ← Treatment uses 3.2W less
    "effect_size": 0.45      ← Medium effect size
  }
  
  Translation: "The powersave governor reduced power consumption by 3.2 watts
               on average. This result is statistically significant (p=0.003),
               meaning we're 99.7% confident this isn't random chance.
               The effect size is medium (0.45)."
```

---

## 6. Trend Analysis

### What is Trend Analysis?

Trend analysis examines how metrics change over time to identify patterns:

- **Increasing trends**: Power consumption going up
- **Decreasing trends**: CPU utilization declining
- **Stable trends**: No significant change
- **Change points**: Sudden shifts in behavior

### Why Trends Matter

```
SCENARIO: Power consumption creeping up

Week 1: 25.0W average
Week 2: 25.5W average
Week 3: 26.1W average
Week 4: 26.8W average

Without trend analysis: "Everything looks fine, power is around 26W"
With trend analysis: "WARNING: Power increasing 0.6W/week. At this rate,
                     we'll be at 30W in 6 weeks. Investigate now."
```

### Trend Detection Algorithm

A/O Server calculates:

1. **Linear regression slope** - Direction and rate of change
2. **R-squared** - How well the trend fits the data
3. **Change point detection** - Where significant shifts occurred

### MCP Tools for Trends

| Tool | Purpose |
|------|---------|
| `get_metric_trend(host, metric, hours)` | Analyze trend for a specific metric |
| `get_all_metric_trends(host, hours)` | Get trends for all key metrics |
| `detect_trend_changes(host, metric, hours)` | Find significant change points |

### Example Trend Analysis Response

```json
{
  "host": "vsf-worker-1",
  "metric": "power_watts",
  "hours": 24,
  "trend": {
    "direction": "increasing",
    "slope": 0.12,
    "slope_per_hour": 0.005,
    "r_squared": 0.73,
    "interpretation": "Power consumption increasing at 0.12W/day"
  },
  "statistics": {
    "mean": 27.3,
    "std": 2.1,
    "min": 23.5,
    "max": 31.2
  }
}
```

---

## 7. Anomaly Detection

### What is Anomaly Detection?

Anomaly detection identifies **unusual behavior** that deviates significantly from normal patterns.

### The Z-Score Method

A/O Server uses z-score based anomaly detection:

```
z-score = (value - mean) / standard_deviation

If |z-score| > 3:
  → Anomaly! (Value is 3+ standard deviations from mean)
```

### Visual Explanation

```
                    Normal Distribution
                    
                         ████
                       ████████
                     ████████████
                   ████████████████
                 ████████████████████
               ████████████████████████
    ─────────────────────────────────────────────
              -3σ   -2σ   -1σ   μ   +1σ   +2σ   +3σ
              
    ◄────────────────────────────────────────────►
         ANOMALY ZONE              ANOMALY ZONE
         (z < -3)                  (z > +3)
         
    If a server suddenly reports 45W when the mean is 28W
    and std is 3W:
    
    z-score = (45 - 28) / 3 = 5.67
    
    This is an ANOMALY (z > 3)
```

### Why Anomaly Detection Matters

1. **Early Warning**: Catch problems before they escalate
2. **Fault Detection**: Identify hardware issues
3. **Security**: Detect unusual activity patterns
4. **Capacity Planning**: Find overloaded servers

### MCP Tools for Anomalies

| Tool | Purpose |
|------|---------|
| `detect_anomalies(host, metric, hours)` | Find anomalous values for a metric |
| `get_anomaly_summary(hours)` | Summary of anomalies across all hosts |

### Example Anomaly Detection Response

```json
{
  "host": "vsf-worker-1",
  "metric": "power_watts",
  "hours": 24,
  "anomalies": [
    {
      "timestamp": "2026-03-05T14:23:00Z",
      "value": 45.2,
      "z_score": 5.67,
      "severity": "high",
      "context": "3+ standard deviations above mean"
    },
    {
      "timestamp": "2026-03-05T18:45:00Z",
      "value": 44.8,
      "z_score": 5.53,
      "severity": "high",
      "context": "3+ standard deviations above mean"
    }
  ],
  "baseline": {
    "mean": 28.0,
    "std": 3.0
  }
}
```

---

## 8. Optimization Suggestions

### The Intelligence Layer

This is where A/O Server's capabilities converge to provide **actionable recommendations**.

### How Suggestions Are Generated

```
┌─────────────────────────────────────────────────────────────────┐
│                 SUGGESTION GENERATION PIPELINE                  │
└─────────────────────────────────────────────────────────────────┘

INPUT SOURCES:
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Experiment  │  │   Cluster    │  │    Trend     │
│   History    │  │    State     │  │   Analysis   │
│  (47 tests)  │  │ (5 clusters) │  │  (24 hours)  │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └─────────────────┼─────────────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │  SUGGESTION ENGINE  │
              │                     │
              │  • Win rates        │
              │  • Cluster matching │
              │  • Confidence calc  │
              └──────────┬──────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      RECOMMENDATIONS                            │
│                                                                 │
│  1. cpu_governor=powersave for "Idle-Light" cluster            │
│     Confidence: 0.78 | Based on: 12 successful experiments     │
│                                                                 │
│  2. Avoid mem_limit changes on "High-Compute" cluster          │
│     Confidence: 0.82 | Based on: 5 failed experiments          │
│                                                                 │
│  3. Run experiment: gpu_power_limit on bizon1                  │
│     Reason: Untested optimization for this workload type       │
└─────────────────────────────────────────────────────────────────┘
```

### MCP Tools for Suggestions

| Tool | Purpose |
|------|---------|
| `get_optimization_effectiveness(type?)` | Win rates and impacts by optimization type |
| `get_optimization_suggestion(cluster_state?)` | Ranked suggestions based on history |
| `should_run_experiment()` | Check if new experiment is recommended |

### Example Suggestion Response

```json
{
  "recommendations": [
    {
      "type": "cpu_governor",
      "suggestion": "Try powersave governor on idle hosts",
      "confidence": 0.78,
      "reason": "67% success rate across 12 experiments for idle clusters",
      "cluster_id": "global-idle-light-001"
    },
    {
      "type": "memory_limit",
      "suggestion": "AVOID memory_limit changes on high-compute clusters",
      "confidence": 0.82,
      "reason": "0% success rate across 5 experiments—caused regressions"
    }
  ],
  "should_experiment": true,
  "experiment_reason": "3 untested optimization types for current workloads",
  "untested_optimizations": ["gpu_power_limit", "cpu_affinity", "numa_binding"]
}
```

---

## 9. MCP Tools Reference

### Complete Tool Inventory

A/O Server exposes **20+ MCP tools** organized by category:

### Cluster Tools

| Tool | Parameters | Returns |
|------|------------|---------|
| `get_local_clusters` | `host?: string` | List of local clusters |
| `get_global_clusters` | none | List of global meta-clusters |
| `get_host_metrics_summary` | `host: string, hours?: int` | Metrics summary (avg/min/max) |

### Experiment Tools

| Tool | Parameters | Returns |
|------|------------|---------|
| `get_experiments` | `status?: string, limit?: int` | List of experiments |
| `create_experiment` | `hypothesis, target_host, control_host, optimization_type, optimization_value, duration_minutes?, baseline_minutes?` | Created experiment |
| `start_experiment` | `experiment_id: string` | Baseline metrics summary |
| `apply_treatment` | `experiment_id: string` | Status confirmation |
| `complete_experiment` | `experiment_id: string, baseline_metrics?, treatment_metrics?` | Winner and statistical results |
| `record_optimization_change` | `host, optimization_type, old_value, new_value, experiment_id?, source?` | Recording confirmation |
| `get_experiment_recommendations` | none | Rule-based recommendations |
| `log_experiment_event` | `source, event_type, what_happened, experiment_id?, status?, error_code?, why?, how_to_fix?, context?, duration_ms?` | Event ID |
| `get_experiment_events` | `experiment_id: string, limit?: int, event_type?` | List of events |

### Analysis Tools

| Tool | Parameters | Returns |
|------|------------|---------|
| `get_optimization_effectiveness` | `optimization_type?: string` | Win rates and impact stats |
| `get_optimization_suggestion` | `cluster_state?: string` | Ranked suggestions |
| `should_run_experiment` | none | Experimentation recommendation |

### Trend Analysis Tools

| Tool | Parameters | Returns |
|------|------------|---------|
| `get_metric_trend` | `host: string, metric: string, hours?: int` | Trend direction and slope |
| `get_all_metric_trends` | `host: string, hours?: int` | Trends for all metrics |
| `detect_trend_changes` | `host: string, metric: string, hours?: int` | Change points |

### Anomaly Detection Tools

| Tool | Parameters | Returns |
|------|------------|---------|
| `detect_anomalies` | `host: string, metric: string, hours?: int` | Anomalous values |
| `get_anomaly_summary` | `hours?: int` | Fleet-wide anomaly summary |

---

## 10. Database Tables

### Tables A/O Server Reads

| Table | Purpose | Written By |
|-------|---------|-----------|
| `server_metrics` | Raw telemetry (power, CPU, memory) | Probes |
| `system_state_clusters` | Local and global clusters | Probes (local), A/O (global) |
| `cluster_assignments` | Metric → cluster mapping | Probes |
| `local_optimizer` | Local optimizer registration | Orchestrator |
| `global_optimizer` | Global optimizer registration | Orchestrator |
| `optimization_idea` | Optimization catalog | Admin |
| `optimization_object` | Optimization instances | Orchestrator |
| `optimization_instance` | Applied optimizations | Orchestrator |

### Tables A/O Server Writes

| Table | Purpose |
|-------|---------|
| `system_state_clusters` (type='global') | Global meta-clusters |
| `auto_experimenter_results` | Experiment tracking and results |
| `ao_optimization_changes` | Optimization change history |
| `ao_experiment_events` | Experiment execution events |

### Schema: auto_experimenter_results

```sql
CREATE TABLE auto_experimenter_results (
  id              BIGINT PRIMARY KEY,
  created_at      TIMESTAMP WITH TIME ZONE,
  hypothesis      TEXT,
  new_settings    JSONB,    -- Treatment config + results
  old_settings    JSONB,    -- Baseline metrics
  status          TEXT,     -- pending, baseline, treatment, completed
  observations    TEXT,     -- Human-readable summary
  start_time      TIMESTAMP WITH TIME ZONE,
  end_time        TIMESTAMP WITH TIME ZONE,
  hypothesis_verified BOOLEAN
);
```

---

## 11. How A/O Server Connects to E-RAD

### E-RAD Recap

E-RAD (Energy-aware Radiance Adaptive Decision-making) is the **learning system** that enables ZON Radiance to improve over time.

### A/O Server's Role in E-RAD

```
┌─────────────────────────────────────────────────────────────────┐
│                         E-RAD SYSTEM                            │
└─────────────────────────────────────────────────────────────────┘

                    ┌──────────────────────┐
                    │    A/O SERVER        │
                    │  ┌────────────────┐  │
                    │  │ Experiment DB  │  │
                    │  │ (What worked)  │  │
                    │  └───────┬────────┘  │
                    │          │           │
                    │  ┌───────▼────────┐  │
                    │  │  Suggestions   │◄─┼──── "Treatment A works 
                    │  │    Engine      │  │      67% of the time"
                    │  └───────┬────────┘  │
                    └──────────┼───────────┘
                               │
                               │ MCP: get_optimization_suggestion()
                               ▼
                    ┌──────────────────────┐
                    │  ORCHESTRATOR KERNEL │
                    │       (E-RAD)        │
                    │                      │
                    │  "I learned that     │
                    │   powersave works    │
                    │   for idle clusters" │
                    └──────────────────────┘
```

### The Learning Loop

1. **Observe**: A/O Server collects metrics and builds clusters
2. **Hypothesize**: Orchestrator Kernel (using LightRAG) generates hypotheses
3. **Experiment**: A/O Server tracks A/B tests
4. **Learn**: Results stored, future suggestions informed by past outcomes
5. **Repeat**: System continuously improves

### Key Integration Points

| A/O Server Capability | E-RAD Component | Purpose |
|----------------------|-----------------|---------|
| Global Clustering | State Representation | "What state is the fleet in?" |
| Experiment Tracking | Hypothesis Validation | "Did the hypothesis prove true?" |
| Optimization Suggestions | Action Selection | "What should we try next?" |
| Trend Analysis | Drift Detection | "Is behavior changing?" |
| Anomaly Detection | Exception Handling | "Something unexpected happened" |

---

## 12. Getting Started

### Installation

```bash
# Clone the repository
git clone git@github.com:danseerintel/ao-server.git
cd ao-server

# Activate conda environment
conda activate bizon_mcp

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Supabase credentials
```

### Required Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `SUPABASE_URL` | Supabase project URL | Yes |
| `SUPABASE_API_KEY` | Supabase anon/service key | Yes |
| `MCP_HOST` | MCP server host | No (default: 0.0.0.0) |
| `MCP_PORT` | MCP server port | No (default: 8765) |
| `CLUSTERING_INTERVAL_MINUTES` | Global clustering frequency | No (default: 60) |
| `EXPERIMENT_DURATION_MINUTES` | Default experiment duration | No (default: 5) |
| `EXPERIMENT_BASELINE_MINUTES` | Default baseline duration | No (default: 5) |

### Starting the Server

```bash
# Manual start
python -m ao_server

# With systemd (production)
sudo cp ao-server.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable ao-server
sudo systemctl start ao-server
```

### Verifying the Connection

```bash
# Test MCP endpoint
curl -s "http://localhost:8765/sse" \
  -H "Accept: text/event-stream" \
  --max-time 2

# Expected output:
# event: endpoint
# data: /messages/?session_id=xxx
```

### Connecting from Cursor (Development)

Add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "ao-server": {
      "url": "http://100.125.67.87:8765/sse"
    }
  }
}
```

After adding, restart Cursor. Tools available as `mcp_ao-server_*`.

### Running Global Clustering Manually

```bash
python -m ao_server --cluster
```

### Running Tests

```bash
pytest tests/
```

---

## Quick Reference Card

### Common Operations

| Task | MCP Tool Call |
|------|--------------|
| See all fleet clusters | `get_global_clusters()` |
| Check if server is anomalous | `detect_anomalies(host="vsf-worker-1", metric="power_watts")` |
| Get optimization recommendation | `get_optimization_suggestion(cluster_state="idle")` |
| Start new experiment | `create_experiment(hypothesis="...", target_host="...", ...)` |
| Check experiment results | `get_experiments(status="completed")` |

### Architecture Quick Reference

```
A/O Server = Read-only analysis layer
           ↓
           Provides: Clusters, Experiments, Trends, Anomalies, Suggestions
           ↓
           Via: 20+ MCP tools
           ↓
           To: Orchestrator Kernel
           ↓
           Which: Decides and executes via AgentOne → Local Optimizers
```

### Key Principle (Remember This!)

> **A/O Server never changes system state directly. It only observes, analyzes, and recommends. All changes flow through Orchestrator Kernel.**

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-03-06 | E-RAD Documentation Project | Initial release |

---

*This document is part of the E-RAD Documentation Suite for ZON Radiance.*
