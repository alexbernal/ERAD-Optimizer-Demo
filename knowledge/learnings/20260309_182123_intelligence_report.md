# ERAD Intelligence Run Report — 20260309_182123

_Generated: 2026-03-09 18:21 | Run #6 | Executed via /run-intelligence_

---

## TL;DR

Clean end-to-end run — all 74 cells executed successfully including the previously broken CODE-021 (Incremental Update), which now shows a healthy centroid_shift of 0.030 (vs 0.0 last run), confirming the partial_fit initialization fix works. Clustering quality is stable at silhouette=0.4888. One persistent broadcast failure (1/4 servers) needs investigation before production deployment.

---

## Key Metrics

| Metric | This Run | Last Run | Delta |
|--------|----------|----------|-------|
| Silhouette | 0.4888 | 0.4888 | 0.000 |
| Optimal k (elbow) | 2 | 2 | 0 |
| Configured k | 5 | 5 | 0 |
| States Found | 5 | 5 | 0 |
| Policies Generated | 80 | 80 | 0 |
| Drift Events | 0 | 0 | 0 |
| Centroid Shift | **0.030** | 0.000 | +0.030 |
| Broadcast Success | 3/4 | 3/4 | 0 |
| Avg Savings % | 17.0% | 17.0% | 0.000 |
| A/B Confidence | 0.95 | — | new |
| Power Saved (kWh) | 12.5 | — | new |

---

## What Worked

- **CODE-021 fixed and confirmed**: `centroid_shift=0.030` proves `partial_fit()` is now actually updating centroids (previous 0.0 was a silent bug where `cluster_centers_` was never initialized)
- **Full notebook execution**: All 74 cells ran clean via nbconvert in <60s in TEST_MODE
- **Policy matrix is perfectly balanced**: 16 policies per goal across 5 goals (80 total), even coverage
- **A/B experiment produced signal**: effect_size=0.35 at 0.95 confidence — statistically meaningful savings of 12.5 kWh
- **Silhouette stability**: 0.4888 reproducible across multiple runs — clustering is deterministic and stable
- **Zero data quality issues**: null_pct=0.0, all 4 hosts present, 30-day date range intact
- **Parquet coverage complete**: 23 artifacts saved this run, all sections instrumented

---

## What Needs Attention

- **Broadcast failure (1/4 servers every run)**: `succeeded=3, failed=1` is 100% reproducible. Likely `server-beta` (heavy_gpu, 8×H100, 3300W TDP) — its extreme power profile may cause the broadcast target to reject the policy. **Must fix before production.**
- **k=5 vs elbow-optimal k=2 mismatch**: Elbow consistently says k=2 (sil=0.584) but we're using k=5 (sil=0.489). The 5-state model gives more granular policies but sacrifices 0.095 silhouette points. This is an intentional tradeoff — document it explicitly.
- **Centroid shift is positive but small (0.030)**: Good that incremental update works, but 0.030 on 200 new samples from the same dataset is expected. Need real streaming data to test meaningful drift.
- **`mb_kmeans_iterations: null`**: MiniBatchKMeans not recording iteration count — minor instrumentation gap.

---

## Recommended Config for Next Run

1. **Investigate broadcast failure**: Add `server_id` to the broadcast failure log to identify which server fails every run. Hypothesis: `server-beta` (TDP=3300W) exceeds policy bounds.
2. **Test k=2 run explicitly**: Set `N_STATES=2` for one run to compare policy quality vs granularity. Silhouette will improve to ~0.584 but state machine becomes binary (IDLE vs ACTIVE).
3. **Enable TEST_MODE=False for one production-scale run**: The full 357K row dataset may produce different cluster geometry — silhouette often improves with larger N due to better centroid estimation.
4. **Reduce `drift_threshold_minor` to 0.6**: Currently applied from last run's recommendation. Monitor whether this triggers false MINOR drift events on stable data.
5. **Track `mb_kmeans_iterations`**: Fix the null value — add `.n_steps_` or `.n_iter_` capture to CODE-021 parquet save.

---

## Data Insights

### Cluster Structure (Stable)
```
Cluster_0 (42.5%): IDLE     — CPU 5.9%,  Power 318W,  Mem 23.4%, GPU 1.6%
Cluster_3 (30.6%): NORMAL   — CPU 23.2%, Power 499W,  Mem 34.3%, GPU 10.6%
Cluster_1 (10.9%): NORMAL   — CPU 65.3%, Power 343W,  Mem 52.7%, GPU 56.1%  ← CPU+GPU active, LOW power (anomaly?)
Cluster_4 ( 8.5%): NORMAL   — CPU 68.0%, Power 327W,  Mem 53.7%, GPU 0.0%   ← CPU-only burst, low power
Cluster_2 ( 7.5%): HYPER    — CPU 71.2%, Power 2451W, Mem 56.8%, GPU 62.0%  ← HPC/AI training mode
```

**Key anomaly in Cluster_1 and Cluster_4**: High CPU (65-68%) but surprisingly low power (327-343W vs 499W for NORMAL). These may represent workloads on `server-gamma` (cpu_compute, 450W TDP, no GPU) vs `server-alpha/beta` (GPU-heavy). The policy generator labels both as NORMAL — consider splitting into `CPU_BURST` vs `GPU_BURST` states in future.

### Policy Savings Distribution
- **0% savings**: Low-effort goals on IDLE states (correct — can't save much when already idle)
- **17% mean**: Consistent with intelligent CPU governor + power capping
- **40% max**: Achievable on HYPER→IDLE transitions via GPU power capping

### Server Hardware Mix
| Server | Type | TDP | GPU | Risk |
|--------|------|-----|-----|------|
| server-alpha | gpu_workstation | 800W | 2×RTX4090 | Medium |
| server-beta | heavy_gpu | 3300W | 8×H100 | **HIGH** (broadcast failure candidate) |
| server-gamma | cpu_compute | 450W | None | Low |
| server-theta | edge_inference | 200W | 1×T4 | Low |

### Elbow Curve Pattern (Consistent Across Runs)
- k=2: sil=0.584 — best mathematical separation (IDLE vs ACTIVE binary)
- k=3: sil=0.486 — worse than k=5 (suggests cluster 3 is trying to split a natural boundary)
- k=5: sil=0.489 — stable, granular, sufficient for policy generation

The k=3 dip below k=5 is notable: it suggests the data has **two strong natural clusters plus several weaker subclusters**. k=5 "accidentally" recovers the right subclusters. This pattern is worth tracking across production data.

---

## Execution Health

- Total runtime: <60s (TEST_MODE=True, N=1000)
- All 23 Parquet artifacts saved successfully
- nbconvert executed clean — zero cell errors
- CODE-021 fix verified: centroid_shift=0.030 (not 0.0)

---

_Next run ID will be: 20260309_18xxxx_
_Report auto-generated by /run-intelligence skill_
