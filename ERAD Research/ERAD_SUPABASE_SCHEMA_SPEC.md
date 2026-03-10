# ERAD Supabase Schema Specification

## Option A: Entity-per-Server Architecture

**Version**: 1.0  
**Date**: March 9, 2026  
**Status**: DESIGN SPECIFICATION  
**Architecture**: Entity-per-Server with Centralized Workers  

---

## Executive Summary

This document specifies the complete Supabase database schema for the ERAD (Evaluate-Recommend-Adapt-Discover) Process using the **Option A: Entity-per-Server** Temporal architecture. The schema supports:

- **10 → 100K+ servers** scaling
- **5 ERAD phases** data storage
- **ZON Master Experiments DB** for cross-customer learning
- **Outbound-only probe security** model

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Data Flow Diagrams](#2-data-flow-diagrams)
3. [Schema Design](#3-schema-design)
4. [Table Specifications](#4-table-specifications)
5. [Indexes & Performance](#5-indexes--performance)
6. [Row Level Security (RLS)](#6-row-level-security-rls)
7. [Migrations](#7-migrations)

---

## 1. Architecture Overview

### System Context

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           ERAD OPTION A ARCHITECTURE                             │
│                        (Entity-per-Server + Supabase)                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                        TEMPORAL SERVER (Cloud)                           │   │
│   │                                                                          │   │
│   │   Workflows:                          Task Queues:                       │   │
│   │   • ServerOptimizerWorkflow × N       • erad-optimizer                   │   │
│   │   • StateDiscoveryWorkflow            • erad-discovery                   │   │
│   │   • AdaptiveClusteringWorkflow        • erad-learning                    │   │
│   │   • ExperimentRunnerWorkflow          • erad-experiment                  │   │
│   │   • LearningPipelineWorkflow                                             │   │
│   │                                                                          │   │
│   └─────────────────────────────────────┬────────────────────────────────────┘   │
│                                         │                                        │
│                              Activities │ (read/write)                           │
│                                         │                                        │
│   ┌─────────────────────────────────────▼────────────────────────────────────┐   │
│   │                         SUPABASE (PostgreSQL)                             │   │
│   │                                                                           │   │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │   │
│   │   │   CORE      │  │   ERAD      │  │ EXPERIMENT  │  │ ZON MASTER  │     │   │
│   │   │   TABLES    │  │   STATE     │  │   SYSTEM    │  │    (Global) │     │   │
│   │   ├─────────────┤  ├─────────────┤  ├─────────────┤  ├─────────────┤     │   │
│   │   │ customers   │  │ server_     │  │ experiments │  │ zon_master_ │     │   │
│   │   │ datacenters │  │ states      │  │ experiment_ │  │ experiments │     │   │
│   │   │ servers     │  │ cluster_    │  │ measurements│  │ zon_aggre-  │     │   │
│   │   │ server_     │  │ definitions │  │ experiment_ │  │ gated_      │     │   │
│   │   │ metrics     │  │ state_      │  │ results     │  │ learnings   │     │   │
│   │   │ probes      │  │ transitions │  │             │  │ zon_univer- │     │   │
│   │   │             │  │ policies    │  │             │  │ sal_policies│     │   │
│   │   │             │  │ policy_     │  │             │  │             │     │   │
│   │   │             │  │ assignments │  │             │  │             │     │   │
│   │   └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘     │   │
│   │                                                                           │   │
│   └───────────────────────────────────────────────────────────────────────────┘   │
│                                         ▲                                        │
│                                         │ (HTTPS POST - outbound only)           │
│                                         │                                        │
│   ┌─────────────────────────────────────┴────────────────────────────────────┐   │
│   │                              PROBES                                       │   │
│   │                                                                           │   │
│   │   ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐              │   │
│   │   │ Probe 1 │    │ Probe 2 │    │ Probe 3 │    │ Probe N │              │   │
│   │   │ Server  │    │ Server  │    │ Server  │    │ Server  │              │   │
│   │   │ Alpha   │    │ Beta    │    │ Gamma   │    │ Theta   │              │   │
│   │   └────┬────┘    └────┬────┘    └────┬────┘    └────┬────┘              │   │
│   │        │              │              │              │                    │   │
│   │        └──────────────┴──────────────┴──────────────┘                    │   │
│   │                       │                                                   │   │
│   │                       ▼                                                   │   │
│   │              Push metrics (outbound)                                      │   │
│   │              Poll commands (outbound)                                     │   │
│   │                                                                           │   │
│   └───────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Database Organization

| Schema | Purpose | Tables |
|--------|---------|--------|
| `public` | Core entities | customers, datacenters, servers, probes |
| `metrics` | Time-series data | server_metrics (partitioned) |
| `erad` | ERAD-specific state | cluster_definitions, server_states, policies, state_transitions |
| `experiments` | A/B testing | experiments, measurements, results |
| `zon_master` | Cross-customer (ZON central only) | experiments, learnings, universal_policies |

---

## 2. Data Flow Diagrams

### 2.1 Phase 1: Data Collection & State Discovery

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    PHASE 1: DATA COLLECTION & STATE DISCOVERY                    │
│                              Data Flow Diagram                                   │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   EVERY 30 SECONDS (Temporal Schedule)                                          │
│                                                                                  │
│   ┌─────────────┐                                                                │
│   │   Probe     │                                                                │
│   │  (on server)│                                                                │
│   └──────┬──────┘                                                                │
│          │ 1. Collect metrics                                                    │
│          │    (CPU, power, memory, GPU)                                          │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  INSERT INTO metrics.server_metrics                                      │   │
│   │  (server_id, cpu_percent, power_watts, memory_percent, gpu_utilization,  │   │
│   │   recorded_at, ...)                                                      │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 2. Temporal Schedule triggers                                         │
│          │    StateDiscoveryWorkflow                                             │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  Activity: fetch_server_metrics                                          │   │
│   │  SELECT * FROM metrics.server_metrics                                    │   │
│   │  WHERE datacenter_id = $1                                                │   │
│   │  AND recorded_at > NOW() - INTERVAL '5 minutes'                          │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 3. K-Means Clustering                                                 │
│          │    (n_clusters = 5)                                                   │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  Activity: cluster_server_states                                         │   │
│   │  - StandardScaler normalization                                          │   │
│   │  - KMeans(n_clusters=5)                                                  │   │
│   │  - Silhouette score validation                                           │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 4. Label clusters                                                     │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  Activity: label_clusters                                                │   │
│   │  - deep_idle (cpu < 3%, power < 40W)                                     │   │
│   │  - light (cpu 3-15%, power 40-80W)                                       │   │
│   │  - moderate (cpu 15-50%, power 80-150W)                                  │   │
│   │  - heavy (cpu 50-85%, power 150-TDP)                                     │   │
│   │  - burst (cpu > 85%, power ~TDP)                                         │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 5. Persist state assignments                                          │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  UPSERT INTO erad.server_states                                          │   │
│   │  (server_id, current_state, cluster_id, confidence, assigned_at)         │   │
│   │                                                                          │   │
│   │  INSERT INTO erad.state_transitions                                      │   │
│   │  (server_id, from_state, to_state, transitioned_at)                      │   │
│   │  -- Only if state changed                                                │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Phase 2: Adaptive Clustering

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        PHASE 2: ADAPTIVE CLUSTERING                              │
│                           Data Flow Diagram                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ETERNAL WORKFLOW (Continue-As-New every ~8 hours)                             │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  AdaptiveClusteringWorkflow                                              │   │
│   │  - One per datacenter                                                    │   │
│   │  - Monitors drift                                                        │   │
│   │  - Triggers retraining                                                   │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ Every 6 hours (incremental update)                                    │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  Activity: incremental_cluster_update                                    │   │
│   │                                                                          │   │
│   │  SELECT * FROM metrics.server_metrics                                    │   │
│   │  WHERE datacenter_id = $1                                                │   │
│   │  AND recorded_at > NOW() - INTERVAL '6 hours'                            │   │
│   │                                                                          │   │
│   │  → MiniBatchKMeans.partial_fit()                                         │   │
│   │  → Calculate drift score                                                 │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ Drift score > threshold (2.0)?                                        │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  Activity: full_cluster_retrain                                          │   │
│   │                                                                          │   │
│   │  SELECT * FROM metrics.server_metrics                                    │   │
│   │  WHERE datacenter_id = $1                                                │   │
│   │  AND recorded_at > NOW() - INTERVAL '7 days'                             │   │
│   │                                                                          │   │
│   │  → Fresh KMeans(n_clusters=5)                                            │   │
│   │  → New centroids, scaler params                                          │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ Persist new cluster definitions                                       │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  INSERT INTO erad.cluster_definitions                                    │   │
│   │  (datacenter_id, version, centroids, scaler_mean, scaler_scale,          │   │
│   │   silhouette_score, created_at, is_active)                               │   │
│   │                                                                          │   │
│   │  UPDATE erad.cluster_definitions SET is_active = false                   │   │
│   │  WHERE datacenter_id = $1 AND id != $new_id                              │   │
│   │                                                                          │   │
│   │  INSERT INTO erad.drift_events                                           │   │
│   │  (datacenter_id, drift_score, action_taken, created_at)                  │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2.3 Phase 3: Policy Generation & Distribution

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    PHASE 3: POLICY GENERATION & DISTRIBUTION                     │
│                              Data Flow Diagram                                   │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   POLICY LIFECYCLE                                                               │
│                                                                                  │
│   ┌────────────────────────────────────────────────────────┐                    │
│   │  1. POLICY GENERATION (Scheduled or manual)            │                    │
│   │     PolicyGeneratorService                             │                    │
│   └────────────────────────────────────────────────────────┘                    │
│          │                                                                       │
│          │ Generate policy for state + goal                                      │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  INSERT INTO erad.policies                                               │   │
│   │  (id, version, state, goal, actions, parameters,                         │   │
│   │   effectiveness_scores, avoid_list, created_at)                          │   │
│   │                                                                          │   │
│   │  Example:                                                                │   │
│   │  {                                                                       │   │
│   │    "state": "deep_idle",                                                 │   │
│   │    "goal": "power_efficiency",                                           │   │
│   │    "actions": {                                                          │   │
│   │      "set_power_limit": {"value": 50, "enabled": true},                  │   │
│   │      "set_governor": {"value": "powersave", "enabled": true},            │   │
│   │      "set_c_state": {"value": "C6", "enabled": true}                     │   │
│   │    },                                                                    │   │
│   │    "effectiveness_scores": {                                             │   │
│   │      "set_power_limit": 0.85,                                            │   │
│   │      "set_governor": 0.72,                                               │   │
│   │      "set_c_state": 0.91                                                 │   │
│   │    }                                                                     │   │
│   │  }                                                                       │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 2. POLICY ASSIGNMENT (link servers to policies)                       │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  INSERT INTO erad.policy_assignments                                     │   │
│   │  (server_id, policy_id, assigned_at, assigned_by)                        │   │
│   │                                                                          │   │
│   │  -- Or update existing                                                   │   │
│   │  UPDATE erad.policy_assignments                                          │   │
│   │  SET policy_id = $new_policy_id, assigned_at = NOW()                     │   │
│   │  WHERE server_id = $1                                                    │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 3. DISTRIBUTION (Temporal Signal to workflow)                         │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  ServerOptimizerWorkflow.update_policy(signal)                           │   │
│   │                                                                          │   │
│   │  For broadcast to many servers:                                          │   │
│   │  for batch in chunks(server_ids, 100):                                   │   │
│   │      send signals in parallel                                            │   │
│   │      rate_limit(0.1s)                                                    │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ 4. EXECUTION (Probe pulls commands)                                   │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  INSERT INTO erad.pending_commands                                       │   │
│   │  (server_id, command_type, payload, status, created_at)                  │   │
│   │                                                                          │   │
│   │  -- Probe polls this table (outbound only)                               │   │
│   │  SELECT * FROM erad.pending_commands                                     │   │
│   │  WHERE server_id = $1 AND status = 'pending'                             │   │
│   │  FOR UPDATE SKIP LOCKED                                                  │   │
│   │  LIMIT 10                                                                │   │
│   │                                                                          │   │
│   │  -- Probe executes, reports back                                         │   │
│   │  UPDATE erad.pending_commands                                            │   │
│   │  SET status = 'completed', completed_at = NOW(), result = $result        │   │
│   │  WHERE id = $command_id                                                  │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2.4 Phase 4: Experimentation

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        PHASE 4: EXPERIMENTATION                                  │
│                           Data Flow Diagram                                      │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   A/B EXPERIMENT LIFECYCLE                                                       │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  1. EXPERIMENT CREATION                                                  │   │
│   │                                                                          │   │
│   │  INSERT INTO experiments.experiments                                     │   │
│   │  (id, name, description, goal, state, hypothesis,                        │   │
│   │   control_policy_id, treatment_policy_id, target_servers,                │   │
│   │   duration_hours, min_measurements, status, created_at)                  │   │
│   │                                                                          │   │
│   │  Example:                                                                │   │
│   │  {                                                                       │   │
│   │    "name": "deep_idle_c6_vs_c3",                                         │   │
│   │    "goal": "power_efficiency",                                           │   │
│   │    "state": "deep_idle",                                                 │   │
│   │    "hypothesis": "C6 saves more power than C3 in deep idle",             │   │
│   │    "target_servers": 40,  -- 20 control + 20 treatment                   │   │
│   │    "duration_hours": 1                                                   │   │
│   │  }                                                                       │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ ExperimentRunnerWorkflow starts                                       │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  2. SERVER ASSIGNMENT (via Saga)                                         │   │
│   │                                                                          │   │
│   │  INSERT INTO experiments.experiment_assignments                          │   │
│   │  (experiment_id, server_id, arm, assigned_at)                            │   │
│   │                                                                          │   │
│   │  -- arm = 'control' or 'treatment'                                       │   │
│   │  -- SELECT eligible servers (same state, not in other experiments)       │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ Apply policies via Saga (with compensation)                           │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  3. MEASUREMENT COLLECTION                                               │   │
│   │                                                                          │   │
│   │  INSERT INTO experiments.measurements                                    │   │
│   │  (experiment_id, server_id, arm, metric_name, metric_value,              │   │
│   │   recorded_at)                                                           │   │
│   │                                                                          │   │
│   │  -- Continuous during experiment duration                                │   │
│   │  -- power_watts, latency_p99, cpu_percent, etc.                          │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ Duration complete or sufficient measurements                          │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  4. STATISTICAL ANALYSIS                                                 │   │
│   │                                                                          │   │
│   │  Activity: analyze_experiment                                            │   │
│   │                                                                          │   │
│   │  SELECT arm, metric_name,                                                │   │
│   │         AVG(metric_value) as mean,                                       │   │
│   │         STDDEV(metric_value) as std,                                     │   │
│   │         COUNT(*) as n                                                    │   │
│   │  FROM experiments.measurements                                           │   │
│   │  WHERE experiment_id = $1                                                │   │
│   │  GROUP BY arm, metric_name                                               │   │
│   │                                                                          │   │
│   │  → t-test / Mann-Whitney U                                               │   │
│   │  → Effect size (Cohen's d)                                               │   │
│   │  → Confidence interval                                                   │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│          │                                                                       │
│          │ Persist results                                                       │
│          ▼                                                                       │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  5. RESULTS STORAGE                                                      │   │
│   │                                                                          │   │
│   │  INSERT INTO experiments.experiment_results                              │   │
│   │  (experiment_id, winner, effect_size, confidence, p_value,               │   │
│   │   control_mean, control_std, treatment_mean, treatment_std,              │   │
│   │   power_saved_kwh, recommendation, completed_at)                         │   │
│   │                                                                          │   │
│   │  UPDATE experiments.experiments                                          │   │
│   │  SET status = 'completed', completed_at = NOW()                          │   │
│   │  WHERE id = $1                                                           │   │
│   │                                                                          │   │
│   │  -- If winner = treatment → update policy effectiveness                  │   │
│   │  UPDATE erad.policies                                                    │   │
│   │  SET effectiveness_scores = updated_scores                               │   │
│   │  WHERE id = $treatment_policy_id                                         │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 2.5 Phase 5: Continuous Learning + ZON Master DB

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    PHASE 5: CONTINUOUS LEARNING + ZON MASTER                     │
│                              Data Flow Diagram                                   │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   LOCAL LEARNING (Per Customer)                                                  │
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  LearningPipelineWorkflow (Daily 3AM)                                    │   │
│   │                                                                          │   │
│   │  1. Fetch completed experiments                                          │   │
│   │     SELECT * FROM experiments.experiment_results                         │   │
│   │     WHERE completed_at > NOW() - INTERVAL '7 days'                       │   │
│   │                                                                          │   │
│   │  2. Update effectiveness scores                                          │   │
│   │     UPDATE erad.policies                                                 │   │
│   │     SET effectiveness_scores = recalculated_scores                       │   │
│   │                                                                          │   │
│   │  3. Discover patterns                                                    │   │
│   │     - Which actions work best for which states?                          │   │
│   │     - Time-of-day correlations?                                          │   │
│   │     - Hardware-specific insights?                                        │   │
│   │                                                                          │   │
│   │  4. Store learnings                                                      │   │
│   │     INSERT INTO erad.local_learnings                                     │   │
│   │     (pattern_name, description, confidence, supporting_experiments)      │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                         │                                        │
│                                         │ Anonymize & upload                     │
│                                         ▼                                        │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  ZON MASTER DATABASE (Central Supabase - ZON Infrastructure)             │   │
│   │                                                                          │   │
│   │  ┌───────────────────────────────────────────────────────────────────┐  │   │
│   │  │  zon_master.experiments                                           │  │   │
│   │  │  - customer_hash (anonymized)                                     │  │   │
│   │  │  - hardware_profile                                               │  │   │
│   │  │  - workload_signature                                             │  │   │
│   │  │  - experiment results (aggregated)                                │  │   │
│   │  └───────────────────────────────────────────────────────────────────┘  │   │
│   │                                         │                                │   │
│   │                                         │ Weekly synthesis                │   │
│   │                                         ▼                                │   │
│   │  ┌───────────────────────────────────────────────────────────────────┐  │   │
│   │  │  ZONRecursiveLearningWorkflow (Weekly)                            │  │   │
│   │  │                                                                   │  │   │
│   │  │  1. Cluster by hardware profile                                   │  │   │
│   │  │  2. Discover cross-customer patterns                              │  │   │
│   │  │  3. Generate universal policies                                   │  │   │
│   │  │  4. Create failure prevention rules                               │  │   │
│   │  └───────────────────────────────────────────────────────────────────┘  │   │
│   │                                         │                                │   │
│   │                                         │ Publish                        │   │
│   │                                         ▼                                │   │
│   │  ┌───────────────────────────────────────────────────────────────────┐  │   │
│   │  │  zon_master.universal_policies                                    │  │   │
│   │  │  zon_master.aggregated_learnings                                  │  │   │
│   │  │  zon_master.failure_rules                                         │  │   │
│   │  └───────────────────────────────────────────────────────────────────┘  │   │
│   │                                         │                                │   │
│   └─────────────────────────────────────────┼────────────────────────────────┘   │
│                                             │                                    │
│                                             │ Pull (all customers)               │
│                                             ▼                                    │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │  BACK TO CUSTOMERS                                                       │   │
│   │                                                                          │   │
│   │  New customers get:                                                      │   │
│   │  - Pre-trained policies from 100K+ experiments                           │   │
│   │  - Hardware-specific optimizations                                       │   │
│   │  - Failure prevention rules                                              │   │
│   │                                                                          │   │
│   │  Existing customers get:                                                 │   │
│   │  - Updated universal policies as fallbacks                               │   │
│   │  - New learnings to validate locally                                     │   │
│   └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Schema Design

### Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              ENTITY RELATIONSHIPS                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌──────────────┐         ┌──────────────┐         ┌──────────────┐            │
│   │  customers   │ 1     N │ datacenters  │ 1     N │   servers    │            │
│   │──────────────│─────────│──────────────│─────────│──────────────│            │
│   │ id           │         │ id           │         │ id           │            │
│   │ name         │         │ customer_id  │←────────│ datacenter_id│            │
│   │ tier         │         │ name         │         │ hostname     │            │
│   │ created_at   │         │ region       │         │ hardware_    │            │
│   └──────────────┘         │ created_at   │         │   profile    │            │
│                            └──────────────┘         │ probe_id     │──┐         │
│                                                     │ created_at   │  │         │
│                                                     └──────────────┘  │         │
│                                                            │          │         │
│                                    ┌───────────────────────┼──────────┘         │
│                                    │                       │                    │
│                                    ▼                       ▼                    │
│   ┌──────────────┐         ┌──────────────┐         ┌──────────────┐            │
│   │   probes     │         │server_metrics│         │server_states │            │
│   │──────────────│         │──────────────│         │──────────────│            │
│   │ id           │◄────────│ server_id    │─────────│ server_id    │            │
│   │ server_id    │         │ cpu_percent  │         │ current_state│            │
│   │ status       │         │ power_watts  │         │ cluster_id   │──┐         │
│   │ last_seen    │         │ memory_%     │         │ confidence   │  │         │
│   │ version      │         │ gpu_util     │         │ assigned_at  │  │         │
│   └──────────────┘         │ recorded_at  │         └──────────────┘  │         │
│                            └──────────────┘                │          │         │
│                              (partitioned)                 │          │         │
│                                                            │          │         │
│                                    ┌───────────────────────┘          │         │
│                                    ▼                                  │         │
│   ┌──────────────┐         ┌──────────────┐         ┌────────────────┼─┐       │
│   │state_        │         │cluster_      │◄────────│                │ │       │
│   │transitions   │         │definitions   │         │                ▼ │       │
│   │──────────────│         │──────────────│         │         ┌──────────────┐ │
│   │ server_id    │─────────│ id           │         │         │  policies    │ │
│   │ from_state   │         │ datacenter_id│         │         │──────────────│ │
│   │ to_state     │         │ version      │         │         │ id           │ │
│   │ transitioned_│         │ centroids    │         │         │ version      │ │
│   │   at         │         │ scaler_params│         │         │ state        │ │
│   └──────────────┘         │ is_active    │         │         │ goal         │ │
│                            └──────────────┘         │         │ actions      │ │
│                                                     │         │ effectiveness│ │
│                                                     │         │   _scores    │ │
│   ┌──────────────┐         ┌──────────────┐        │         │ avoid_list   │ │
│   │ experiments  │ 1     N │experiment_   │        │         └──────────────┘ │
│   │──────────────│─────────│assignments   │        │                │         │
│   │ id           │         │──────────────│        │                │         │
│   │ name         │         │ experiment_id│        │                │         │
│   │ goal         │         │ server_id    │────────┘                │         │
│   │ control_     │         │ arm          │                         │         │
│   │   policy_id  │─────────│ assigned_at  │                         │         │
│   │ treatment_   │         └──────────────┘                         │         │
│   │   policy_id  │─────────────────────────────────────────────────┘         │
│   │ status       │                                                            │
│   └──────────────┘         ┌──────────────┐         ┌──────────────┐          │
│          │                 │ measurements │         │experiment_   │          │
│          │ 1             N │──────────────│         │results       │          │
│          └─────────────────│ experiment_id│         │──────────────│          │
│                            │ server_id    │         │ experiment_id│◄─────────┘
│                            │ arm          │         │ winner       │
│                            │ metric_name  │         │ effect_size  │
│                            │ metric_value │         │ confidence   │
│                            │ recorded_at  │         │ p_value      │
│                            └──────────────┘         │ completed_at │
│                                                     └──────────────┘
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Table Specifications

### 4.1 Core Tables (public schema)

#### customers

```sql
CREATE TABLE public.customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    tier TEXT NOT NULL DEFAULT 'standard' CHECK (tier IN ('free', 'standard', 'enterprise')),
    settings JSONB NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Unique constraint
CREATE UNIQUE INDEX idx_customers_name ON public.customers(name) WHERE is_active = true;

-- Trigger for updated_at
CREATE TRIGGER set_customers_updated_at
    BEFORE UPDATE ON public.customers
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();
```

#### datacenters

```sql
CREATE TABLE public.datacenters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES public.customers(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    region TEXT NOT NULL,
    timezone TEXT NOT NULL DEFAULT 'UTC',
    settings JSONB NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(customer_id, name)
);

CREATE INDEX idx_datacenters_customer_id ON public.datacenters(customer_id);
CREATE INDEX idx_datacenters_region ON public.datacenters(region);
```

#### servers

```sql
CREATE TABLE public.servers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    datacenter_id UUID NOT NULL REFERENCES public.datacenters(id) ON DELETE CASCADE,
    hostname TEXT NOT NULL,
    
    -- Hardware profile (for ZON Master matching)
    hardware_profile TEXT NOT NULL DEFAULT 'unknown',
    tdp_watts INTEGER,
    idle_power_watts INTEGER,
    cpu_cores INTEGER,
    memory_gb INTEGER,
    gpu_count INTEGER DEFAULT 0,
    gpu_model TEXT,
    
    -- Status
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'maintenance', 'decommissioned')),
    
    -- Temporal workflow tracking
    workflow_id TEXT,  -- e.g., "server-optimizer-{id}"
    
    -- Metadata
    tags JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(datacenter_id, hostname)
);

CREATE INDEX idx_servers_datacenter_id ON public.servers(datacenter_id);
CREATE INDEX idx_servers_hardware_profile ON public.servers(hardware_profile);
CREATE INDEX idx_servers_status ON public.servers(status);
CREATE INDEX idx_servers_workflow_id ON public.servers(workflow_id);
```

#### probes

```sql
CREATE TABLE public.probes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    server_id UUID NOT NULL REFERENCES public.servers(id) ON DELETE CASCADE,
    
    -- Connection info
    status TEXT NOT NULL DEFAULT 'offline' CHECK (status IN ('online', 'offline', 'error')),
    last_seen_at TIMESTAMPTZ,
    last_metrics_at TIMESTAMPTZ,
    
    -- Version info
    version TEXT NOT NULL DEFAULT '0.0.0',
    capabilities JSONB NOT NULL DEFAULT '[]',
    
    -- Error tracking
    last_error TEXT,
    error_count INTEGER NOT NULL DEFAULT 0,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(server_id)
);

CREATE INDEX idx_probes_status ON public.probes(status);
CREATE INDEX idx_probes_last_seen ON public.probes(last_seen_at);
```

### 4.2 Metrics Tables (metrics schema)

#### server_metrics (partitioned by time)

```sql
CREATE SCHEMA IF NOT EXISTS metrics;

-- Parent table (partitioned)
CREATE TABLE metrics.server_metrics (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    server_id UUID NOT NULL,
    datacenter_id UUID NOT NULL,  -- Denormalized for query efficiency
    
    -- Core metrics
    cpu_percent DECIMAL(5,2) NOT NULL,
    power_watts DECIMAL(8,2) NOT NULL,
    memory_percent DECIMAL(5,2) NOT NULL,
    
    -- GPU metrics (nullable for non-GPU servers)
    gpu_utilization DECIMAL(5,2),
    gpu_memory_percent DECIMAL(5,2),
    gpu_power_watts DECIMAL(8,2),
    
    -- Extended metrics
    load_average_1m DECIMAL(6,2),
    load_average_5m DECIMAL(6,2),
    load_average_15m DECIMAL(6,2),
    disk_io_read_mbps DECIMAL(10,2),
    disk_io_write_mbps DECIMAL(10,2),
    network_rx_mbps DECIMAL(10,2),
    network_tx_mbps DECIMAL(10,2),
    
    -- Latency (if applicable)
    latency_p50_ms DECIMAL(10,2),
    latency_p99_ms DECIMAL(10,2),
    
    -- Timestamp
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    PRIMARY KEY (recorded_at, id)
) PARTITION BY RANGE (recorded_at);

-- Create partitions (example: weekly)
CREATE TABLE metrics.server_metrics_2026_w10 
    PARTITION OF metrics.server_metrics
    FOR VALUES FROM ('2026-03-02') TO ('2026-03-09');

CREATE TABLE metrics.server_metrics_2026_w11 
    PARTITION OF metrics.server_metrics
    FOR VALUES FROM ('2026-03-09') TO ('2026-03-16');

-- More partitions created automatically by cron job

-- Indexes (created on each partition)
CREATE INDEX idx_server_metrics_server_id ON metrics.server_metrics(server_id, recorded_at DESC);
CREATE INDEX idx_server_metrics_datacenter_id ON metrics.server_metrics(datacenter_id, recorded_at DESC);
CREATE INDEX idx_server_metrics_cpu ON metrics.server_metrics(cpu_percent, recorded_at DESC);
CREATE INDEX idx_server_metrics_power ON metrics.server_metrics(power_watts, recorded_at DESC);
```

### 4.3 ERAD Tables (erad schema)

#### cluster_definitions

```sql
CREATE SCHEMA IF NOT EXISTS erad;

CREATE TABLE erad.cluster_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    datacenter_id UUID NOT NULL REFERENCES public.datacenters(id) ON DELETE CASCADE,
    
    -- Version (monotonically increasing per datacenter)
    version INTEGER NOT NULL,
    
    -- Cluster parameters (5 clusters)
    centroids JSONB NOT NULL,  -- [[cpu, power, mem, gpu], ...]
    scaler_mean JSONB NOT NULL,  -- [mean_cpu, mean_power, ...]
    scaler_scale JSONB NOT NULL,  -- [scale_cpu, scale_power, ...]
    
    -- Quality metrics
    silhouette_score DECIMAL(4,3) NOT NULL,
    inertia DECIMAL(12,2),
    samples_used INTEGER NOT NULL,
    
    -- Labels
    cluster_labels JSONB NOT NULL,  -- ["deep_idle", "light", ...]
    
    -- Status
    is_active BOOLEAN NOT NULL DEFAULT false,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    activated_at TIMESTAMPTZ,
    deactivated_at TIMESTAMPTZ,
    
    UNIQUE(datacenter_id, version)
);

CREATE INDEX idx_cluster_definitions_datacenter ON erad.cluster_definitions(datacenter_id);
CREATE INDEX idx_cluster_definitions_active ON erad.cluster_definitions(datacenter_id, is_active) WHERE is_active = true;
```

#### server_states

```sql
CREATE TABLE erad.server_states (
    server_id UUID PRIMARY KEY REFERENCES public.servers(id) ON DELETE CASCADE,
    
    -- Current state
    current_state TEXT NOT NULL,  -- "deep_idle", "light", etc.
    cluster_index INTEGER NOT NULL,  -- 0-4
    cluster_definition_id UUID NOT NULL REFERENCES erad.cluster_definitions(id),
    
    -- Confidence
    confidence DECIMAL(4,3) NOT NULL,  -- Distance to centroid (normalized)
    distance_to_centroid DECIMAL(10,4) NOT NULL,
    
    -- Previous state (for transition tracking)
    previous_state TEXT,
    
    -- Timestamps
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    state_changed_at TIMESTAMPTZ,
    
    -- Duration in current state
    time_in_state_seconds INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_server_states_state ON erad.server_states(current_state);
CREATE INDEX idx_server_states_cluster ON erad.server_states(cluster_definition_id);
```

#### state_transitions

```sql
CREATE TABLE erad.state_transitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    server_id UUID NOT NULL REFERENCES public.servers(id) ON DELETE CASCADE,
    
    from_state TEXT NOT NULL,
    to_state TEXT NOT NULL,
    
    -- Context at transition
    trigger_reason TEXT,  -- "metrics_change", "manual", "retrain"
    cpu_at_transition DECIMAL(5,2),
    power_at_transition DECIMAL(8,2),
    
    transitioned_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Partitioned by time for efficient cleanup
CREATE INDEX idx_state_transitions_server ON erad.state_transitions(server_id, transitioned_at DESC);
CREATE INDEX idx_state_transitions_states ON erad.state_transitions(from_state, to_state);
```

#### policies

```sql
CREATE TABLE erad.policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Identity
    version INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    
    -- Targeting
    state TEXT NOT NULL,  -- "deep_idle", "light", etc. or "*" for all
    goal TEXT NOT NULL,   -- "power_efficiency", "performance", etc.
    
    -- Actions
    actions JSONB NOT NULL,
    -- Example:
    -- {
    --   "set_power_limit": {"value": 50, "enabled": true},
    --   "set_governor": {"value": "powersave", "enabled": true},
    --   "set_c_state": {"value": "C6", "enabled": true}
    -- }
    
    -- Effectiveness (learned from experiments)
    effectiveness_scores JSONB NOT NULL DEFAULT '{}',
    -- Example:
    -- {
    --   "set_power_limit": 0.85,
    --   "set_governor": 0.72,
    --   "set_c_state": 0.91
    -- }
    
    -- Avoid list (actions that failed)
    avoid_list JSONB NOT NULL DEFAULT '[]',
    
    -- Parameters
    parameters JSONB NOT NULL DEFAULT '{}',
    -- Example:
    -- {
    --   "min_hold_time_seconds": 60,
    --   "ramp_rate": "gradual"
    -- }
    
    -- Status
    is_active BOOLEAN NOT NULL DEFAULT true,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(version, state, goal)
);

CREATE INDEX idx_policies_state_goal ON erad.policies(state, goal) WHERE is_active = true;
CREATE INDEX idx_policies_active ON erad.policies(is_active);
```

#### policy_assignments

```sql
CREATE TABLE erad.policy_assignments (
    server_id UUID PRIMARY KEY REFERENCES public.servers(id) ON DELETE CASCADE,
    policy_id UUID NOT NULL REFERENCES erad.policies(id),
    
    -- Assignment metadata
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    assigned_by TEXT NOT NULL DEFAULT 'system',  -- "system", "experiment", "manual"
    
    -- Previous policy (for rollback)
    previous_policy_id UUID REFERENCES erad.policies(id),
    
    -- Override (temporary policy for experiments)
    override_policy_id UUID REFERENCES erad.policies(id),
    override_expires_at TIMESTAMPTZ
);

CREATE INDEX idx_policy_assignments_policy ON erad.policy_assignments(policy_id);
```

#### pending_commands (for outbound-only probe pattern)

```sql
CREATE TABLE erad.pending_commands (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    server_id UUID NOT NULL REFERENCES public.servers(id) ON DELETE CASCADE,
    
    -- Command
    command_type TEXT NOT NULL,  -- "set_power_limit", "set_governor", etc.
    payload JSONB NOT NULL,
    
    -- Status
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed', 'failed', 'cancelled')),
    
    -- Priority
    priority INTEGER NOT NULL DEFAULT 0,  -- Higher = more urgent
    
    -- Result
    result JSONB,
    error_message TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ  -- Auto-cancel if not picked up
);

CREATE INDEX idx_pending_commands_server_status ON erad.pending_commands(server_id, status) WHERE status = 'pending';
CREATE INDEX idx_pending_commands_status ON erad.pending_commands(status, created_at);
```

#### drift_events

```sql
CREATE TABLE erad.drift_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    datacenter_id UUID NOT NULL REFERENCES public.datacenters(id) ON DELETE CASCADE,
    
    drift_score DECIMAL(6,4) NOT NULL,
    threshold_used DECIMAL(6,4) NOT NULL,
    action_taken TEXT NOT NULL,  -- "none", "incremental_update", "full_retrain"
    
    -- Details
    details JSONB,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_drift_events_datacenter ON erad.drift_events(datacenter_id, created_at DESC);
```

### 4.4 Experiments Tables (experiments schema)

#### experiments

```sql
CREATE SCHEMA IF NOT EXISTS experiments;

CREATE TABLE experiments.experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    datacenter_id UUID NOT NULL REFERENCES public.datacenters(id) ON DELETE CASCADE,
    
    -- Identity
    name TEXT NOT NULL,
    description TEXT,
    
    -- Hypothesis
    goal TEXT NOT NULL,
    state TEXT NOT NULL,
    hypothesis TEXT,
    
    -- Policies
    control_policy_id UUID NOT NULL REFERENCES erad.policies(id),
    treatment_policy_id UUID NOT NULL REFERENCES erad.policies(id),
    
    -- Design
    target_server_count INTEGER NOT NULL,
    min_measurements INTEGER NOT NULL DEFAULT 100,
    duration_hours DECIMAL(5,2) NOT NULL DEFAULT 1,
    
    -- Status
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'running', 'completed', 'cancelled', 'failed')),
    
    -- Temporal tracking
    workflow_id TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_experiments_datacenter ON experiments.experiments(datacenter_id);
CREATE INDEX idx_experiments_status ON experiments.experiments(status);
CREATE INDEX idx_experiments_goal_state ON experiments.experiments(goal, state);
```

#### experiment_assignments

```sql
CREATE TABLE experiments.experiment_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    experiment_id UUID NOT NULL REFERENCES experiments.experiments(id) ON DELETE CASCADE,
    server_id UUID NOT NULL REFERENCES public.servers(id) ON DELETE CASCADE,
    
    arm TEXT NOT NULL CHECK (arm IN ('control', 'treatment')),
    
    -- Baseline captured at assignment
    baseline_metrics JSONB,
    
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(experiment_id, server_id)
);

CREATE INDEX idx_experiment_assignments_experiment ON experiments.experiment_assignments(experiment_id);
CREATE INDEX idx_experiment_assignments_server ON experiments.experiment_assignments(server_id);
```

#### measurements

```sql
CREATE TABLE experiments.measurements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    experiment_id UUID NOT NULL REFERENCES experiments.experiments(id) ON DELETE CASCADE,
    server_id UUID NOT NULL REFERENCES public.servers(id) ON DELETE CASCADE,
    
    arm TEXT NOT NULL,
    metric_name TEXT NOT NULL,  -- "power_watts", "latency_p99", etc.
    metric_value DECIMAL(12,4) NOT NULL,
    
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Partitioned by time (similar to server_metrics)
CREATE INDEX idx_measurements_experiment ON experiments.measurements(experiment_id, recorded_at);
CREATE INDEX idx_measurements_analysis ON experiments.measurements(experiment_id, arm, metric_name);
```

#### experiment_results

```sql
CREATE TABLE experiments.experiment_results (
    experiment_id UUID PRIMARY KEY REFERENCES experiments.experiments(id) ON DELETE CASCADE,
    
    -- Outcome
    winner TEXT NOT NULL CHECK (winner IN ('control', 'treatment', 'inconclusive')),
    
    -- Statistics
    effect_size DECIMAL(6,4) NOT NULL,  -- Cohen's d
    confidence DECIMAL(5,4) NOT NULL,   -- 0-1
    p_value DECIMAL(8,6) NOT NULL,
    
    -- Control metrics
    control_mean DECIMAL(12,4) NOT NULL,
    control_std DECIMAL(12,4) NOT NULL,
    control_n INTEGER NOT NULL,
    
    -- Treatment metrics
    treatment_mean DECIMAL(12,4) NOT NULL,
    treatment_std DECIMAL(12,4) NOT NULL,
    treatment_n INTEGER NOT NULL,
    
    -- Business impact
    power_saved_kwh DECIMAL(10,4),
    latency_impact_ms DECIMAL(8,4),
    
    -- Recommendation
    recommendation TEXT,
    
    -- Full statistics
    full_stats JSONB,
    
    completed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 4.5 ZON Master Tables (zon_master schema)

> **Note**: These tables exist on **ZON Central Supabase**, not customer instances.

#### zon_master_experiments

```sql
CREATE SCHEMA IF NOT EXISTS zon_master;

CREATE TABLE zon_master.experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Anonymized identity
    customer_hash TEXT NOT NULL,  -- SHA256 of customer_id
    deployment_hash TEXT NOT NULL,
    experiment_id_hash TEXT NOT NULL,
    
    -- Context (no PII)
    server_count INTEGER NOT NULL,
    hardware_profile TEXT NOT NULL,
    workload_signature TEXT NOT NULL,
    datacenter_region TEXT NOT NULL,
    
    -- Experiment
    experiment_type TEXT NOT NULL,
    optimization_type TEXT NOT NULL,
    state_context TEXT NOT NULL,
    goal TEXT NOT NULL,
    control_policy JSONB NOT NULL,   -- Structure only, no identifiers
    treatment_policy JSONB NOT NULL,
    
    -- Timing
    started_at TIMESTAMPTZ NOT NULL,
    ended_at TIMESTAMPTZ NOT NULL,
    duration_minutes INTEGER NOT NULL,
    measurements INTEGER NOT NULL,
    
    -- Results (aggregated)
    control_metrics JSONB NOT NULL,
    treatment_metrics JSONB NOT NULL,
    winner TEXT NOT NULL,
    effect_size DECIMAL(6,4) NOT NULL,
    confidence DECIMAL(5,4) NOT NULL,
    p_value DECIMAL(8,6) NOT NULL,
    
    -- Outcomes
    power_saved_kwh DECIMAL(10,4),
    latency_impact_ms DECIMAL(8,4),
    success BOOLEAN NOT NULL,
    failure_reason TEXT,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_zon_experiments_hardware ON zon_master.experiments(hardware_profile);
CREATE INDEX idx_zon_experiments_workload ON zon_master.experiments(workload_signature);
CREATE INDEX idx_zon_experiments_optimization ON zon_master.experiments(optimization_type);
CREATE INDEX idx_zon_experiments_state_goal ON zon_master.experiments(state_context, goal);
```

#### zon_aggregated_learnings

```sql
CREATE TABLE zon_master.aggregated_learnings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    learning_id TEXT UNIQUE NOT NULL,
    
    category TEXT NOT NULL,  -- "hardware", "workload", "optimization", "failure"
    
    pattern_name TEXT NOT NULL,
    pattern_description TEXT,
    
    -- Evidence
    supporting_experiments INTEGER NOT NULL DEFAULT 0,
    total_servers_tested INTEGER NOT NULL DEFAULT 0,
    confidence DECIMAL(5,4) NOT NULL,
    
    -- Applicability
    applicable_hardware JSONB NOT NULL DEFAULT '[]',
    applicable_workloads JSONB NOT NULL DEFAULT '[]',
    applicable_states JSONB NOT NULL DEFAULT '[]',
    
    -- Recommendation
    recommended_action TEXT NOT NULL,
    expected_improvement DECIMAL(5,4),
    risk_level TEXT NOT NULL DEFAULT 'low',
    
    -- Versioning
    discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_validated TIMESTAMPTZ,
    validation_count INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT true
);

CREATE INDEX idx_zon_learnings_category ON zon_master.aggregated_learnings(category);
CREATE INDEX idx_zon_learnings_confidence ON zon_master.aggregated_learnings(confidence DESC);
```

#### zon_universal_policies

```sql
CREATE TABLE zon_master.universal_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    version INTEGER NOT NULL,
    
    hardware_profile TEXT NOT NULL,
    workload_signature TEXT NOT NULL,
    state TEXT NOT NULL,
    goal TEXT NOT NULL,
    
    recommended_policy JSONB NOT NULL,
    effectiveness_score DECIMAL(5,4),
    supporting_experiments INTEGER NOT NULL,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(hardware_profile, workload_signature, state, goal, version)
);

CREATE INDEX idx_zon_policies_lookup ON zon_master.universal_policies(
    hardware_profile, workload_signature, state, goal
);
```

#### zon_failure_rules

```sql
CREATE TABLE zon_master.failure_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id TEXT UNIQUE NOT NULL,
    
    trigger_conditions JSONB NOT NULL,
    prevention_action TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'warning',
    
    source_experiments INTEGER NOT NULL,
    confidence DECIMAL(5,4) NOT NULL,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_triggered TIMESTAMPTZ,
    trigger_count INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT true
);

CREATE INDEX idx_zon_failure_rules_active ON zon_master.failure_rules(is_active) WHERE is_active = true;
```

---

## 5. Indexes & Performance

### Critical Query Patterns

| Query | Tables | Index Strategy |
|-------|--------|----------------|
| Fetch recent metrics by datacenter | `server_metrics` | Composite `(datacenter_id, recorded_at DESC)` |
| Get server current state | `server_states` | Primary key `(server_id)` |
| Find servers in state | `server_states` | Index on `(current_state)` |
| Get active policy for state+goal | `policies` | Partial index `WHERE is_active = true` |
| Poll pending commands | `pending_commands` | Partial index `WHERE status = 'pending'` |
| Experiment measurements for analysis | `measurements` | Composite `(experiment_id, arm, metric_name)` |

### Partition Strategy

```sql
-- Automatic partition creation (run weekly via cron)
CREATE OR REPLACE FUNCTION metrics.create_weekly_partition()
RETURNS void AS $$
DECLARE
    partition_name TEXT;
    start_date DATE;
    end_date DATE;
BEGIN
    start_date := date_trunc('week', CURRENT_DATE + INTERVAL '1 week');
    end_date := start_date + INTERVAL '1 week';
    partition_name := 'server_metrics_' || to_char(start_date, 'IYYY_"w"IW');
    
    EXECUTE format(
        'CREATE TABLE IF NOT EXISTS metrics.%I 
         PARTITION OF metrics.server_metrics 
         FOR VALUES FROM (%L) TO (%L)',
        partition_name, start_date, end_date
    );
END;
$$ LANGUAGE plpgsql;

-- Retention: drop partitions older than 90 days
CREATE OR REPLACE FUNCTION metrics.drop_old_partitions()
RETURNS void AS $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN 
        SELECT tablename FROM pg_tables 
        WHERE schemaname = 'metrics' 
        AND tablename LIKE 'server_metrics_%'
        AND to_date(substring(tablename from 'server_metrics_(\d{4}_w\d{2})'), 'IYYY_"w"IW') 
            < CURRENT_DATE - INTERVAL '90 days'
    LOOP
        EXECUTE 'DROP TABLE metrics.' || r.tablename;
    END LOOP;
END;
$$ LANGUAGE plpgsql;
```

---

## 6. Row Level Security (RLS)

### Security Model

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              RLS SECURITY MODEL                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ROLES                                                                          │
│   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│   │    anon      │  │ authenticated│  │service_role  │  │ erad_worker  │        │
│   │──────────────│  │──────────────│  │──────────────│  │──────────────│        │
│   │ Public API   │  │ Customer     │  │ Backend      │  │ Temporal     │        │
│   │ (none)       │  │ Dashboard    │  │ Admin        │  │ Activities   │        │
│   └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘        │
│          │                 │                 │                 │                │
│          │                 │                 │                 │                │
│          ▼                 ▼                 ▼                 ▼                │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │  customers      │ own data only  │ all customers │ own customer only  │  │  │
│   │  datacenters    │ own data only  │ all           │ own customer only  │  │  │
│   │  servers        │ own data only  │ all           │ own customer only  │  │  │
│   │  server_metrics │ own data only  │ all           │ own customer only  │  │  │
│   │  erad.*         │ own data only  │ all           │ own customer only  │  │  │
│   │  experiments.*  │ own data only  │ all           │ own customer only  │  │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### RLS Policies

```sql
-- Enable RLS
ALTER TABLE public.customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datacenters ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.servers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.probes ENABLE ROW LEVEL SECURITY;
ALTER TABLE metrics.server_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE erad.server_states ENABLE ROW LEVEL SECURITY;
ALTER TABLE erad.policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE erad.policy_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE erad.pending_commands ENABLE ROW LEVEL SECURITY;
ALTER TABLE experiments.experiments ENABLE ROW LEVEL SECURITY;
ALTER TABLE experiments.experiment_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE experiments.measurements ENABLE ROW LEVEL SECURITY;
ALTER TABLE experiments.experiment_results ENABLE ROW LEVEL SECURITY;

-- Helper function: Get customer_id from JWT
CREATE OR REPLACE FUNCTION auth.customer_id()
RETURNS UUID AS $$
    SELECT (auth.jwt() -> 'app_metadata' ->> 'customer_id')::UUID;
$$ LANGUAGE SQL STABLE;

-- Customers: user can only see their own customer
CREATE POLICY "Users can view own customer" ON public.customers
    FOR SELECT USING (id = auth.customer_id());

-- Datacenters: user can see datacenters belonging to their customer
CREATE POLICY "Users can view own datacenters" ON public.datacenters
    FOR SELECT USING (customer_id = auth.customer_id());

CREATE POLICY "Users can insert own datacenters" ON public.datacenters
    FOR INSERT WITH CHECK (customer_id = auth.customer_id());

-- Servers: user can see servers in their datacenters
CREATE POLICY "Users can view own servers" ON public.servers
    FOR SELECT USING (
        datacenter_id IN (
            SELECT id FROM public.datacenters WHERE customer_id = auth.customer_id()
        )
    );

-- Server metrics: user can see metrics for their servers
CREATE POLICY "Users can view own metrics" ON metrics.server_metrics
    FOR SELECT USING (
        server_id IN (
            SELECT s.id FROM public.servers s
            JOIN public.datacenters d ON s.datacenter_id = d.id
            WHERE d.customer_id = auth.customer_id()
        )
    );

-- Service role: full access
CREATE POLICY "Service role has full access" ON public.customers
    FOR ALL USING (auth.role() = 'service_role');
    
-- (Repeat for all tables)

-- ERAD Worker role: scoped to customer in request
CREATE ROLE erad_worker;

CREATE POLICY "ERAD worker scoped access" ON public.servers
    FOR ALL USING (
        auth.role() = 'erad_worker' 
        AND datacenter_id IN (
            SELECT id FROM public.datacenters 
            WHERE customer_id = current_setting('app.current_customer_id')::UUID
        )
    );
```

---

## 7. Migrations

### Migration Order

```bash
# Phase 1: Core tables
001_create_schemas.sql
002_create_customers.sql
003_create_datacenters.sql
004_create_servers.sql
005_create_probes.sql

# Phase 2: Metrics
010_create_server_metrics_partitioned.sql
011_create_metrics_functions.sql

# Phase 3: ERAD
020_create_cluster_definitions.sql
021_create_server_states.sql
022_create_state_transitions.sql
023_create_policies.sql
024_create_policy_assignments.sql
025_create_pending_commands.sql
026_create_drift_events.sql

# Phase 4: Experiments
030_create_experiments.sql
031_create_experiment_assignments.sql
032_create_measurements.sql
033_create_experiment_results.sql

# Phase 5: RLS
040_enable_rls.sql
041_create_rls_policies.sql

# Phase 6: ZON Master (Central only)
050_create_zon_master_experiments.sql
051_create_zon_aggregated_learnings.sql
052_create_zon_universal_policies.sql
053_create_zon_failure_rules.sql
```

### Sample Migration File

```sql
-- 020_create_cluster_definitions.sql
-- ERAD Cluster Definitions table

BEGIN;

CREATE SCHEMA IF NOT EXISTS erad;

CREATE TABLE erad.cluster_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    datacenter_id UUID NOT NULL REFERENCES public.datacenters(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    centroids JSONB NOT NULL,
    scaler_mean JSONB NOT NULL,
    scaler_scale JSONB NOT NULL,
    silhouette_score DECIMAL(4,3) NOT NULL,
    inertia DECIMAL(12,2),
    samples_used INTEGER NOT NULL,
    cluster_labels JSONB NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    activated_at TIMESTAMPTZ,
    deactivated_at TIMESTAMPTZ,
    UNIQUE(datacenter_id, version)
);

CREATE INDEX idx_cluster_definitions_datacenter ON erad.cluster_definitions(datacenter_id);
CREATE INDEX idx_cluster_definitions_active ON erad.cluster_definitions(datacenter_id, is_active) WHERE is_active = true;

COMMENT ON TABLE erad.cluster_definitions IS 'Stores K-Means clustering models for each datacenter';
COMMENT ON COLUMN erad.cluster_definitions.centroids IS 'Array of centroid coordinates: [[cpu, power, mem, gpu], ...]';
COMMENT ON COLUMN erad.cluster_definitions.cluster_labels IS 'Human-readable labels: ["deep_idle", "light", ...]';

COMMIT;
```

---

## Summary

### Table Count

| Schema | Tables | Purpose |
|--------|--------|---------|
| `public` | 4 | Core entities |
| `metrics` | 1 (partitioned) | Time-series data |
| `erad` | 7 | ERAD state machine |
| `experiments` | 4 | A/B testing |
| `zon_master` | 4 | Cross-customer learning |
| **Total** | **20** | |

### Key Design Decisions

1. **Partitioned metrics table** — Weekly partitions, 90-day retention
2. **Denormalized datacenter_id** — Avoids joins in hot path queries
3. **JSONB for flexible schemas** — Policies, metrics, centroids
4. **Outbound-only via pending_commands** — Probes poll, don't expose ports
5. **Separate ZON Master schema** — Cross-customer learning isolated

---

*This schema supports Option A (Entity-per-Server) Temporal architecture scaling to 100K+ servers.*
