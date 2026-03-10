# Temporal for Dummies: ERAD Edition
## The Comprehensive Guide to Durable Workflow Orchestration for Server Optimization at Military-Grade Scale

**Version 1.0 | March 2026**

**Target Audience**: Intermediate Temporal users deploying to tens of thousands of servers across multiple data centers

**Language Focus**: Python SDK

---

# Table of Contents

## Part I: Setting the Stage
1. [Why Temporal for ERAD](#chapter-1-why-temporal-for-erad)
2. [The Mental Model: Thinking in Durable Executions](#chapter-2-the-mental-model)
3. [Architecture Overview for Large-Scale Deployments](#chapter-3-architecture-overview)

## Part II: Core Building Blocks
4. [Workflows: The Heart of Your System](#chapter-4-workflows)
5. [Activities: Where the Real Work Happens](#chapter-5-activities)
6. [Workers: Your Execution Fleet](#chapter-6-workers)

## Part III: Real-Time Control Plane
7. [Signals: Live Policy Injection](#chapter-7-signals)
8. [Queries: State Inspection Without Side Effects](#chapter-8-queries)
9. [Updates: Synchronous State Mutation](#chapter-9-updates)

## Part IV: Automated Operations
10. [Schedules: Recurring Workflows at Scale](#chapter-10-schedules)
11. [Durable Timers: Sleep for Days, Wake on Demand](#chapter-11-durable-timers)

## Part V: Hierarchical Orchestration
12. [Child Workflows: Fan-Out/Fan-In Patterns](#chapter-12-child-workflows)
13. [The Scatter-Gather Pattern](#chapter-13-scatter-gather)
14. [Continue-As-New: Eternal Workflows](#chapter-14-continue-as-new)

## Part VI: Safe Rollback
15. [The Saga Pattern: Distributed Transactions Done Right](#chapter-15-saga-pattern)
16. [Compensation Activities: Undoing What You Did](#chapter-16-compensation)
17. [Designing for Failure: Circuit Breakers and Guardrails](#chapter-17-designing-for-failure)

## Part VII: Safe Evolution
18. [Versioning Fundamentals: The Determinism Contract](#chapter-18-versioning-fundamentals)
19. [Patching: Branch Logic in Running Workflows](#chapter-19-patching)
20. [Worker Versioning: Blue-Green Deployments](#chapter-20-worker-versioning)

## Part VIII: Military-Grade Scale
21. [Scaling to 10,000+ Servers](#chapter-21-scaling-fundamentals)
22. [Worker Fleet Management](#chapter-22-worker-fleet)
23. [Performance Tuning: Slots, Pollers, and Caches](#chapter-23-performance-tuning)

## Part IX: Global Architecture
24. [Namespaces: Environment and Tenant Isolation](#chapter-24-namespaces)
25. [Multi-Cluster Replication](#chapter-25-multi-cluster)
26. [Cross-Datacenter Patterns](#chapter-26-cross-datacenter)

## Part X: ERAD Integration
27. [Mapping ERAD Phases to Temporal](#chapter-27-erad-mapping)
28. [Complete ERAD Workflow Examples](#chapter-28-erad-examples)
29. [Production Checklist](#chapter-29-production-checklist)

## Appendices
- [A: Python SDK Quick Reference](#appendix-a-python-reference)
- [B: Troubleshooting Guide](#appendix-b-troubleshooting)
- [C: Glossary](#appendix-c-glossary)

---

# Part I: Setting the Stage

---

# Chapter 1: Why Temporal for ERAD

## The Problem ERAD Solves

The ERAD (Evaluate-Recommend-Adapt-Discover) process orchestrates server optimization across potentially tens of thousands of servers. Each optimization involves:

1. **Evaluating** current server states via metrics collection
2. **Recommending** optimization actions based on learned policies
3. **Adapting** configurations in real-time
4. **Discovering** new patterns through A/B experimentation

Without proper orchestration, this becomes a nightmare of:
- Lost state on worker crashes
- Inconsistent rollbacks on failure
- No visibility into what's running where
- Manual intervention for every edge case

## Why Temporal is the Answer

Temporal provides **durable execution** — your code runs exactly as written, surviving:
- Worker crashes
- Network partitions
- Datacenter failovers
- Deployment updates

### The Key Insight

> **Your workflow code is your source of truth.** Temporal replays it deterministically from event history, so you write straightforward code that handles complex distributed scenarios.

### What This Means for ERAD

| ERAD Requirement | Temporal Solution |
|-----------------|-------------------|
| Periodic state discovery | Schedules with `ScheduleIntervalSpec` |
| Real-time policy updates | Signals to running workflows |
| Current state inspection | Queries without side effects |
| Hierarchical optimization | Child workflows (DC → Server → Action) |
| Safe rollback on failure | Saga pattern with compensation |
| Evolution without downtime | Workflow versioning with patching |
| Multi-datacenter deployment | Namespaces + multi-cluster replication |

---

# Chapter 2: The Mental Model

## Thinking in Durable Executions

### The Traditional Approach (Fragile)

```python
# ❌ Traditional approach - state lost on crash
async def optimize_server(server_id: str):
    state = await get_server_state(server_id)        # Crash here? Start over.
    decision = await compute_decision(state)          # Crash here? Lost state.
    await apply_optimization(server_id, decision)    # Crash here? Partial apply?
    await log_result(server_id, decision)            # Crash here? No audit trail.
```

### The Temporal Approach (Durable)

```python
# ✅ Temporal approach - survives any crash
@workflow.defn
class ServerOptimizationWorkflow:
    @workflow.run
    async def run(self, server_id: str) -> OptimizationResult:
        # Each activity is durably recorded
        state = await workflow.execute_activity(
            get_server_state,
            server_id,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        decision = await workflow.execute_activity(
            compute_decision,
            state,
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        await workflow.execute_activity(
            apply_optimization,
            args=[server_id, decision],
            start_to_close_timeout=timedelta(seconds=120),
        )
        
        return OptimizationResult(server_id=server_id, decision=decision)
```

### What Happens on Crash?

1. **Worker crashes after `get_server_state` completes**
   - Temporal has recorded the result in event history
   - New worker picks up the workflow
   - Replay skips the completed activity
   - Continues from `compute_decision`

2. **Worker crashes mid-`apply_optimization`**
   - Activity times out
   - Temporal retries according to retry policy
   - If activity was idempotent, no harm done

## The Determinism Contract

**CRITICAL**: Workflow code must be **deterministic**. Given the same input and history, it must produce the same commands.

### ✅ Safe in Workflows
```python
@workflow.run
async def run(self):
    # ✅ Temporal's deterministic random
    random_value = workflow.random().random()
    
    # ✅ Temporal's deterministic UUID
    unique_id = workflow.uuid4()
    
    # ✅ Temporal's deterministic time
    current_time = workflow.now()
    
    # ✅ Durable sleep
    await workflow.sleep(timedelta(hours=1))
    
    # ✅ Activity execution (non-deterministic code goes here)
    result = await workflow.execute_activity(my_activity, ...)
```

### ❌ Forbidden in Workflows
```python
@workflow.run
async def run(self):
    # ❌ Non-deterministic - different on replay
    import random
    value = random.random()
    
    # ❌ Non-deterministic - changes between runs
    import uuid
    id = uuid.uuid4()
    
    # ❌ Non-deterministic - time changes
    from datetime import datetime
    now = datetime.now()
    
    # ❌ Non-deterministic - external state
    import os
    value = os.environ.get("SOME_VAR")
    
    # ❌ Blocks the event loop
    import time
    time.sleep(1)
    
    # ❌ Direct I/O (use activities instead)
    async with aiohttp.ClientSession() as session:
        await session.get("https://api.example.com")
```

### The Golden Rule

> **Put all non-deterministic operations in Activities.** Workflows orchestrate; Activities execute.

---

# Chapter 3: Architecture Overview

## Temporal System Components

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TEMPORAL SERVICE                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐│
│  │   Frontend  │  │   History   │  │   Matching  │  │   Worker    ││
│  │   Service   │  │   Service   │  │   Service   │  │   Service   ││
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘│
│                              │                                      │
│                    ┌─────────┴─────────┐                           │
│                    │   Persistence     │                           │
│                    │   (PostgreSQL/    │                           │
│                    │   Cassandra/etc)  │                           │
│                    └───────────────────┘                           │
└─────────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
        ┌───────────▼───────────┐   ┌───▼───────────────────┐
        │    YOUR WORKERS       │   │    YOUR CLIENT APP    │
        │  ┌─────────────────┐  │   │  (FastAPI, etc.)      │
        │  │ Workflow Worker │  │   │                       │
        │  └─────────────────┘  │   │  client.start_workflow│
        │  ┌─────────────────┐  │   │  handle.signal(...)   │
        │  │ Activity Worker │  │   │  handle.query(...)    │
        │  └─────────────────┘  │   │                       │
        └───────────────────────┘   └───────────────────────┘
```

## ERAD-Specific Architecture

For the ERAD system at scale, we recommend this architecture:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           TEMPORAL CLOUD / SELF-HOSTED                       │
│                                                                              │
│   ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐     │
│   │ erad-prod        │    │ erad-staging     │    │ erad-dev         │     │
│   │ (Namespace)      │    │ (Namespace)      │    │ (Namespace)      │     │
│   └──────────────────┘    └──────────────────┘    └──────────────────┘     │
└─────────────────────────────────────────────────────────────────────────────┘
                    │                      │
    ┌───────────────┴───────────────┐      │
    │                               │      │
┌───▼─────────────┐    ┌───────────▼──────▼────────────────────────────────┐
│ TASK QUEUES     │    │                YOUR INFRASTRUCTURE                │
│                 │    │                                                   │
│ erad-discovery  │    │  ┌─────────────────────────────────────────────┐ │
│ erad-policy     │    │  │  DATACENTER A                               │ │
│ erad-optimizer  │    │  │  ┌─────────────┐  ┌─────────────┐          │ │
│ erad-experiment │    │  │  │  Workers    │  │  Workers    │          │ │
│                 │    │  │  │  (K8s Pod)  │  │  (K8s Pod)  │          │ │
└─────────────────┘    │  │  └─────────────┘  └─────────────┘          │ │
                       │  │         │                │                  │ │
                       │  │         └────────┬───────┘                  │ │
                       │  │                  │                          │ │
                       │  │  ┌───────────────▼───────────────┐         │ │
                       │  │  │       10,000+ SERVERS         │         │ │
                       │  │  │  ┌─────┐ ┌─────┐ ┌─────┐     │         │ │
                       │  │  │  │Probe│ │Probe│ │Probe│ ... │         │ │
                       │  │  │  └─────┘ └─────┘ └─────┘     │         │ │
                       │  │  └───────────────────────────────┘         │ │
                       │  └─────────────────────────────────────────────┘ │
                       │                                                   │
                       │  ┌─────────────────────────────────────────────┐ │
                       │  │  DATACENTER B (Similar structure)           │ │
                       │  └─────────────────────────────────────────────┘ │
                       └───────────────────────────────────────────────────┘
```

## Task Queue Strategy

For ERAD, we recommend separate task queues for different workflow types:

| Task Queue | Purpose | Worker Profile |
|-----------|---------|----------------|
| `erad-discovery` | State clustering, metric analysis | High CPU, moderate memory |
| `erad-policy` | Policy generation, decision making | Moderate CPU, high memory (for models) |
| `erad-optimizer` | Apply optimizations to servers | Low CPU, many concurrent connections |
| `erad-experiment` | A/B experiment coordination | Low resource, long-running |

---

# Part II: Core Building Blocks

---

# Chapter 4: Workflows

## Workflow Definition Basics

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow

# Always use dataclasses for inputs/outputs - they serialize cleanly
@dataclass
class ServerOptimizationInput:
    server_id: str
    optimization_goal: str  # "power_efficiency", "performance", etc.
    dry_run: bool = False

@dataclass
class ServerOptimizationOutput:
    server_id: str
    actions_taken: list[str]
    power_saved_watts: float
    status: str

@workflow.defn(name="server_optimization_v1")
class ServerOptimizationWorkflow:
    """Workflow to optimize a single server based on current state."""
    
    def __init__(self):
        # Instance variables for state that signals/queries can access
        self._current_phase = "initialized"
        self._actions_taken: list[str] = []
        self._cancelled = False
    
    @workflow.run
    async def run(self, input: ServerOptimizationInput) -> ServerOptimizationOutput:
        """Main workflow logic."""
        self._current_phase = "analyzing"
        
        # Step 1: Get current server state
        state = await workflow.execute_activity(
            get_server_state,
            input.server_id,
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=workflow.RetryPolicy(maximum_attempts=3),
        )
        
        # Check if cancelled (via signal)
        if self._cancelled:
            return ServerOptimizationOutput(
                server_id=input.server_id,
                actions_taken=[],
                power_saved_watts=0,
                status="cancelled",
            )
        
        self._current_phase = "deciding"
        
        # Step 2: Compute optimization decision
        decision = await workflow.execute_activity(
            compute_optimization_decision,
            args=[state, input.optimization_goal],
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        self._current_phase = "applying"
        
        # Step 3: Apply optimizations (unless dry run)
        if not input.dry_run:
            for action in decision.actions:
                result = await workflow.execute_activity(
                    apply_optimization_action,
                    args=[input.server_id, action],
                    start_to_close_timeout=timedelta(seconds=120),
                    heartbeat_timeout=timedelta(seconds=30),
                )
                self._actions_taken.append(action.name)
        
        self._current_phase = "complete"
        
        return ServerOptimizationOutput(
            server_id=input.server_id,
            actions_taken=self._actions_taken,
            power_saved_watts=decision.estimated_savings,
            status="success",
        )
    
    @workflow.signal
    async def cancel_optimization(self) -> None:
        """Signal to cancel the optimization mid-flight."""
        self._cancelled = True
        workflow.logger.info("Optimization cancelled via signal")
    
    @workflow.query
    def get_current_phase(self) -> str:
        """Query the current phase without affecting execution."""
        return self._current_phase
    
    @workflow.query
    def get_actions_taken(self) -> list[str]:
        """Query the actions taken so far."""
        return self._actions_taken.copy()
```

## Key Workflow Patterns

### Pattern 1: Wait for Condition

```python
@workflow.defn
class ApprovalWorkflow:
    def __init__(self):
        self._approved = False
        self._approver: str | None = None
    
    @workflow.run
    async def run(self, request_id: str) -> str:
        # Wait up to 24 hours for approval
        try:
            await workflow.wait_condition(
                lambda: self._approved,
                timeout=timedelta(hours=24),
            )
            return f"Approved by {self._approver}"
        except asyncio.TimeoutError:
            return "Approval timed out - auto-rejected"
    
    @workflow.signal
    def approve(self, approver_name: str) -> None:
        self._approved = True
        self._approver = approver_name
```

### Pattern 2: Polling with Backoff

```python
@workflow.defn
class WaitForServerReadyWorkflow:
    @workflow.run
    async def run(self, server_id: str) -> bool:
        max_attempts = 10
        
        for attempt in range(max_attempts):
            is_ready = await workflow.execute_activity(
                check_server_ready,
                server_id,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            if is_ready:
                return True
            
            # Exponential backoff with jitter
            wait_time = min(300, 10 * (2 ** attempt))
            await workflow.sleep(timedelta(seconds=wait_time))
        
        return False
```

### Pattern 3: Parallel Execution with asyncio.gather

```python
@workflow.defn
class ParallelOptimizationWorkflow:
    @workflow.run
    async def run(self, server_ids: list[str]) -> list[OptimizationResult]:
        # Execute optimizations in parallel (up to a limit)
        results = []
        batch_size = 10  # Limit concurrent executions
        
        for i in range(0, len(server_ids), batch_size):
            batch = server_ids[i:i + batch_size]
            
            # Create tasks for this batch
            tasks = [
                workflow.execute_activity(
                    optimize_single_server,
                    server_id,
                    start_to_close_timeout=timedelta(minutes=5),
                )
                for server_id in batch
            ]
            
            # Wait for all in batch
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for server_id, result in zip(batch, batch_results):
                if isinstance(result, Exception):
                    workflow.logger.error(f"Failed to optimize {server_id}: {result}")
                    results.append(OptimizationResult(
                        server_id=server_id,
                        status="failed",
                        error=str(result),
                    ))
                else:
                    results.append(result)
        
        return results
```

---

# Chapter 5: Activities

## Activity Definition Best Practices

```python
from temporalio import activity
from temporalio.exceptions import ApplicationError
from dataclasses import dataclass
import httpx
import asyncio

@dataclass
class ServerState:
    server_id: str
    cpu_percent: float
    memory_percent: float
    power_watts: float
    state_label: str  # "DEEP_IDLE", "IDLE", "NORMAL", "HYPER"

@activity.defn
async def get_server_state(server_id: str) -> ServerState:
    """
    Fetch current server state from the metrics database.
    
    This is an Activity because it performs I/O (database query).
    Activities can be retried, timed out, and heartbeat.
    """
    activity.logger.info(f"Fetching state for server {server_id}")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"http://metrics-service/servers/{server_id}/state",
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()
            
            return ServerState(
                server_id=server_id,
                cpu_percent=data["cpu_percent"],
                memory_percent=data["memory_percent"],
                power_watts=data["power_watts"],
                state_label=data["state_label"],
            )
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                # Non-retryable error - server doesn't exist
                raise ApplicationError(
                    f"Server {server_id} not found",
                    non_retryable=True,
                )
            raise  # Other errors are retryable
```

## Heartbeating for Long-Running Activities

```python
@activity.defn
async def apply_firmware_update(server_id: str, firmware_version: str) -> bool:
    """
    Apply firmware update - can take 10+ minutes.
    Heartbeat to show progress and allow cancellation.
    """
    activity.logger.info(f"Starting firmware update on {server_id}")
    
    # Start the update
    job_id = await _start_firmware_job(server_id, firmware_version)
    
    # Poll for completion, heartbeating progress
    while True:
        # Check for cancellation
        activity.heartbeat(f"Checking job {job_id}")
        
        status = await _check_firmware_job(job_id)
        
        if status == "complete":
            return True
        elif status == "failed":
            raise ApplicationError(f"Firmware update failed: {job_id}")
        
        # Wait before next check
        await asyncio.sleep(10)
```

## Idempotency: The Key to Reliable Activities

```python
@activity.defn
async def apply_power_limit(server_id: str, power_limit_watts: int) -> dict:
    """
    Apply a power limit to a server.
    
    IDEMPOTENT: Calling this multiple times with the same args
    produces the same result.
    """
    # Use idempotency key to prevent duplicate operations
    idempotency_key = f"power-limit-{server_id}-{power_limit_watts}"
    
    async with get_db_connection() as conn:
        # Check if already applied
        existing = await conn.fetchone(
            "SELECT * FROM applied_limits WHERE idempotency_key = $1",
            idempotency_key,
        )
        
        if existing:
            activity.logger.info(f"Power limit already applied: {idempotency_key}")
            return {"status": "already_applied", "applied_at": existing["applied_at"]}
        
        # Apply the limit
        await _apply_power_limit_to_server(server_id, power_limit_watts)
        
        # Record the application
        await conn.execute(
            """
            INSERT INTO applied_limits (idempotency_key, server_id, limit_watts, applied_at)
            VALUES ($1, $2, $3, NOW())
            """,
            idempotency_key, server_id, power_limit_watts,
        )
        
        return {"status": "applied", "applied_at": datetime.now().isoformat()}
```

---

# Chapter 6: Workers

## Basic Worker Setup

```python
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker

from workflows import (
    ServerOptimizationWorkflow,
    StateDiscoveryWorkflow,
    PolicyEvaluationWorkflow,
)
from activities import (
    get_server_state,
    compute_optimization_decision,
    apply_optimization_action,
)

async def main():
    # Connect to Temporal
    client = await Client.connect("localhost:7233")
    
    # Create worker
    worker = Worker(
        client,
        task_queue="erad-optimizer",
        workflows=[
            ServerOptimizationWorkflow,
            StateDiscoveryWorkflow,
            PolicyEvaluationWorkflow,
        ],
        activities=[
            get_server_state,
            compute_optimization_decision,
            apply_optimization_action,
        ],
    )
    
    print("Starting ERAD optimizer worker...")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())
```

## Production Worker with Tuning

```python
from temporalio.worker import Worker
from temporalio.worker.tuning import (
    WorkerTuner,
    ResourceBasedTunerConfig,
    ResourceBasedSlotSupplier,
    ResourceBasedSlotConfig,
    FixedSizeSlotSupplier,
    PollerBehaviorAutoscaling,
)

async def create_production_worker(client: Client) -> Worker:
    """
    Create a production-tuned worker for ERAD.
    
    Key tuning decisions:
    1. Fixed slots for workflows (predictable, low resource)
    2. Resource-based slots for activities (variable, may be heavy)
    3. Autoscaling pollers for efficiency
    """
    
    # Resource-based tuner config
    # Target 80% memory, 90% CPU utilization
    resource_config = ResourceBasedTunerConfig(
        target_memory_usage=0.8,
        target_cpu_usage=0.9,
    )
    
    # Create composite tuner
    tuner = WorkerTuner.create_composite(
        # Fixed slots for workflow tasks (they're lightweight)
        workflow_supplier=FixedSizeSlotSupplier(100),
        
        # Resource-based for activities (they do the heavy lifting)
        activity_supplier=ResourceBasedSlotSupplier(
            ResourceBasedSlotConfig(
                minimum_slots=10,
                maximum_slots=500,
                ramp_throttle=timedelta(milliseconds=50),
            ),
            resource_config,
        ),
        
        # Resource-based for local activities
        local_activity_supplier=ResourceBasedSlotSupplier(
            ResourceBasedSlotConfig(
                minimum_slots=5,
                maximum_slots=100,
            ),
            resource_config,
        ),
    )
    
    return Worker(
        client,
        task_queue="erad-optimizer",
        workflows=[...],
        activities=[...],
        tuner=tuner,
        
        # Autoscaling pollers for optimal throughput
        workflow_task_poller_behavior=PollerBehaviorAutoscaling(),
        activity_task_poller_behavior=PollerBehaviorAutoscaling(),
        
        # Cache settings for workflow replay efficiency
        max_cached_workflows=1000,
    )
```

## Worker Deployment Checklist

| Setting | Development | Production | Why |
|---------|------------|------------|-----|
| `max_cached_workflows` | 100 | 1000+ | More cache = fewer replays |
| Workflow slots | 10 | 100+ | Based on expected load |
| Activity slots | 10 | Resource-based | Adapt to workload |
| Poller behavior | Default | Autoscaling | Better throughput |
| Graceful shutdown | Optional | Required | Prevent stuck tasks |

---

# Part III: Real-Time Control Plane

---

# Chapter 7: Signals

## The Power of Signals

Signals let you inject information into running workflows. For ERAD, this means:
- **Live policy updates** without restarting workflows
- **Emergency stop** capabilities
- **Dynamic parameter adjustment**

## Signal Definition and Handling

```python
from dataclasses import dataclass
from temporalio import workflow

@dataclass
class PolicyUpdate:
    policy_version: str
    parameters: dict
    effective_immediately: bool = True

@workflow.defn
class ServerMonitoringWorkflow:
    """
    Long-running workflow that monitors a server and applies policies.
    Can receive policy updates via signals.
    """
    
    def __init__(self):
        self._current_policy: PolicyUpdate | None = None
        self._policy_updates: list[PolicyUpdate] = []
        self._should_stop = False
    
    @workflow.run
    async def run(self, server_id: str) -> str:
        workflow.logger.info(f"Starting monitoring for {server_id}")
        
        while not self._should_stop:
            # Check for policy updates
            if self._policy_updates:
                self._current_policy = self._policy_updates.pop(0)
                workflow.logger.info(
                    f"Applied policy update: {self._current_policy.policy_version}"
                )
            
            # Execute monitoring cycle with current policy
            await workflow.execute_activity(
                monitor_server,
                args=[server_id, self._current_policy],
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            # Wait before next cycle
            await workflow.sleep(timedelta(seconds=60))
        
        return f"Monitoring stopped for {server_id}"
    
    @workflow.signal
    async def update_policy(self, policy: PolicyUpdate) -> None:
        """
        Receive a policy update signal.
        
        Note: Signals can be async, allowing you to do work
        before the signal handler returns.
        """
        workflow.logger.info(f"Received policy update: {policy.policy_version}")
        
        if policy.effective_immediately:
            # Prepend to apply next cycle
            self._policy_updates.insert(0, policy)
        else:
            # Append to queue
            self._policy_updates.append(policy)
    
    @workflow.signal
    def stop_monitoring(self) -> None:
        """Signal to gracefully stop monitoring."""
        self._should_stop = True
```

## Sending Signals from Clients

```python
from temporalio.client import Client

async def update_server_policy(
    client: Client,
    workflow_id: str,
    new_policy: PolicyUpdate,
):
    """Send a policy update to a running monitoring workflow."""
    handle = client.get_workflow_handle(workflow_id)
    
    # Send the signal (fire-and-forget)
    await handle.signal(
        ServerMonitoringWorkflow.update_policy,
        new_policy,
    )
    
    print(f"Policy update sent to {workflow_id}")
```

## Signals at Scale: Batch Operations

When you need to signal thousands of workflows:

```python
async def broadcast_policy_update(
    client: Client,
    policy: PolicyUpdate,
    server_ids: list[str],
):
    """
    Broadcast a policy update to all server monitoring workflows.
    
    At scale, use batch operations or Temporal's Batch API.
    """
    # For moderate scale (100s of workflows)
    tasks = []
    for server_id in server_ids:
        workflow_id = f"monitoring-{server_id}"
        handle = client.get_workflow_handle(workflow_id)
        tasks.append(handle.signal(
            ServerMonitoringWorkflow.update_policy,
            policy,
        ))
    
    # Send all signals concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Count successes/failures
    successes = sum(1 for r in results if not isinstance(r, Exception))
    failures = len(results) - successes
    
    print(f"Policy broadcast: {successes} succeeded, {failures} failed")
```

## Signal Ordering Guarantees

**Important**: Signals are delivered in order per workflow, but not across workflows.

```python
# These signals to the SAME workflow are guaranteed to be delivered in order:
await handle.signal(Workflow.signal_a, "first")
await handle.signal(Workflow.signal_a, "second")  # Always after "first"

# These signals to DIFFERENT workflows have no ordering guarantee:
await handle1.signal(Workflow.signal_a, "to_server_1")
await handle2.signal(Workflow.signal_a, "to_server_2")  # Could arrive first!
```

## Anti-Patterns to Avoid

```python
# ❌ Don't do blocking I/O in signal handlers
@workflow.signal
async def bad_signal_handler(self, data: str) -> None:
    # This blocks the workflow and could cause timeouts
    async with aiohttp.ClientSession() as session:
        await session.post("http://api.example.com", json={"data": data})

# ✅ Instead, set state and let the main workflow handle it
@workflow.signal
async def good_signal_handler(self, data: str) -> None:
    self._pending_data.append(data)
    # Main workflow will pick this up and call an activity
```

---

# Chapter 8: Queries

## Queries: Read-Only State Inspection

Queries let you inspect workflow state without affecting execution. For ERAD:
- **Dashboard views** of current optimization status
- **Health checks** for monitoring systems
- **Debugging** production issues

## Query Definition

```python
@workflow.defn
class BatchOptimizationWorkflow:
    def __init__(self):
        self._total_servers = 0
        self._completed = 0
        self._failed = 0
        self._current_server: str | None = None
        self._errors: list[dict] = []
    
    @workflow.run
    async def run(self, server_ids: list[str]) -> BatchResult:
        self._total_servers = len(server_ids)
        
        for server_id in server_ids:
            self._current_server = server_id
            
            try:
                await workflow.execute_activity(
                    optimize_server,
                    server_id,
                    start_to_close_timeout=timedelta(minutes=5),
                )
                self._completed += 1
            except Exception as e:
                self._failed += 1
                self._errors.append({
                    "server_id": server_id,
                    "error": str(e),
                })
        
        self._current_server = None
        return BatchResult(
            completed=self._completed,
            failed=self._failed,
        )
    
    # Queries - MUST be synchronous (def, not async def)
    # MUST NOT modify state
    
    @workflow.query
    def get_progress(self) -> dict:
        """Get current progress."""
        return {
            "total": self._total_servers,
            "completed": self._completed,
            "failed": self._failed,
            "percent": (
                (self._completed + self._failed) / self._total_servers * 100
                if self._total_servers > 0 else 0
            ),
            "current_server": self._current_server,
        }
    
    @workflow.query
    def get_errors(self) -> list[dict]:
        """Get list of errors encountered."""
        return self._errors.copy()  # Return copy to prevent mutation
```

## Calling Queries from Clients

```python
async def get_batch_status(client: Client, workflow_id: str) -> dict:
    """Query the status of a batch optimization workflow."""
    handle = client.get_workflow_handle(workflow_id)
    
    # Query returns immediately with current state
    progress = await handle.query(BatchOptimizationWorkflow.get_progress)
    
    return progress
```

## Query Best Practices

### ✅ Do's

```python
@workflow.query
def get_status(self) -> str:
    # ✅ Return immutable data
    return self._status

@workflow.query
def get_items(self) -> list[str]:
    # ✅ Return a copy to prevent external mutation
    return self._items.copy()

@workflow.query
def get_stats(self) -> dict:
    # ✅ Compute derived values (fast, deterministic)
    return {
        "count": len(self._items),
        "has_errors": len(self._errors) > 0,
    }
```

### ❌ Don'ts

```python
@workflow.query
def bad_query_1(self) -> str:
    # ❌ Don't modify state in queries
    self._query_count += 1
    return self._status

@workflow.query
async def bad_query_2(self) -> str:
    # ❌ Queries CANNOT be async
    await workflow.execute_activity(...)
    return self._status

@workflow.query
def bad_query_3(self) -> str:
    # ❌ Don't do non-deterministic operations
    import random
    return random.choice(self._items)
```

---

# Chapter 9: Updates

## Updates: Synchronous State Mutation

Updates combine the best of signals and queries:
- Like signals, they can **modify workflow state**
- Like queries, they **return a value** to the caller

## Update Definition with Validation

```python
from temporalio.exceptions import ApplicationError

@dataclass
class OptimizationGoalUpdate:
    new_goal: str  # "power_efficiency", "performance", "cost"
    reason: str

@workflow.defn
class AdaptiveOptimizationWorkflow:
    def __init__(self):
        self._current_goal = "power_efficiency"
        self._goal_history: list[tuple[str, str, str]] = []
    
    @workflow.run
    async def run(self, server_id: str) -> str:
        while True:
            # Optimize based on current goal
            await workflow.execute_activity(
                optimize_for_goal,
                args=[server_id, self._current_goal],
                start_to_close_timeout=timedelta(minutes=5),
            )
            
            # Check if should continue
            if await self._should_stop():
                break
            
            await workflow.sleep(timedelta(minutes=15))
        
        return f"Optimization complete for {server_id}"
    
    @workflow.update
    async def change_goal(self, update: OptimizationGoalUpdate) -> str:
        """
        Change the optimization goal.
        
        Returns the previous goal for confirmation.
        """
        previous_goal = self._current_goal
        self._current_goal = update.new_goal
        self._goal_history.append((
            previous_goal,
            update.new_goal,
            update.reason,
        ))
        
        workflow.logger.info(
            f"Goal changed: {previous_goal} -> {update.new_goal} ({update.reason})"
        )
        
        return previous_goal
    
    @change_goal.validator
    def validate_goal_change(self, update: OptimizationGoalUpdate) -> None:
        """
        Validate the update BEFORE it's accepted.
        
        If validation fails, the update is rejected and
        NO event is written to history.
        """
        valid_goals = ["power_efficiency", "performance", "cost", "latency"]
        
        if update.new_goal not in valid_goals:
            raise ApplicationError(
                f"Invalid goal: {update.new_goal}. Valid: {valid_goals}",
                non_retryable=True,
            )
        
        if update.new_goal == self._current_goal:
            raise ApplicationError(
                f"Goal is already {update.new_goal}",
                non_retryable=True,
            )
    
    @workflow.query
    def get_goal_history(self) -> list[tuple[str, str, str]]:
        """Query the history of goal changes."""
        return self._goal_history.copy()
```

## Calling Updates from Clients

```python
async def change_server_goal(
    client: Client,
    workflow_id: str,
    new_goal: str,
    reason: str,
) -> str:
    """Change the optimization goal for a server."""
    handle = client.get_workflow_handle(workflow_id)
    
    try:
        # execute_update waits for the update to complete
        previous_goal = await handle.execute_update(
            AdaptiveOptimizationWorkflow.change_goal,
            OptimizationGoalUpdate(new_goal=new_goal, reason=reason),
        )
        return f"Changed from {previous_goal} to {new_goal}"
    except WorkflowUpdateFailedError as e:
        return f"Update failed: {e}"
```

## When to Use Each Message Type

| Need | Use | Why |
|------|-----|-----|
| Fire-and-forget state change | Signal | Don't need confirmation |
| Read-only state inspection | Query | No side effects |
| State change with confirmation | Update | Get return value |
| Long-running state change | Update (async) | Can execute activities |

---

# Part IV: Automated Operations

---

# Chapter 10: Schedules

## Schedules: The Modern Way to Run Recurring Workflows

For ERAD, schedules power:
- **Periodic state discovery** (every 30 seconds)
- **Daily model retraining**
- **Hourly policy evaluation**

## Creating Schedules

```python
from datetime import timedelta
from temporalio.client import (
    Client,
    Schedule,
    ScheduleActionStartWorkflow,
    ScheduleIntervalSpec,
    ScheduleSpec,
    ScheduleState,
)

async def create_state_discovery_schedule(client: Client, datacenter_id: str):
    """
    Create a schedule to run state discovery every 30 seconds.
    """
    schedule_id = f"state-discovery-{datacenter_id}"
    
    await client.create_schedule(
        schedule_id,
        Schedule(
            action=ScheduleActionStartWorkflow(
                StateDiscoveryWorkflow.run,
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
            state=ScheduleState(
                note=f"State discovery for datacenter {datacenter_id}",
            ),
        ),
    )
    
    print(f"Created schedule: {schedule_id}")
```

## Calendar-Based Schedules

```python
from temporalio.client import ScheduleCalendarSpec

async def create_daily_retraining_schedule(client: Client):
    """
    Create a schedule to run model retraining at 2 AM every day.
    """
    await client.create_schedule(
        "daily-model-retraining",
        Schedule(
            action=ScheduleActionStartWorkflow(
                ModelRetrainingWorkflow.run,
                ModelRetrainingInput(model_type="state_classifier"),
                id="model-retraining",
                task_queue="erad-policy",
            ),
            spec=ScheduleSpec(
                calendars=[
                    ScheduleCalendarSpec(
                        hour=[2],    # 2 AM
                        minute=[0],   # :00
                    ),
                ],
            ),
            state=ScheduleState(
                note="Daily state classifier retraining",
            ),
        ),
    )
```

## Managing Schedules at Scale

### List All Schedules

```python
async def list_all_schedules(client: Client) -> list[dict]:
    """List all schedules in the namespace."""
    schedules = []
    
    async for schedule in await client.list_schedules():
        schedules.append({
            "id": schedule.id,
            "is_running": schedule.info.num_actions > 0,
            "last_run": schedule.info.recent_actions[-1].actual_time
                        if schedule.info.recent_actions else None,
        })
    
    return schedules
```

### Pause/Resume Schedules

```python
async def pause_datacenter_discovery(client: Client, datacenter_id: str):
    """Pause state discovery for a datacenter (e.g., during maintenance)."""
    handle = client.get_schedule_handle(f"state-discovery-{datacenter_id}")
    await handle.pause(note="Paused for scheduled maintenance")

async def resume_datacenter_discovery(client: Client, datacenter_id: str):
    """Resume state discovery after maintenance."""
    handle = client.get_schedule_handle(f"state-discovery-{datacenter_id}")
    await handle.unpause(note="Maintenance complete, resuming")
```

### Update Schedule Parameters

```python
from temporalio.client import ScheduleUpdate, ScheduleUpdateInput

async def update_discovery_interval(
    client: Client,
    datacenter_id: str,
    new_interval_seconds: int,
):
    """Update the discovery interval for a datacenter."""
    handle = client.get_schedule_handle(f"state-discovery-{datacenter_id}")
    
    async def updater(input: ScheduleUpdateInput) -> ScheduleUpdate:
        schedule = input.description.schedule
        schedule.spec.intervals = [
            ScheduleIntervalSpec(every=timedelta(seconds=new_interval_seconds))
        ]
        return ScheduleUpdate(schedule=schedule)
    
    await handle.update(updater)
    print(f"Updated interval to {new_interval_seconds}s")
```

## Schedule Overlap Policies

What happens when a scheduled run is due but the previous run hasn't finished?

```python
from temporalio.client import ScheduleOverlapPolicy

await client.create_schedule(
    "long-running-analysis",
    Schedule(
        action=ScheduleActionStartWorkflow(...),
        spec=ScheduleSpec(
            intervals=[ScheduleIntervalSpec(every=timedelta(minutes=5))],
        ),
        policy=SchedulePolicy(
            # Options:
            # SKIP - Skip this run, wait for next scheduled time
            # BUFFER_ONE - Buffer one pending run
            # BUFFER_ALL - Buffer all pending runs
            # CANCEL_OTHER - Cancel running workflow, start new
            # TERMINATE_OTHER - Terminate running workflow, start new
            # ALLOW_ALL - Start new workflow even if previous running
            overlap=ScheduleOverlapPolicy.SKIP,
        ),
    ),
)
```

---

# Chapter 11: Durable Timers

## Sleep for Days, Wake Exactly When Needed

Temporal timers are **durable** — they survive worker crashes, deployments, and even datacenter failovers.

```python
@workflow.defn
class ScheduledMaintenanceWorkflow:
    @workflow.run
    async def run(
        self,
        server_id: str,
        maintenance_time: datetime,
    ) -> str:
        # Calculate sleep duration
        now = workflow.now()
        sleep_duration = maintenance_time - now
        
        if sleep_duration.total_seconds() > 0:
            workflow.logger.info(
                f"Sleeping until maintenance time: {maintenance_time}"
            )
            
            # This sleep is DURABLE — survives crashes
            await workflow.sleep(sleep_duration)
        
        # Execute maintenance
        result = await workflow.execute_activity(
            perform_maintenance,
            server_id,
            start_to_close_timeout=timedelta(hours=1),
        )
        
        return f"Maintenance completed: {result}"
```

## Updatable Timers

```python
@workflow.defn
class WatchdogWorkflow:
    """
    Workflow that can be "pet" to reset its timer.
    If not pet within the timeout, it takes action.
    """
    
    def __init__(self):
        self._last_heartbeat = None
        self._timeout = timedelta(minutes=5)
    
    @workflow.run
    async def run(self, server_id: str) -> str:
        self._last_heartbeat = workflow.now()
        
        while True:
            # Wait until timeout or heartbeat
            try:
                await workflow.wait_condition(
                    lambda: self._needs_reset(),
                    timeout=self._timeout,
                )
                # Heartbeat received, reset
                self._last_heartbeat = workflow.now()
            except asyncio.TimeoutError:
                # No heartbeat — take action!
                await workflow.execute_activity(
                    alert_server_unresponsive,
                    server_id,
                    start_to_close_timeout=timedelta(seconds=30),
                )
    
    def _needs_reset(self) -> bool:
        return workflow.now() - self._last_heartbeat < timedelta(seconds=1)
    
    @workflow.signal
    def heartbeat(self) -> None:
        """Pet the watchdog to reset the timer."""
        self._last_heartbeat = workflow.now()
```

---

# Part V: Hierarchical Orchestration

---

# Chapter 12: Child Workflows

## When to Use Child Workflows

Child workflows are useful when:
1. **Different task queues**: Child runs on specialized workers
2. **Independent lifecycle**: Child can outlive parent
3. **Cleaner organization**: Break large workflows into manageable pieces
4. **Different retry/timeout needs**: Child has its own settings

## Basic Child Workflow Pattern

```python
from temporalio import workflow
from temporalio.common import WorkflowIDReusePolicy

@workflow.defn
class ServerOptimizationWorkflow:
    @workflow.run
    async def run(self, server_id: str) -> OptimizationResult:
        return await workflow.execute_activity(...)

@workflow.defn
class DatacenterOptimizationWorkflow:
    """
    Parent workflow that coordinates optimization across all servers
    in a datacenter using child workflows.
    """
    
    @workflow.run
    async def run(self, datacenter_id: str) -> DatacenterResult:
        # Get list of servers
        servers = await workflow.execute_activity(
            get_datacenter_servers,
            datacenter_id,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        results = []
        
        for server_id in servers:
            # Execute child workflow
            result = await workflow.execute_child_workflow(
                ServerOptimizationWorkflow.run,
                server_id,
                id=f"optimize-{server_id}",
                task_queue="erad-optimizer",
                execution_timeout=timedelta(minutes=30),
                id_reuse_policy=WorkflowIDReusePolicy.ALLOW_DUPLICATE,
            )
            results.append(result)
        
        return DatacenterResult(
            datacenter_id=datacenter_id,
            server_results=results,
        )
```

## Parallel Child Workflows (Fan-Out)

```python
@workflow.defn
class ParallelDatacenterOptimizationWorkflow:
    @workflow.run
    async def run(self, datacenter_id: str) -> DatacenterResult:
        servers = await workflow.execute_activity(
            get_datacenter_servers,
            datacenter_id,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # Start all child workflows
        handles = []
        for server_id in servers:
            handle = await workflow.start_child_workflow(
                ServerOptimizationWorkflow.run,
                server_id,
                id=f"optimize-{server_id}",
            )
            handles.append((server_id, handle))
        
        # Wait for all to complete (fan-in)
        results = []
        for server_id, handle in handles:
            try:
                result = await handle
                results.append(result)
            except ChildWorkflowError as e:
                workflow.logger.error(f"Child failed for {server_id}: {e}")
                results.append(OptimizationResult(
                    server_id=server_id,
                    status="failed",
                    error=str(e),
                ))
        
        return DatacenterResult(
            datacenter_id=datacenter_id,
            server_results=results,
        )
```

## Parent Close Policies

What happens to children when parent completes or fails?

```python
from temporalio.workflow import ParentClosePolicy

# ABANDON: Children continue running after parent closes
handle = await workflow.start_child_workflow(
    LongRunningChildWorkflow.run,
    args,
    parent_close_policy=ParentClosePolicy.ABANDON,
)

# TERMINATE: Children are terminated when parent closes
handle = await workflow.start_child_workflow(
    CleanupChildWorkflow.run,
    args,
    parent_close_policy=ParentClosePolicy.TERMINATE,
)

# REQUEST_CANCEL: Children receive cancellation request (can handle gracefully)
handle = await workflow.start_child_workflow(
    GracefulChildWorkflow.run,
    args,
    parent_close_policy=ParentClosePolicy.REQUEST_CANCEL,
)
```

---

# Chapter 13: The Scatter-Gather Pattern

## Pattern Overview

Scatter-Gather is essential for ERAD's hierarchical optimization:

```
                    ┌─────────────────────┐
                    │   Global Optimizer  │
                    │   (Scatter-Gather)  │
                    └─────────┬───────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼
      ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
      │  Datacenter A │ │  Datacenter B │ │  Datacenter C │
      │  (Child WF)   │ │  (Child WF)   │ │  (Child WF)   │
      └───────┬───────┘ └───────┬───────┘ └───────┬───────┘
              │                 │                 │
       ┌──────┼──────┐   ┌──────┼──────┐   ┌──────┼──────┐
       ▼      ▼      ▼   ▼      ▼      ▼   ▼      ▼      ▼
     [Srv] [Srv] [Srv] [Srv] [Srv] [Srv] [Srv] [Srv] [Srv]
```

## Complete Implementation

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow
from temporalio.exceptions import ChildWorkflowError
import asyncio

@dataclass
class ScatterGatherInput:
    task_type: str
    parameters: dict
    datacenter_ids: list[str]
    timeout_per_child_seconds: int = 300

@dataclass
class ChildResult:
    datacenter_id: str
    status: str
    data: dict | None
    error: str | None

@dataclass
class ScatterGatherResult:
    total: int
    succeeded: int
    failed: int
    results: list[ChildResult]

@workflow.defn
class ScatterGatherWorkflow:
    """
    Coordinates parallel execution across multiple datacenters.
    Gathers all results, handles partial failures gracefully.
    """
    
    def __init__(self):
        self._completed = 0
        self._failed = 0
        self._total = 0
    
    @workflow.run
    async def run(self, input: ScatterGatherInput) -> ScatterGatherResult:
        self._total = len(input.datacenter_ids)
        
        # SCATTER: Start all child workflows
        handles = []
        for dc_id in input.datacenter_ids:
            handle = await workflow.start_child_workflow(
                DatacenterTaskWorkflow.run,
                DatacenterTaskInput(
                    datacenter_id=dc_id,
                    task_type=input.task_type,
                    parameters=input.parameters,
                ),
                id=f"dc-task-{dc_id}-{workflow.info().workflow_id[:8]}",
                execution_timeout=timedelta(seconds=input.timeout_per_child_seconds),
                # Children continue even if parent is cancelled
                parent_close_policy=workflow.ParentClosePolicy.ABANDON,
            )
            handles.append((dc_id, handle))
        
        # GATHER: Collect all results
        results = []
        
        for dc_id, handle in handles:
            try:
                result = await handle
                self._completed += 1
                results.append(ChildResult(
                    datacenter_id=dc_id,
                    status="success",
                    data=result.data,
                    error=None,
                ))
            except ChildWorkflowError as e:
                self._failed += 1
                results.append(ChildResult(
                    datacenter_id=dc_id,
                    status="failed",
                    data=None,
                    error=str(e),
                ))
        
        return ScatterGatherResult(
            total=self._total,
            succeeded=self._completed,
            failed=self._failed,
            results=results,
        )
    
    @workflow.query
    def get_progress(self) -> dict:
        return {
            "total": self._total,
            "completed": self._completed,
            "failed": self._failed,
            "in_progress": self._total - self._completed - self._failed,
        }
```

---

# Chapter 14: Continue-As-New

## Why Continue-As-New Exists

Temporal workflows have limits:
- **Event History**: Max ~50K events
- **Payload Size**: Max 2MB per event
- **Memory**: Workflow state accumulates

For eternal workflows (like server monitoring), use `continue_as_new` to start fresh.

## Basic Continue-As-New

```python
@dataclass
class MonitoringState:
    """State that persists across continue-as-new."""
    server_id: str
    total_cycles: int
    errors_encountered: int
    current_policy_version: str

@workflow.defn
class EternalMonitoringWorkflow:
    """
    Workflow that monitors forever, using continue-as-new
    to prevent unbounded history growth.
    """
    
    @workflow.run
    async def run(self, state: MonitoringState) -> str:
        cycles_this_run = 0
        max_cycles_per_run = 1000  # Continue-as-new after 1000 cycles
        
        while cycles_this_run < max_cycles_per_run:
            # Check if continue-as-new is suggested by Temporal
            if workflow.info().is_continue_as_new_suggested():
                workflow.logger.info("Continue-as-new suggested, breaking early")
                break
            
            # Execute monitoring cycle
            try:
                await workflow.execute_activity(
                    monitor_server,
                    state.server_id,
                    start_to_close_timeout=timedelta(seconds=30),
                )
            except Exception as e:
                state.errors_encountered += 1
                workflow.logger.error(f"Monitoring error: {e}")
            
            cycles_this_run += 1
            state.total_cycles += 1
            
            # Wait before next cycle
            await workflow.sleep(timedelta(seconds=60))
        
        # Continue-as-new with updated state
        workflow.continue_as_new(state)
```

## Continue-As-New with Message Handlers

**Critical**: Wait for all handlers to finish before continue-as-new!

```python
@workflow.defn
class MonitoringWithSignalsWorkflow:
    def __init__(self):
        self._pending_commands: list[str] = []
    
    @workflow.run
    async def run(self, state: MonitoringState) -> str:
        cycles = 0
        
        while cycles < 1000:
            # Process pending commands
            while self._pending_commands:
                cmd = self._pending_commands.pop(0)
                await self._process_command(cmd)
            
            # Monitor
            await workflow.execute_activity(
                monitor_server,
                state.server_id,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            cycles += 1
            await workflow.sleep(timedelta(seconds=60))
        
        # CRITICAL: Wait for all handlers to finish
        await workflow.wait_condition(workflow.all_handlers_finished)
        
        # Now safe to continue-as-new
        workflow.continue_as_new(state)
    
    @workflow.signal
    async def add_command(self, command: str) -> None:
        self._pending_commands.append(command)
```

---

# Part VI: Safe Rollback

---

# Chapter 15: The Saga Pattern

## What is a Saga?

A Saga is a sequence of transactions where:
1. Each transaction has a **compensating action**
2. If any step fails, **previous steps are undone in reverse order**
3. The system reaches a **consistent state** even on failure

## ERAD Saga Example

```
┌──────────────────────────────────────────────────────────────────┐
│                    Server Optimization Saga                       │
├──────────────────────────────────────────────────────────────────┤
│  Step 1: Reserve optimization slot                               │
│          Compensate: Release optimization slot                   │
│                                                                   │
│  Step 2: Apply power limit                                       │
│          Compensate: Restore original power limit                │
│                                                                   │
│  Step 3: Migrate workloads                                       │
│          Compensate: Migrate workloads back                      │
│                                                                   │
│  Step 4: Update configuration                                    │
│          Compensate: Restore original configuration              │
│                                                                   │
│  Step 5: Verify optimization                                     │
│          Compensate: (none - read-only)                          │
└──────────────────────────────────────────────────────────────────┘
```

## Saga Implementation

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
    compensation_data: dict | None = None

@dataclass
class OptimizationSagaInput:
    server_id: str
    new_power_limit_watts: int
    new_cpu_governor: str

@workflow.defn
class OptimizationSagaWorkflow:
    """
    Saga workflow for server optimization.
    If any step fails, all previous steps are compensated.
    """
    
    def __init__(self):
        self._steps: list[SagaStep] = []
        self._failed = False
        self._failure_reason: str | None = None
    
    @workflow.run
    async def run(self, input: OptimizationSagaInput) -> dict:
        try:
            # Step 1: Reserve slot
            await self._execute_step(
                "reserve_slot",
                reserve_optimization_slot,
                input.server_id,
            )
            
            # Step 2: Get current state (for rollback)
            original_state = await workflow.execute_activity(
                get_server_state,
                input.server_id,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            # Step 3: Apply power limit
            await self._execute_step(
                "apply_power_limit",
                apply_power_limit,
                args=[input.server_id, input.new_power_limit_watts],
                compensation_activity=restore_power_limit,
                compensation_args=[input.server_id, original_state.power_limit],
            )
            
            # Step 4: Change CPU governor
            await self._execute_step(
                "change_cpu_governor",
                change_cpu_governor,
                args=[input.server_id, input.new_cpu_governor],
                compensation_activity=change_cpu_governor,
                compensation_args=[input.server_id, original_state.cpu_governor],
            )
            
            # Step 5: Verify (no compensation needed)
            verification = await workflow.execute_activity(
                verify_optimization,
                input.server_id,
                start_to_close_timeout=timedelta(seconds=60),
            )
            
            if not verification.success:
                raise Exception(f"Verification failed: {verification.reason}")
            
            # Success! Release slot
            await workflow.execute_activity(
                release_optimization_slot,
                input.server_id,
                start_to_close_timeout=timedelta(seconds=30),
            )
            
            return {
                "status": "success",
                "server_id": input.server_id,
                "steps_completed": len(self._steps),
            }
            
        except Exception as e:
            self._failed = True
            self._failure_reason = str(e)
            
            # COMPENSATE in reverse order
            await self._compensate()
            
            return {
                "status": "rolled_back",
                "server_id": input.server_id,
                "failure_reason": self._failure_reason,
                "steps_compensated": len([s for s in self._steps if s.completed]),
            }
    
    async def _execute_step(
        self,
        name: str,
        activity_fn,
        *args,
        compensation_activity=None,
        compensation_args=None,
        **kwargs,
    ):
        """Execute a saga step and record for potential compensation."""
        step = SagaStep(
            name=name,
            compensation_data={
                "activity": compensation_activity,
                "args": compensation_args,
            } if compensation_activity else None,
        )
        self._steps.append(step)
        
        # Execute the step
        result = await workflow.execute_activity(
            activity_fn,
            *args,
            start_to_close_timeout=timedelta(seconds=60),
            **kwargs,
        )
        
        step.completed = True
        return result
    
    async def _compensate(self):
        """Compensate all completed steps in reverse order."""
        workflow.logger.info("Starting compensation...")
        
        # Reverse order
        for step in reversed(self._steps):
            if step.completed and step.compensation_data:
                comp_activity = step.compensation_data["activity"]
                comp_args = step.compensation_data["args"]
                
                if comp_activity:
                    try:
                        workflow.logger.info(f"Compensating step: {step.name}")
                        await workflow.execute_activity(
                            comp_activity,
                            *comp_args if comp_args else [],
                            start_to_close_timeout=timedelta(seconds=60),
                        )
                    except Exception as e:
                        # Log but continue - must attempt all compensations
                        workflow.logger.error(
                            f"Compensation failed for {step.name}: {e}"
                        )
        
        # Always release slot
        await workflow.execute_activity(
            release_optimization_slot,
            self._steps[0].compensation_data.get("server_id") if self._steps else "unknown",
            start_to_close_timeout=timedelta(seconds=30),
        )
    
    @workflow.query
    def get_saga_status(self) -> dict:
        return {
            "steps": [
                {"name": s.name, "completed": s.completed}
                for s in self._steps
            ],
            "failed": self._failed,
            "failure_reason": self._failure_reason,
        }
```

---

# Chapter 16: Compensation Activities

## Designing Idempotent Compensations

Compensations might be retried. They MUST be idempotent.

```python
@activity.defn
async def restore_power_limit(
    server_id: str,
    original_limit_watts: int,
) -> dict:
    """
    Restore power limit - IDEMPOTENT.
    
    Can be called multiple times safely.
    """
    # Use idempotency key
    idempotency_key = f"restore-power-{server_id}-{original_limit_watts}"
    
    async with get_db_connection() as conn:
        # Check if already restored
        existing = await conn.fetchone(
            """
            SELECT * FROM power_limit_changes
            WHERE idempotency_key = $1 AND operation = 'restore'
            """,
            idempotency_key,
        )
        
        if existing:
            activity.logger.info(f"Power limit already restored: {idempotency_key}")
            return {
                "status": "already_restored",
                "restored_at": existing["created_at"].isoformat(),
            }
        
        # Get current limit
        current = await _get_current_power_limit(server_id)
        
        if current == original_limit_watts:
            activity.logger.info(f"Power limit already at original: {original_limit_watts}W")
            return {"status": "no_change_needed"}
        
        # Apply restoration
        await _apply_power_limit(server_id, original_limit_watts)
        
        # Record the restoration
        await conn.execute(
            """
            INSERT INTO power_limit_changes
            (idempotency_key, server_id, operation, old_value, new_value, created_at)
            VALUES ($1, $2, 'restore', $3, $4, NOW())
            """,
            idempotency_key, server_id, current, original_limit_watts,
        )
        
        return {
            "status": "restored",
            "from_watts": current,
            "to_watts": original_limit_watts,
        }
```

---

# Chapter 17: Designing for Failure

## Circuit Breaker Pattern

```python
@dataclass
class CircuitBreakerState:
    failure_count: int = 0
    last_failure_time: datetime | None = None
    state: str = "closed"  # closed, open, half_open

@workflow.defn
class ResilientOptimizationWorkflow:
    def __init__(self):
        self._circuit_breaker = CircuitBreakerState()
        self._failure_threshold = 5
        self._recovery_timeout = timedelta(minutes=5)
    
    @workflow.run
    async def run(self, server_id: str) -> dict:
        while True:
            # Check circuit breaker
            if self._circuit_breaker.state == "open":
                time_since_failure = workflow.now() - self._circuit_breaker.last_failure_time
                
                if time_since_failure > self._recovery_timeout:
                    # Try half-open
                    self._circuit_breaker.state = "half_open"
                else:
                    # Still open, skip
                    await workflow.sleep(timedelta(seconds=30))
                    continue
            
            try:
                await workflow.execute_activity(
                    optimize_server,
                    server_id,
                    start_to_close_timeout=timedelta(minutes=5),
                )
                
                # Success - reset circuit breaker
                self._circuit_breaker.failure_count = 0
                self._circuit_breaker.state = "closed"
                
            except Exception as e:
                self._circuit_breaker.failure_count += 1
                self._circuit_breaker.last_failure_time = workflow.now()
                
                if self._circuit_breaker.failure_count >= self._failure_threshold:
                    self._circuit_breaker.state = "open"
                    workflow.logger.warning(
                        f"Circuit breaker opened after {self._failure_threshold} failures"
                    )
            
            await workflow.sleep(timedelta(minutes=1))
    
    @workflow.query
    def get_circuit_breaker_state(self) -> dict:
        return {
            "state": self._circuit_breaker.state,
            "failure_count": self._circuit_breaker.failure_count,
            "last_failure": (
                self._circuit_breaker.last_failure_time.isoformat()
                if self._circuit_breaker.last_failure_time else None
            ),
        }
```

---

# Part VII: Safe Evolution

---

# Chapter 18: Versioning Fundamentals

## The Determinism Contract (Revisited)

When you change workflow code, existing running workflows might break on replay. This happens because:

1. Workflow was started with code version A
2. You deploy code version B
3. Workflow needs to replay (worker crash, cache eviction, etc.)
4. Replay using version B produces different commands than version A
5. **NON-DETERMINISM ERROR** — workflow fails

## Safe Changes (No Versioning Needed)

These changes are always safe:

```python
# ✅ Adding new logging
workflow.logger.info("New log message")

# ✅ Changing activity timeouts (for new executions)
# Only affects activities that haven't started yet

# ✅ Adding new signal/query handlers
@workflow.signal
def new_signal_handler(self, data: str) -> None:
    pass

# ✅ Changing code after workflow.execute_activity returns
# (only affects future executions)
```

## Unsafe Changes (Require Versioning)

These changes REQUIRE versioning:

```python
# ❌ Changing activity order
# Before:
await workflow.execute_activity(activity_a, ...)
await workflow.execute_activity(activity_b, ...)

# After (BREAKING):
await workflow.execute_activity(activity_b, ...)  # Swapped!
await workflow.execute_activity(activity_a, ...)

# ❌ Adding new activity calls
# Before:
await workflow.execute_activity(activity_a, ...)

# After (BREAKING):
await workflow.execute_activity(activity_a, ...)
await workflow.execute_activity(new_activity, ...)  # Added!

# ❌ Changing activity names
# Before:
await workflow.execute_activity(old_name, ...)

# After (BREAKING):
await workflow.execute_activity(new_name, ...)  # Renamed!

# ❌ Changing timers
# Before:
await workflow.sleep(timedelta(hours=1))

# After (BREAKING):
await workflow.sleep(timedelta(hours=2))  # Changed duration!
```

---

# Chapter 19: Patching

## The `patched()` Function

Use `workflow.patched()` to safely evolve workflow code:

```python
@workflow.defn
class EvolvingWorkflow:
    @workflow.run
    async def run(self, server_id: str) -> str:
        # Original code path
        state = await workflow.execute_activity(
            get_server_state,
            server_id,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # NEW: Add analysis step (safely)
        if workflow.patched("add-analysis-step"):
            # New workflows will execute this
            analysis = await workflow.execute_activity(
                analyze_server_state,
                state,
                start_to_close_timeout=timedelta(seconds=60),
            )
        else:
            # Old workflows skip this (during replay)
            analysis = None
        
        # Continue with rest of workflow
        decision = await workflow.execute_activity(
            compute_decision,
            args=[state, analysis],
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        return decision
```

## How Patching Works

1. **New workflow execution**: `patched("add-analysis-step")` returns `True`, records a marker
2. **Old workflow replay (no marker)**: `patched()` returns `False`, skips new code
3. **Old workflow replay (has marker)**: `patched()` returns `True`, executes new code

## Deprecating Patches

Once all old workflows have completed, deprecate the patch:

```python
@workflow.defn
class EvolvingWorkflow:
    @workflow.run
    async def run(self, server_id: str) -> str:
        state = await workflow.execute_activity(
            get_server_state,
            server_id,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        # Patch is deprecated - new code is now standard
        workflow.deprecate_patch("add-analysis-step")
        
        # All workflows now execute this
        analysis = await workflow.execute_activity(
            analyze_server_state,
            state,
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        decision = await workflow.execute_activity(
            compute_decision,
            args=[state, analysis],
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        return decision
```

## Patch Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PATCH LIFECYCLE                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Stage 1: INTRODUCE PATCH                                                   │
│  ───────────────────────                                                    │
│  if workflow.patched("my-change"):                                          │
│      # New code path                                                        │
│  else:                                                                      │
│      # Old code path                                                        │
│                                                                              │
│  Deploy, wait for all workflows started BEFORE this deploy to complete      │
│                                                                              │
│  ────────────────────────────────────────────────────────────────────────── │
│                                                                              │
│  Stage 2: DEPRECATE PATCH                                                   │
│  ────────────────────────                                                   │
│  workflow.deprecate_patch("my-change")                                      │
│  # New code path only (old code removed)                                    │
│                                                                              │
│  Deploy, wait for all workflows started BEFORE Stage 1 to complete          │
│                                                                              │
│  ────────────────────────────────────────────────────────────────────────── │
│                                                                              │
│  Stage 3: REMOVE PATCH                                                      │
│  ───────────────────────                                                    │
│  # Remove deprecate_patch call                                              │
│  # Just the new code                                                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# Chapter 20: Worker Versioning

## Build ID-Based Versioning

For complex changes, use Worker Versioning to run different code versions side-by-side:

```python
from temporalio.worker import Worker
from temporalio.worker.workflow_sandbox import (
    SandboxedWorkflowRunner,
    RestrictedWorkflowAccessError,
)

async def create_versioned_worker(client: Client, build_id: str) -> Worker:
    """
    Create a worker with a specific build ID.
    
    Different build IDs can run different workflow code.
    """
    return Worker(
        client,
        task_queue="erad-optimizer",
        workflows=[ServerOptimizationWorkflow],
        activities=[...],
        build_id=build_id,
        use_worker_versioning=True,
    )
```

## Deployment Strategy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    BLUE-GREEN DEPLOYMENT WITH VERSIONING                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Phase 1: Deploy new workers (build_id="v2")                                │
│           Old workers (build_id="v1") still running                         │
│           New workflows → v2 workers                                        │
│           Existing workflows → v1 workers                                   │
│                                                                              │
│  Phase 2: Wait for v1 workflows to complete                                 │
│           Monitor: temporal workflow list --query "BuildIds='v1'"           │
│                                                                              │
│  Phase 3: Scale down v1 workers                                             │
│           All traffic now on v2                                             │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# Part VIII: Military-Grade Scale

---

# Chapter 21: Scaling to 10,000+ Servers

## Architecture for Scale

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ERAD AT SCALE (10K+ SERVERS)                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  TEMPORAL CLOUD                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐ │
│  │  Namespace: erad-prod                                                  │ │
│  │  - Actions/sec limit: 10,000 (request increase for more)              │ │
│  │  - Retention: 30 days                                                  │ │
│  │  - Search Attributes: server_id, datacenter_id, state, goal           │ │
│  └───────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│  TASK QUEUE ARCHITECTURE                                                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │ erad-discovery  │  │ erad-policy     │  │ erad-optimizer  │            │
│  │ (30s cycles)    │  │ (decisions)     │  │ (apply changes) │            │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘            │
│           │                    │                    │                       │
│  ┌────────▼────────┐  ┌────────▼────────┐  ┌────────▼────────┐            │
│  │ 10 Workers      │  │ 5 Workers       │  │ 20 Workers      │            │
│  │ (CPU-heavy)     │  │ (Memory-heavy)  │  │ (I/O-heavy)     │            │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘            │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Key Scaling Patterns

### 1. One Workflow Per Server (Entity Pattern)

```python
async def ensure_server_workflow_exists(
    client: Client,
    server_id: str,
) -> str:
    """
    Start or get existing monitoring workflow for a server.
    Uses workflow ID to ensure exactly one per server.
    """
    workflow_id = f"server-monitor-{server_id}"
    
    try:
        # Try to start (will fail if already exists)
        handle = await client.start_workflow(
            ServerMonitoringWorkflow.run,
            server_id,
            id=workflow_id,
            task_queue="erad-optimizer",
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
        )
        return f"Started new workflow: {workflow_id}"
    except WorkflowAlreadyStartedError:
        return f"Workflow already exists: {workflow_id}"
```

### 2. Batched Operations

```python
@workflow.defn
class BatchedDiscoveryWorkflow:
    """
    Process servers in batches to avoid overwhelming the system.
    """
    
    @workflow.run
    async def run(self, datacenter_id: str) -> BatchResult:
        # Get all servers
        servers = await workflow.execute_activity(
            get_datacenter_servers,
            datacenter_id,
            start_to_close_timeout=timedelta(seconds=30),
        )
        
        batch_size = 100
        results = []
        
        for i in range(0, len(servers), batch_size):
            batch = servers[i:i + batch_size]
            
            # Process batch with controlled concurrency
            batch_results = await workflow.execute_activity(
                process_server_batch,
                batch,
                start_to_close_timeout=timedelta(minutes=5),
            )
            
            results.extend(batch_results)
            
            # Brief pause between batches
            await workflow.sleep(timedelta(seconds=1))
        
        return BatchResult(
            total=len(servers),
            processed=len(results),
        )
```

### 3. Task Queue Partitioning

```python
def get_task_queue_for_server(server_id: str, num_partitions: int = 10) -> str:
    """
    Distribute servers across multiple task queues for better load distribution.
    """
    partition = hash(server_id) % num_partitions
    return f"erad-optimizer-{partition}"
```

---

# Chapter 22: Worker Fleet Management

## Kubernetes Deployment

```yaml
# worker-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: erad-optimizer-worker
spec:
  replicas: 20
  selector:
    matchLabels:
      app: erad-optimizer-worker
  template:
    metadata:
      labels:
        app: erad-optimizer-worker
    spec:
      containers:
      - name: worker
        image: your-registry/erad-worker:v1.2.3
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        env:
        - name: TEMPORAL_ADDRESS
          value: "your-namespace.tmprl.cloud:7233"
        - name: TASK_QUEUE
          value: "erad-optimizer"
        - name: WORKER_BUILD_ID
          value: "v1.2.3"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 5
```

## Graceful Shutdown

```python
import signal
import asyncio
from temporalio.worker import Worker

class WorkerManager:
    def __init__(self):
        self._workers: list[Worker] = []
        self._shutdown_event = asyncio.Event()
    
    async def run(self):
        # Setup signal handlers
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._handle_shutdown)
        
        # Create workers
        client = await Client.connect(...)
        
        for i in range(3):
            worker = Worker(
                client,
                task_queue=f"erad-optimizer-{i}",
                workflows=[...],
                activities=[...],
            )
            self._workers.append(worker)
        
        # Run workers
        try:
            await asyncio.gather(*[w.run() for w in self._workers])
        except asyncio.CancelledError:
            pass
    
    def _handle_shutdown(self):
        print("Shutdown signal received, gracefully stopping workers...")
        
        # Request shutdown for all workers
        for worker in self._workers:
            worker.shutdown()
        
        self._shutdown_event.set()

if __name__ == "__main__":
    manager = WorkerManager()
    asyncio.run(manager.run())
```

---

# Chapter 23: Performance Tuning

## Monitoring Metrics

Key metrics to watch:

| Metric | Healthy | Warning | Action |
|--------|---------|---------|--------|
| `temporal_workflow_task_schedule_to_start_latency` | < 100ms | > 500ms | Add workers |
| `temporal_activity_schedule_to_start_latency` | < 1s | > 5s | Add activity slots |
| `temporal_worker_task_slots_available` | > 20% | < 10% | Scale workers |
| `temporal_sticky_cache_size` | < limit | at limit | Increase cache |

## Tuning Checklist

```python
# Production-optimized worker
worker = Worker(
    client,
    task_queue="erad-optimizer",
    workflows=[...],
    activities=[...],
    
    # 1. Workflow cache - more = fewer replays
    max_cached_workflows=2000,
    
    # 2. Activity slots - based on workload
    tuner=WorkerTuner.create_composite(
        workflow_supplier=FixedSizeSlotSupplier(200),
        activity_supplier=ResourceBasedSlotSupplier(
            ResourceBasedSlotConfig(
                minimum_slots=50,
                maximum_slots=1000,
            ),
            ResourceBasedTunerConfig(
                target_memory_usage=0.75,
                target_cpu_usage=0.85,
            ),
        ),
    ),
    
    # 3. Poller autoscaling
    workflow_task_poller_behavior=PollerBehaviorAutoscaling(),
    activity_task_poller_behavior=PollerBehaviorAutoscaling(),
)
```

---

# Part IX: Global Architecture

---

# Chapter 24: Namespaces

## Namespace Strategy for ERAD

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         NAMESPACE ARCHITECTURE                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  BY ENVIRONMENT                                                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │ erad-prod       │  │ erad-staging    │  │ erad-dev        │            │
│  │ - 30 day ret.   │  │ - 7 day ret.    │  │ - 1 day ret.    │            │
│  │ - Full scale    │  │ - Limited scale │  │ - Local testing │            │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘            │
│                                                                              │
│  BY DATACENTER (if needed for isolation)                                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │ erad-us-west    │  │ erad-us-east    │  │ erad-eu-west    │            │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘            │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Custom Search Attributes

```python
# Setup custom search attributes for ERAD
# Run once per namespace

search_attributes = {
    "ServerId": SearchAttributeType.KEYWORD,
    "DatacenterId": SearchAttributeType.KEYWORD,
    "ServerState": SearchAttributeType.KEYWORD,  # DEEP_IDLE, IDLE, NORMAL, HYPER
    "OptimizationGoal": SearchAttributeType.KEYWORD,
    "PowerWatts": SearchAttributeType.DOUBLE,
    "LastOptimizedAt": SearchAttributeType.DATETIME,
}

# Query examples
await client.list_workflows(
    query='ServerState = "HYPER" AND DatacenterId = "us-west-1"'
)

await client.list_workflows(
    query='PowerWatts > 800 AND OptimizationGoal = "power_efficiency"'
)
```

---

# Chapter 25: Multi-Cluster Replication

## When You Need Multi-Cluster

- **Disaster recovery**: Failover to another region
- **Low latency**: Workers close to servers being optimized
- **Compliance**: Data residency requirements

## Multi-Cluster Setup (Self-Hosted)

```yaml
# Temporal Server config for multi-cluster
clusterMetadata:
  enableGlobalNamespace: true
  replicationConsumer:
    type: kafka
  failoverVersionIncrement: 10
  primaryClusterName: "us-west"
  currentClusterName: "us-west"
  clusterInformation:
    us-west:
      enabled: true
      initialFailoverVersion: 1
      rpcAddress: "temporal-us-west.example.com:7233"
    us-east:
      enabled: true
      initialFailoverVersion: 2
      rpcAddress: "temporal-us-east.example.com:7233"
```

---

# Chapter 26: Cross-Datacenter Patterns

## Pattern: Datacenter-Local Workflows

```python
@workflow.defn
class DatacenterLocalOptimizationWorkflow:
    """
    Runs in the same datacenter as the servers it optimizes.
    Uses local task queue to ensure co-location.
    """
    
    @workflow.run
    async def run(self, input: DatacenterInput) -> DatacenterResult:
        # Task queue is datacenter-specific
        local_task_queue = f"erad-optimizer-{input.datacenter_id}"
        
        results = []
        for server_id in input.server_ids:
            # Activities run on local workers
            result = await workflow.execute_activity(
                optimize_server,
                server_id,
                task_queue=local_task_queue,  # Ensures locality
                start_to_close_timeout=timedelta(minutes=5),
            )
            results.append(result)
        
        return DatacenterResult(results=results)
```

## Pattern: Global Coordinator

```python
@workflow.defn
class GlobalCoordinatorWorkflow:
    """
    Runs centrally, coordinates across all datacenters.
    """
    
    @workflow.run
    async def run(self, datacenters: list[str]) -> GlobalResult:
        # Start child workflows in each datacenter
        handles = []
        
        for dc_id in datacenters:
            handle = await workflow.start_child_workflow(
                DatacenterLocalOptimizationWorkflow.run,
                DatacenterInput(datacenter_id=dc_id),
                task_queue=f"erad-optimizer-{dc_id}",  # Route to local DC
            )
            handles.append((dc_id, handle))
        
        # Gather results
        results = {}
        for dc_id, handle in handles:
            try:
                results[dc_id] = await handle
            except Exception as e:
                results[dc_id] = {"error": str(e)}
        
        return GlobalResult(datacenter_results=results)
```

---

# Part X: ERAD Integration

---

# Chapter 27: Mapping ERAD Phases to Temporal

## ERAD Phase → Temporal Mapping

| ERAD Phase | Temporal Component | Pattern |
|------------|-------------------|---------|
| **State Discovery** | Scheduled Workflow | Every 30s, cluster metrics into states |
| **Policy Evaluation** | Activity in Workflow | Lookup policy matrix, compute decision |
| **Action Execution** | Saga Workflow | Apply optimization with rollback |
| **Experiment Management** | Long-running Workflow | Thompson Sampling with signals |
| **Continuous Learning** | Scheduled Child Workflow | Daily model retraining |

## Complete ERAD Workflow Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ERAD TEMPORAL ARCHITECTURE                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  SCHEDULES                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  state-discovery-{dc_id}     │ Every 30s  │ StateDiscoveryWorkflow  │   │
│  │  policy-evaluation-{dc_id}   │ Every 5m   │ PolicyEvaluationWorkflow│   │
│  │  model-retraining            │ Daily 2AM  │ ModelRetrainingWorkflow │   │
│  │  experiment-analysis         │ Hourly     │ ExperimentAnalysisWorkflow│ │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  LONG-RUNNING ENTITY WORKFLOWS (one per server)                            │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  server-optimizer-{server_id}                                        │   │
│  │  - Receives policy updates via Signals                               │   │
│  │  - Reports state via Queries                                         │   │
│  │  - Executes optimizations via Saga pattern                          │   │
│  │  - Uses Continue-As-New for longevity                               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  COORDINATION WORKFLOWS                                                     │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  scatter-gather-{dc_id}      │ Coordinate DC-wide optimizations     │   │
│  │  experiment-runner-{exp_id}  │ Manage A/B experiments               │   │
│  │  rollout-coordinator         │ Gradual policy rollout               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# Chapter 28: Complete ERAD Workflow Examples

## Example 1: State Discovery Workflow

```python
from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow
import numpy as np

@dataclass
class StateDiscoveryInput:
    datacenter_id: str
    n_clusters: int = 5

@dataclass
class StateDiscoveryOutput:
    datacenter_id: str
    servers_analyzed: int
    state_distribution: dict[str, int]
    drift_detected: bool

@workflow.defn(name="erad_state_discovery_v1")
class ERADStateDiscoveryWorkflow:
    """
    Phase 1 of ERAD: Discover current server states using clustering.
    Runs on schedule every 30 seconds per datacenter.
    """
    
    @workflow.run
    async def run(self, input: StateDiscoveryInput) -> StateDiscoveryOutput:
        workflow.logger.info(f"Starting state discovery for {input.datacenter_id}")
        
        # Step 1: Fetch current metrics for all servers
        metrics = await workflow.execute_activity(
            fetch_server_metrics,
            input.datacenter_id,
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=workflow.RetryPolicy(maximum_attempts=3),
        )
        
        # Step 2: Run clustering (MiniBatchKMeans for efficiency)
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
        
        # Count state distribution
        state_distribution = {}
        for server_id, state in cluster_result.assignments.items():
            label = labeled_states[state]
            state_distribution[label] = state_distribution.get(label, 0) + 1
        
        return StateDiscoveryOutput(
            datacenter_id=input.datacenter_id,
            servers_analyzed=len(metrics),
            state_distribution=state_distribution,
            drift_detected=drift_detected,
        )
```

## Example 2: Server Optimizer Entity Workflow

```python
@dataclass
class ServerOptimizerState:
    """State persisted across Continue-As-New."""
    server_id: str
    current_policy_version: str
    optimization_goal: str
    total_optimizations: int
    total_power_saved_kwh: float
    last_optimization_time: str | None

@dataclass
class PolicyUpdate:
    policy_version: str
    goal: str
    parameters: dict

@workflow.defn(name="erad_server_optimizer_v1")
class ERADServerOptimizerWorkflow:
    """
    Long-running entity workflow for a single server.
    Receives policy updates via signals, reports state via queries.
    Uses Continue-As-New for unlimited duration.
    """
    
    def __init__(self):
        self._policy: PolicyUpdate | None = None
        self._pending_optimization = False
        self._last_state: str | None = None
        self._circuit_open = False
    
    @workflow.run
    async def run(self, state: ServerOptimizerState) -> str:
        cycles = 0
        max_cycles = 500  # Continue-as-new after 500 cycles (~8 hours at 1min/cycle)
        
        while cycles < max_cycles:
            # Check for continue-as-new suggestion
            if workflow.info().is_continue_as_new_suggested():
                break
            
            # Get current server state
            try:
                server_state = await workflow.execute_activity(
                    get_server_state,
                    state.server_id,
                    start_to_close_timeout=timedelta(seconds=30),
                )
                self._last_state = server_state.state_label
                self._circuit_open = False
            except Exception as e:
                if not self._circuit_open:
                    workflow.logger.error(f"Failed to get state: {e}")
                    self._circuit_open = True
                await workflow.sleep(timedelta(seconds=60))
                cycles += 1
                continue
            
            # Check if optimization needed
            if self._policy and self._should_optimize(server_state):
                self._pending_optimization = True
                
                # Execute optimization saga
                try:
                    result = await workflow.execute_child_workflow(
                        OptimizationSagaWorkflow.run,
                        OptimizationSagaInput(
                            server_id=state.server_id,
                            policy=self._policy,
                            current_state=server_state,
                        ),
                        id=f"optimize-{state.server_id}-{cycles}",
                        execution_timeout=timedelta(minutes=10),
                    )
                    
                    if result.status == "success":
                        state.total_optimizations += 1
                        state.total_power_saved_kwh += result.power_saved_kwh
                        state.last_optimization_time = workflow.now().isoformat()
                except Exception as e:
                    workflow.logger.error(f"Optimization failed: {e}")
                
                self._pending_optimization = False
            
            cycles += 1
            await workflow.sleep(timedelta(seconds=60))
        
        # Wait for handlers to finish
        await workflow.wait_condition(workflow.all_handlers_finished)
        
        # Continue-as-new with updated state
        state.current_policy_version = self._policy.policy_version if self._policy else state.current_policy_version
        state.optimization_goal = self._policy.goal if self._policy else state.optimization_goal
        workflow.continue_as_new(state)
    
    def _should_optimize(self, server_state) -> bool:
        """Determine if optimization should be attempted."""
        if not self._policy:
            return False
        if self._circuit_open:
            return False
        
        # Example: optimize if server is in HYPER state and goal is power_efficiency
        if self._policy.goal == "power_efficiency":
            return server_state.state_label in ["HYPER", "NORMAL"]
        elif self._policy.goal == "performance":
            return server_state.state_label in ["IDLE", "DEEP_IDLE"]
        
        return False
    
    @workflow.signal
    async def update_policy(self, policy: PolicyUpdate) -> None:
        """Receive a new policy from the control plane."""
        workflow.logger.info(f"Policy updated: {policy.policy_version}")
        self._policy = policy
    
    @workflow.signal
    def request_optimization(self) -> None:
        """Manually trigger optimization check."""
        self._pending_optimization = True
    
    @workflow.query
    def get_status(self) -> dict:
        """Query current optimizer status."""
        return {
            "last_state": self._last_state,
            "policy_version": self._policy.policy_version if self._policy else None,
            "goal": self._policy.goal if self._policy else None,
            "pending_optimization": self._pending_optimization,
            "circuit_open": self._circuit_open,
        }
```

## Example 3: Experiment Runner Workflow

```python
@dataclass
class ExperimentConfig:
    experiment_id: str
    control_policy: PolicyUpdate
    treatment_policy: PolicyUpdate
    server_ids: list[str]
    duration_hours: int
    success_metric: str  # "power_saved", "latency", etc.

@workflow.defn(name="erad_experiment_runner_v1")
class ERADExperimentRunnerWorkflow:
    """
    Manages A/B experiments with Thompson Sampling.
    Long-running workflow that can be signaled to stop early.
    """
    
    def __init__(self):
        self._should_stop = False
        self._results: dict[str, list[float]] = {"control": [], "treatment": []}
    
    @workflow.run
    async def run(self, config: ExperimentConfig) -> dict:
        workflow.logger.info(f"Starting experiment: {config.experiment_id}")
        
        # Split servers into control and treatment
        midpoint = len(config.server_ids) // 2
        control_servers = config.server_ids[:midpoint]
        treatment_servers = config.server_ids[midpoint:]
        
        # Apply policies
        await self._apply_policies(control_servers, config.control_policy)
        await self._apply_policies(treatment_servers, config.treatment_policy)
        
        # Run experiment for duration
        end_time = workflow.now() + timedelta(hours=config.duration_hours)
        measurement_interval = timedelta(minutes=15)
        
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
            
            # Wait for next measurement
            await workflow.sleep(measurement_interval)
        
        # Analyze results
        analysis = await workflow.execute_activity(
            analyze_experiment,
            self._results,
            start_to_close_timeout=timedelta(seconds=60),
        )
        
        # Record experiment results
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
        }
    
    async def _apply_policies(
        self,
        server_ids: list[str],
        policy: PolicyUpdate,
    ):
        """Signal all server workflows with the policy."""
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

# Chapter 29: Production Checklist

## Pre-Production Checklist

### Infrastructure
- [ ] Temporal Cloud namespace provisioned (or self-hosted cluster deployed)
- [ ] Custom Search Attributes created (ServerId, DatacenterId, State, Goal)
- [ ] Retention period configured (30 days recommended)
- [ ] Actions/sec limit appropriate for scale

### Workers
- [ ] Worker deployment manifests (K8s, ECS, etc.)
- [ ] Graceful shutdown handling
- [ ] Resource limits set (memory, CPU)
- [ ] Health check endpoints exposed
- [ ] Logging configured (structured, levels)
- [ ] Metrics exporter running (Prometheus)

### Code Quality
- [ ] All workflows use `workflow.logger` (not Python logging)
- [ ] All activities are idempotent
- [ ] Replay tests passing
- [ ] No forbidden operations in workflows
- [ ] Proper timeout hierarchy (workflow > activity > heartbeat)

### Observability
- [ ] Temporal Web UI accessible
- [ ] Grafana dashboards for Temporal metrics
- [ ] Alerting on schedule_to_start_latency
- [ ] Alerting on workflow failures

### Security
- [ ] mTLS configured (Temporal Cloud or self-hosted)
- [ ] Namespace-level access control
- [ ] Secrets managed properly (not in workflow inputs)

### Operations
- [ ] Runbook for common scenarios
- [ ] On-call rotation defined
- [ ] Backup/restore procedures documented
- [ ] Upgrade path documented

## Go-Live Checklist

- [ ] Load test completed at 2x expected traffic
- [ ] Chaos testing passed (worker crashes, network partitions)
- [ ] Rollback procedure tested
- [ ] Monitoring alerts tested
- [ ] First responders trained

---

# Appendix A: Python SDK Quick Reference

## Workflow Decorators

```python
@workflow.defn(name="my_workflow")  # Optional name override
@workflow.run                        # Main entry point
@workflow.signal                     # Signal handler
@workflow.query                      # Query handler (must be sync)
@workflow.update                     # Update handler
@update_handler.validator            # Update validator
```

## Common Workflow APIs

```python
# Workflow info
workflow.info().workflow_id
workflow.info().run_id
workflow.info().is_continue_as_new_suggested()

# Deterministic operations
workflow.now()                       # Current time
workflow.random().random()           # Random float
workflow.uuid4()                     # Random UUID
await workflow.sleep(timedelta(...)) # Durable sleep

# Conditions
await workflow.wait_condition(lambda: self._ready)
await workflow.wait_condition(lambda: self._ready, timeout=timedelta(hours=1))

# Activity execution
result = await workflow.execute_activity(
    activity_fn,
    arg1,
    start_to_close_timeout=timedelta(seconds=30),
    retry_policy=workflow.RetryPolicy(maximum_attempts=3),
)

# Child workflows
result = await workflow.execute_child_workflow(
    ChildWorkflow.run,
    arg1,
    id="child-id",
)

handle = await workflow.start_child_workflow(...)
await handle.signal(...)
result = await handle

# External workflow signals
handle = workflow.get_external_workflow_handle("workflow-id")
await handle.signal(Workflow.signal_handler, arg)

# Continue-as-new
workflow.continue_as_new(arg1, arg2)

# Logging
workflow.logger.info("Message")
```

## Activity Decorators and APIs

```python
@activity.defn(name="my_activity")   # Optional name override

activity.info().activity_id
activity.info().attempt
activity.heartbeat("progress info")
activity.logger.info("Message")
```

## Client APIs

```python
# Connect
client = await Client.connect("localhost:7233")

# Start workflow
handle = await client.start_workflow(
    Workflow.run,
    arg1,
    id="workflow-id",
    task_queue="my-queue",
)

# Execute workflow (start + wait for result)
result = await client.execute_workflow(...)

# Get existing handle
handle = client.get_workflow_handle("workflow-id")

# Operations on handle
await handle.signal(Workflow.signal_handler, arg)
result = await handle.query(Workflow.query_handler)
result = await handle.execute_update(Workflow.update_handler, arg)
await handle.cancel()
await handle.terminate()
result = await handle.result()
```

---

# Appendix B: Troubleshooting Guide

## Common Errors

### Non-Determinism Error

**Symptom**: Workflow fails with "Non-determinism detected"

**Causes**:
1. Changed workflow code for running workflows
2. Using non-deterministic operations (random, time, etc.)
3. Activity order changed

**Solution**:
1. Use `workflow.patched()` for changes
2. Move non-deterministic code to activities
3. Check for changes in activity order

### Activity Timeout

**Symptom**: Activity fails with timeout error

**Causes**:
1. `start_to_close_timeout` too short
2. Activity actually stuck
3. No heartbeat for long-running activity

**Solution**:
1. Increase timeout
2. Add heartbeating
3. Check activity logs

### Schedule Not Running

**Symptom**: Scheduled workflow not starting

**Causes**:
1. Schedule paused
2. No workers polling task queue
3. Overlap policy skipping

**Solution**:
1. Check `schedule.describe()`
2. Verify workers are running
3. Check overlap policy setting

---

# Appendix C: Glossary

| Term | Definition |
|------|------------|
| **Activity** | A single unit of work that performs I/O or non-deterministic operations |
| **Child Workflow** | A workflow started by another workflow |
| **Compensation** | An action that undoes the effect of a previous action in a saga |
| **Continue-As-New** | Mechanism to start a new workflow run to avoid history limits |
| **Deterministic** | Producing the same output given the same input |
| **Event History** | The append-only log of all events in a workflow execution |
| **Namespace** | A unit of isolation within Temporal |
| **Query** | A synchronous read-only request to a workflow |
| **Replay** | Re-executing workflow code using event history to rebuild state |
| **Saga** | A pattern for managing distributed transactions with compensation |
| **Schedule** | A timer that starts workflows on a recurring basis |
| **Signal** | An asynchronous message sent to a workflow |
| **Task Queue** | A queue that workers poll for tasks |
| **Update** | A synchronous request that can modify workflow state and return a value |
| **Worker** | A process that executes workflows and activities |
| **Workflow** | A durable, reliable orchestration of activities |

---

# About This Guide

**Author**: Generated for ZON-Radiance ERAD Project  
**Version**: 1.0  
**Date**: March 2026  
**Target SDK Version**: Temporal Python SDK 1.x

## Acknowledgments

This guide incorporates patterns from:
- Temporal official documentation
- Temporal samples repository
- Production deployments at Uber, Netflix, Stripe
- ZON-Radiance existing codebase patterns

## Feedback

For corrections or suggestions, please open an issue in the ZON-Radiance repository.

---

*"Your code is a workflow. Your workflow is durable. Sleep well."*
