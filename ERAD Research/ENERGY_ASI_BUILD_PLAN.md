# Energy ASI Optimizer - Comprehensive Build Plan

**Version**: 1.0  
**Date**: March 5, 2026  
**Status**: ACTIVE DEVELOPMENT  
**Target**: Gold-Tier Production System  

---

## Executive Summary

This document defines the complete build plan for the Energy ASI Optimizer system. The goal is a **production-ready, autonomous energy optimization system** that:

1. Monitors server energy consumption in real-time
2. Automatically applies optimizations to reduce power usage
3. Learns from outcomes to improve future decisions
4. Provides visibility through dashboards and reports
5. Measures and reports actual energy/cost savings

---

## Definition of Success (Gold-Tier)

### Must-Have Criteria (100% required)

| Criterion | Measurement | Acceptance |
|-----------|-------------|------------|
| **Live Optimization** | Workflow executes real commands on probes | Command reaches probe, change applied |
| **Real Metrics** | Optimizer uses actual system state, not mock data | `evaluate_system_state` queries Supabase metrics |
| **End-to-End Cycle** | Full EVALUATE→SELECT→EXECUTE→RECORD cycle completes | Database records show verified optimization |
| **Rollback Capability** | Failed optimizations can be reverted | Rollback state recorded, system restored |
| **Production Tables** | Non-sandbox tables exist and are used | Tables without `sandbox_` prefix operational |
| **Scheduler Runs** | Optimizations trigger automatically on schedule | Scheduler workflow runs without manual trigger |

### Should-Have Criteria (High priority)

| Criterion | Measurement | Acceptance |
|-----------|-------------|------------|
| **A/O Server Integration** | Optimizer uses clustering/suggestions from A/O Server | API calls to A/O Server in workflow |
| **Closed-Loop Learning** | Success/failure affects future optimization selection | `priority_score` updates based on outcomes |
| **Dashboard Visibility** | Optimization activity visible in GUI | Dedicated page showing history/stats |
| **Energy Savings Tracking** | Measurable power reduction | Before/after power metrics recorded |

### Could-Have Criteria (Nice to have)

| Criterion | Measurement | Acceptance |
|-----------|-------------|------------|
| **Multi-Customer Support** | Optimizations scoped by customer_id | Customer isolation in queries |
| **Alerting** | Notifications on optimization events | Webhook/email on success/failure |
| **Cost Calculation** | Dollar savings computed | Savings displayed in dashboard |

---

## Current State Analysis

### What's Built (Sandbox Phase A-H Complete)

```
✅ Database Schema
   └── sandbox_optimization_ideas (15 rows seeded)
   └── sandbox_optimization_objects (created on optimization)
   └── sandbox_optimization_instances (tracks per-server execution)
   └── sandbox_local_optimizer (3 probes configured)
   └── sandbox_global_optimizer (1 fleet optimizer)
   └── sandbox_global_to_local_optimizer (mappings)

✅ Workflows
   └── sandbox_local_optimizer_workflow.py (4-step cycle)
   └── sandbox_global_optimizer_workflow.py (scatter-gather)
   └── sandbox_scheduler_workflow.py (recurring trigger)

✅ Activities
   └── sandbox_optimizer_activities.py (all CRUD operations)
   └── sandbox_execute_via_probe (MCP client integration)

✅ Worker Registration
   └── All workflows/activities registered in worker/main.py

✅ Test Data
   └── 45,000+ metric rows from 3 probes actively collecting
```

### What's Broken/Missing

```
⚠️ evaluate_system_state
   └── Currently returns MOCK data (hardcoded values)
   └── MUST query sandbox_server_metrics for real state

⚠️ Probe Connectivity
   └── Mac cannot reach probe MCP (different Tailnets)
   └── Needs: run from bizon1 OR setup tunnel

❌ A/O Server Integration
   └── No clustering integration
   └── No suggestion API calls
   └── Optimizer makes decisions without A/O analysis

❌ Production Tables
   └── Only sandbox_ tables exist
   └── No environment switching logic

❌ Closed-Loop Learning
   └── Success/failure recorded but not used
   └── priority_score never updated

❌ Dashboard
   └── No optimizer visibility in GUI
   └── No energy savings display
```

---

## Build Phases

### Phase I: Live System State (TODAY'S FOCUS)

**Goal**: Optimizer uses REAL data from REAL probes

#### I.1: Fix evaluate_system_state Activity

**Current Code** (sandbox_local_optimizer_workflow.py:205-215):
```python
async def _evaluate_system_state(self, hostname: str) -> Dict[str, Any]:
    """Evaluate current system state (placeholder - would query probe)."""
    return {
        "cpu_percent": 45,      # ❌ HARDCODED
        "memory_percent": 60,   # ❌ HARDCODED
        "gpu_percent": 20,      # ❌ HARDCODED
        "power_watts": 250,     # ❌ HARDCODED
        "cpu_temp_c": 65,       # ❌ HARDCODED
        ...
    }
```

**Required Implementation**:
```python
@activity.defn(name="sandbox_evaluate_system_state")
async def sandbox_evaluate_system_state(hostname: str) -> Dict[str, Any]:
    """
    Query latest metrics from sandbox_server_metrics table.
    Returns aggregated system state for optimization decisions.
    """
    # Query last 5 minutes of metrics
    query_params = {
        "hostname": f"eq.{hostname}",
        "select": "cpu_percent,memory_percent,gpu_percent,power_draw_watts,cpu_temp,gpu_temp,timestamp",
        "order": "timestamp.desc",
        "limit": "10"
    }
    
    metrics = await _supabase_query("sandbox_server_metrics", params=query_params)
    
    if not metrics:
        raise ValueError(f"No metrics found for {hostname}")
    
    # Aggregate recent metrics
    return {
        "cpu_percent": avg([m["cpu_percent"] for m in metrics]),
        "memory_percent": avg([m["memory_percent"] for m in metrics]),
        "gpu_percent": avg([m.get("gpu_percent", 0) for m in metrics if m.get("gpu_percent")]),
        "power_watts": avg([m["power_draw_watts"] for m in metrics]),
        "cpu_temp_c": avg([m["cpu_temp"] for m in metrics]),
        "gpu_temp_c": avg([m.get("gpu_temp", 0) for m in metrics if m.get("gpu_temp")]),
        "workload_class": classify_workload(metrics),
        "metric_count": len(metrics),
        "latest_timestamp": metrics[0]["timestamp"],
    }
```

**Files to Modify**:
- `orchestrator/event-router/src/activities/optimizers/sandbox_optimizer_activities.py`
- `orchestrator/event-router/src/workflows/optimizers/sandbox_local_optimizer_workflow.py`

**Acceptance Criteria**:
- [ ] Activity queries sandbox_server_metrics table
- [ ] Returns real CPU, memory, power, temperature values
- [ ] Handles missing metrics gracefully
- [ ] Workflow uses activity instead of inline mock function

---

#### I.2: Verify Probe Data Flow

**Verify Metrics Are Being Collected**:
```sql
SELECT hostname, 
       COUNT(*) as metric_count,
       MAX(timestamp) as latest,
       AVG(cpu_percent) as avg_cpu,
       AVG(power_draw_watts) as avg_power
FROM sandbox_server_metrics 
WHERE timestamp > NOW() - INTERVAL '1 hour'
GROUP BY hostname;
```

**Expected Output**:
```
hostname                              | metric_count | latest              | avg_cpu | avg_power
--------------------------------------+--------------+---------------------+---------+-----------
bizon1-sandbox                        | 120          | 2026-03-05 09:00:00 | 12.5    | 285.3
radiance-vm-linux-01-azure-sandbox    | 120          | 2026-03-05 09:00:00 | 8.2     | 145.7
radiance-vm-linux-02-azure-sandbox    | 120          | 2026-03-05 09:00:00 | 6.8     | 142.1
```

**Acceptance Criteria**:
- [ ] All 3 probes have recent metrics (< 5 min old)
- [ ] Metrics include cpu_percent, power_draw_watts, cpu_temp
- [ ] No gaps > 2 minutes in collection

---

#### I.3: End-to-End Live Test

**Test Script**:
```python
import asyncio
from temporalio.client import Client

async def test_live_optimization():
    client = await Client.connect("localhost:7233")
    
    # Trigger optimization for real probe
    handle = await client.start_workflow(
        "sandbox_local_optimizer_workflow",
        {"hostname": "bizon1-sandbox", "safety_level": "safe"},
        id=f"live-test-{int(time.time())}",
        task_queue="agent-coordination",
    )
    
    result = await handle.result()
    
    # Verify result uses real data
    assert result["action_taken"] in [True, False]
    if result["action_taken"]:
        assert result["optimization"]["success"] is not None
        print(f"Optimization applied: {result['optimization']['name']}")
    else:
        print(f"No optimization needed: {result['reason']}")
    
    return result

asyncio.run(test_live_optimization())
```

**Acceptance Criteria**:
- [ ] Workflow completes without error
- [ ] `evaluate_system_state` returns real metrics (verify in logs)
- [ ] Decision is based on actual system state
- [ ] Database records created in optimization_instances

---

### Phase II: A/O Server Integration

**Goal**: Optimizer leverages analysis from A/O Server

#### II.1: Add Clustering Context to Selection

**Current Selection Logic** (simplified decision tree):
```python
if cpu_temp > 80:
    select_powersave
elif cpu_usage < 20:
    select_idle_optimization
...
```

**Enhanced Selection with A/O Server**:
```python
@activity.defn(name="sandbox_get_ao_context")
async def sandbox_get_ao_context(hostname: str) -> Dict[str, Any]:
    """Get A/O Server analysis for this hostname."""
    ao_server_url = os.getenv("AO_SERVER_URL", "http://localhost:8765")
    
    async with httpx.AsyncClient() as client:
        # Get cluster assignment
        cluster_resp = await client.get(
            f"{ao_server_url}/api/v1/clusters/server/{hostname}"
        )
        
        # Get optimization suggestions
        suggestions_resp = await client.get(
            f"{ao_server_url}/api/v1/suggestions/{hostname}"
        )
        
        return {
            "cluster": cluster_resp.json() if cluster_resp.status_code == 200 else None,
            "suggestions": suggestions_resp.json() if suggestions_resp.status_code == 200 else [],
        }
```

**Selection Algorithm Enhancement**:
```python
async def sandbox_select_optimization(hostname, system_metrics, available_ideas):
    # Get A/O Server context
    ao_context = await sandbox_get_ao_context(hostname)
    
    # If A/O Server has a suggestion, prioritize it
    if ao_context["suggestions"]:
        top_suggestion = ao_context["suggestions"][0]
        matching_idea = find_idea_matching_suggestion(top_suggestion, available_ideas)
        if matching_idea:
            return create_optimization_object(matching_idea, top_suggestion)
    
    # Otherwise fall back to rule-based selection
    return rule_based_selection(system_metrics, available_ideas)
```

**Files to Modify**:
- `orchestrator/event-router/src/activities/optimizers/sandbox_optimizer_activities.py`

**Acceptance Criteria**:
- [ ] Activity calls A/O Server API
- [ ] Handles A/O Server unavailable gracefully (fallback to rules)
- [ ] A/O suggestions appear in selection logs
- [ ] Cluster context logged for debugging

---

#### II.2: Record Outcomes for Learning

**Current Recording** (records but doesn't affect future):
```python
await sandbox_record_result(instance_id, hostname, optimization_object, execution_result, workflow_id)
```

**Enhanced Recording**:
```python
async def sandbox_record_result(...):
    # ... existing recording logic ...
    
    # Update idea effectiveness based on outcome
    if success:
        await _supabase_query(
            "sandbox_optimization_ideas",
            params={"id": f"eq.{idea_id}"},
            method="PATCH",
            json_body={
                "success_count": idea.get("success_count", 0) + 1,
                "total_applications": idea.get("total_applications", 0) + 1,
                "effectiveness_score": recalculate_effectiveness(idea, success=True),
            }
        )
    else:
        await _supabase_query(
            "sandbox_optimization_ideas",
            params={"id": f"eq.{idea_id}"},
            method="PATCH",
            json_body={
                "failure_count": idea.get("failure_count", 0) + 1,
                "total_applications": idea.get("total_applications", 0) + 1,
                "effectiveness_score": recalculate_effectiveness(idea, success=False),
            }
        )
    
    # Notify A/O Server of outcome for learning
    await notify_ao_server_outcome(hostname, idea_id, success, metrics_before, metrics_after)
```

**Acceptance Criteria**:
- [ ] `success_count` and `failure_count` increment on ideas
- [ ] `effectiveness_score` recalculates after each application
- [ ] A/O Server receives outcome notification
- [ ] Future selections consider effectiveness_score

---

### Phase III: Production Tables

**Goal**: System uses real (non-sandbox) tables for production

#### III.1: Create Production Tables

**Migration Script** (`production_optimization_tables.sql`):
```sql
-- Production tables (same schema as sandbox, no prefix)
CREATE TABLE IF NOT EXISTS optimization_ideas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    description TEXT,
    category TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    default_params JSONB DEFAULT '{}',
    safety_level TEXT DEFAULT 'moderate',
    expected_energy_savings_pct NUMERIC(5,2),
    is_active BOOLEAN DEFAULT true,
    success_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,
    total_applications INTEGER DEFAULT 0,
    effectiveness_score NUMERIC(5,4) DEFAULT 0.5,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- ... (same for optimization_objects, optimization_instances, local_optimizer, global_optimizer)

-- Copy seed data from sandbox
INSERT INTO optimization_ideas 
SELECT * FROM sandbox_optimization_ideas 
WHERE NOT EXISTS (SELECT 1 FROM optimization_ideas WHERE optimization_ideas.id = sandbox_optimization_ideas.id);
```

**Acceptance Criteria**:
- [ ] Production tables created in Supabase
- [ ] Seed data copied from sandbox
- [ ] No data loss during migration

---

#### III.2: Environment-Based Table Switching

**Implementation**:
```python
# config.py
import os

def get_table_prefix() -> str:
    """Return table prefix based on environment."""
    env = os.getenv("OPTIMIZER_ENV", "sandbox")
    return "sandbox_" if env == "sandbox" else ""

def get_table_name(base_name: str) -> str:
    """Get full table name with environment prefix."""
    return f"{get_table_prefix()}{base_name}"

# Usage in activities
async def get_local_optimizer(hostname: str):
    table = get_table_name("local_optimizer")
    return await _supabase_query(table, params={"hostname": f"eq.{hostname}"})
```

**Environment Variables**:
```bash
# Development/Testing
OPTIMIZER_ENV=sandbox

# Production
OPTIMIZER_ENV=production
```

**Acceptance Criteria**:
- [ ] All activities use `get_table_name()` function
- [ ] `OPTIMIZER_ENV=sandbox` uses sandbox_ tables
- [ ] `OPTIMIZER_ENV=production` uses production tables
- [ ] No hardcoded table names in code

---

### Phase IV: Closed-Loop Learning

**Goal**: System learns from outcomes to improve decisions

#### IV.1: Effectiveness Score Algorithm

```python
def calculate_effectiveness_score(idea: Dict[str, Any]) -> float:
    """
    Calculate effectiveness score for an optimization idea.
    
    Score = (success_rate * 0.6) + (energy_savings_factor * 0.3) + (recency_factor * 0.1)
    
    Range: 0.0 to 1.0 (higher = better)
    """
    total = idea.get("total_applications", 0)
    if total == 0:
        return 0.5  # Neutral score for untested ideas
    
    # Success rate (60% weight)
    success_count = idea.get("success_count", 0)
    success_rate = success_count / total
    
    # Energy savings factor (30% weight)
    # Based on recorded before/after power measurements
    avg_savings = idea.get("avg_energy_savings_pct", 0)
    energy_factor = min(avg_savings / 30, 1.0)  # Normalize to 30% max
    
    # Recency factor (10% weight)
    # Prefer ideas that worked recently
    last_success = idea.get("last_success_at")
    if last_success:
        days_since = (datetime.now() - last_success).days
        recency_factor = max(0, 1 - (days_since / 30))  # Decay over 30 days
    else:
        recency_factor = 0.5
    
    return (success_rate * 0.6) + (energy_factor * 0.3) + (recency_factor * 0.1)
```

#### IV.2: Priority-Based Selection

```python
async def sandbox_select_optimization(hostname, system_metrics, available_ideas):
    # Sort ideas by effectiveness score
    ranked_ideas = sorted(
        available_ideas,
        key=lambda i: i.get("effectiveness_score", 0.5),
        reverse=True
    )
    
    # Filter by safety level
    safe_ideas = [i for i in ranked_ideas if meets_safety_criteria(i, system_metrics)]
    
    # Select top candidate that matches system state
    for idea in safe_ideas:
        if idea_applies_to_state(idea, system_metrics):
            return create_optimization_object(idea)
    
    return None
```

**Acceptance Criteria**:
- [ ] `effectiveness_score` recalculates after each optimization
- [ ] Selection prefers higher-scoring ideas
- [ ] Score considers success rate, energy savings, and recency
- [ ] New ideas start with neutral score (0.5)

---

### Phase V: Dashboard Visibility

**Goal**: Users can see optimizer activity in the GUI

#### V.1: Optimizer Status API Endpoint

```python
# event-router/src/api/routes/optimizer_routes.py

@router.get("/api/v1/optimizer/status")
async def get_optimizer_status():
    """Get current optimizer status across all servers."""
    return {
        "active_optimizers": await get_active_optimizer_count(),
        "total_optimizations_today": await get_today_optimization_count(),
        "success_rate": await get_success_rate(),
        "total_energy_saved_kwh": await calculate_energy_saved(),
    }

@router.get("/api/v1/optimizer/history")
async def get_optimization_history(
    hostname: Optional[str] = None,
    limit: int = 50,
):
    """Get recent optimization history."""
    return await query_optimization_instances(hostname, limit)

@router.get("/api/v1/optimizer/savings")
async def get_energy_savings(
    period: str = "week",  # day, week, month
):
    """Get energy savings summary."""
    return {
        "period": period,
        "total_kwh_saved": await calculate_savings(period),
        "cost_savings_usd": await calculate_cost_savings(period),
        "co2_reduction_kg": await calculate_co2_reduction(period),
    }
```

#### V.2: Dashboard UI Components

**Optimizer Dashboard Page** (`gui/src/pages/OptimizerDashboard.tsx`):
```tsx
export function OptimizerDashboard() {
  return (
    <div className="optimizer-dashboard">
      <h1>Energy Optimizer</h1>
      
      {/* Status Cards */}
      <div className="status-cards">
        <StatusCard title="Active Optimizers" value={status.active_optimizers} />
        <StatusCard title="Today's Optimizations" value={status.total_optimizations_today} />
        <StatusCard title="Success Rate" value={`${status.success_rate}%`} />
        <StatusCard title="Energy Saved" value={`${status.total_energy_saved_kwh} kWh`} />
      </div>
      
      {/* Energy Savings Chart */}
      <EnergySavingsChart period="week" />
      
      {/* Recent Optimizations Table */}
      <OptimizationHistoryTable limit={20} />
    </div>
  );
}
```

**Acceptance Criteria**:
- [ ] API endpoints return real data
- [ ] Dashboard page exists and is routable
- [ ] Status cards show live metrics
- [ ] History table shows recent optimizations
- [ ] Energy savings chart renders

---

## File Manifest

### Files to Create

| File | Purpose | Phase |
|------|---------|-------|
| `sandbox_optimizer_activities.py` (modify) | Add real evaluate_system_state | I |
| `production_optimization_tables.sql` | Production table schema | III |
| `config.py` | Environment-based table switching | III |
| `optimizer_routes.py` | API endpoints for dashboard | V |
| `OptimizerDashboard.tsx` | Dashboard UI page | V |

### Files to Modify

| File | Changes | Phase |
|------|---------|-------|
| `sandbox_local_optimizer_workflow.py` | Use activity for evaluate_system_state | I |
| `sandbox_optimizer_activities.py` | Add A/O Server integration | II |
| `sandbox_optimizer_activities.py` | Add effectiveness score updates | IV |
| `worker/main.py` | Register new activities | I, II |

---

## Testing Strategy

### Unit Tests

```python
# test_optimizer_activities.py

async def test_evaluate_system_state_returns_real_metrics():
    """Verify evaluate_system_state queries database."""
    result = await sandbox_evaluate_system_state("bizon1-sandbox")
    
    assert "cpu_percent" in result
    assert isinstance(result["cpu_percent"], (int, float))
    assert 0 <= result["cpu_percent"] <= 100
    assert "latest_timestamp" in result

async def test_select_optimization_uses_effectiveness_score():
    """Verify selection prefers higher-scoring ideas."""
    ideas = [
        {"id": "1", "name": "Low Score", "effectiveness_score": 0.2, ...},
        {"id": "2", "name": "High Score", "effectiveness_score": 0.9, ...},
    ]
    metrics = {"cpu_percent": 10, "power_watts": 200}
    
    selected = await sandbox_select_optimization("test", metrics, ideas)
    
    assert selected["_idea"]["name"] == "High Score"
```

### Integration Tests

```python
# test_optimizer_integration.py

async def test_full_optimization_cycle():
    """Test complete EVALUATE→SELECT→EXECUTE→RECORD cycle."""
    client = await Client.connect("localhost:7233")
    
    # Start workflow
    handle = await client.start_workflow(
        "sandbox_local_optimizer_workflow",
        {"hostname": "bizon1-sandbox"},
        id=f"integration-test-{uuid4()}",
        task_queue="agent-coordination",
    )
    
    # Wait for completion
    result = await handle.result(timeout=timedelta(minutes=2))
    
    # Verify database records
    instances = await query_instances(hostname="bizon1-sandbox")
    assert len(instances) > 0
    assert instances[-1]["state"] in ["verified", "failed"]
```

### Manual Test Checklist

- [ ] Trigger optimization via Temporal UI
- [ ] Verify logs show real metrics (not hardcoded)
- [ ] Check database for optimization_instances record
- [ ] Verify optimization_ideas stats updated
- [ ] Confirm A/O Server received outcome (Phase II)
- [ ] Validate dashboard shows activity (Phase V)

---

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Probe MCP unreachable | High | Fallback to simulation mode with clear logging |
| A/O Server unavailable | Medium | Graceful fallback to rule-based selection |
| Database connection issues | High | Retry logic with exponential backoff |
| Optimization causes harm | Critical | Safety limits enforced, auto-rollback on degradation |
| Production table corruption | Critical | Always test on sandbox first, backup before migration |

---

## Rollback Plan

### If Phase I breaks system:
```bash
# Revert to mock evaluate_system_state
git checkout HEAD~1 -- orchestrator/event-router/src/workflows/optimizers/sandbox_local_optimizer_workflow.py
```

### If Phase III migration fails:
```sql
-- Drop production tables, keep sandbox
DROP TABLE IF EXISTS optimization_instances CASCADE;
DROP TABLE IF EXISTS optimization_objects CASCADE;
DROP TABLE IF EXISTS optimization_ideas CASCADE;
DROP TABLE IF EXISTS local_optimizer CASCADE;
DROP TABLE IF EXISTS global_optimizer CASCADE;
DROP TABLE IF EXISTS global_to_local_optimizer CASCADE;

-- System continues using sandbox_ tables
```

---

## Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Successful optimizations per day | > 10 | Count of verified instances |
| Optimization success rate | > 80% | verified / (verified + failed) |
| Average energy savings | > 10% | Before/after power comparison |
| System uptime | > 99% | Workflow completion rate |
| Dashboard response time | < 2s | API latency |

---

## Appendix: Quick Reference

### Supabase Tables

```
sandbox_optimization_ideas     → Catalog of available optimizations
sandbox_optimization_objects   → Concrete instances with specific params  
sandbox_optimization_instances → Per-server application tracking
sandbox_local_optimizer        → Per-server optimizer config
sandbox_global_optimizer       → Fleet-wide optimizer config
sandbox_server_metrics         → Probe telemetry data
```

### Workflow Names

```
sandbox_local_optimizer_workflow    → Per-server optimization
sandbox_global_optimizer_workflow   → Fleet-wide coordination
sandbox_single_optimization_workflow → One-shot optimization
sandbox_optimizer_schedule_workflow → Recurring scheduler
```

### Activity Names

```
sandbox_get_local_optimizer
sandbox_get_applicable_ideas
sandbox_select_optimization
sandbox_create_instance
sandbox_update_instance_state
sandbox_execute_via_probe
sandbox_record_result
sandbox_evaluate_system_state  ← NEW (Phase I)
sandbox_get_ao_context         ← NEW (Phase II)
```

---

*This document is the authoritative build plan for the Energy ASI Optimizer. All development must align with the phases and acceptance criteria defined herein.*
