# ERAD Process Blueprint

## The Complete Server Optimization Learning System with Temporal Orchestration

**Version**: 2.0 REVISED  
**Status**: DESIGN REVISED — Temporal Integration Complete  
**Date**: March 9, 2026  
**Purpose**: End-to-end blueprint for the ERAD Process within ZON Radiance  
**Decisions**: See [ERAD_DECISIONS.md](./ERAD_DECISIONS.md) for all finalized choices  
**Temporal Guide**: See [TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md](./TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md) for implementation details

---

## Executive Summary

This blueprint defines the **ERAD Process** — a five-phase system that transforms raw server metrics into continuously improving optimization intelligence, orchestrated by **Temporal** for military-grade durability and scale.

```
PHASE 1: DATA COLLECTION & STATE DISCOVERY
         Probes → Metrics → K-Means Clustering → State Classification
         [Temporal: ScheduledWorkflow every 30s per datacenter]
                                    ↓
PHASE 2: ADAPTIVE CLUSTERING
         Rolling K-Means → Drift Detection → State Evolution
         [Temporal: Long-running workflow with Continue-As-New]
                                    ↓
PHASE 3: POLICY GENERATION
         States + Server Attributes + Research → Policies
         [Temporal: Signals for live policy updates, Queries for inspection]
                                    ↓
PHASE 4: EXPERIMENTATION
         Policies → Experiments → A/B Testing → Goal Optimization
         [Temporal: Saga pattern for safe rollback, Child workflows for scatter-gather]
                                    ↓
PHASE 5: CONTINUOUS LEARNING
         Experiment Data → Statistical Analysis → Algorithm Evolution
         [Temporal: Scheduled batch analysis + real-time effectiveness updates]
                                    ↓
                        [LOOPS BACK TO PHASE 1]
```

---

## Table of Contents

1. [Temporal Architecture Overview](#1-temporal-architecture-overview)
2. [Scope Alignment Analysis](#2-scope-alignment-analysis)
3. [Phase 1: Data Collection & State Discovery](#3-phase-1-data-collection--state-discovery)
4. [Phase 2: Adaptive Clustering](#4-phase-2-adaptive-clustering)
5. [Phase 3: Policy Generation](#5-phase-3-policy-generation)
6. [Phase 4: Experimentation System](#6-phase-4-experimentation-system)
7. [Phase 5: Continuous Learning Pipeline](#7-phase-5-continuous-learning-pipeline)
8. [Technology Stack Alignment](#8-technology-stack-alignment)
9. [Database Schema Design](#9-database-schema-design)
10. [Implementation Roadmap](#10-implementation-roadmap)
11. [Production Checklist](#11-production-checklist)
12. [Scaling Guide](#12-scaling-guide)

---

## 1. Temporal Architecture Overview

### Why Temporal for ERAD

Temporal provides **durable execution** — your code runs exactly as written, surviving:
- Worker crashes
- Network partitions
- Datacenter failovers
- Deployment updates

### ERAD Phase → Temporal Primitive Mapping

| ERAD Phase | Temporal Primitive | Pattern | Task Queue |
|------------|-------------------|---------|------------|
| **Phase 1: State Discovery** | `Schedule` | Every 30s, cluster metrics into states | `erad-discovery` |
| **Phase 2: Adaptive Clustering** | `Continue-As-New` | Eternal workflow with drift detection | `erad-discovery` |
| **Phase 3: Policy Generation** | `Signal` / `Query` | Live policy injection, state inspection | `erad-policy` |
| **Phase 4: Experimentation** | `Saga` / `Child Workflow` | Safe rollback, scatter-gather | `erad-experiment` |
| **Phase 5: Continuous Learning** | `Scheduled Workflow` | Daily batch analysis | `erad-learning` |

### Complete ERAD Temporal Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         ERAD TEMPORAL ARCHITECTURE                               │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│  TEMPORAL CLOUD / SELF-HOSTED                                                   │
│  ┌───────────────────────────────────────────────────────────────────────────┐  │
│  │  Namespace: erad-prod                                                      │  │
│  │  - Actions/sec limit: 10,000 (request increase for more)                  │  │
│  │  - Retention: 30 days                                                      │  │
│  │  - Search Attributes: server_id, datacenter_id, state, goal               │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
│                                                                                  │
│  SCHEDULES                                                                      │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  state-discovery-{dc_id}     │ Every 30s  │ StateDiscoveryWorkflow      │   │
│  │  policy-evaluation-{dc_id}   │ Every 5m   │ PolicyEvaluationWorkflow    │   │
│  │  model-retraining            │ Daily 2AM  │ ModelRetrainingWorkflow     │   │
│  │  experiment-analysis         │ Hourly     │ ExperimentAnalysisWorkflow  │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  LONG-RUNNING ENTITY WORKFLOWS (one per server)                                │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  server-optimizer-{server_id}                                            │   │
│  │  - Receives policy updates via Signals                                   │   │
│  │  - Reports state via Queries                                             │   │
│  │  - Executes optimizations via Saga pattern                               │   │
│  │  - Uses Continue-As-New for longevity                                    │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  COORDINATION WORKFLOWS                                                         │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  scatter-gather-{dc_id}      │ Coordinate DC-wide optimizations          │   │
│  │  experiment-runner-{exp_id}  │ Manage A/B experiments                    │   │
│  │  rollout-coordinator         │ Gradual policy rollout                    │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  TASK QUEUES                                                                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐                 │
│  │ erad-discovery  │  │ erad-policy     │  │ erad-optimizer  │                 │
│  │ (CPU-heavy)     │  │ (Memory-heavy)  │  │ (I/O-heavy)     │                 │
│  │ 10 Workers      │  │ 5 Workers       │  │ 20 Workers      │                 │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘                 │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Task Queue Strategy

| Task Queue | Purpose | Worker Profile | Activities |
|-----------|---------|----------------|------------|
| `erad-discovery` | State clustering, metric analysis | High CPU, moderate memory | `fetch_server_metrics`, `cluster_server_states`, `detect_cluster_drift` |
| `erad-policy` | Policy generation, decision making | Moderate CPU, high memory (for models) | `generate_policy`, `evaluate_policy`, `compute_optimization_decision` |
| `erad-optimizer` | Apply optimizations to servers | Low CPU, many concurrent connections | `apply_power_limit`, `change_cpu_governor`, `verify_optimization` |
| `erad-experiment` | A/B experiment coordination | Low resource, long-running | `measure_group_metric`, `analyze_experiment`, `record_experiment_results` |
| `erad-learning` | Model training, pattern discovery | GPU if available, high memory | `update_effectiveness_scores`, `discover_patterns`, `synthesize_knowledge` |

---

## 2. Scope Alignment Analysis

### How ERAD Process Fits in ZON Radiance

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                            ZON RADIANCE ARCHITECTURE                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    ERAD PROCESS (Temporal-Orchestrated)                  │   │
│   │   ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────────┐   │   │
│   │   │ Phase 1 │→ │ Phase 2 │→ │ Phase 3 │→ │ Phase 4 │→ │   Phase 5   │   │   │
│   │   │  State  │  │Adaptive │  │ Policy  │  │ Experi- │  │ Continuous  │   │   │
│   │   │Discovery│  │Clustering│ │  Gen    │  │  ment   │  │  Learning   │   │   │
│   │   │ [Sched] │  │ [C-A-N] │  │ [Signal]│  │ [Saga]  │  │  [Batch]    │   │   │
│   │   └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────────┘   │   │
│   └──────────────────────────────────┬──────────────────────────────────────┘   │
│                                      │                                          │
│                                      │ Integrates With                          │
│                                      ▼                                          │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │                              A/O SERVER                                   │  │
│   │   • Clustering (Extended)     • Experiments (Enhanced)                    │  │
│   │   • Trends                    • Anomaly Detection                         │  │
│   │   • Suggestions (Powered by ERAD)                                         │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                      │                                          │
│                    ┌─────────────────┼─────────────────┐                        │
│                    ▼                 ▼                 ▼                        │
│             ┌────────────┐    ┌────────────┐    ┌────────────┐                  │
│             │   Global   │    │   Local    │    │   Local    │                  │
│             │  Optimizer │    │  Optimizer │    │  Optimizer │                  │
│             └────────────┘    └─────┬──────┘    └─────┬──────┘                  │
│                                     │                 │                         │
│                                     ▼                 ▼                         │
│                              [Probe A]          [Probe B]                       │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Current State vs. Your Vision (Updated with Temporal)

| Your Phase | Current ZON Radiance | Temporal Solution |
|------------|---------------------|-------------------|
| **1. Probes → K-Means → States** | Probes collect metrics, use AgglomerativeClustering | `ScheduledWorkflow` every 30s with K-Means |
| **2. Rolling/Adaptive Clustering** | Full retrain every 60 minutes | `Continue-As-New` eternal workflow with drift detection |
| **3. Policies from States** | Programmatic optimizer logic | `Signals` for live policy injection, `Queries` for state |
| **4. Experiments + Multi-Goal A/B** | Basic A/B testing (one at a time) | `Saga` pattern, `Child Workflows` for parallel experiments |
| **5. Continuous Learning** | E-RAD spec exists but not implemented | `Scheduled Batch Workflow` with pattern discovery |

---

## 3. Phase 1: Data Collection & State Discovery

### Temporal Implementation

Phase 1 is implemented as a **Scheduled Workflow** that runs every 30 seconds per datacenter.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    PHASE 1: DATA COLLECTION & STATE DISCOVERY                    │
│                    [Temporal: Scheduled Workflow, 30s interval]                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   SCHEDULE: state-discovery-{datacenter_id}                                     │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │  Interval: 30 seconds                                                      │ │
│   │  Overlap Policy: SKIP (if previous run still running)                     │ │
│   │  Retention: 7 days of schedule history                                    │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                       │                                         │
│                                       ▼                                         │
│   WORKFLOW: ERADStateDiscoveryWorkflow                                          │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   @workflow.defn(name="erad_state_discovery_v1")                          │ │
│   │   class ERADStateDiscoveryWorkflow:                                        │ │
│   │                                                                            │ │
│   │       @workflow.run                                                        │ │
│   │       async def run(self, input: StateDiscoveryInput):                    │ │
│   │           # Activity 1: Fetch metrics (30s timeout, 3 retries)            │ │
│   │           metrics = await workflow.execute_activity(                       │ │
│   │               fetch_server_metrics,                                        │ │
│   │               input.datacenter_id,                                         │ │
│   │               start_to_close_timeout=timedelta(seconds=30),               │ │
│   │               retry_policy=RetryPolicy(maximum_attempts=3),               │ │
│   │           )                                                                │ │
│   │                                                                            │ │
│   │           # Activity 2: Cluster (60s timeout)                             │ │
│   │           cluster_result = await workflow.execute_activity(                │ │
│   │               cluster_server_states,                                       │ │
│   │               args=[metrics, input.n_clusters],                           │ │
│   │               start_to_close_timeout=timedelta(seconds=60),               │ │
│   │           )                                                                │ │
│   │                                                                            │ │
│   │           # Activity 3: Label clusters                                    │ │
│   │           # Activity 4: Detect drift                                      │ │
│   │           # Activity 5: Persist assignments                               │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Complete Workflow Implementation

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow, activity
from temporalio.common import RetryPolicy

@dataclass
class StateDiscoveryInput:
    datacenter_id: str
    n_clusters: int = 5  # 5 states (approved)

@dataclass
class StateDiscoveryOutput:
    datacenter_id: str
    servers_analyzed: int
    state_distribution: dict[str, int]
    drift_detected: bool
    silhouette_score: float

@workflow.defn(name="erad_state_discovery_v1")
class ERADStateDiscoveryWorkflow:
    """
    Phase 1 of ERAD: Discover current server states using K-Means clustering.
    
    Runs on schedule every 30 seconds per datacenter.
    Uses durable activities with proper timeouts and retries.
    """
    
    @workflow.run
    async def run(self, input: StateDiscoveryInput) -> StateDiscoveryOutput:
        workflow.logger.info(f"Starting state discovery for {input.datacenter_id}")
        
        # Step 1: Fetch current metrics for all servers
        # - 30s timeout: Metrics API should respond quickly
        # - 3 retries: Transient network failures are common
        metrics = await workflow.execute_activity(
            fetch_server_metrics,
            input.datacenter_id,
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=RetryPolicy(
                maximum_attempts=3,
                initial_interval=timedelta(seconds=1),
                backoff_coefficient=2.0,
            ),
        )
        
        # Step 2: Run K-Means clustering
        # - 60s timeout: Clustering is CPU-intensive
        # - No retries: Deterministic, failure means bad data
        cluster_result = await workflow.execute_activity(
            cluster_server_states,
            args=[metrics, input.n_clusters],
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        # Step 3: Label clusters based on centroids
        labeled_states = await workflow.execute_activity(
            label_clusters,
            cluster_result.centroids,
            start_to_close_timeout=timedelta(seconds=10),
        )
        
        # Step 4: Check for drift from previous run
        drift_detected = await workflow.execute_activity(
            detect_cluster_drift,
            args=[input.datacenter_id, cluster_result.centroids],
            start_to_close_timeout=timedelta(seconds=10),
        )
        
        # Step 5: Persist state assignments
        await workflow.execute_activity(
            persist_state_assignments,
            args=[input.datacenter_id, cluster_result.assignments, labeled_states],
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # Calculate state distribution
        state_distribution = {}
        for server_id, state_idx in cluster_result.assignments.items():
            label = labeled_states[state_idx]
            state_distribution[label] = state_distribution.get(label, 0) + 1
        
        return StateDiscoveryOutput(
            datacenter_id=input.datacenter_id,
            servers_analyzed=len(metrics),
            state_distribution=state_distribution,
            drift_detected=drift_detected,
            silhouette_score=cluster_result.silhouette_score,
        )
```

### Schedule Creation

```python
from temporalio.client import (
    Client,
    Schedule,
    ScheduleActionStartWorkflow,
    ScheduleIntervalSpec,
    ScheduleSpec,
    ScheduleState,
    ScheduleOverlapPolicy,
    SchedulePolicy,
)

async def create_state_discovery_schedule(client: Client, datacenter_id: str):
    """
    Create a schedule to run state discovery every 30 seconds.
    
    ERAD requires frequent state updates to respond to workload changes.
    30 seconds balances freshness with resource usage.
    """
    schedule_id = f"state-discovery-{datacenter_id}"
    
    await client.create_schedule(
        schedule_id,
        Schedule(
            action=ScheduleActionStartWorkflow(
                ERADStateDiscoveryWorkflow.run,
                StateDiscoveryInput(datacenter_id=datacenter_id),
                id=f"state-discovery-{datacenter_id}",
                task_queue="erad-discovery",
            ),
            spec=ScheduleSpec(
                intervals=[
                    ScheduleIntervalSpec(
                        every=timedelta(seconds=30),
                        offset=timedelta(seconds=0),
                    )
                ],
            ),
            policy=SchedulePolicy(
                # Skip if previous run is still going
                overlap=ScheduleOverlapPolicy.SKIP,
            ),
            state=ScheduleState(
                note=f"ERAD Phase 1: State discovery for datacenter {datacenter_id}",
            ),
        ),
    )
    
    print(f"Created schedule: {schedule_id}")
```

### Activity Implementations

```python
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
import numpy as np

@activity.defn
async def fetch_server_metrics(datacenter_id: str) -> list[dict]:
    """
    Fetch current metrics for all servers in a datacenter.
    
    This is an Activity because it performs I/O (database/API query).
    """
    activity.logger.info(f"Fetching metrics for datacenter {datacenter_id}")
    
    async with get_supabase_client() as client:
        response = await client.table("server_metrics") \
            .select("server_id, cpu_percent, power_watts, memory_percent, gpu_utilization") \
            .eq("datacenter_id", datacenter_id) \
            .order("recorded_at", desc=True) \
            .limit(1000) \
            .execute()
        
        return response.data

@activity.defn
async def cluster_server_states(
    metrics: list[dict],
    n_clusters: int,
) -> ClusterResult:
    """
    Run K-Means clustering on server metrics.
    
    CPU-intensive but deterministic — no retries needed.
    """
    activity.logger.info(f"Clustering {len(metrics)} samples into {n_clusters} states")
    
    # Extract feature vectors
    features = np.array([
        [m["cpu_percent"], m["power_watts"], m["memory_percent"], m["gpu_utilization"] or 0]
        for m in metrics
    ])
    
    # Normalize
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    # K-Means
    kmeans = KMeans(n_clusters=n_clusters, init='k-means++', n_init=10, random_state=42)
    labels = kmeans.fit_predict(features_scaled)
    
    # Quality metric
    sil_score = silhouette_score(features_scaled, labels)
    
    # Get centroids in original scale
    centroids = scaler.inverse_transform(kmeans.cluster_centers_)
    
    # Build assignments
    assignments = {metrics[i]["server_id"]: int(labels[i]) for i in range(len(metrics))}
    
    return ClusterResult(
        centroids=centroids.tolist(),
        assignments=assignments,
        silhouette_score=float(sil_score),
    )

@activity.defn
async def label_clusters(centroids: list[list[float]]) -> list[str]:
    """
    Auto-generate state labels from centroid characteristics.
    
    5 states: deep_idle, light, moderate, heavy, burst
    """
    labels = []
    
    for centroid in centroids:
        cpu = centroid[0]
        power = centroid[1]
        
        # Activity level (5 states)
        if cpu < 3: activity_level = "deep_idle"
        elif cpu < 15: activity_level = "light"
        elif cpu < 50: activity_level = "moderate"
        elif cpu < 85: activity_level = "heavy"
        else: activity_level = "burst"
        
        # Power level
        if power < 40: power_level = "very_low_power"
        elif power < 80: power_level = "low_power"
        elif power < 150: power_level = "medium_power"
        elif power < 200: power_level = "high_power"
        else: power_level = "max_power"
        
        labels.append(f"{activity_level}_{power_level}")
    
    return labels
```

### Bootstrap / Cold-Start Protocol

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           COLD-START PROTOCOL                                    │
│                           [Temporal Workflow]                                    │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   WORKFLOW: ColdStartWorkflow                                                   │
│   - Triggered once per datacenter when ERAD is first deployed                   │
│   - Uses durable timers to wait for sufficient data                             │
│                                                                                  │
│   STAGE 1: COLLECTION MODE (24-48 hours)                                        │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ • Start metrics collection schedule                                       │  │
│   │ • Apply fallback states (industry defaults)                               │  │
│   │ • await workflow.sleep(timedelta(hours=24))  # Durable timer             │  │
│   │ • Check if sufficient data accumulated                                    │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                            │                                                     │
│                            ▼                                                     │
│   STAGE 2: INITIAL CLUSTERING                                                   │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ • Run K-Means on accumulated data                                        │  │
│   │ • Validate with silhouette score                                         │  │
│   │ • If quality < 0.3: extend collection, await workflow.sleep(hours=12)    │  │
│   │ • If quality >= 0.3: proceed to state assignment                         │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                            │                                                     │
│                            ▼                                                     │
│   STAGE 3: ACTIVATE NORMAL OPERATION                                            │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ • Replace fallback states with data-derived states                       │  │
│   │ • Start regular 30s discovery schedule                                   │  │
│   │ • Start server optimizer workflows                                       │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Phase 2: Adaptive Clustering

### Temporal Implementation

Phase 2 is implemented as a **Long-Running Entity Workflow** that uses **Continue-As-New** to run indefinitely without unbounded history growth.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        PHASE 2: ADAPTIVE CLUSTERING                              │
│                        [Temporal: Continue-As-New Pattern]                       │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   WORKFLOW: AdaptiveClusteringWorkflow                                          │
│   - One instance per datacenter                                                 │
│   - Runs forever using Continue-As-New                                          │
│   - Detects drift and triggers incremental/full retraining                     │
│                                                                                  │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   @workflow.defn                                                           │ │
│   │   class AdaptiveClusteringWorkflow:                                        │ │
│   │       def __init__(self):                                                  │ │
│   │           self._drift_scores: list[float] = []                            │ │
│   │           self._last_full_retrain: datetime | None = None                 │ │
│   │                                                                            │ │
│   │       @workflow.run                                                        │ │
│   │       async def run(self, state: AdaptiveClusteringState):                │ │
│   │           cycles = 0                                                       │ │
│   │           max_cycles = 500  # ~8 hours at 1 check/min                     │ │
│   │                                                                            │ │
│   │           while cycles < max_cycles:                                      │ │
│   │               # Check Temporal's suggestion                               │ │
│   │               if workflow.info().is_continue_as_new_suggested():          │ │
│   │                   break                                                    │ │
│   │                                                                            │ │
│   │               # Incremental update every 6 hours                          │ │
│   │               drift = await self._incremental_update(state)               │ │
│   │               self._drift_scores.append(drift)                            │ │
│   │                                                                            │ │
│   │               # Full retrain if severe drift                              │ │
│   │               if drift > SEVERE_DRIFT_THRESHOLD:                          │ │
│   │                   await self._full_retrain(state)                         │ │
│   │                                                                            │ │
│   │               cycles += 1                                                  │ │
│   │               await workflow.sleep(timedelta(minutes=1))                  │ │
│   │                                                                            │ │
│   │           # Continue-as-new with updated state                            │ │
│   │           await workflow.wait_condition(workflow.all_handlers_finished)   │ │
│   │           workflow.continue_as_new(state)                                 │ │
│   │                                                                            │ │
│   │       @workflow.signal                                                    │ │
│   │       async def force_retrain(self):                                      │ │
│   │           """Signal to trigger immediate full retrain."""                 │ │
│   │           self._force_retrain = True                                      │ │
│   │                                                                            │ │
│   │       @workflow.query                                                     │ │
│   │       def get_drift_history(self) -> list[float]:                         │ │
│   │           return self._drift_scores.copy()                                │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Complete Workflow Implementation

```python
from dataclasses import dataclass
from datetime import timedelta, datetime
from temporalio import workflow

# Thresholds
DRIFT_WARNING_THRESHOLD = 1.0
SEVERE_DRIFT_THRESHOLD = 2.0
INCREMENTAL_UPDATE_INTERVAL = timedelta(hours=6)
MAX_CYCLES_BEFORE_CONTINUE_AS_NEW = 500

@dataclass
class AdaptiveClusteringState:
    """State persisted across Continue-As-New."""
    datacenter_id: str
    baseline_centroids: list[list[float]]
    total_incremental_updates: int
    total_full_retrains: int
    last_full_retrain_time: str | None
    scaler_params: dict  # StandardScaler mean/std for consistency

@workflow.defn(name="erad_adaptive_clustering_v1")
class AdaptiveClusteringWorkflow:
    """
    Phase 2 of ERAD: Maintain adaptive clustering with drift detection.
    
    This is an ETERNAL workflow — it runs forever using Continue-As-New
    to avoid unbounded history growth.
    
    Key Temporal patterns:
    - Continue-As-New: Prevents history overflow (~50K event limit)
    - Signals: External trigger for force retrain
    - Queries: Inspect drift history without side effects
    - Durable timers: Sleep survives crashes
    """
    
    def __init__(self):
        self._drift_scores: list[float] = []
        self._force_retrain = False
        self._last_incremental_update = None
    
    @workflow.run
    async def run(self, state: AdaptiveClusteringState) -> str:
        cycles = 0
        
        workflow.logger.info(
            f"Starting adaptive clustering for {state.datacenter_id}, "
            f"total updates so far: {state.total_incremental_updates}"
        )
        
        while cycles < MAX_CYCLES_BEFORE_CONTINUE_AS_NEW:
            # Check if Temporal suggests continue-as-new (history getting large)
            if workflow.info().is_continue_as_new_suggested():
                workflow.logger.info("Continue-as-new suggested, breaking early")
                break
            
            # Check if incremental update is due
            now = workflow.now()
            if self._last_incremental_update is None or \
               (now - self._last_incremental_update) > INCREMENTAL_UPDATE_INTERVAL:
                
                # Perform incremental update
                drift_score = await workflow.execute_activity(
                    incremental_cluster_update,
                    args=[state.datacenter_id, state.baseline_centroids, state.scaler_params],
                    start_to_close_timeout=timedelta(minutes=5),
                    heartbeat_timeout=timedelta(seconds=30),
                )
                
                self._drift_scores.append(drift_score)
                self._last_incremental_update = now
                state.total_incremental_updates += 1
                
                workflow.logger.info(f"Incremental update complete, drift={drift_score:.3f}")
                
                # Check for severe drift or force retrain
                if drift_score > SEVERE_DRIFT_THRESHOLD or self._force_retrain:
                    workflow.logger.warning(
                        f"Triggering full retrain: drift={drift_score:.3f}, forced={self._force_retrain}"
                    )
                    
                    # Full retrain
                    new_centroids, new_scaler_params = await workflow.execute_activity(
                        full_cluster_retrain,
                        state.datacenter_id,
                        start_to_close_timeout=timedelta(minutes=10),
                        heartbeat_timeout=timedelta(seconds=60),
                    )
                    
                    state.baseline_centroids = new_centroids
                    state.scaler_params = new_scaler_params
                    state.total_full_retrains += 1
                    state.last_full_retrain_time = now.isoformat()
                    self._drift_scores = []  # Reset drift history
                    self._force_retrain = False
            
            cycles += 1
            
            # Wait before next check (durable timer)
            await workflow.sleep(timedelta(minutes=1))
        
        # CRITICAL: Wait for all signal/update handlers to finish
        await workflow.wait_condition(workflow.all_handlers_finished)
        
        # Continue-as-new with updated state
        workflow.continue_as_new(state)
    
    @workflow.signal
    async def force_retrain(self) -> None:
        """
        Signal to trigger immediate full retrain.
        
        Use case: Human operator notices issues, wants fresh clustering.
        """
        workflow.logger.info("Force retrain signal received")
        self._force_retrain = True
    
    @workflow.signal
    async def update_thresholds(self, warning: float, severe: float) -> None:
        """
        Signal to update drift thresholds without restarting.
        """
        global DRIFT_WARNING_THRESHOLD, SEVERE_DRIFT_THRESHOLD
        DRIFT_WARNING_THRESHOLD = warning
        SEVERE_DRIFT_THRESHOLD = severe
        workflow.logger.info(f"Thresholds updated: warning={warning}, severe={severe}")
    
    @workflow.query
    def get_drift_history(self) -> list[float]:
        """Query drift scores without affecting execution."""
        return self._drift_scores.copy()
    
    @workflow.query
    def get_status(self) -> dict:
        """Query current status."""
        return {
            "drift_scores": self._drift_scores[-10:],  # Last 10
            "pending_force_retrain": self._force_retrain,
            "last_incremental_update": (
                self._last_incremental_update.isoformat()
                if self._last_incremental_update else None
            ),
        }
```

### Drift Detection Activities

```python
@activity.defn
async def incremental_cluster_update(
    datacenter_id: str,
    baseline_centroids: list[list[float]],
    scaler_params: dict,
) -> float:
    """
    Perform incremental MiniBatchKMeans update.
    
    Returns drift score (distance centroids have moved).
    """
    activity.logger.info(f"Incremental update for {datacenter_id}")
    
    # Fetch recent samples (last 6 hours)
    async with get_supabase_client() as client:
        response = await client.table("server_metrics") \
            .select("cpu_percent, power_watts, memory_percent, gpu_utilization") \
            .eq("datacenter_id", datacenter_id) \
            .gte("recorded_at", datetime.now(UTC) - timedelta(hours=6)) \
            .execute()
    
    if len(response.data) < 100:
        activity.logger.warning("Insufficient samples for update")
        return 0.0
    
    # Reconstruct scaler
    scaler = StandardScaler()
    scaler.mean_ = np.array(scaler_params["mean"])
    scaler.scale_ = np.array(scaler_params["scale"])
    
    # Extract and scale features
    features = np.array([
        [m["cpu_percent"], m["power_watts"], m["memory_percent"], m["gpu_utilization"] or 0]
        for m in response.data
    ])
    features_scaled = scaler.transform(features)
    
    # MiniBatchKMeans partial_fit
    mbkmeans = MiniBatchKMeans(
        n_clusters=len(baseline_centroids),
        init=np.array(baseline_centroids),
        n_init=1,
        batch_size=256,
    )
    mbkmeans.partial_fit(features_scaled)
    
    # Calculate drift
    baseline = np.array(baseline_centroids)
    current = mbkmeans.cluster_centers_
    distances = np.linalg.norm(current - baseline, axis=1)
    avg_drift = float(np.mean(distances))
    
    # Heartbeat with progress
    activity.heartbeat(f"Drift calculated: {avg_drift:.3f}")
    
    return avg_drift

@activity.defn
async def full_cluster_retrain(datacenter_id: str) -> tuple[list, dict]:
    """
    Complete retrain on sliding window data.
    
    Long-running activity — uses heartbeating.
    """
    activity.logger.info(f"Full retrain for {datacenter_id}")
    
    # Fetch 7 days of data
    activity.heartbeat("Fetching historical data")
    async with get_supabase_client() as client:
        response = await client.table("server_metrics") \
            .select("cpu_percent, power_watts, memory_percent, gpu_utilization") \
            .eq("datacenter_id", datacenter_id) \
            .gte("recorded_at", datetime.now(UTC) - timedelta(days=7)) \
            .execute()
    
    activity.heartbeat(f"Processing {len(response.data)} samples")
    
    features = np.array([
        [m["cpu_percent"], m["power_watts"], m["memory_percent"], m["gpu_utilization"] or 0]
        for m in response.data
    ])
    
    # Fresh K-Means
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    kmeans = KMeans(n_clusters=5, init='k-means++', n_init=10, random_state=42)
    kmeans.fit(features_scaled)
    
    activity.heartbeat("Clustering complete")
    
    return (
        kmeans.cluster_centers_.tolist(),
        {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist()},
    )
```

---

## 5. Phase 3: Policy Generation

### Temporal Implementation

Phase 3 uses **Signals** for live policy updates and **Queries** for state inspection. Each server has a long-running **Server Optimizer Workflow** that receives policies.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        PHASE 3: POLICY GENERATION                                │
│                        [Temporal: Signals + Queries + Entity Pattern]            │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   POLICY FLOW                                                                   │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   1. PolicyGeneratorService creates/updates policy                        │ │
│   │                    │                                                       │ │
│   │                    ▼                                                       │ │
│   │   2. Signal sent to affected server workflows                             │ │
│   │      await handle.signal(ServerOptimizerWorkflow.update_policy, policy)   │ │
│   │                    │                                                       │ │
│   │                    ▼                                                       │ │
│   │   3. Server workflow receives signal, applies policy next cycle          │ │
│   │                    │                                                       │ │
│   │                    ▼                                                       │ │
│   │   4. Query to verify policy applied                                       │ │
│   │      status = await handle.query(ServerOptimizerWorkflow.get_status)      │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
│   SERVER OPTIMIZER WORKFLOW (Entity Pattern)                                    │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   • One workflow per server (workflow_id = "server-optimizer-{server_id}")│ │
│   │   • Runs forever using Continue-As-New                                    │ │
│   │   • Receives policy updates via Signals                                   │ │
│   │   • Reports current state via Queries                                     │ │
│   │   • Executes optimizations via Saga pattern (Phase 4)                     │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Server Optimizer Entity Workflow

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow
from temporalio.exceptions import ChildWorkflowError

@dataclass
class ServerOptimizerState:
    """State persisted across Continue-As-New."""
    server_id: str
    current_policy_version: str | None
    optimization_goal: str
    total_optimizations: int
    total_power_saved_kwh: float
    last_optimization_time: str | None

@dataclass
class PolicyUpdate:
    """Policy sent via Signal."""
    policy_version: str
    goal: str  # 'power_efficiency', 'performance', 'carbon', 'cost'
    allowed_actions: dict
    effectiveness_scores: dict
    avoid_list: list[str]
    parameters: dict

@workflow.defn(name="erad_server_optimizer_v1")
class ERADServerOptimizerWorkflow:
    """
    Long-running entity workflow for a single server.
    
    Key Temporal patterns:
    - Entity Pattern: One workflow per server, started idempotently
    - Signals: Receive policy updates without restart
    - Queries: Inspect state without side effects
    - Child Workflows: Delegate optimization execution (Saga)
    - Continue-As-New: Run indefinitely
    """
    
    def __init__(self):
        self._policy: PolicyUpdate | None = None
        self._pending_policies: list[PolicyUpdate] = []
        self._last_state: str | None = None
        self._circuit_open = False
        self._failure_count = 0
    
    @workflow.run
    async def run(self, state: ServerOptimizerState) -> str:
        cycles = 0
        max_cycles = 500  # Continue-as-new after ~8 hours
        
        workflow.logger.info(f"Starting optimizer for server {state.server_id}")
        
        while cycles < max_cycles:
            if workflow.info().is_continue_as_new_suggested():
                break
            
            # Process pending policy updates
            if self._pending_policies:
                self._policy = self._pending_policies.pop(0)
                workflow.logger.info(f"Applied policy: {self._policy.policy_version}")
            
            # Get current server state
            try:
                server_state = await workflow.execute_activity(
                    get_server_state,
                    state.server_id,
                    start_to_close_timeout=timedelta(seconds=30),
                )
                self._last_state = server_state.state_label
                self._circuit_open = False
                self._failure_count = 0
            except Exception as e:
                self._failure_count += 1
                if self._failure_count >= 5:
                    self._circuit_open = True
                    workflow.logger.error(f"Circuit breaker opened: {e}")
                await workflow.sleep(timedelta(seconds=60))
                cycles += 1
                continue
            
            # Check if optimization should be attempted
            if self._policy and self._should_optimize(server_state):
                try:
                    # Execute optimization via child workflow (Saga pattern)
                    result = await workflow.execute_child_workflow(
                        OptimizationSagaWorkflow.run,
                        OptimizationSagaInput(
                            server_id=state.server_id,
                            policy=self._policy,
                            current_state=server_state,
                        ),
                        id=f"optimize-{state.server_id}-{workflow.uuid4()[:8]}",
                        execution_timeout=timedelta(minutes=10),
                    )
                    
                    if result.status == "success":
                        state.total_optimizations += 1
                        state.total_power_saved_kwh += result.power_saved_kwh
                        state.last_optimization_time = workflow.now().isoformat()
                        workflow.logger.info(
                            f"Optimization succeeded: {result.power_saved_kwh:.2f} kWh saved"
                        )
                    else:
                        workflow.logger.warning(f"Optimization rolled back: {result.failure_reason}")
                        
                except ChildWorkflowError as e:
                    workflow.logger.error(f"Optimization failed: {e}")
            
            cycles += 1
            await workflow.sleep(timedelta(seconds=60))
        
        # Update state before continue-as-new
        if self._policy:
            state.current_policy_version = self._policy.policy_version
            state.optimization_goal = self._policy.goal
        
        await workflow.wait_condition(workflow.all_handlers_finished)
        workflow.continue_as_new(state)
    
    def _should_optimize(self, server_state) -> bool:
        """Determine if optimization should be attempted."""
        if not self._policy:
            return False
        if self._circuit_open:
            return False
        
        # Check against policy effectiveness scores
        goal = self._policy.goal
        if goal == "power_efficiency":
            return server_state.state_label in ["heavy", "burst", "moderate"]
        elif goal == "performance":
            return server_state.state_label in ["deep_idle", "light"]
        
        return False
    
    @workflow.signal
    async def update_policy(self, policy: PolicyUpdate) -> None:
        """
        Receive a new policy from the control plane.
        
        Signals are delivered in order and can be sent to running workflows
        without interrupting their execution.
        """
        workflow.logger.info(f"Received policy update: {policy.policy_version}")
        self._pending_policies.append(policy)
    
    @workflow.signal
    def request_immediate_optimization(self) -> None:
        """Manually trigger optimization check."""
        workflow.logger.info("Immediate optimization requested")
        # Set flag that causes optimization on next cycle
    
    @workflow.query
    def get_status(self) -> dict:
        """
        Query current optimizer status.
        
        Queries are read-only and must be synchronous (def, not async def).
        """
        return {
            "last_state": self._last_state,
            "policy_version": self._policy.policy_version if self._policy else None,
            "goal": self._policy.goal if self._policy else None,
            "circuit_open": self._circuit_open,
            "failure_count": self._failure_count,
            "pending_policies": len(self._pending_policies),
        }
    
    @workflow.query
    def get_policy_details(self) -> dict | None:
        """Query full policy details."""
        if not self._policy:
            return None
        return {
            "version": self._policy.policy_version,
            "goal": self._policy.goal,
            "allowed_actions": self._policy.allowed_actions,
            "avoid_list": self._policy.avoid_list,
        }
```

### Policy Broadcast Pattern

```python
async def broadcast_policy_update(
    client: Client,
    policy: PolicyUpdate,
    server_ids: list[str],
) -> dict:
    """
    Broadcast a policy update to all server optimizer workflows.
    
    At scale (10K+ servers), use batching and parallel execution.
    """
    results = {"succeeded": 0, "failed": 0, "errors": []}
    
    # Batch for efficiency
    batch_size = 100
    for i in range(0, len(server_ids), batch_size):
        batch = server_ids[i:i + batch_size]
        
        # Send signals in parallel
        tasks = []
        for server_id in batch:
            workflow_id = f"server-optimizer-{server_id}"
            handle = client.get_workflow_handle(workflow_id)
            tasks.append(handle.signal(
                ERADServerOptimizerWorkflow.update_policy,
                policy,
            ))
        
        # Wait for batch
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for server_id, result in zip(batch, batch_results):
            if isinstance(result, Exception):
                results["failed"] += 1
                results["errors"].append({"server_id": server_id, "error": str(result)})
            else:
                results["succeeded"] += 1
    
    return results
```

---

## 6. Phase 4: Experimentation System

### Temporal Implementation

Phase 4 uses the **Saga Pattern** for safe rollback of optimizations and **Child Workflows** for scatter-gather experiment coordination.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                       PHASE 4: EXPERIMENTATION SYSTEM                            │
│                       [Temporal: Saga + Child Workflows + Signals]               │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   SAGA PATTERN: Safe Optimization with Rollback                                 │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   Step 1: Reserve optimization slot     → Compensate: Release slot        │ │
│   │   Step 2: Get current state (baseline)  → Compensate: None (read-only)    │ │
│   │   Step 3: Apply power limit             → Compensate: Restore limit       │ │
│   │   Step 4: Change CPU governor           → Compensate: Restore governor    │ │
│   │   Step 5: Verify optimization           → Compensate: None (read-only)    │ │
│   │                                                                            │ │
│   │   If ANY step fails → Execute compensations in REVERSE order              │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
│   EXPERIMENT RUNNER: Long-running A/B Test                                      │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   • Split servers into control/treatment groups                           │ │
│   │   • Signal policy updates to each group                                   │ │
│   │   • Collect metrics at intervals (durable timers)                         │ │
│   │   • Can be stopped early via Signal                                       │ │
│   │   • Analyze results and record learnings                                  │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Optimization Saga Workflow

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow, activity
from temporalio.exceptions import ActivityError

@dataclass
class SagaStep:
    """Represents a step in the saga with its compensation."""
    name: str
    completed: bool = False
    compensation_activity: str | None = None
    compensation_args: list | None = None

@dataclass
class OptimizationSagaInput:
    server_id: str
    policy: PolicyUpdate
    current_state: ServerState

@dataclass
class OptimizationSagaResult:
    status: str  # 'success', 'rolled_back', 'failed'
    server_id: str
    actions_applied: list[str]
    power_saved_kwh: float
    failure_reason: str | None

@workflow.defn(name="erad_optimization_saga_v1")
class OptimizationSagaWorkflow:
    """
    Saga workflow for server optimization with safe rollback.
    
    Key Temporal pattern:
    - If ANY step fails, compensating actions are executed in REVERSE order
    - Compensations are idempotent (can be retried safely)
    - System reaches consistent state even on failure
    """
    
    def __init__(self):
        self._steps: list[SagaStep] = []
        self._failed = False
        self._failure_reason: str | None = None
    
    @workflow.run
    async def run(self, input: OptimizationSagaInput) -> OptimizationSagaResult:
        server_id = input.server_id
        actions_applied = []
        power_saved = 0.0
        
        try:
            # Step 1: Reserve optimization slot
            await self._execute_step(
                "reserve_slot",
                reserve_optimization_slot,
                server_id,
                compensation_activity=release_optimization_slot,
                compensation_args=[server_id],
            )
            
            # Step 2: Get baseline state
            baseline = await workflow.execute_activity(
                get_server_state,
                server_id,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            # Step 3: Apply power limit (if in policy)
            if "power_limit" in input.policy.allowed_actions:
                target_watts = input.policy.allowed_actions["power_limit"]["max_watts"]
                
                await self._execute_step(
                    "apply_power_limit",
                    apply_power_limit,
                    args=[server_id, target_watts],
                    compensation_activity=restore_power_limit,
                    compensation_args=[server_id, baseline.power_limit_watts],
                )
                actions_applied.append(f"power_limit={target_watts}W")
            
            # Step 4: Change CPU governor (if in policy)
            if "cpu_governor" in input.policy.allowed_actions:
                target_governor = input.policy.allowed_actions["cpu_governor"]["default"]
                
                # Check avoid list
                if target_governor not in input.policy.avoid_list:
                    await self._execute_step(
                        "change_governor",
                        change_cpu_governor,
                        args=[server_id, target_governor],
                        compensation_activity=change_cpu_governor,
                        compensation_args=[server_id, baseline.cpu_governor],
                    )
                    actions_applied.append(f"governor={target_governor}")
            
            # Step 5: Verify optimization (read-only, no compensation)
            verification = await workflow.execute_activity(
                verify_optimization,
                server_id,
                start_to_close_timeout=timedelta(seconds=60),
            )
            
            if not verification.success:
                raise Exception(f"Verification failed: {verification.reason}")
            
            power_saved = verification.power_saved_kwh
            
            # Step 6: Release slot (success path)
            await workflow.execute_activity(
                release_optimization_slot,
                server_id,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            return OptimizationSagaResult(
                status="success",
                server_id=server_id,
                actions_applied=actions_applied,
                power_saved_kwh=power_saved,
                failure_reason=None,
            )
            
        except Exception as e:
            self._failed = True
            self._failure_reason = str(e)
            
            workflow.logger.error(f"Saga failed: {e}, starting compensation")
            
            # COMPENSATE in reverse order
            await self._compensate()
            
            return OptimizationSagaResult(
                status="rolled_back",
                server_id=server_id,
                actions_applied=actions_applied,
                power_saved_kwh=0.0,
                failure_reason=self._failure_reason,
            )
    
    async def _execute_step(
        self,
        name: str,
        activity_fn,
        *args,
        compensation_activity=None,
        compensation_args=None,
    ):
        """Execute a saga step and record for potential compensation."""
        step = SagaStep(
            name=name,
            compensation_activity=compensation_activity.__name__ if compensation_activity else None,
            compensation_args=compensation_args,
        )
        self._steps.append(step)
        
        # Execute the step
        if args:
            result = await workflow.execute_activity(
                activity_fn,
                *args,
                start_to_close_timeout=timedelta(seconds=60),
            )
        else:
            result = await workflow.execute_activity(
                activity_fn,
                start_to_close_timeout=timedelta(seconds=60),
            )
        
        step.completed = True
        return result
    
    async def _compensate(self):
        """Compensate all completed steps in reverse order."""
        workflow.logger.info("Starting compensation...")
        
        # Reverse order
        for step in reversed(self._steps):
            if step.completed and step.compensation_activity:
                try:
                    workflow.logger.info(f"Compensating step: {step.name}")
                    
                    # Get activity function by name
                    comp_fn = globals()[step.compensation_activity]
                    
                    await workflow.execute_activity(
                        comp_fn,
                        *step.compensation_args if step.compensation_args else [],
                        start_to_close_timeout=timedelta(seconds=60),
                        retry_policy=workflow.RetryPolicy(maximum_attempts=5),
                    )
                except Exception as e:
                    # Log but continue — must attempt all compensations
                    workflow.logger.error(f"Compensation failed for {step.name}: {e}")
    
    @workflow.query
    def get_saga_status(self) -> dict:
        return {
            "steps": [{"name": s.name, "completed": s.completed} for s in self._steps],
            "failed": self._failed,
            "failure_reason": self._failure_reason,
        }
```

### Experiment Runner Workflow

```python
@dataclass
class ExperimentConfig:
    experiment_id: str
    control_policy: PolicyUpdate
    treatment_policy: PolicyUpdate
    server_ids: list[str]
    duration_hours: int
    success_metric: str  # "power_saved", "latency", etc.
    measurement_interval_minutes: int = 15

@workflow.defn(name="erad_experiment_runner_v1")
class ERADExperimentRunnerWorkflow:
    """
    Manages A/B experiments with Thompson Sampling support.
    
    Key Temporal patterns:
    - Long-running workflow with durable timers
    - External workflow signals to apply policies
    - Can be stopped early via signal
    - Gathers results from distributed measurements
    """
    
    def __init__(self):
        self._should_stop = False
        self._results: dict[str, list[float]] = {"control": [], "treatment": []}
    
    @workflow.run
    async def run(self, config: ExperimentConfig) -> dict:
        workflow.logger.info(f"Starting experiment: {config.experiment_id}")
        
        # Split servers
        midpoint = len(config.server_ids) // 2
        control_servers = config.server_ids[:midpoint]
        treatment_servers = config.server_ids[midpoint:]
        
        # Apply policies via signals to server optimizer workflows
        await self._apply_policies_to_group(control_servers, config.control_policy)
        await self._apply_policies_to_group(treatment_servers, config.treatment_policy)
        
        # Run experiment
        end_time = workflow.now() + timedelta(hours=config.duration_hours)
        
        while workflow.now() < end_time and not self._should_stop:
            # Collect metrics
            control_metric = await workflow.execute_activity(
                measure_group_metric,
                args=[control_servers, config.success_metric],
                start_to_close_timeout=timedelta(seconds=60),
            )
            self._results["control"].append(control_metric)
            
            treatment_metric = await workflow.execute_activity(
                measure_group_metric,
                args=[treatment_servers, config.success_metric],
                start_to_close_timeout=timedelta(seconds=60),
            )
            self._results["treatment"].append(treatment_metric)
            
            # Check guardrails
            guardrail_ok = await workflow.execute_activity(
                check_experiment_guardrails,
                args=[treatment_servers],
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            if not guardrail_ok:
                workflow.logger.warning("Guardrail violated, stopping experiment")
                self._should_stop = True
                break
            
            # Durable timer — survives crashes
            await workflow.sleep(timedelta(minutes=config.measurement_interval_minutes))
        
        # Analyze results
        analysis = await workflow.execute_activity(
            analyze_experiment,
            self._results,
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        # Record results
        await workflow.execute_activity(
            record_experiment_results,
            args=[config.experiment_id, analysis],
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        return {
            "experiment_id": config.experiment_id,
            "winner": analysis.winner,
            "confidence": analysis.confidence,
            "control_mean": analysis.control_mean,
            "treatment_mean": analysis.treatment_mean,
            "measurements": len(self._results["control"]),
            "stopped_early": self._should_stop,
        }
    
    async def _apply_policies_to_group(
        self,
        server_ids: list[str],
        policy: PolicyUpdate,
    ):
        """Signal policy updates to a group of servers."""
        for server_id in server_ids:
            handle = workflow.get_external_workflow_handle(
                f"server-optimizer-{server_id}"
            )
            await handle.signal(
                ERADServerOptimizerWorkflow.update_policy,
                policy,
            )
    
    @workflow.signal
    def stop_experiment(self) -> None:
        """Early stop the experiment."""
        workflow.logger.info("Stop signal received")
        self._should_stop = True
    
    @workflow.query
    def get_interim_results(self) -> dict:
        """Get current experiment metrics."""
        control_mean = (
            sum(self._results["control"]) / len(self._results["control"])
            if self._results["control"] else 0
        )
        treatment_mean = (
            sum(self._results["treatment"]) / len(self._results["treatment"])
            if self._results["treatment"] else 0
        )
        return {
            "measurements": len(self._results["control"]),
            "control_mean": control_mean,
            "treatment_mean": treatment_mean,
            "difference": treatment_mean - control_mean,
        }
```

---

## 7. Phase 5: Continuous Learning Pipeline

### Temporal Implementation

Phase 5 is implemented as a **Scheduled Batch Workflow** that runs analysis periodically and updates effectiveness scores.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    PHASE 5: CONTINUOUS LEARNING PIPELINE                         │
│                    [Temporal: Scheduled Workflow + Batch Processing]             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   SCHEDULE: erad-learning-pipeline                                              │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │  Frequency: Hourly (pattern discovery), Daily (model retraining)          │ │
│   │  Task Queue: erad-learning                                                 │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
│   WORKFLOW STEPS                                                                │
│   ┌───────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                            │ │
│   │   1. FETCH NEW RESULTS                                                    │ │
│   │      └── Activity: fetch_new_experiment_results                           │ │
│   │                                                                            │ │
│   │   2. UPDATE EFFECTIVENESS SCORES                                          │ │
│   │      └── Activity: update_effectiveness_scores (Bayesian update)          │ │
│   │                                                                            │ │
│   │   3. DISCOVER PATTERNS                                                    │ │
│   │      └── Activity: discover_patterns (Association rules, time series)     │ │
│   │      └── heartbeat_timeout for long-running analysis                      │ │
│   │                                                                            │ │
│   │   4. ANALYZE FAILURES                                                     │ │
│   │      └── Activity: analyze_failures (Root cause, avoidance rules)         │ │
│   │                                                                            │ │
│   │   5. SYNTHESIZE KNOWLEDGE                                                 │ │
│   │      └── Activity: synthesize_knowledge (Strategy playbook)               │ │
│   │                                                                            │ │
│   │   6. UPDATE POLICIES                                                      │ │
│   │      └── Activity: update_policies (Increment versions)                   │ │
│   │      └── Signal: Broadcast to affected server workflows                   │ │
│   │                                                                            │ │
│   └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Learning Pipeline Workflow

```python
@workflow.defn(name="erad_learning_pipeline_v1")
class ERADLearningPipelineWorkflow:
    """
    Continuous learning workflow that processes experiment results
    and updates policies.
    
    Key Temporal patterns:
    - Scheduled execution (hourly/daily)
    - Activity heartbeating for long-running analysis
    - Child workflow for policy broadcast
    """
    
    @workflow.run
    async def run(self) -> dict:
        workflow.logger.info("Starting learning pipeline")
        
        stats = {
            "experiments_processed": 0,
            "patterns_discovered": 0,
            "policies_updated": 0,
        }
        
        # Step 1: Fetch new experiment results
        new_results = await workflow.execute_activity(
            fetch_new_experiment_results,
            start_to_close_timeout=timedelta(minutes=5),
        )
        
        if not new_results:
            workflow.logger.info("No new results to process")
            return stats
        
        stats["experiments_processed"] = len(new_results)
        
        # Step 2: Update effectiveness scores (Bayesian)
        await workflow.execute_activity(
            update_effectiveness_scores,
            new_results,
            start_to_close_timeout=timedelta(minutes=10),
        )
        
        # Step 3: Discover patterns (can be long-running)
        patterns = await workflow.execute_activity(
            discover_patterns,
            start_to_close_timeout=timedelta(minutes=30),
            heartbeat_timeout=timedelta(seconds=60),
        )
        stats["patterns_discovered"] = len(patterns)
        
        # Step 4: Analyze failures
        failure_rules = await workflow.execute_activity(
            analyze_failures,
            start_to_close_timeout=timedelta(minutes=15),
        )
        
        # Step 5: Synthesize knowledge
        knowledge = await workflow.execute_activity(
            synthesize_knowledge,
            args=[patterns, failure_rules],
            start_to_close_timeout=timedelta(minutes=10),
        )
        
        # Step 6: Update policies
        updated_policies = await workflow.execute_activity(
            update_policies,
            knowledge,
            start_to_close_timeout=timedelta(minutes=15),
        )
        stats["policies_updated"] = len(updated_policies)
        
        # Step 7: Broadcast updated policies to server workflows
        if updated_policies:
            await workflow.execute_child_workflow(
                PolicyBroadcastWorkflow.run,
                PolicyBroadcastInput(policies=updated_policies),
                task_queue="erad-policy",
            )
        
        workflow.logger.info(f"Learning pipeline complete: {stats}")
        return stats
```

### Learning Activities

```python
@activity.defn
async def update_effectiveness_scores(results: list[dict]) -> None:
    """
    Update effectiveness scores using Bayesian inference.
    
    For each (optimization × state × server_type × goal):
    - win_count += 1 if treatment won
    - loss_count += 1 if baseline won
    - Recompute effectiveness = wins / (wins + losses) with confidence
    """
    activity.logger.info(f"Updating scores from {len(results)} experiments")
    
    async with get_supabase_client() as client:
        for result in results:
            activity.heartbeat(f"Processing {result['experiment_id']}")
            
            # Determine winner
            winner = result.get("winner", "control")
            
            # Update the relevant effectiveness record
            opt_type = result.get("optimization_type")
            state = result.get("state")
            server_type = result.get("server_type")
            goal = result.get("goal")
            
            # Upsert with increment
            if winner == "treatment":
                await client.rpc("increment_effectiveness_wins", {
                    "p_optimization_type": opt_type,
                    "p_state": state,
                    "p_server_type": server_type,
                    "p_goal": goal,
                    "p_effect_size": result.get("effect_size", 0),
                })
            else:
                await client.rpc("increment_effectiveness_losses", {
                    "p_optimization_type": opt_type,
                    "p_state": state,
                    "p_server_type": server_type,
                    "p_goal": goal,
                })

@activity.defn
async def discover_patterns() -> list[dict]:
    """
    Discover patterns in successful optimizations.
    
    Long-running activity — uses heartbeating.
    """
    activity.logger.info("Starting pattern discovery")
    patterns = []
    
    # Fetch successful optimizations
    activity.heartbeat("Fetching data")
    async with get_supabase_client() as client:
        response = await client.table("optimization_instances") \
            .select("*") \
            .eq("success", True) \
            .gte("created_at", datetime.now(UTC) - timedelta(days=30)) \
            .execute()
    
    data = response.data
    activity.heartbeat(f"Analyzing {len(data)} records")
    
    # Association rule mining
    activity.heartbeat("Mining association rules")
    rules = mine_association_rules(data)
    patterns.extend(rules)
    
    # Time series patterns
    activity.heartbeat("Analyzing time series")
    temporal_patterns = analyze_temporal_patterns(data)
    patterns.extend(temporal_patterns)
    
    # Correlation detection
    activity.heartbeat("Detecting correlations")
    correlations = detect_correlations(data)
    patterns.extend(correlations)
    
    activity.logger.info(f"Discovered {len(patterns)} patterns")
    return patterns
```

---

## 7.1 ZON Master Experiments Database (Recursive Learning)

### The Network Effect: Cross-Customer Learning

Every experiment run by ANY ZON Radiance customer feeds into a central knowledge base. The more customers we have, the smarter ALL deployments become.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                    ZON MASTER EXPERIMENTS DATABASE                               │
│                    [Recursive Learning Across All Customers]                     │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   CUSTOMER A                 CUSTOMER B                 CUSTOMER C              │
│   ┌─────────────┐            ┌─────────────┐            ┌─────────────┐         │
│   │ 50 servers  │            │ 500 servers │            │ 10K servers │         │
│   │ GPU workload│            │ CPU compute │            │ Mixed fleet │         │
│   │ Exp: 10/mo  │            │ Exp: 100/mo │            │ Exp: 1000/mo│         │
│   └──────┬──────┘            └──────┬──────┘            └──────┬──────┘         │
│          │                          │                          │                │
│          └──────────────────────────┼──────────────────────────┘                │
│                                     │                                           │
│                                     ▼                                           │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    ZON MASTER EXPERIMENTS DB                             │   │
│   │                                                                          │   │
│   │  • ALL experiment results (anonymized)                                   │   │
│   │  • ALL optimization outcomes                                             │   │
│   │  • ALL failure patterns & avoidance rules                                │   │
│   │  • ALL hardware-specific learnings                                       │   │
│   │  • ALL workload pattern discoveries                                      │   │
│   │                                                                          │   │
│   │  Total: 1,110 experiments/month → 13,320/year → MASSIVE training data   │   │
│   │                                                                          │   │
│   └──────────────────────────────────┬──────────────────────────────────────┘   │
│                                      │                                          │
│                                      ▼                                          │
│   ┌─────────────────────────────────────────────────────────────────────────┐   │
│   │                    RECURSIVE LEARNING ENGINE                             │   │
│   │                                                                          │   │
│   │  1. Pattern Discovery: Find what works across ALL customers             │   │
│   │  2. Hardware Profiles: Build universal optimization profiles            │   │
│   │  3. Workload Signatures: Classify workloads, predict optimal policies   │   │
│   │  4. Failure Prediction: Prevent failures before they happen             │   │
│   │  5. Policy Synthesis: Generate better starting policies                 │   │
│   │                                                                          │   │
│   └──────────────────────────────────┬──────────────────────────────────────┘   │
│                                      │                                          │
│                                      ▼                                          │
│                           BACK TO ALL CUSTOMERS                                 │
│                    (Improved policies, smarter defaults)                        │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Experiment Logger Workflow

Every experiment automatically logs to ZON Master DB via a child workflow:

```python
@dataclass
class ExperimentRecord:
    """Every experiment gets logged to ZON Master DB."""
    
    # Identity (anonymized)
    experiment_id: str
    customer_id: str  # Hashed, not actual customer name
    deployment_id: str
    
    # Context
    server_count: int
    hardware_profile: str  # 'gpu_heavy', 'cpu_compute', 'mixed', etc.
    workload_signature: str  # Classified workload type
    datacenter_region: str  # Coarse region, not exact location
    
    # Experiment Design
    experiment_type: str  # 'ab_test', 'bandit', 'factorial'
    optimization_type: str  # 'power_limit', 'governor', 'c_state', etc.
    state_context: str  # 'deep_idle', 'heavy', etc.
    goal: str  # 'power_efficiency', 'performance', etc.
    control_policy: dict
    treatment_policy: dict
    
    # Results
    winner: str  # 'control', 'treatment', 'inconclusive'
    effect_size: float  # Cohen's d or similar
    confidence: float
    power_saved_kwh: float
    latency_impact_ms: float
    success: bool
    failure_reason: str | None


@workflow.defn(name="zon_experiment_logger_v1")
class ZONExperimentLoggerWorkflow:
    """
    Logs every experiment to ZON Master DB.
    Runs as a child workflow of every experiment runner.
    """
    
    @workflow.run
    async def run(self, record: ExperimentRecord) -> dict:
        # Step 1: Anonymize and enrich record
        enriched = await workflow.execute_activity(
            anonymize_and_enrich,
            record,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # Step 2: Log to ZON Master DB (central Supabase)
        await workflow.execute_activity(
            log_to_zon_master_db,
            enriched,
            start_to_close_timeout=timedelta(seconds=60),
            retry_policy=RetryPolicy(maximum_attempts=5),  # Critical data
        )
        
        # Step 3: Extract patterns
        patterns = await workflow.execute_activity(
            extract_patterns_from_experiment,
            enriched,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        return {"logged": True, "patterns_extracted": len(patterns)}
```

### Recursive Learning Pipeline (ZON Central)

```python
@workflow.defn(name="zon_recursive_learning_v1")
class ZONRecursiveLearningWorkflow:
    """
    Scheduled workflow that synthesizes learnings from all customers.
    Runs weekly on ZON central infrastructure.
    """
    
    @workflow.run
    async def run(self) -> dict:
        # Step 1: Fetch new experiments from all customers
        new_experiments = await workflow.execute_activity(
            fetch_all_customer_experiments,
            start_to_close_timeout=timedelta(minutes=10),
        )
        
        # Step 2: Cluster by hardware profile
        hardware_clusters = await workflow.execute_activity(
            cluster_by_hardware_profile,
            new_experiments,
            start_to_close_timeout=timedelta(minutes=30),
        )
        
        # Step 3: Discover cross-customer patterns
        patterns = await workflow.execute_activity(
            discover_cross_customer_patterns,
            hardware_clusters,
            start_to_close_timeout=timedelta(minutes=30),
        )
        
        # Step 4: Generate universal policy recommendations
        universal_policies = await workflow.execute_activity(
            generate_universal_policies,
            patterns,
            start_to_close_timeout=timedelta(minutes=15),
        )
        
        # Step 5: Generate failure prevention rules
        failure_rules = await workflow.execute_activity(
            generate_failure_prevention_rules,
            new_experiments,
            start_to_close_timeout=timedelta(minutes=15),
        )
        
        # Step 6: Publish to customer deployments
        # (Customers pull on their schedule)
        await workflow.execute_activity(
            publish_aggregated_learnings,
            args=[universal_policies, failure_rules],
            start_to_close_timeout=timedelta(minutes=5),
        )
        
        return {
            "experiments_processed": len(new_experiments),
            "patterns_discovered": len(patterns),
            "policies_generated": len(universal_policies),
            "failure_rules_created": len(failure_rules),
        }
```

### Privacy-Preserving Data Flow

| Data Type | Customer DB | ZON Master DB |
|-----------|-------------|---------------|
| Server IDs | ✅ Real IDs | ❌ Hashed/anonymized |
| Customer name | ✅ Full details | ❌ Hashed ID only |
| Metrics | ✅ Raw values | ✅ Aggregated only |
| Policies | ✅ Full config | ✅ Structure only |
| Hardware specs | ✅ Full details | ✅ Profile category |
| Workload data | ✅ Full details | ✅ Signature only |

**Customer can opt-out of contributing to ZON Master DB while still receiving universal learnings.**

### Value Proposition

```
NEW CUSTOMER ONBOARDING:
├── Day 1: Deploy with universal policies (learned from 10K+ experiments)
├── Day 1: Automatic failure prevention (learned from others' mistakes)
├── Day 7: Local learning starts refining universal recommendations
└── Day 30: Customer's experiments contribute back to ecosystem

RESULT: New customers start at 80% optimal instead of 0%
```

---

## 8. Technology Stack Alignment

### Required Technologies

| Component | Technology | Existing in ZON? | Temporal Integration |
|-----------|------------|-----------------|----------------------|
| **Workflow Orchestration** | Temporal | Yes | Core of ERAD |
| **Clustering** | scikit-learn (KMeans, MiniBatchKMeans) | No | Activities |
| **Data Storage** | Supabase/PostgreSQL | Yes | Activity I/O |
| **Statistics** | scipy.stats, statsmodels | Partial | Activity analysis |
| **ML Pipeline** | Custom Python | No | Scheduled workflows |

### Worker Fleet Configuration

```python
# Production worker setup
async def create_erad_workers(client: Client) -> list[Worker]:
    """
    Create the ERAD worker fleet.
    
    Different task queues for different workload profiles.
    """
    from temporalio.worker import Worker
    from temporalio.worker.tuning import (
        WorkerTuner,
        ResourceBasedTunerConfig,
        ResourceBasedSlotSupplier,
        FixedSizeSlotSupplier,
        PollerBehaviorAutoscaling,
    )
    
    workers = []
    
    # Discovery workers (CPU-heavy)
    discovery_worker = Worker(
        client,
        task_queue="erad-discovery",
        workflows=[
            ERADStateDiscoveryWorkflow,
            AdaptiveClusteringWorkflow,
        ],
        activities=[
            fetch_server_metrics,
            cluster_server_states,
            label_clusters,
            detect_cluster_drift,
            persist_state_assignments,
            incremental_cluster_update,
            full_cluster_retrain,
        ],
        tuner=WorkerTuner.create_composite(
            workflow_supplier=FixedSizeSlotSupplier(100),
            activity_supplier=ResourceBasedSlotSupplier(
                ResourceBasedSlotConfig(minimum_slots=10, maximum_slots=200),
                ResourceBasedTunerConfig(target_cpu_usage=0.85),
            ),
        ),
        workflow_task_poller_behavior=PollerBehaviorAutoscaling(),
    )
    workers.append(discovery_worker)
    
    # Optimizer workers (I/O-heavy, many connections)
    optimizer_worker = Worker(
        client,
        task_queue="erad-optimizer",
        workflows=[
            ERADServerOptimizerWorkflow,
            OptimizationSagaWorkflow,
        ],
        activities=[
            get_server_state,
            apply_power_limit,
            change_cpu_governor,
            verify_optimization,
            reserve_optimization_slot,
            release_optimization_slot,
            restore_power_limit,
        ],
        tuner=WorkerTuner.create_composite(
            workflow_supplier=FixedSizeSlotSupplier(500),  # Many server workflows
            activity_supplier=FixedSizeSlotSupplier(1000),  # Many concurrent I/O
        ),
    )
    workers.append(optimizer_worker)
    
    # Learning workers (GPU/memory-heavy)
    learning_worker = Worker(
        client,
        task_queue="erad-learning",
        workflows=[
            ERADLearningPipelineWorkflow,
            PolicyBroadcastWorkflow,
        ],
        activities=[
            fetch_new_experiment_results,
            update_effectiveness_scores,
            discover_patterns,
            analyze_failures,
            synthesize_knowledge,
            update_policies,
        ],
        max_cached_workflows=500,
    )
    workers.append(learning_worker)
    
    return workers
```

---

## 9. Database Schema Design

### New Tables for ERAD Process

```sql
-- Phase 1 & 2: State Definitions
CREATE TABLE erad_state_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version INTEGER NOT NULL DEFAULT 1,
    state_name TEXT NOT NULL,  -- 'deep_idle', 'light', 'moderate', 'heavy', 'burst'
    cluster_index INTEGER NOT NULL,
    centroid JSONB NOT NULL,  -- {"cpu_percent": 5.0, "power_watts": 45.0, ...}
    threshold_rules JSONB,  -- Optional explicit thresholds
    sample_count INTEGER DEFAULT 0,
    silhouette_score DECIMAL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT now(),
    expires_at TIMESTAMPTZ,
    UNIQUE(state_name, version)
);

-- Phase 2: Drift History
CREATE TABLE erad_drift_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    datacenter_id TEXT NOT NULL,
    recorded_at TIMESTAMPTZ DEFAULT now(),
    drift_score DECIMAL NOT NULL,
    centroid_movements JSONB,  -- Per-cluster drift
    samples_processed INTEGER,
    action_taken TEXT,  -- 'none', 'incremental_update', 'full_retrain'
    notes TEXT
);

-- Phase 3: Policies
CREATE TABLE erad_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version INTEGER NOT NULL DEFAULT 1,
    state_name TEXT NOT NULL,
    server_type TEXT NOT NULL,  -- 'cpu_only', 'gpu_srv', 'hpc'
    goal TEXT NOT NULL,  -- 'power_efficiency', 'performance', 'carbon', 'cost', 'latency_slo'
    context JSONB NOT NULL,  -- Hardware, datacenter constraints
    allowed_actions JSONB NOT NULL,  -- Actions and preferences
    effectiveness_scores JSONB,  -- From E-RAD learning
    avoid_list JSONB,  -- Actions to avoid
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(state_name, server_type, goal, version)
);

-- Phase 4: Experiments (extends existing)
ALTER TABLE auto_experimenter_results ADD COLUMN IF NOT EXISTS
    goal TEXT DEFAULT 'power_efficiency';
ALTER TABLE auto_experimenter_results ADD COLUMN IF NOT EXISTS
    multi_goal_results JSONB;
ALTER TABLE auto_experimenter_results ADD COLUMN IF NOT EXISTS
    experiment_type TEXT DEFAULT 'ab_test';  -- 'ab_test', 'bandit', 'factorial'

-- Phase 5: Learning Tables
CREATE TABLE erad_effectiveness (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    optimization_type TEXT NOT NULL,
    state_name TEXT NOT NULL,
    server_type TEXT NOT NULL,
    goal TEXT NOT NULL,
    win_count INTEGER DEFAULT 0,
    loss_count INTEGER DEFAULT 0,
    total_improvement DECIMAL,
    effectiveness_score DECIMAL,  -- 0-1 computed score
    confidence DECIMAL,  -- Statistical confidence
    last_updated TIMESTAMPTZ DEFAULT now(),
    UNIQUE(optimization_type, state_name, server_type, goal)
);

CREATE TABLE erad_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_name TEXT NOT NULL,
    pattern_type TEXT,  -- 'temporal', 'contextual', 'correlation'
    detection_rule JSONB NOT NULL,
    recommended_action TEXT,
    effectiveness DECIMAL,
    discovery_date TIMESTAMPTZ DEFAULT now(),
    last_validated TIMESTAMPTZ,
    occurrence_count INTEGER DEFAULT 0
);

CREATE TABLE erad_avoidance_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    optimization_type TEXT NOT NULL,
    context_conditions JSONB NOT NULL,
    reason TEXT NOT NULL,
    source_experiment_id UUID,
    severity TEXT DEFAULT 'warning',
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Stored procedures for atomic updates
CREATE OR REPLACE FUNCTION increment_effectiveness_wins(
    p_optimization_type TEXT,
    p_state TEXT,
    p_server_type TEXT,
    p_goal TEXT,
    p_effect_size DECIMAL
) RETURNS VOID AS $$
BEGIN
    INSERT INTO erad_effectiveness (optimization_type, state_name, server_type, goal, win_count, total_improvement)
    VALUES (p_optimization_type, p_state, p_server_type, p_goal, 1, p_effect_size)
    ON CONFLICT (optimization_type, state_name, server_type, goal)
    DO UPDATE SET
        win_count = erad_effectiveness.win_count + 1,
        total_improvement = erad_effectiveness.total_improvement + p_effect_size,
        effectiveness_score = (erad_effectiveness.win_count + 1)::DECIMAL / 
            (erad_effectiveness.win_count + erad_effectiveness.loss_count + 1),
        confidence = LEAST(0.99, SQRT((erad_effectiveness.win_count + erad_effectiveness.loss_count + 1) / 50.0)),
        last_updated = now();
END;
$$ LANGUAGE plpgsql;
```

---

## 10. Implementation Roadmap

### Phase Ordering (Revised for Temporal)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         IMPLEMENTATION ROADMAP                                   │
│                         [Temporal-First Approach]                                │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   MILESTONE 1: TEMPORAL FOUNDATION (Week 1-2)                                   │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ ☐ Set up Temporal namespace (erad-prod, erad-staging, erad-dev)          │  │
│   │ ☐ Configure custom search attributes (server_id, datacenter_id, state)   │  │
│   │ ☐ Create worker deployment manifests (K8s)                               │  │
│   │ ☐ Set up Temporal Web UI and Grafana dashboards                          │  │
│   │ ☐ Integration test: Basic workflow round-trip                            │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                       │                                         │
│                                       ▼                                         │
│   MILESTONE 2: PHASE 1 - STATE DISCOVERY (Week 3-4)                             │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ ☐ Implement ERADStateDiscoveryWorkflow                                   │  │
│   │ ☐ Implement clustering activities (K-Means, labeling)                    │  │
│   │ ☐ Create schedules for each datacenter                                   │  │
│   │ ☐ Database migrations for state tables                                   │  │
│   │ ☐ Integration test: Cluster metrics from dev fleet                       │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                       │                                         │
│                                       ▼                                         │
│   MILESTONE 3: PHASE 2 - ADAPTIVE CLUSTERING (Week 5-6)                         │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ ☐ Implement AdaptiveClusteringWorkflow (Continue-As-New)                 │  │
│   │ ☐ Implement drift detection activities                                   │  │
│   │ ☐ Add Signals for force retrain                                          │  │
│   │ ☐ Add Queries for drift inspection                                       │  │
│   │ ☐ Dashboard for cluster visualization                                    │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                       │                                         │
│                                       ▼                                         │
│   MILESTONE 4: PHASE 3 - POLICY SYSTEM (Week 7-8)                               │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ ☐ Implement ERADServerOptimizerWorkflow (Entity Pattern)                 │  │
│   │ ☐ Implement policy Signal handlers                                       │  │
│   │ ☐ Implement status Query handlers                                        │  │
│   │ ☐ Policy broadcast via Signals                                           │  │
│   │ ☐ Integration with Local Optimizer                                       │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                       │                                         │
│                                       ▼                                         │
│   MILESTONE 5: PHASE 4 - EXPERIMENTATION (Week 9-10)                            │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ ☐ Implement OptimizationSagaWorkflow                                     │  │
│   │ ☐ Implement compensation activities                                      │  │
│   │ ☐ Implement ERADExperimentRunnerWorkflow                                 │  │
│   │ ☐ Guardrail monitoring and early stop                                    │  │
│   │ ☐ Multi-armed bandit support                                             │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                       │                                         │
│                                       ▼                                         │
│   MILESTONE 6: PHASE 5 - LEARNING PIPELINE (Week 11-12)                         │
│   ┌──────────────────────────────────────────────────────────────────────────┐  │
│   │ ☐ Implement ERADLearningPipelineWorkflow                                 │  │
│   │ ☐ Implement effectiveness scoring activities                             │  │
│   │ ☐ Pattern discovery engine                                               │  │
│   │ ☐ Automated policy updates                                               │  │
│   │ ☐ Full pipeline integration test                                         │  │
│   └──────────────────────────────────────────────────────────────────────────┘  │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 11. Production Checklist

### Pre-Production Checklist

#### Infrastructure
- [ ] Temporal Cloud namespace provisioned (or self-hosted cluster deployed)
- [ ] Custom Search Attributes created (ServerId, DatacenterId, State, Goal)
- [ ] Retention period configured (30 days recommended)
- [ ] Actions/sec limit appropriate for scale (request increase if >10K servers)

#### Workers
- [ ] Worker deployment manifests (K8s, ECS, etc.)
- [ ] Graceful shutdown handling (SIGTERM → worker.shutdown())
- [ ] Resource limits set (memory, CPU per task queue profile)
- [ ] Health check endpoints exposed (/health, /ready)
- [ ] Logging configured (structured, Temporal context)
- [ ] Metrics exporter running (Prometheus + Temporal SDK metrics)

#### Code Quality
- [ ] All workflows use `workflow.logger` (not Python logging)
- [ ] All activities are idempotent
- [ ] Replay tests passing (test workflows against saved histories)
- [ ] No forbidden operations in workflows (no I/O, no random, no time)
- [ ] Proper timeout hierarchy (workflow > activity > heartbeat)

#### Observability
- [ ] Temporal Web UI accessible
- [ ] Grafana dashboards for Temporal metrics
- [ ] Alerting on `schedule_to_start_latency` > 500ms
- [ ] Alerting on workflow failures
- [ ] Alerting on activity timeouts

#### Security
- [ ] mTLS configured (Temporal Cloud or self-hosted)
- [ ] Namespace-level access control
- [ ] Secrets managed properly (not in workflow inputs)

#### Operations
- [ ] Runbook for common scenarios (restart workers, cancel stuck workflows)
- [ ] On-call rotation defined
- [ ] Backup/restore procedures documented
- [ ] Upgrade path documented (worker versioning)

### Go-Live Checklist

- [ ] Load test completed at 2x expected traffic
- [ ] Chaos testing passed (worker crashes, network partitions)
- [ ] Rollback procedure tested (worker versioning)
- [ ] Monitoring alerts tested
- [ ] First responders trained
- [ ] Canary deployment successful (10% of servers for 24h)

---

## 12. Scaling Guide

### Scaling to 10,000+ Servers

#### Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        ERAD AT SCALE (10K+ SERVERS)                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│  TEMPORAL CLOUD                                                                 │
│  ┌───────────────────────────────────────────────────────────────────────────┐ │
│  │  Namespace: erad-prod                                                      │ │
│  │  - Actions/sec limit: 10,000 (request increase for more)                  │ │
│  │  - Retention: 30 days                                                      │ │
│  │  - Search Attributes: server_id, datacenter_id, state, goal               │ │
│  └───────────────────────────────────────────────────────────────────────────┘ │
│                                                                                  │
│  TASK QUEUE ARCHITECTURE                                                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐                 │
│  │ erad-discovery  │  │ erad-policy     │  │ erad-optimizer  │                 │
│  │ (30s cycles)    │  │ (decisions)     │  │ (apply changes) │                 │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘                 │
│           │                    │                    │                           │
│  ┌────────▼────────┐  ┌────────▼────────┐  ┌────────▼────────┐                 │
│  │ 10 Workers      │  │ 5 Workers       │  │ 20 Workers      │                 │
│  │ (CPU-heavy)     │  │ (Memory-heavy)  │  │ (I/O-heavy)     │                 │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘                 │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

#### Key Scaling Patterns

##### 1. One Workflow Per Server (Entity Pattern)

```python
async def ensure_server_workflow_exists(client: Client, server_id: str) -> str:
    """
    Start or get existing optimizer workflow for a server.
    Uses workflow ID to ensure exactly one per server.
    """
    workflow_id = f"server-optimizer-{server_id}"
    
    try:
        handle = await client.start_workflow(
            ERADServerOptimizerWorkflow.run,
            ServerOptimizerState(server_id=server_id, ...),
            id=workflow_id,
            task_queue="erad-optimizer",
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
        )
        return f"Started new workflow: {workflow_id}"
    except WorkflowAlreadyStartedError:
        return f"Workflow already exists: {workflow_id}"
```

##### 2. Batched Signal Broadcasting

```python
async def broadcast_policy_batched(
    client: Client,
    policy: PolicyUpdate,
    server_ids: list[str],
    batch_size: int = 100,
) -> dict:
    """Broadcast policy to many servers with batching."""
    results = {"succeeded": 0, "failed": 0}
    
    for i in range(0, len(server_ids), batch_size):
        batch = server_ids[i:i + batch_size]
        
        tasks = [
            client.get_workflow_handle(f"server-optimizer-{sid}").signal(
                ERADServerOptimizerWorkflow.update_policy,
                policy,
            )
            for sid in batch
        ]
        
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        results["succeeded"] += sum(1 for r in batch_results if not isinstance(r, Exception))
        results["failed"] += sum(1 for r in batch_results if isinstance(r, Exception))
        
        # Brief pause between batches
        await asyncio.sleep(0.1)
    
    return results
```

##### 3. Task Queue Partitioning

```python
def get_task_queue_for_server(server_id: str, num_partitions: int = 10) -> str:
    """Distribute servers across multiple task queues."""
    partition = hash(server_id) % num_partitions
    return f"erad-optimizer-{partition}"
```

### Performance Tuning

| Metric | Healthy | Warning | Action |
|--------|---------|---------|--------|
| `workflow_task_schedule_to_start_latency` | < 100ms | > 500ms | Add workflow workers |
| `activity_schedule_to_start_latency` | < 1s | > 5s | Add activity slots |
| `worker_task_slots_available` | > 20% | < 10% | Scale workers |
| `sticky_cache_size` | < limit | at limit | Increase `max_cached_workflows` |

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-03-06 | ERAD Process Blueprint | Initial draft |
| 1.1 | 2026-03-06 | ERAD Process Blueprint | All decisions finalized |
| 2.0 | 2026-03-09 | ERAD Process Blueprint | **Temporal Integration** - Complete rewrite with Temporal patterns from TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md |

### v2.0 Changes Summary
- Added **Temporal Architecture Overview** section (Chapter 1)
- Revised all 5 phases with complete **Temporal workflow implementations**
- Added **Signals** for live policy updates (Phase 3)
- Added **Saga pattern** for safe optimization rollback (Phase 4)
- Added **Continue-As-New** for eternal workflows (Phase 2, 3)
- Added **Production Checklist** (Chapter 11)
- Added **Scaling Guide** for 10K+ servers (Chapter 12)
- Updated **Implementation Roadmap** with Temporal-first approach
- Added complete **Worker Fleet Configuration**

---

*This blueprint is part of the E-RAD Documentation Suite for ZON Radiance.*
*See TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md for detailed Temporal patterns and examples.*
