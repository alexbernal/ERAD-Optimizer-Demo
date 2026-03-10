# E-RAD SPEC — The Universal Discovery Engine

> **Component**: E-RAD (Energy-Radiance Autonomous Discovery)  
> **Version**: 1.0  
> **Last Updated**: March 5, 2026  
> **Status**: DRAFT — Proposed New Component  
> **Owner**: Engineering Team

---

## 1. Executive Summary

**E-RAD** (Energy-Radiance Autonomous Discovery) is the meta-learning layer of ZON Radiance that synthesizes knowledge from optimization experiments, tracks what works across the fleet, and continuously improves the system's decision-making capabilities.

While the A/O Server performs analysis (clustering, anomaly detection, experiments), E-RAD sits above it as the **learning brain** that:
- Remembers outcomes across time
- Identifies patterns that transcend individual experiments
- Builds institutional knowledge about server optimization
- Makes the entire system smarter with each optimization cycle

**E-RAD is what makes ZON Radiance an AI-native learning system, not just an automation tool.**

---

## 2. Problem Statement

### The Gap in Current Architecture

ZON Radiance has sophisticated components:
- **Probes** collect metrics
- **Local Optimizers** execute per-server decisions
- **Global Optimizers** coordinate fleet-wide strategy
- **A/O Server** performs clustering, experiments, anomaly detection

But there's no unified component that:
1. **Synthesizes learning** across thousands of experiments
2. **Tracks effectiveness** of optimization strategies over time
3. **Discovers new optimization opportunities** from accumulated data
4. **Transfers knowledge** from one server cluster to another
5. **Evolves strategies** as workloads and hardware change

Without E-RAD, each optimization cycle starts nearly fresh. With E-RAD, the system compounds its intelligence.

---

## 3. E-RAD Definition

### 3.1 What E-RAD Is

E-RAD is the **Universal Discovery Engine** — the learning layer that:

| Function | Description |
|----------|-------------|
| **Observes** | Ingests all optimization outcomes, metrics, and experiment results |
| **Learns** | Updates effectiveness scores, identifies winning strategies, detects failures |
| **Discovers** | Finds new optimization opportunities from pattern analysis |
| **Recommends** | Suggests next-best-actions to Global and Local Optimizers |
| **Evolves** | Continuously refines its models based on new evidence |

### 3.2 What E-RAD Is NOT

| E-RAD is NOT | That's the job of |
|--------------|-------------------|
| The execution engine | AgentOne + Probes |
| The clustering engine | A/O Server |
| The experiment runner | A/O Server + Experimenter |
| The per-server decision maker | Local Optimizer |
| The fleet coordinator | Global Optimizer |

**E-RAD learns. Others act.**

### 3.3 Canonical Definition (for Glossary)

> **E-RAD (Energy-Radiance Autonomous Discovery)** — The meta-learning layer of ZON Radiance that synthesizes knowledge from optimization experiments, maintains effectiveness scores, discovers new optimization opportunities, and continuously improves the system's decision-making capabilities. E-RAD wraps the A/O Server's analytical capabilities with persistent learning and knowledge synthesis.

---

## 4. Architecture

### 4.1 Position in ZON Radiance Stack

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                             │
│                         ┌─────────────────────────┐                         │
│                         │         E-RAD           │                         │
│                         │   Universal Discovery   │                         │
│                         │        Engine           │                         │
│                         │                         │                         │
│                         │  • Knowledge Synthesis  │                         │
│                         │  • Effectiveness Learning│                        │
│                         │  • Pattern Discovery    │                         │
│                         │  • Strategy Evolution   │                         │
│                         └───────────┬─────────────┘                         │
│                                     │                                       │
│                    ┌────────────────┼────────────────┐                      │
│                    ▼                ▼                ▼                      │
│             ┌────────────┐   ┌────────────┐   ┌────────────┐               │
│             │   IDEAS    │   │  METHODS   │   │   PLANS    │               │
│             │            │   │            │   │            │               │
│             │ "What CAN  │──▶│ "How to    │──▶│ "Do it on  │               │
│             │  we do?"   │   │  do it"    │   │  this host"│               │
│             └────────────┘   └────────────┘   └────────────┘               │
│                    │                                  ▲                     │
│                    │                                  │                     │
│                    ▼                                  │                     │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        A/O SERVER                                    │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐  │   │
│  │  │ Clustering  │  │  Anomaly    │  │   Trend     │  │Experimenter│  │   │
│  │  │             │  │  Detection  │  │  Analysis   │  │            │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                    ┌────────────────┼────────────────┐                      │
│                    ▼                ▼                ▼                      │
│             ┌────────────┐   ┌────────────┐   ┌────────────┐               │
│             │  Global    │   │   Local    │   │   Local    │               │
│             │ Optimizer  │   │ Optimizer  │   │ Optimizer  │               │
│             └────────────┘   └─────┬──────┘   └─────┬──────┘               │
│                                    │                │                       │
│                                    ▼                ▼                       │
│                              [Probe A]        [Probe B]                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Component Relationships

| Component | E-RAD's Relationship |
|-----------|---------------------|
| **A/O Server** | E-RAD wraps and extends A/O Server; uses its clustering/experiments as inputs |
| **Global Optimizer** | E-RAD recommends fleet-wide strategies; GO executes them |
| **Local Optimizer** | E-RAD updates effectiveness scores that LO uses for selection |
| **Three-Tier Model** | E-RAD populates Ideas, ranks Methods, tracks Plan outcomes |
| **Supabase** | E-RAD reads/writes to learning tables (effectiveness, patterns, knowledge) |

### 4.3 E-RAD Internal Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              E-RAD INTERNALS                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        KNOWLEDGE STORE                               │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐  │   │
│  │  │Effectiveness│  │  Pattern    │  │  Strategy   │  │  Failure   │  │   │
│  │  │   Scores    │  │  Library    │  │  Playbook   │  │  Registry  │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        LEARNING ENGINE                               │   │
│  │                                                                      │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                  │   │
│  │  │  Outcome    │  │   Pattern   │  │  Strategy   │                  │   │
│  │  │  Analyzer   │  │  Recognizer │  │  Evolver    │                  │   │
│  │  │             │  │             │  │             │                  │   │
│  │  │ Processes   │  │ Identifies  │  │ Evolves     │                  │   │
│  │  │ experiment  │  │ cross-exp   │  │ strategies  │                  │   │
│  │  │ results     │  │ patterns    │  │ over time   │                  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      RECOMMENDATION ENGINE                           │   │
│  │                                                                      │   │
│  │  • Ranks optimization options by predicted effectiveness             │   │
│  │  • Suggests new experiments based on knowledge gaps                  │   │
│  │  • Identifies servers that would benefit from proven strategies      │   │
│  │  • Detects when strategies are degrading and need refresh            │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. The Learning Loop

E-RAD implements a continuous learning loop that compounds intelligence over time.

### 5.1 The OBSERVE → DECIDE → ACT → LEARN Cycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           E-RAD LEARNING LOOP                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│       ┌─────────┐         ┌──────────┐         ┌──────────┐                │
│       │ OBSERVE │────────▶│  DECIDE  │────────▶│   ACT    │                │
│       │         │         │          │         │          │                │
│       │ Collect │         │ Pick best│         │ Apply    │                │
│       │ metrics │         │ strategy │         │ change   │                │
│       └─────────┘         └──────────┘         └────┬─────┘                │
│            ▲                                        │                       │
│            │                                        │                       │
│            │              ┌──────────┐              │                       │
│            └──────────────│  LEARN   │◀─────────────┘                       │
│                           │          │                                      │
│                           │ Record   │                                      │
│                           │ results  │                                      │
│                           │ Update   │                                      │
│                           │ scores   │                                      │
│                           └──────────┘                                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 5.2 Learning Loop Details

| Phase | What Happens | E-RAD's Role |
|-------|--------------|--------------|
| **OBSERVE** | Probes collect metrics; A/O Server clusters servers | E-RAD ingests cluster assignments and metric patterns |
| **DECIDE** | Local Optimizer selects optimization | E-RAD provides effectiveness scores to rank options |
| **ACT** | AgentOne executes via Probe MCP | E-RAD watches but doesn't execute |
| **LEARN** | Results recorded to database | E-RAD analyzes outcome, updates effectiveness scores, detects patterns |

### 5.3 What E-RAD Learns

| Learning Type | Description | Example |
|---------------|-------------|---------|
| **Effectiveness** | Which optimizations work for which server states | "powersave governor saves 15% on idle servers" |
| **Patterns** | Cross-server regularities | "GPU-idle + CPU-idle pattern indicates night workload" |
| **Failures** | What to avoid | "aggressive frequency scaling causes latency spikes on web servers" |
| **Transfers** | What works in Cluster A might work in Cluster B | "Cluster 3 matches Cluster 1's profile — apply same strategy" |
| **Degradation** | When strategies stop working | "powersave effectiveness dropped from 85% to 60% — workload changed" |

---

## 6. Data Model

### 6.1 E-RAD Tables (Proposed)

```sql
-- Effectiveness scores for optimization strategies
CREATE TABLE erad_effectiveness (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    optimization_idea_id UUID REFERENCES optimization_ideas(id),
    cluster_id TEXT,                    -- Server cluster this applies to
    context_hash TEXT,                  -- Hash of system state features
    win_count INTEGER DEFAULT 0,        -- Successful applications
    loss_count INTEGER DEFAULT 0,       -- Failed applications
    total_energy_saved_kwh DECIMAL,     -- Cumulative energy saved
    avg_performance_impact DECIMAL,     -- Average performance delta
    effectiveness_score DECIMAL,        -- Computed score (0-1)
    confidence DECIMAL,                 -- Statistical confidence
    last_updated TIMESTAMPTZ DEFAULT now(),
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Pattern library — discovered regularities
CREATE TABLE erad_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_name TEXT NOT NULL,
    pattern_type TEXT,                  -- 'workload', 'time', 'hardware', 'correlation'
    detection_rule JSONB,               -- How to detect this pattern
    recommended_action TEXT,            -- What to do when detected
    confidence DECIMAL,
    discovery_date TIMESTAMPTZ DEFAULT now(),
    last_seen TIMESTAMPTZ,
    occurrence_count INTEGER DEFAULT 0
);

-- Failure registry — what to avoid
CREATE TABLE erad_failures (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    optimization_idea_id UUID REFERENCES optimization_ideas(id),
    failure_context JSONB,              -- Conditions that caused failure
    failure_type TEXT,                  -- 'performance_degradation', 'instability', 'rollback'
    severity TEXT,                      -- 'critical', 'major', 'minor'
    avoidance_rule JSONB,               -- When to NOT apply this optimization
    occurrence_count INTEGER DEFAULT 1,
    first_seen TIMESTAMPTZ DEFAULT now(),
    last_seen TIMESTAMPTZ DEFAULT now()
);

-- Knowledge synthesis — high-level learnings
CREATE TABLE erad_knowledge (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    knowledge_type TEXT,                -- 'strategy', 'constraint', 'insight'
    title TEXT NOT NULL,
    description TEXT,
    evidence JSONB,                     -- Supporting data/experiments
    confidence DECIMAL,
    applicable_contexts JSONB,          -- Where this knowledge applies
    created_at TIMESTAMPTZ DEFAULT now(),
    validated_at TIMESTAMPTZ
);
```

### 6.2 Integration with Existing Tables

| Existing Table | E-RAD Integration |
|----------------|-------------------|
| `optimization_ideas` | E-RAD ranks ideas by learned effectiveness |
| `optimization_objects` | E-RAD suggests parameter values based on context |
| `optimization_instances` | E-RAD learns from instance outcomes |
| `experiments` | E-RAD synthesizes cross-experiment patterns |
| `server_metrics` | E-RAD detects state patterns for matching |

---

## 7. E-RAD Processes

### 7.1 Effectiveness Score Update

After each optimization completes:

```python
async def update_effectiveness(
    optimization_id: UUID,
    cluster_id: str,
    context: SystemState,
    outcome: OptimizationOutcome
):
    """
    Update E-RAD effectiveness score based on optimization outcome.
    """
    # 1. Compute context hash for matching similar situations
    context_hash = hash_system_state(context)
    
    # 2. Get or create effectiveness record
    record = await get_or_create_effectiveness(
        optimization_id, cluster_id, context_hash
    )
    
    # 3. Update win/loss counts
    if outcome.success and outcome.energy_saved > 0:
        record.win_count += 1
        record.total_energy_saved_kwh += outcome.energy_saved
    else:
        record.loss_count += 1
    
    # 4. Recompute effectiveness score (Bayesian update)
    record.effectiveness_score = compute_bayesian_score(
        wins=record.win_count,
        losses=record.loss_count,
        prior=0.5  # Neutral prior
    )
    
    # 5. Update confidence based on sample size
    record.confidence = compute_confidence(
        n=record.win_count + record.loss_count
    )
    
    # 6. Persist
    await save_effectiveness(record)
```

### 7.2 Pattern Discovery

Periodic batch process to find patterns:

```python
async def discover_patterns():
    """
    Analyze accumulated data to discover new patterns.
    """
    # 1. Get recent optimization outcomes
    outcomes = await get_recent_outcomes(days=30)
    
    # 2. Cluster by context features
    clusters = cluster_by_context(outcomes)
    
    # 3. For each cluster, identify regularities
    for cluster in clusters:
        # Time patterns (e.g., "idle at night")
        time_pattern = detect_time_pattern(cluster)
        if time_pattern:
            await register_pattern(time_pattern)
        
        # Workload patterns (e.g., "GPU-bound batch jobs")
        workload_pattern = detect_workload_pattern(cluster)
        if workload_pattern:
            await register_pattern(workload_pattern)
        
        # Correlation patterns (e.g., "high temp → performance drop")
        correlation = detect_correlation(cluster)
        if correlation:
            await register_pattern(correlation)
    
    # 4. Cross-cluster knowledge transfer
    await identify_transferable_strategies(clusters)
```

### 7.3 Recommendation Generation

When Local Optimizer needs to select:

```python
async def recommend_optimization(
    hostname: str,
    current_state: SystemState,
    available_ideas: List[OptimizationIdea]
) -> RankedRecommendations:
    """
    E-RAD recommends best optimization for current situation.
    """
    # 1. Get server's cluster assignment
    cluster_id = await get_cluster_assignment(hostname)
    
    # 2. Hash current state for matching
    context_hash = hash_system_state(current_state)
    
    # 3. Get effectiveness scores for all available ideas
    scores = []
    for idea in available_ideas:
        effectiveness = await get_effectiveness(
            idea.id, cluster_id, context_hash
        )
        
        # Check failure registry
        failure_risk = await get_failure_risk(idea.id, current_state)
        
        # Compute final score
        final_score = effectiveness.score * (1 - failure_risk)
        
        scores.append(RankedOption(
            idea=idea,
            score=final_score,
            confidence=effectiveness.confidence,
            evidence=effectiveness.evidence_summary
        ))
    
    # 4. Sort by score, return top recommendations
    return sorted(scores, key=lambda x: x.score, reverse=True)
```

---

## 8. Integration Points

### 8.1 E-RAD ↔ A/O Server

| Direction | Data Flow |
|-----------|-----------|
| A/O → E-RAD | Cluster assignments, experiment results, anomaly alerts |
| E-RAD → A/O | Experiment suggestions, hypothesis priorities |

### 8.2 E-RAD ↔ Optimizers

| Direction | Data Flow |
|-----------|-----------|
| E-RAD → Global Optimizer | Fleet-wide strategy recommendations, constraint updates |
| E-RAD → Local Optimizer | Effectiveness scores for selection, failure warnings |
| Local Optimizer → E-RAD | Optimization outcomes for learning |

### 8.3 E-RAD ↔ Supabase

| Operation | Tables |
|-----------|--------|
| Read | `optimization_instances`, `experiments`, `server_metrics`, `clusters` |
| Write | `erad_effectiveness`, `erad_patterns`, `erad_failures`, `erad_knowledge` |

---

## 9. Deployment

### 9.1 E-RAD as Part of A/O Server

E-RAD is not a separate deployable service. It extends the A/O Server:

```
┌─────────────────────────────────────────────────┐
│              A/O SERVER (Port 8765)             │
│                                                 │
│  ┌─────────────────────────────────────────┐   │
│  │           ANALYSIS LAYER                 │   │
│  │  Clustering │ Anomaly │ Trends │ Expts   │   │
│  └─────────────────────────────────────────┘   │
│                                                 │
│  ┌─────────────────────────────────────────┐   │
│  │           E-RAD LAYER                    │   │  ← NEW
│  │  Learning │ Patterns │ Recommendations   │   │
│  └─────────────────────────────────────────┘   │
│                                                 │
└─────────────────────────────────────────────────┘
```

### 9.2 E-RAD MCP Tools (Proposed)

| Tool | Purpose |
|------|---------|
| `erad_get_recommendation` | Get ranked optimization suggestions for a server |
| `erad_report_outcome` | Report optimization result for learning |
| `erad_get_effectiveness` | Query effectiveness score for an optimization |
| `erad_get_patterns` | Get discovered patterns for a context |
| `erad_get_failures` | Get failure warnings for a proposed optimization |

---

## 10. Success Metrics

### 10.1 E-RAD Health Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| **Prediction Accuracy** | >80% | Recommended optimizations succeed |
| **Coverage** | >90% | E-RAD has effectiveness data for most scenarios |
| **Pattern Discovery Rate** | >1/week | New patterns identified from data |
| **Knowledge Transfer Success** | >70% | Strategies that work in one cluster work in similar clusters |

### 10.2 Business Impact Metrics

| Metric | Measurement |
|--------|-------------|
| **Energy Savings Improvement** | % increase in kWh saved over time (learning effect) |
| **Failure Rate Reduction** | % decrease in rolled-back optimizations |
| **Time to Optimal** | How quickly E-RAD converges on best strategy for new server types |

---

## 11. Implementation Phases

### Phase 1: Foundation (Current Sprint)
- [ ] Define E-RAD tables in Supabase schema
- [ ] Implement basic effectiveness score tracking
- [ ] Integrate with Local Optimizer selection

### Phase 2: Learning Engine
- [ ] Implement Bayesian effectiveness updates
- [ ] Add failure registry and avoidance logic
- [ ] Build pattern discovery batch job

### Phase 3: Advanced Discovery
- [ ] Cross-cluster knowledge transfer
- [ ] Strategy degradation detection
- [ ] Automated experiment suggestion

### Phase 4: Intelligence Amplification
- [ ] LLM-assisted pattern interpretation
- [ ] Natural language knowledge synthesis
- [ ] Proactive optimization recommendations

---

## 12. Related Specifications

| Document | Relationship |
|----------|--------------|
| [OPTIMIZERS_SPEC.md](./OPTIMIZERS_SPEC.md) | E-RAD extends optimizer lifecycle |
| [RADIANCE_SPEC.md](./RADIANCE_SPEC.md) | E-RAD fits into overall architecture |
| [A/O Server docs] | E-RAD wraps A/O Server capabilities |
| [Three-Tier Model] | E-RAD learns from Ideas → Methods → Plans |

---

## 13. Open Questions

| Question | Status | Notes |
|----------|--------|-------|
| Should E-RAD be a separate service or embedded in A/O? | Proposed: Embedded | Simpler deployment, shared data access |
| How often should pattern discovery run? | TBD | Daily? Weekly? On-demand? |
| What's the cold-start strategy for new deployments? | TBD | Pre-seed with industry benchmarks? |
| How to handle E-RAD knowledge across customer boundaries? | TBD | Privacy-preserving federated learning? |

---

*This specification defines E-RAD as the meta-learning layer of ZON Radiance. E-RAD transforms Radiance from an automation tool into a continuously improving intelligent system.*

---

**Document History**
- 2026-03-05 v1.0: Initial draft created
