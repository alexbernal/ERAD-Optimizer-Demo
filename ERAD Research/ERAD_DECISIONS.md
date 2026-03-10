# ERAD Process — Finalized Design Decisions

**Status**: APPROVED — REVISED FOR TEMPORAL & INFINITE SCALE  
**Date**: March 9, 2026  
**Document**: Quick reference for all architectural decisions  
**Reference**: [ERAD_PROCESS_BLUEPRINT.md](./ERAD_PROCESS_BLUEPRINT.md) | [TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md](./TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md)

---

## Decision Summary

| # | Decision Area | Choice | Rationale |
|---|---------------|--------|-----------|
| 1 | Clustering Algorithm | K-Means + MiniBatchKMeans | K-Means for discovery, MiniBatch for incremental rolling updates |
| 2 | Number of States | **5 states** | Research-backed: maps to hardware P-states, silhouette-optimal |
| 3 | State Naming | Auto-generated from characteristics | Names derived from centroid values (e.g., `low_cpu_low_power`) |
| 4 | Optimization Goals | 5 goals, Power Efficiency default | Power, Performance, Carbon, Cost, Latency SLO |
| 5 | Goal Weighting | Single primary (default), weighted mix (optional) | Simple default, flexibility when needed |
| 6 | Experiment Capacity | 2-5 parallel experiments | Balance learning speed with statistical power |
| 7 | Learning Speed | Conservative (weekly/monthly) | Weekly policy updates, monthly full retrains |
| 8 | Cold Start | Hybrid (defaults → learned) | Start with industry defaults, replace with learned states |
| **9** | **Orchestration** | **Temporal** | **Durable execution, infinite scale, crash recovery** |
| **10** | **Workflow Pattern** | **Entity (1 workflow per server)** | **Scales to 10K→100K→1M+ servers** |
| **11** | **Policy Distribution** | **Temporal Signals** | **Live updates without workflow restart** |
| **12** | **Safe Rollback** | **Saga Pattern** | **Automatic compensation on failure** |
| **13** | **Long-Running Workflows** | **Continue-As-New** | **Eternal operation without history overflow** |
| **14** | **State Inspection** | **Temporal Queries** | **Read current state without side effects** |
| **15** | **Scheduled Operations** | **Temporal Schedules** | **Cron-like with durable execution** |
| **16** | **Cross-Customer Learning** | **ZON Master Experiments DB** | **Recursive learning across all customers** |

---

## D1: Clustering Algorithm

### Decision: K-Means + MiniBatchKMeans

```
PHASE 1 (Initial Discovery):
├── Use standard KMeans with k=5
├── Fit on accumulated metrics (24-48 hours)
└── Establish baseline state definitions

PHASE 2 (Ongoing Updates):
├── Use MiniBatchKMeans.partial_fit()
├── Process new samples incrementally (every 6 hours)
├── Drift detection triggers full retrain if needed
└── Weekly scheduled quality review
```

**Why not AgglomerativeClustering (current)?**
- K-Means is O(nkd) vs O(n²) — scales better
- MiniBatchKMeans supports incremental updates
- K-Means works well when k is known (we know k=5)

---

## D2: Number of States

### Decision: 5 States

| State | Label Pattern | CPU Range | Power Range | Optimization Strategy |
|-------|---------------|-----------|-------------|----------------------|
| **1** | `deep_idle_*` | < 3% | < 40W | Aggressive power saving (C6, min freq) |
| **2** | `light_*` | 3-15% | 40-80W | Moderate saving (C3, powersave governor) |
| **3** | `moderate_*` | 15-50% | 80-150W | Balanced (schedutil, dynamic scaling) |
| **4** | `heavy_*` | 50-85% | 150-TDP | Performance-biased efficiency |
| **5** | `burst_*` | > 85% | ~TDP | Maximum performance |

**Evidence for 5 states:**
- Intel P-states: P0-P5 (6 levels)
- AMD ACPI states: Similar 5-6 levels
- Silhouette analysis on typical DC data: k=4-6 optimal
- Diminishing returns beyond k=6

---

## D3: State Naming

### Decision: Auto-generated from Characteristics

**Format**: `{activity_level}_{power_level}_{optional_qualifier}`

**Examples:**
```
deep_idle_very_low_power    → CPU < 3%, Power < 40W
light_low_power             → CPU 3-15%, Power 40-80W
moderate_medium_power       → CPU 15-50%, Power 80-150W
heavy_high_power            → CPU 50-85%, Power 150-TDP
burst_max_power             → CPU > 85%, Power ~TDP
```

**Generation Logic:**
```python
def generate_state_label(centroid: dict) -> str:
    cpu = centroid["cpu_percent"]
    power = centroid["power_watts"]
    
    # Activity level
    if cpu < 3: activity = "deep_idle"
    elif cpu < 15: activity = "light"
    elif cpu < 50: activity = "moderate"
    elif cpu < 85: activity = "heavy"
    else: activity = "burst"
    
    # Power level (relative to typical TDP of 200W)
    if power < 40: power_level = "very_low_power"
    elif power < 80: power_level = "low_power"
    elif power < 150: power_level = "medium_power"
    elif power < 200: power_level = "high_power"
    else: power_level = "max_power"
    
    return f"{activity}_{power_level}"
```

---

## D4: Optimization Goals

### Decision: 5 Goals (Power Efficiency as Default)

| Goal ID | Name | Primary Metric | Secondary Metrics | Default? |
|---------|------|----------------|-------------------|----------|
| `G1` | **Power Efficiency** | kWh saved | FLOPS/watt | ✅ YES |
| `G2` | **Performance** | Latency p99, throughput | CPU headroom | No |
| `G3` | **Carbon Reduction** | kg CO2e | Grid carbon intensity | No |
| `G4` | **Cost Optimization** | $/hour | Demand charges | No |
| `G5` | **Latency SLO** | p99 latency vs target | Latency variance | No |

**Goal Definitions:**

```yaml
goals:
  power_efficiency:
    description: "Minimize energy consumption per unit of useful work"
    primary_metric: "watts_per_flops"
    direction: "minimize"
    constraints:
      - latency_p99 <= slo_target * 1.1  # Allow 10% degradation
      - error_rate <= 0.1%
  
  performance:
    description: "Maximize throughput and minimize latency"
    primary_metric: "latency_p99"
    direction: "minimize"
    constraints:
      - power_watts <= power_budget
  
  carbon_reduction:
    description: "Minimize carbon emissions"
    primary_metric: "kg_co2e_per_hour"
    direction: "minimize"
    constraints:
      - latency_p99 <= slo_target
    notes: "Considers grid carbon intensity, may time-shift workloads"
  
  cost_optimization:
    description: "Minimize operational cost"
    primary_metric: "dollars_per_hour"
    direction: "minimize"
    constraints:
      - latency_p99 <= slo_target
    notes: "Factors electricity rates, demand charges, cooling"
  
  latency_slo:
    description: "Guarantee latency stays within SLO"
    primary_metric: "slo_compliance_percent"
    direction: "maximize"
    constraints:
      - power_watts <= power_budget * 1.2  # Allow 20% overage
```

---

## D5: Goal Weighting

### Decision: Single Primary (Default), Weighted Mix (Optional)

**Default Mode: Single Primary**
```yaml
optimization:
  mode: "single"
  primary_goal: "power_efficiency"
  constraints:
    - latency_p99 <= 10ms
    - error_rate <= 0.1%
```

**Advanced Mode: Weighted Mix**
```yaml
optimization:
  mode: "weighted"
  weights:
    power_efficiency: 0.6
    performance: 0.2
    carbon_reduction: 0.1
    cost_optimization: 0.1
  constraints:
    - latency_p99 <= 10ms
```

**Score Calculation (Weighted Mode):**
```
score = Σ (weight_i × normalized_metric_i)

Where normalized_metric is scaled 0-1:
  - For "minimize" goals: (max - value) / (max - min)
  - For "maximize" goals: (value - min) / (max - min)
```

---

## D6: Experiment Capacity

### Decision: 2-5 Parallel Experiments

**Allocation Formula:**
```
max_experiments = min(5, fleet_size / 20)

Each experiment requires:
- Minimum 10 servers per arm (treatment + control = 20)
- No server in multiple experiments simultaneously
- 10% holdout (never experimented on)
```

**Example Allocations:**

| Fleet Size | Max Experiments | Servers per Experiment | Holdout |
|------------|-----------------|------------------------|---------|
| 50 servers | 2 | 20 each | 10 |
| 100 servers | 4 | 20 each | 20 |
| 200 servers | 5 | 30 each | 50 |
| 500 servers | 5 | 80 each | 100 |

**Temporal Implementation:**
```python
# Each experiment runs as a child workflow
await workflow.execute_child_workflow(
    ERADExperimentRunnerWorkflow.run,
    ExperimentConfig(
        experiment_id=f"exp-{uuid4()}",
        server_ids=selected_servers,
        duration_hours=1,
    ),
)
```

---

## D7: Learning Speed

### Decision: Conservative (Weekly/Monthly)

| Activity | Frequency | Temporal Implementation |
|----------|-----------|------------------------|
| **Effectiveness score updates** | Weekly | `ScheduledWorkflow` |
| **Policy preference re-ranking** | Weekly | `Signal` to workflows |
| **Cluster incremental update** | Weekly | Activity with `partial_fit()` |
| **Drift detection check** | Weekly | `Query` on AdaptiveClusteringWorkflow |
| **Full cluster retrain** | Monthly | Activity triggered by drift |
| **Policy version bump** | Monthly | Child workflow + Signal broadcast |
| **Human review checkpoint** | Monthly | Dashboard + manual approval |

**Why Conservative?**
- Production stability is paramount
- Avoids chasing noise in metrics
- Gives experiments time to complete (30min baseline + 30min treatment)
- Aligns with typical change management cycles

---

## D8: Cold Start Strategy

### Decision: Hybrid (Defaults → Learned)

```
┌─────────────────────────────────────────────────────────────────────┐
│                     COLD START TIMELINE                             │
│                     [Temporal Workflow]                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  T=0 (Probe Install)                                                │
│  ├── Load industry-standard state definitions                      │
│  ├── Begin metric collection (passive)                             │
│  └── Apply conservative optimizations (low-risk only)              │
│                                                                     │
│  T=6 hours                                                          │
│  ├── First incremental clustering attempt                          │
│  ├── If silhouette > 0.3: Start using learned states               │
│  └── If silhouette < 0.3: Continue with defaults                   │
│                                                                     │
│  T=24 hours                                                         │
│  ├── Full K-Means clustering on accumulated data                   │
│  ├── Validate quality metrics                                      │
│  └── Replace defaults with learned state definitions               │
│                                                                     │
│  T=48 hours                                                         │
│  ├── Begin first experiments                                       │
│  ├── Policy generation from learned states                         │
│  └── Full ERAD Process active                                      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Temporal Pattern:**
```python
@workflow.defn
class ColdStartWorkflow:
    @workflow.run
    async def run(self, datacenter_id: str):
        # Stage 1: Start with defaults
        await workflow.execute_activity(apply_cold_start_defaults, datacenter_id)
        
        # Durable timer - survives crashes
        await workflow.sleep(timedelta(hours=24))
        
        # Stage 2: Initial clustering
        result = await workflow.execute_activity(initial_clustering, datacenter_id)
        
        if result.silhouette_score >= 0.3:
            # Activate learned states via Signal
            await workflow.execute_activity(activate_learned_states, datacenter_id)
```

**Industry Default States:**

```yaml
default_states:
  deep_idle:
    cpu_percent_max: 3
    power_watts_max: 40
    recommended_governor: "powersave"
    recommended_cstate: "C6"
  
  light:
    cpu_percent_range: [3, 15]
    power_watts_range: [40, 80]
    recommended_governor: "powersave"
    recommended_cstate: "C3"
  
  moderate:
    cpu_percent_range: [15, 50]
    power_watts_range: [80, 150]
    recommended_governor: "schedutil"
    recommended_cstate: "C1E"
  
  heavy:
    cpu_percent_range: [50, 85]
    power_watts_range: [150, 200]
    recommended_governor: "schedutil"
    recommended_cstate: "C1"
  
  burst:
    cpu_percent_min: 85
    power_watts_min: 200
    recommended_governor: "performance"
    recommended_cstate: "C0"
```

---

## D9: Workflow Orchestration

### Decision: Temporal

**Why Temporal over alternatives?**

| Alternative | Why Not |
|-------------|---------|
| Celery | No durable execution, manual retry logic, no signals/queries |
| Airflow | DAG-based, not designed for long-running entity workflows |
| Step Functions | AWS-only, 1-year max duration, limited control flow |
| Custom scheduler | Massive engineering effort, won't match Temporal's durability |

**Key Temporal Benefits for ERAD:**
- **Durable execution**: Workflow state survives crashes, deploys, network partitions
- **Signals**: Live policy updates without restarting workflows
- **Queries**: Inspect optimizer state without side effects
- **Continue-As-New**: Eternal workflows without history overflow
- **Saga pattern**: Automatic rollback on optimization failure
- **Versioning**: Safe deploys with `workflow.patched()`

**Configuration:**
```yaml
temporal:
  namespace: "erad-prod"
  retention: "30d"
  search_attributes:
    - server_id: Keyword
    - datacenter_id: Keyword  
    - state: Keyword
    - goal: Keyword
  actions_per_second_limit: 10000  # Request increase for >10K servers
```

---

## D10: Workflow Pattern

### Decision: Entity Pattern (One Workflow Per Server)

**Pattern:**
```python
# Each server gets one long-running workflow
workflow_id = f"server-optimizer-{server_id}"

# Idempotent start
await client.start_workflow(
    ERADServerOptimizerWorkflow.run,
    ServerOptimizerState(server_id=server_id),
    id=workflow_id,
    task_queue="erad-optimizer",
    id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
)
```

**Why Entity Pattern?**

| Alternative | Issue |
|-------------|-------|
| Single coordinator | Bottleneck at scale, complex state management |
| One workflow per optimization | Too many short-lived workflows, Signal delivery issues |
| Batch processing | Latency, can't target individual servers |

**Entity Pattern Benefits:**
- **Natural 1:1 mapping**: Server lifecycle = workflow lifecycle
- **Targeted signals**: Send policy to specific server instantly
- **Query any server**: Get status without scanning databases
- **Independent scaling**: 10K workflows = 10K parallel state machines
- **Isolation**: One server's failure doesn't affect others

**Scale Implications:**
```
10 servers     →   10 workflows    → 1 worker handles easily
1,000 servers  → 1,000 workflows   → 5-10 workers
10,000 servers → 10,000 workflows  → 20-50 workers (task queue partitioning)
100,000 servers → 100,000 workflows → Multiple namespaces, regional workers
```

---

## D11: Policy Distribution

### Decision: Temporal Signals

**Why Signals over alternatives?**

| Alternative | Issue |
|-------------|-------|
| Restart workflow | Loses in-progress operations, expensive |
| Database polling | Latency, wasteful queries |
| Message queue | Need to manage queue separately, delivery guarantees unclear |
| gRPC push | Need persistent connections, complex reconnect logic |

**Signal Pattern:**
```python
@workflow.signal
async def update_policy(self, policy: PolicyUpdate) -> None:
    """Receive policy without interrupting current operation."""
    workflow.logger.info(f"Received policy v{policy.version}")
    self._pending_policies.append(policy)

# Sender (from control plane)
handle = client.get_workflow_handle(f"server-optimizer-{server_id}")
await handle.signal(ERADServerOptimizerWorkflow.update_policy, new_policy)
```

**Broadcast to 10K servers:**
```python
async def broadcast_policy(policy: PolicyUpdate, server_ids: list[str]):
    """Broadcast to all servers, batched for efficiency."""
    batch_size = 100
    for i in range(0, len(server_ids), batch_size):
        batch = server_ids[i:i + batch_size]
        tasks = [
            client.get_workflow_handle(f"server-optimizer-{sid}")
            .signal(ERADServerOptimizerWorkflow.update_policy, policy)
            for sid in batch
        ]
        await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.sleep(0.1)  # Rate limit
```

---

## D12: Safe Rollback

### Decision: Saga Pattern

**Why Saga over alternatives?**

| Alternative | Issue |
|-------------|-------|
| Two-phase commit | Requires distributed transactions, blocking |
| Manual rollback | Error-prone, often forgotten |
| Eventual consistency | Can leave servers in bad state for extended periods |

**Saga Pattern:**
```
┌─────────────────────────────────────────────────────────────────────┐
│                    OPTIMIZATION SAGA                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Step 1: Reserve slot        → Compensate: Release slot            │
│  Step 2: Get baseline        → Compensate: None (read-only)        │
│  Step 3: Apply power limit   → Compensate: Restore old limit       │
│  Step 4: Change governor     → Compensate: Restore old governor    │
│  Step 5: Verify success      → Compensate: None (read-only)        │
│                                                                     │
│  If Step 4 fails → Run compensations 3, 1 (reverse order)          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Implementation:**
```python
@workflow.defn
class OptimizationSagaWorkflow:
    async def run(self, input: SagaInput) -> SagaResult:
        steps: list[SagaStep] = []
        
        try:
            # Step 1
            await self._execute_step("reserve", reserve_slot, input.server_id,
                compensation=release_slot, comp_args=[input.server_id])
            
            # Step 3
            await self._execute_step("apply_limit", apply_power_limit, 
                [input.server_id, target_watts],
                compensation=restore_power_limit,
                comp_args=[input.server_id, baseline.power_limit])
            
            # ... more steps
            
        except Exception as e:
            # COMPENSATE in reverse order
            for step in reversed(steps):
                if step.completed and step.compensation:
                    await workflow.execute_activity(step.compensation, *step.comp_args)
            
            return SagaResult(status="rolled_back", reason=str(e))
```

---

## D13: Long-Running Workflows

### Decision: Continue-As-New

**Why Continue-As-New?**

Temporal workflow history has a practical limit (~50K events). Server optimizer workflows run forever — without Continue-As-New, history would overflow.

**Pattern:**
```python
@workflow.run
async def run(self, state: ServerOptimizerState) -> str:
    cycles = 0
    max_cycles = 500  # ~8 hours at 1 cycle/min
    
    while cycles < max_cycles:
        # Check Temporal's suggestion
        if workflow.info().is_continue_as_new_suggested():
            break
        
        # Do work...
        await workflow.sleep(timedelta(minutes=1))
        cycles += 1
    
    # CRITICAL: Wait for in-flight signals/updates
    await workflow.wait_condition(workflow.all_handlers_finished)
    
    # Continue with preserved state
    workflow.continue_as_new(state)
```

**What transfers across Continue-As-New:**
- ✅ Workflow arguments (state)
- ✅ Search attributes
- ❌ Local variables (must serialize into state)
- ❌ In-flight signals (must drain first)

---

## D14: State Inspection

### Decision: Temporal Queries

**Why Queries over alternatives?**

| Alternative | Issue |
|-------------|-------|
| Database reads | Stale data, requires sync to DB |
| Signals with response | Complex, not read-only |
| External state store | Another system to maintain |

**Query Pattern:**
```python
@workflow.query
def get_status(self) -> dict:
    """Read-only, synchronous, no side effects."""
    return {
        "server_id": self._state.server_id,
        "current_state": self._last_state,
        "policy_version": self._policy.version if self._policy else None,
        "optimizations_applied": self._state.total_optimizations,
        "circuit_breaker_open": self._circuit_open,
    }

# Caller
handle = client.get_workflow_handle(f"server-optimizer-{server_id}")
status = await handle.query(ERADServerOptimizerWorkflow.get_status)
```

**Dashboard aggregation:**
```python
async def get_fleet_status(server_ids: list[str]) -> list[dict]:
    """Query all servers for dashboard."""
    tasks = [
        client.get_workflow_handle(f"server-optimizer-{sid}")
        .query(ERADServerOptimizerWorkflow.get_status)
        for sid in server_ids
    ]
    return await asyncio.gather(*tasks, return_exceptions=True)
```

---

## D15: Scheduled Operations

### Decision: Temporal Schedules

**Why Temporal Schedules over alternatives?**

| Alternative | Issue |
|-------------|-------|
| Cron + script | No durability, misses runs on downtime |
| Kubernetes CronJob | No overlap policy, limited error handling |
| Airflow scheduler | Overkill for simple schedules |

**Schedule Pattern:**
```python
await client.create_schedule(
    "state-discovery-dc1",
    Schedule(
        action=ScheduleActionStartWorkflow(
            ERADStateDiscoveryWorkflow.run,
            StateDiscoveryInput(datacenter_id="dc1"),
            task_queue="erad-discovery",
        ),
        spec=ScheduleSpec(
            intervals=[ScheduleIntervalSpec(every=timedelta(seconds=30))],
        ),
        policy=SchedulePolicy(
            overlap=ScheduleOverlapPolicy.SKIP,  # Don't pile up
        ),
    ),
)
```

**ERAD Schedules:**

| Schedule | Frequency | Overlap Policy | Purpose |
|----------|-----------|----------------|---------|
| `state-discovery-{dc_id}` | 30 seconds | SKIP | Cluster server states |
| `policy-evaluation-{dc_id}` | 5 minutes | SKIP | Recompute policies |
| `model-retraining` | Daily 2AM | SKIP | Full K-Means retrain |
| `experiment-analysis` | Hourly | SKIP | Process experiment results |
| `learning-pipeline` | Daily 3AM | SKIP | Update effectiveness scores |

---

## Implementation Priority

Based on these decisions, implementation order:

```
PHASE 1 (Week 1-2): Temporal Foundation
├── Set up Temporal namespace (erad-prod, erad-staging)
├── Configure Search Attributes
├── Worker deployment manifests
└── Basic workflow round-trip test

PHASE 2 (Week 3-4): State Discovery (K-Means)
├── ERADStateDiscoveryWorkflow
├── Clustering activities
├── Schedules per datacenter
└── Database migrations

PHASE 3 (Week 5-6): Adaptive Clustering  
├── AdaptiveClusteringWorkflow (Continue-As-New)
├── Drift detection activities
├── Signal: force_retrain
└── Query: get_drift_history

PHASE 4 (Week 7-8): Policy System
├── ERADServerOptimizerWorkflow (Entity Pattern)
├── Signal: update_policy
├── Query: get_status
└── Policy broadcast pattern

PHASE 5 (Week 9-10): Experimentation
├── OptimizationSagaWorkflow
├── Compensation activities
├── ERADExperimentRunnerWorkflow
└── Guardrail monitoring

PHASE 6 (Week 11-12): Learning Pipeline
├── ERADLearningPipelineWorkflow
├── Effectiveness scoring activities
├── Pattern discovery
└── Full integration test
```

---

## D16: ZON Master Experiments Database (Recursive Learning)

### Decision: Centralized Cross-Customer Experiment Knowledge Base

**The Big Picture:**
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

### Data Flow Architecture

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
    started_at: datetime
    ended_at: datetime
    duration_minutes: int
    measurements: int
    
    control_metrics: dict  # {power_mean, power_std, latency_p99, ...}
    treatment_metrics: dict
    
    winner: str  # 'control', 'treatment', 'inconclusive'
    effect_size: float  # Cohen's d or similar
    confidence: float  # Statistical confidence
    p_value: float
    
    # Outcomes
    power_saved_kwh: float
    latency_impact_ms: float
    success: bool
    failure_reason: str | None
    
    # Learnings (extracted)
    patterns_discovered: list[str]
    avoidance_rules: list[str]
    effectiveness_update: dict  # How this updated our knowledge


@dataclass
class AggregatedLearning:
    """Synthesized knowledge from many experiments."""
    
    learning_id: str
    category: str  # 'hardware', 'workload', 'optimization', 'failure'
    
    # Pattern
    pattern_name: str
    pattern_description: str
    
    # Evidence
    supporting_experiments: int
    total_servers_tested: int
    confidence: float
    
    # Applicability
    applicable_hardware: list[str]
    applicable_workloads: list[str]
    applicable_states: list[str]
    
    # Recommendation
    recommended_action: str
    expected_improvement: float
    risk_level: str  # 'low', 'medium', 'high'
    
    # Versioning
    discovered_at: datetime
    last_validated: datetime
    validation_count: int
```

### Temporal Workflow for Experiment Logging

```python
@workflow.defn(name="zon_experiment_logger_v1")
class ZONExperimentLoggerWorkflow:
    """
    Logs every experiment to ZON Master DB.
    
    Runs as a child workflow of every experiment runner.
    Ensures durable logging even if local systems fail.
    """
    
    @workflow.run
    async def run(self, record: ExperimentRecord) -> dict:
        # Step 1: Validate and enrich record
        enriched = await workflow.execute_activity(
            enrich_experiment_record,
            record,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # Step 2: Log to ZON Master DB (Supabase)
        await workflow.execute_activity(
            log_to_zon_master_db,
            enriched,
            start_to_close_timeout=timedelta(seconds=60),
            retry_policy=RetryPolicy(maximum_attempts=5),  # Critical data
        )
        
        # Step 3: Extract patterns for recursive learning
        patterns = await workflow.execute_activity(
            extract_patterns,
            enriched,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # Step 4: Update aggregated learnings
        if patterns:
            await workflow.execute_activity(
                update_aggregated_learnings,
                patterns,
                start_to_close_timeout=timedelta(seconds=60),
            )
        
        return {
            "experiment_id": record.experiment_id,
            "logged": True,
            "patterns_extracted": len(patterns),
        }
```

### Recursive Learning Pipeline

```python
@workflow.defn(name="zon_recursive_learning_v1")
class ZONRecursiveLearningWorkflow:
    """
    Scheduled workflow that synthesizes learnings from all experiments.
    
    Runs weekly on ZON central infrastructure.
    Outputs: Updated universal policies, new hardware profiles, 
             workload signatures, failure prevention rules.
    """
    
    @workflow.run
    async def run(self) -> dict:
        stats = {"experiments_analyzed": 0, "learnings_synthesized": 0}
        
        # Step 1: Fetch new experiments since last run
        new_experiments = await workflow.execute_activity(
            fetch_new_experiments,
            start_to_close_timeout=timedelta(minutes=10),
        )
        stats["experiments_analyzed"] = len(new_experiments)
        
        # Step 2: Cluster by hardware profile
        hardware_clusters = await workflow.execute_activity(
            cluster_by_hardware,
            new_experiments,
            start_to_close_timeout=timedelta(minutes=30),
            heartbeat_timeout=timedelta(seconds=60),
        )
        
        # Step 3: Discover cross-customer patterns
        patterns = await workflow.execute_activity(
            discover_cross_customer_patterns,
            hardware_clusters,
            start_to_close_timeout=timedelta(minutes=30),
            heartbeat_timeout=timedelta(seconds=60),
        )
        
        # Step 4: Update universal policy recommendations
        policy_updates = await workflow.execute_activity(
            update_universal_policies,
            patterns,
            start_to_close_timeout=timedelta(minutes=15),
        )
        
        # Step 5: Update hardware profiles
        await workflow.execute_activity(
            update_hardware_profiles,
            patterns,
            start_to_close_timeout=timedelta(minutes=15),
        )
        
        # Step 6: Generate failure prevention rules
        failure_rules = await workflow.execute_activity(
            generate_failure_prevention_rules,
            new_experiments,
            start_to_close_timeout=timedelta(minutes=15),
        )
        
        # Step 7: Publish updated learnings to all customers
        await workflow.execute_child_workflow(
            LearningsBroadcastWorkflow.run,
            LearningsBroadcastInput(
                policies=policy_updates,
                failure_rules=failure_rules,
            ),
        )
        
        stats["learnings_synthesized"] = len(patterns) + len(failure_rules)
        return stats
```

### Database Schema (ZON Master)

```sql
-- ZON Master Experiments Database
-- Hosted on ZON central Supabase instance

-- Raw experiment records from all customers
CREATE TABLE zon_master_experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    experiment_id TEXT NOT NULL,
    customer_hash TEXT NOT NULL,  -- Anonymized customer ID
    deployment_hash TEXT NOT NULL,
    
    -- Context
    server_count INTEGER,
    hardware_profile TEXT,
    workload_signature TEXT,
    datacenter_region TEXT,
    
    -- Experiment
    experiment_type TEXT,
    optimization_type TEXT,
    state_context TEXT,
    goal TEXT,
    control_policy JSONB,
    treatment_policy JSONB,
    
    -- Timing
    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    duration_minutes INTEGER,
    measurements INTEGER,
    
    -- Results
    control_metrics JSONB,
    treatment_metrics JSONB,
    winner TEXT,
    effect_size DECIMAL,
    confidence DECIMAL,
    p_value DECIMAL,
    
    -- Outcomes
    power_saved_kwh DECIMAL,
    latency_impact_ms DECIMAL,
    success BOOLEAN,
    failure_reason TEXT,
    
    -- Metadata
    created_at TIMESTAMPTZ DEFAULT now(),
    
    -- Indexes for analysis
    INDEX idx_hardware (hardware_profile),
    INDEX idx_workload (workload_signature),
    INDEX idx_optimization (optimization_type),
    INDEX idx_created (created_at)
);

-- Aggregated learnings
CREATE TABLE zon_aggregated_learnings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    learning_id TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL,  -- 'hardware', 'workload', 'optimization', 'failure'
    
    pattern_name TEXT NOT NULL,
    pattern_description TEXT,
    
    supporting_experiments INTEGER DEFAULT 0,
    total_servers_tested INTEGER DEFAULT 0,
    confidence DECIMAL,
    
    applicable_hardware JSONB,
    applicable_workloads JSONB,
    applicable_states JSONB,
    
    recommended_action TEXT,
    expected_improvement DECIMAL,
    risk_level TEXT,
    
    discovered_at TIMESTAMPTZ DEFAULT now(),
    last_validated TIMESTAMPTZ,
    validation_count INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    
    INDEX idx_category (category),
    INDEX idx_confidence (confidence DESC)
);

-- Universal policy recommendations (pushed to customers)
CREATE TABLE zon_universal_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version INTEGER NOT NULL,
    
    hardware_profile TEXT NOT NULL,
    workload_signature TEXT NOT NULL,
    state TEXT NOT NULL,
    goal TEXT NOT NULL,
    
    recommended_policy JSONB NOT NULL,
    effectiveness_score DECIMAL,
    supporting_experiments INTEGER,
    
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(hardware_profile, workload_signature, state, goal, version)
);

-- Failure prevention rules
CREATE TABLE zon_failure_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id TEXT UNIQUE NOT NULL,
    
    trigger_conditions JSONB NOT NULL,  -- When to apply this rule
    prevention_action TEXT NOT NULL,
    severity TEXT,  -- 'warning', 'block', 'auto_rollback'
    
    source_experiments INTEGER,  -- How many failures contributed
    confidence DECIMAL,
    
    created_at TIMESTAMPTZ DEFAULT now(),
    last_triggered TIMESTAMPTZ,
    trigger_count INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT true
);
```

### Privacy & Data Handling

| Data Type | Customer DB | ZON Master DB |
|-----------|-------------|---------------|
| Server IDs | ✅ Real IDs | ❌ Hashed/anonymized |
| Customer name | ✅ Full details | ❌ Hashed ID only |
| Metrics | ✅ Raw values | ✅ Aggregated only |
| Policies | ✅ Full config | ✅ Structure only |
| Hardware specs | ✅ Full details | ✅ Profile category |
| Workload data | ✅ Full details | ✅ Signature only |

**Privacy Guarantees:**
- No PII ever leaves customer environment
- Customer IDs are one-way hashed before transmission
- Individual server metrics aggregated to fleet level
- Experiments are attributed to hardware/workload profiles, not customers
- Customer can opt-out of contributing to ZON Master DB

### Value Proposition

```
CUSTOMER VALUE:
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  Customer A (new, 50 servers) gets:                                 │
│  • Pre-trained policies from 100K+ experiments across all customers│
│  • Hardware-specific optimizations learned from similar servers    │
│  • Workload-aware defaults before any local experiments            │
│  • Failure prevention from mistakes others already made            │
│                                                                     │
│  Instead of starting from scratch, they start at 80% optimal       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

ZON VALUE:
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  • Network effects: More customers = smarter for everyone          │
│  • Competitive moat: Knowledge base grows with usage               │
│  • Premium tier: Advanced recursive learning = paid feature        │
│  • Hardware partnerships: Data-backed optimization profiles        │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Implementation Priority (Revised)

```
PHASE 1 (Week 1-2): Temporal Foundation
├── Set up Temporal namespace (erad-prod, erad-staging)
├── Configure Search Attributes
├── Worker deployment manifests
└── Basic workflow round-trip test

PHASE 2 (Week 3-4): State Discovery (K-Means)
├── ERADStateDiscoveryWorkflow
├── Clustering activities
├── Schedules per datacenter
└── Database migrations

PHASE 3 (Week 5-6): Adaptive Clustering  
├── AdaptiveClusteringWorkflow (Continue-As-New)
├── Drift detection activities
├── Signal: force_retrain
└── Query: get_drift_history

PHASE 4 (Week 7-8): Policy System
├── ERADServerOptimizerWorkflow (Entity Pattern)
├── Signal: update_policy
├── Query: get_status
└── Policy broadcast pattern

PHASE 5 (Week 9-10): Experimentation + ZON Master Logging
├── OptimizationSagaWorkflow
├── ERADExperimentRunnerWorkflow
├── ZONExperimentLoggerWorkflow  ← NEW
├── ZON Master DB schema
└── Guardrail monitoring

PHASE 6 (Week 11-12): Learning Pipeline + Recursive Learning
├── ERADLearningPipelineWorkflow
├── ZONRecursiveLearningWorkflow  ← NEW
├── Cross-customer pattern discovery
├── Universal policy synthesis
└── Full integration test
```

---

## Document History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-03-06 | Initial decisions (D1-D8) |
| 2.0 | 2026-03-09 | **Temporal Integration** — Added D9-D15 for orchestration, scaling to infinite servers |
| 2.1 | 2026-03-09 | **ZON Master DB** — Added D16 for cross-customer recursive learning |

### v2.1 Changes Summary
- Added **D16: ZON Master Experiments Database** — Cross-customer knowledge base
- Added **Recursive Learning Engine** architecture
- Added **ZONExperimentLoggerWorkflow** — Durable experiment logging
- Added **ZONRecursiveLearningWorkflow** — Weekly cross-customer synthesis
- Added **Privacy-preserving data flow** — Anonymization and aggregation rules
- Updated **Implementation Priority** with new phases

---

*These decisions form the foundation for ERAD Process implementation with Temporal orchestration.*
*See TEMPORAL_FOR_DUMMIES_ERAD_EDITION.md for detailed Temporal patterns.*
*D16 enables ZON's competitive moat: network effects from cross-customer learning.*
