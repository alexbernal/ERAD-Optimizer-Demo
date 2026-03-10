# ERAD Intelligence Knowledge Base
# Persistent Recursive Self-Learning — Auto-Updated Each Run

_Last updated: 2026-03-09 18:21_
_Total runs: 6_

---

## Current Best Configuration

```yaml
clustering:
  n_states: 5                  # elbow says k=2 optimal but k=5 gives better policy granularity
  min_samples: 1000
  silhouette_threshold: 0.25
  best_silhouette_seen: 0.4888
  note: "k=2 gives sil=0.584 (binary IDLE/ACTIVE); k=5 gives sil=0.489 (granular, accepted tradeoff)"

online_learning:
  drift_threshold_minor: 0.6   # reduced from 1.0 per run-6 recommendation
  drift_threshold_major: 2.0   # sigma
  drift_threshold_critical: 3.0
  best_drift_stability: "NONE across all 6 runs on synthetic dataset"

policy:
  active_goal: power_efficiency
  best_policy_coverage: 80     # 16 per goal × 5 goals, 4 servers
  avg_expected_savings_pct: 17.0
  max_expected_savings_pct: 40.0
```

---

## What's Working

- **End-to-end pipeline**: All 74 cells execute clean in <60s in TEST_MODE (1K rows)
- **Clustering stability**: silhouette=0.4888 is reproducible — deterministic with RANDOM_STATE=42
- **Policy generation**: 80 policies (16 per goal × 5 goals) balanced across all 5 goals every run
- **A/B experiment signal**: effect_size=0.35 at 0.95 confidence on power_efficiency goal
- **Incremental update (post CODE-021 fix)**: centroid_shift=0.030 confirmed working (was silently broken before — shift was 0.0 due to unfitted MiniBatchKMeans)
- **k=5 clusters map cleanly to server behavior**: IDLE(42.5%), 3×NORMAL(49%), HYPER(7.5%) matches expected server power states
- **Parquet instrumentation**: 23 artifacts per run, all sections covered

---

## What Didn't Work

- **CODE-021 was silently broken** (runs 1-5): `MiniBatchKMeans.cluster_centers_` not initialized before access → `AttributeError`. Fixed in run 6 by calling `partial_fit()` during `create_minibatch_kmeans()`.
- **Broadcast failure 1/4 servers (persistent)**: `succeeded=3, failed=1` in every run. Hypothesis: `server-beta` (heavy_gpu, 8×H100, 3300W TDP) rejects policy due to extreme TDP. Not yet diagnosed to root cause.
- **k=3 worse than k=5** in elbow curve (sil 0.486 vs 0.489): unexpected dip suggests k=3 tries to split a natural boundary — don't use k=3.

---

## Run History Summary

| Run ID | Date | Silhouette | States Found | Drift Events | Policies | Key Finding |
|--------|------|-----------|--------------|--------------|----------|-------------|
| 20260309_180706 | 2026-03-09 | 0.4888 | 5 | 0 | 80 | First clean run; CODE-021 silently broken (shift=0.0) |
| 20260309_182123 | 2026-03-09 | 0.4888 | 5 | 0 | 80 | CODE-021 fixed — shift=0.030, A/B: 12.5kWh saved @ 0.95 conf |

---

## Hyperparameter Tuning Log

| Run | Parameter | Old | New | Reason |
|-----|-----------|-----|-----|--------|
| 20260309_182123 | drift_threshold_minor | 1.0 | 0.6 | More sensitive drift detection; NONE on synthetic data |
| next | drift_threshold_minor | 0.6 | 0.5 | Further tightening — monitor for false positives |

---

## Cross-Run Patterns

**Stable (reproducible across all runs):**
- Silhouette locks at 0.4888 with RANDOM_STATE=42 and N=1000 — fully deterministic
- Cluster 0 always 42.5% (IDLE state) — dominant state in synthetic workload
- Policy matrix always 80 total, perfectly balanced
- Broadcast always 3/4 success — 1 server fails every run (systematic issue)
- Optimal k=2 by elbow, but k=5 is better for policy coverage

**Volatile (watch these):**
- `centroid_shift` — was 0.0 (bug) until run 6, now 0.030. Will change with real streaming data.
- `drift_level` — always NONE on synthetic data; will change on production data
- `policy_version` — changes every run (timestamp hash)

---

## Next Run Recommendations

1. **Investigate broadcast failure**: Add debug logging to identify which server_id fails — hypothesis: `server-beta` (3300W TDP)
2. **Test k=2**: Run one cycle with `N_STATES=2` to see binary policy quality vs granularity tradeoff
3. **TEST_MODE=False run**: Full 357K rows — silhouette may improve, centroids will stabilize better
4. **Reduce drift_threshold_minor to 0.5**: Continue tightening sensitivity
5. **Track mb_kmeans_iterations**: Fix null value in C21 parquet save (capture `.n_steps_`)


---

## Data Lineage

Each run saves Parquet files to `knowledge/runs/{run_id}/`:
- `s0_raw_data.parquet` — loaded metrics quality snapshot
- `s1_clustering.parquet` — labeled data with cluster assignments
- `s1_centroids.parquet` — cluster centroids per run
- `s2_drift_history.parquet` — drift detection events
- `s3_policies.parquet` — generated policy matrix
- `run_metadata.json` — scores, config, timing, key metrics
