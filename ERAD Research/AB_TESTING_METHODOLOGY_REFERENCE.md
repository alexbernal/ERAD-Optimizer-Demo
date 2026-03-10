# A/B Testing Methodology for Server Optimization

**Version**: 1.0  
**Date**: March 5, 2026  
**Status**: REFERENCE DOCUMENT  
**Downstream**: Experimenter Component, E-RAD Learning Validation  
**Context**: ZON Radiance — Infrastructure Optimization via Controlled Experiments

---

## Table of Contents

1. [Why A/B Testing for Infrastructure](#1-why-ab-testing-for-infrastructure)
2. [Experimental Design Fundamentals](#2-experimental-design-fundamentals)
3. [Statistical Tests for Performance Metrics](#3-statistical-tests-for-performance-metrics)
4. [Sample Size Calculation](#4-sample-size-calculation)
5. [Measurement Windows](#5-measurement-windows)
6. [Confounding Variables & Controls](#6-confounding-variables--controls)
7. [Variance Reduction (CUPED)](#7-variance-reduction-cuped)
8. [Sequential Testing & Early Stopping](#8-sequential-testing--early-stopping)
9. [Multi-Armed Bandits](#9-multi-armed-bandits)
10. [Decision Criteria & Rollout Rules](#10-decision-criteria--rollout-rules)
11. [Worked Examples](#11-worked-examples)
12. [Implementation Guidance for Radiance](#12-implementation-guidance-for-radiance)
13. [References](#13-references)

---

## 1. Why A/B Testing for Infrastructure

### The Problem with Uncontrolled Optimization

Server optimization changes (CPU governor settings, memory allocation policies, I/O scheduler parameters, container resource limits, kernel tuning) can have subtle, interacting effects. Without controlled experiments:

- **Regression risk**: A change that improves CPU utilization may degrade tail latency
- **Confounding**: Performance improvements may coincide with workload changes, not the optimization itself
- **Irreproducibility**: "It worked in staging" fails in production due to different traffic patterns
- **Compounding errors**: Sequential unvalidated changes accumulate unknown interactions

### How Infrastructure A/B Differs from Web/UX A/B

| Dimension | Web/UX A/B Testing | Infrastructure A/B Testing |
|-----------|--------------------|-----------------------------|
| **Unit of randomization** | Users/sessions | Servers/pods/time windows |
| **Metric distribution** | Often binary (click/no-click) | Continuous, heavy-tailed (latency, power) |
| **Sample size** | Millions of users | Tens to hundreds of servers |
| **Measurement cadence** | Per-event | Per-interval (1min, 5min aggregates) |
| **Confounders** | User demographics | Time-of-day, workload mix, hardware heterogeneity |
| **Effect size** | 0.1–2% relative lift | 2–15% relative change in power/performance |
| **Stationarity** | Mostly stationary | Strongly non-stationary (diurnal, weekly cycles) |
| **Cost of error** | Lost conversions | Hardware damage, SLA violations, outages |

> **Key insight**: Infrastructure experiments have *fewer units* but *more measurements per unit*, creating autocorrelated time-series data that violates standard i.i.d. assumptions. This fundamentally shapes our statistical approach.

### Precedent: Google DeepMind Data Center Optimization

Google's DeepMind achieved a **40% reduction in cooling energy** (15% overall PUE improvement) using ML-driven optimization of data center cooling systems. Their approach used model-predictive control with reinforcement learning, trained on thousands of sensor data points. Critically, they validated improvements through controlled A/B comparisons between ML-controlled and PID-controlled periods.

> **Source**: Lazic et al., "Data center cooling using model-predictive control," NeurIPS 2018 ([paper](https://proceedings.neurips.cc/paper/7638-data-center-cooling-using-model-predictive-control.pdf)); Evans & Gao, "DeepMind AI Reduces Google Data Centre Cooling Bill by 40%," [DeepMind Blog, 2016](https://deepmind.google/blog/deepmind-ai-reduces-google-data-centre-cooling-bill-by-40/)

---

## 2. Experimental Design Fundamentals

### 2.1 Experiment Structure

Every Radiance experiment follows this structure:

```
┌─────────────────────────────────────────────────┐
│                 EXPERIMENT                        │
│                                                   │
│  ┌──────────────┐     ┌──────────────────┐       │
│  │   CONTROL     │     │   TREATMENT       │      │
│  │  (unchanged)  │     │  (optimization    │      │
│  │               │     │   applied)        │      │
│  │  Servers:     │     │  Servers:         │      │
│  │  S1, S3, S5   │     │  S2, S4, S6      │      │
│  └──────────────┘     └──────────────────┘       │
│                                                   │
│  Primary Metric: Power consumption (watts)        │
│  Guardrail Metrics: p99 latency, error rate       │
│  Duration: 7–28 days                              │
│  Decision: Statistical significance + effect size  │
└─────────────────────────────────────────────────┘
```

### 2.2 Randomization Strategies for Servers

**Server-level randomization** (recommended for Radiance):

1. **Simple random assignment**: Each server independently assigned to control/treatment with probability 0.5. Works when servers are homogeneous.

2. **Stratified randomization**: Group servers by hardware generation, rack location, or workload type, then randomize within strata. **Preferred** — reduces variance from hardware heterogeneity.

3. **Paired design**: Match servers by similar characteristics (same CPU, same rack, similar historical load), assign one of each pair to treatment. Most powerful for small fleet sizes.

4. **Switchback (crossover) design**: Each server alternates between control and treatment across time windows. Eliminates between-server variance entirely but introduces carryover effects.

```
Switchback Design Example:
                Hour 1    Hour 2    Hour 3    Hour 4
Server A:     [Control] [Treat]   [Control] [Treat]
Server B:     [Treat]   [Control] [Treat]   [Control]
```

> **Recommendation for Radiance**: Use **stratified randomization** for fleet-wide experiments and **paired design** for small-N experiments (< 20 servers). Reserve switchback for parameters with no carryover (e.g., CPU frequency scaling has near-instant effect; memory page cache changes have long carryover).

### 2.3 Hypothesis Formulation

Every experiment must pre-register:

1. **Null hypothesis (H₀)**: The optimization has no effect on the primary metric
   - H₀: μ_treatment = μ_control
   
2. **Alternative hypothesis (H₁)**: The optimization changes the primary metric
   - H₁: μ_treatment ≠ μ_control (two-sided)
   - H₁: μ_treatment < μ_control (one-sided, for power reduction)

3. **Primary metric**: One metric that drives the decision (e.g., average power consumption in watts)

4. **Guardrail metrics**: Metrics that must not degrade beyond a threshold (e.g., p99 latency must not increase > 5%)

5. **Minimum Detectable Effect (MDE)**: The smallest effect worth detecting (e.g., 3% power reduction)

> **Rule**: One primary metric per experiment. Everything else is a guardrail or secondary metric. This prevents multiple-testing inflation.

---

## 3. Statistical Tests for Performance Metrics

### 3.1 Test Selection Decision Tree

```
                    Is your metric continuous?
                    /                        \
                  YES                         NO (binary)
                  /                             \
        Is n ≥ 30 per group?              Use Chi-squared
        /                \                 or Fisher's exact
      YES                NO
      /                    \
  Are distributions        Use Mann-Whitney U
  approximately normal     or permutation test
  (or CLT applies)?
    /            \
  YES            NO (heavy tails,
  /              extreme skew)
Welch's          Bootstrap or
t-test           Mann-Whitney U
```

### 3.2 Welch's t-test (Primary Recommendation)

**When to use**: Comparing means of two groups with continuous metrics, n ≥ 30 per group, even with unequal variances.

**Why Welch's over Student's t**: Welch's t-test does not assume equal variances between groups — critical for infrastructure where treatment may change variance (e.g., an optimization that reduces average power may also reduce power variance).

**Formula**:

```
t = (X̄₁ - X̄₂) / √(s₁²/n₁ + s₂²/n₂)

Where:
  X̄₁, X̄₂  = sample means of control and treatment
  s₁², s₂² = sample variances
  n₁, n₂   = sample sizes

Degrees of freedom (Welch-Satterthwaite):
  df = (s₁²/n₁ + s₂²/n₂)² / [(s₁²/n₁)²/(n₁-1) + (s₂²/n₂)²/(n₂-1)]
```

**Key properties**:
- Robust to unequal variances
- Robust to moderate non-normality when n ≥ 30 (Central Limit Theorem)
- Directly estimates the mean difference — what we usually care about for power/performance
- Well-understood confidence intervals

> **Source**: Ergin & Koskan (2023) compared Student's t, Welch's t, and Mann-Whitney U across violations of parametric assumptions. Welch's t maintained correct Type I error rates even with unequal variances and moderate non-normality. ([ResearchGate](https://www.researchgate.net/publication/373523075))

**Python implementation**:

```python
from scipy import stats

def welch_t_test(control: np.ndarray, treatment: np.ndarray, alpha: float = 0.05):
    """
    Two-sample Welch's t-test for infrastructure metrics.
    
    Returns:
        t_stat: Test statistic
        p_value: Two-sided p-value
        ci: 95% confidence interval for the difference
        effect_size: Cohen's d
    """
    t_stat, p_value = stats.ttest_ind(control, treatment, equal_var=False)
    
    # Confidence interval for the difference
    mean_diff = treatment.mean() - control.mean()
    se = np.sqrt(treatment.var(ddof=1)/len(treatment) + control.var(ddof=1)/len(control))
    
    # Welch-Satterthwaite degrees of freedom
    s1, s2 = control.var(ddof=1), treatment.var(ddof=1)
    n1, n2 = len(control), len(treatment)
    df = (s1/n1 + s2/n2)**2 / ((s1/n1)**2/(n1-1) + (s2/n2)**2/(n2-1))
    
    t_crit = stats.t.ppf(1 - alpha/2, df)
    ci = (mean_diff - t_crit * se, mean_diff + t_crit * se)
    
    # Cohen's d (pooled standard deviation)
    pooled_std = np.sqrt(((n1-1)*s1 + (n2-1)*s2) / (n1+n2-2))
    cohens_d = mean_diff / pooled_std
    
    return {
        't_statistic': t_stat,
        'p_value': p_value,
        'mean_difference': mean_diff,
        'confidence_interval': ci,
        'cohens_d': cohens_d,
        'degrees_of_freedom': df
    }
```

### 3.3 Mann-Whitney U Test (Non-parametric Alternative)

**When to use**: 
- Small samples (n < 30 per group)
- Heavily skewed distributions that resist transformation
- Ordinal data or when you care about *stochastic dominance* rather than mean difference
- As a robustness check alongside Welch's t-test

**What it actually tests**: Whether values from one group tend to be larger than values from the other (stochastic dominance). It does **not** compare means or medians — it compares the probability P(X_treatment > X_control).

> **Source**: Statsig's analysis notes: "Mann-Whitney just ranks your data points and compares the groups — no assumptions about bell curves required... instead of comparing average revenue between groups, you're asking a simpler question: which group tends to have higher values overall?" ([Statsig](https://www.statsig.com/perspectives/mannwhitney-nonparametric-abtesting))

> **Caution**: Georgiev (2024) argues that for mean-based metrics (which most infrastructure metrics are), Welch's t-test is perfectly suitable even for non-normal data, and Mann-Whitney can be misleading because it tests a different hypothesis than "are the means different?" ([Analytics Toolkit](https://blog.analytics-toolkit.com/2024/stop-abusing-the-mann-whitney-u-test-mwu/))

**Formula**:

```
U₁ = R₁ - n₁(n₁+1)/2

Where:
  R₁ = sum of ranks for group 1
  n₁ = sample size of group 1

For large samples, the test statistic is approximately normal:
  z = (U - n₁n₂/2) / √(n₁n₂(n₁+n₂+1)/12)
```

**Python implementation**:

```python
from scipy import stats

def mann_whitney_test(control: np.ndarray, treatment: np.ndarray):
    """
    Mann-Whitney U test for non-parametric comparison.
    Use as robustness check alongside Welch's t-test.
    """
    u_stat, p_value = stats.mannwhitneyu(
        control, treatment, alternative='two-sided'
    )
    
    # Rank-biserial correlation (effect size for Mann-Whitney)
    n1, n2 = len(control), len(treatment)
    r = 1 - (2 * u_stat) / (n1 * n2)
    
    return {
        'u_statistic': u_stat,
        'p_value': p_value,
        'rank_biserial_r': r,  # -1 to 1, like correlation
        'n_control': n1,
        'n_treatment': n2
    }
```

### 3.4 Bootstrap Confidence Intervals (Recommended Supplement)

**When to use**: Always, as a supplement. Bootstrap methods make no distributional assumptions and provide intuitive confidence intervals for any statistic (mean, median, percentiles, ratios).

**Particularly valuable for infrastructure metrics because**:
- Power consumption and latency distributions are often heavy-tailed
- We frequently care about percentiles (p95, p99 latency) not just means
- Bootstrap handles ratio metrics naturally (e.g., performance-per-watt)

```python
def bootstrap_ci(control: np.ndarray, treatment: np.ndarray, 
                 statistic=np.mean, n_bootstrap=10000, alpha=0.05):
    """
    Bootstrap confidence interval for the difference in any statistic.
    Works for means, medians, percentiles, ratios, etc.
    """
    diffs = []
    for _ in range(n_bootstrap):
        ctrl_sample = np.random.choice(control, size=len(control), replace=True)
        treat_sample = np.random.choice(treatment, size=len(treatment), replace=True)
        diffs.append(statistic(treat_sample) - statistic(ctrl_sample))
    
    diffs = np.array(diffs)
    ci_lower = np.percentile(diffs, 100 * alpha/2)
    ci_upper = np.percentile(diffs, 100 * (1 - alpha/2))
    
    return {
        'observed_diff': statistic(treatment) - statistic(control),
        'ci_lower': ci_lower,
        'ci_upper': ci_upper,
        'bootstrap_se': diffs.std(),
        'p_value_approx': np.mean(diffs <= 0) * 2  # two-sided
    }

# Example: Bootstrap CI for p99 latency difference
result = bootstrap_ci(
    control_latencies, treatment_latencies,
    statistic=lambda x: np.percentile(x, 99)
)
```

### 3.5 Permutation Test (Exact Non-parametric)

**When to use**: Small samples where even bootstrap may be unreliable (n < 15 per group). Provides exact p-values by enumerating all possible assignments.

```python
def permutation_test(control: np.ndarray, treatment: np.ndarray, 
                     n_permutations=100000):
    """
    Permutation test — the gold standard for small samples.
    Tests whether the observed difference could arise by chance
    under random assignment.
    """
    observed_diff = treatment.mean() - control.mean()
    combined = np.concatenate([control, treatment])
    n_ctrl = len(control)
    
    count_extreme = 0
    for _ in range(n_permutations):
        np.random.shuffle(combined)
        perm_diff = combined[n_ctrl:].mean() - combined[:n_ctrl].mean()
        if abs(perm_diff) >= abs(observed_diff):
            count_extreme += 1
    
    return {
        'observed_diff': observed_diff,
        'p_value': count_extreme / n_permutations
    }
```

### 3.6 Recommendation Matrix for Radiance

| Scenario | Primary Test | Supplement | Rationale |
|----------|-------------|------------|-----------|
| Fleet-wide experiment (n ≥ 30 servers/group) | Welch's t-test | Bootstrap CI | CLT applies; mean difference is the target |
| Small fleet (n < 30 servers/group) | Permutation test | Mann-Whitney U | Exact inference; no distributional assumptions |
| Tail latency comparison (p95, p99) | Bootstrap CI | — | No parametric test for percentile differences |
| Binary metric (error rate, SLA compliance) | Chi-squared / Fisher's exact | — | Standard for proportions |
| Time-series comparison (switchback design) | Paired t-test or Wilcoxon signed-rank | Bootstrap CI | Accounts for within-server correlation |

---

## 4. Sample Size Calculation

### 4.1 The Fundamental Formula

For a two-sample t-test comparing means:

```
n = 2 × [(z_{α/2} + z_β)² × σ²] / δ²

Where:
  n     = sample size per group
  z_{α/2} = critical value for significance level (1.96 for α=0.05)
  z_β   = critical value for power (0.84 for 80% power, 1.28 for 90%)
  σ     = standard deviation of the metric
  δ     = minimum detectable effect (absolute difference)

Equivalently, using relative MDE:
  n = 2 × [(z_{α/2} + z_β)² × CV²] / (MDE_relative)²

Where:
  CV = coefficient of variation (σ/μ)
  MDE_relative = δ/μ (e.g., 0.05 for 5% relative change)
```

### 4.2 Practical Sample Size Tables for Infrastructure

**Assumptions**: Two-sided test, α = 0.05

| Relative MDE | CV = 0.10 | CV = 0.20 | CV = 0.30 | CV = 0.50 |
|-------------|-----------|-----------|-----------|-----------|
| **Power = 80%** | | | | |
| 2% | 197 | 786 | 1,769 | 4,914 |
| 3% | 88 | 350 | 786 | 2,184 |
| 5% | 32 | 126 | 283 | 786 |
| 10% | 8 | 32 | 71 | 197 |
| 15% | 4 | 14 | 32 | 88 |
| **Power = 90%** | | | | |
| 2% | 264 | 1,053 | 2,369 | 6,581 |
| 3% | 117 | 468 | 1,053 | 2,925 |
| 5% | 43 | 169 | 379 | 1,053 |
| 10% | 11 | 43 | 95 | 264 |
| 15% | 5 | 19 | 43 | 117 |

> **Reading the table**: With CV=0.20 (typical for server power consumption), to detect a 5% reduction with 80% power, you need **126 measurement intervals per group**. With 10 servers per group measured every 5 minutes over 24 hours, that's 2,880 measurements per server — but **autocorrelation** means effective sample size is much smaller (see §4.3).

### 4.3 Adjusting for Autocorrelation (Critical for Infrastructure)

Server metrics are time-series data. Consecutive 5-minute power readings from the same server are highly correlated. The **effective sample size** is much smaller than the raw count:

```
n_effective = n / (1 + (n-1) × ρ̄)

Where:
  n = raw number of observations
  ρ̄ = average autocorrelation

Simplified (for large n):
  n_effective ≈ n × (1 - ρ) / (1 + ρ)

Example:
  n = 2,880 (24 hours of 5-min readings)
  ρ = 0.85 (typical for power consumption)
  n_effective ≈ 2,880 × 0.15 / 1.85 ≈ 233
```

**Practical approach**: Aggregate to longer intervals (hourly, 4-hourly) to reduce autocorrelation, then apply standard formulas. Alternatively, use the **server** as the unit of analysis (one observation per server = mean over the experiment period), which eliminates within-server autocorrelation entirely.

### 4.4 Server-Level Analysis (Recommended)

When using servers as the unit of analysis:

```
Required servers per group = 2 × [(z_{α/2} + z_β)² × CV_between²] / (MDE_relative)²

Where:
  CV_between = between-server coefficient of variation
```

**Typical values for server power consumption**:
- CV_between ≈ 0.05–0.15 (homogeneous fleet)
- CV_between ≈ 0.15–0.30 (heterogeneous fleet)

| Relative MDE | CV_between = 0.05 | CV_between = 0.10 | CV_between = 0.15 | CV_between = 0.20 |
|-------------|-------------------|-------------------|-------------------|-------------------|
| 3% | 22 | 88 | 197 | 350 |
| 5% | 8 | 32 | 71 | 126 |
| 10% | 2 | 8 | 18 | 32 |
| 15% | 1 | 4 | 8 | 14 |

> **Key insight**: For a homogeneous fleet (CV_between = 0.10), detecting a 5% power reduction with 80% power requires only **32 servers per group** (64 total). This is achievable for most data center deployments.

### 4.5 Python Sample Size Calculator

```python
from scipy import stats
import numpy as np

def calculate_sample_size(
    mde_relative: float,      # e.g., 0.05 for 5%
    cv: float,                 # coefficient of variation
    alpha: float = 0.05,       # significance level
    power: float = 0.80,       # statistical power
    two_sided: bool = True     # two-sided test
) -> int:
    """
    Calculate required sample size per group for a two-sample t-test.
    
    Args:
        mde_relative: Minimum detectable effect as relative change
        cv: Coefficient of variation of the metric
        alpha: Significance level
        power: Desired statistical power
        two_sided: Whether to use two-sided test
    
    Returns:
        Required sample size per group
    """
    if two_sided:
        z_alpha = stats.norm.ppf(1 - alpha/2)
    else:
        z_alpha = stats.norm.ppf(1 - alpha)
    
    z_beta = stats.norm.ppf(power)
    
    n = 2 * ((z_alpha + z_beta) ** 2 * cv ** 2) / (mde_relative ** 2)
    
    return int(np.ceil(n))

# Example: How many servers needed to detect 5% power reduction?
n = calculate_sample_size(
    mde_relative=0.05,
    cv=0.10,           # between-server CV for homogeneous fleet
    alpha=0.05,
    power=0.80
)
print(f"Required servers per group: {n}")  # → 32
```

> **Source**: Zhou, Lu & Shallah (Apple, 2023), "All about sample-size calculations for A/B testing: novel extensions & practical guide" ([arXiv:2305.16459](https://arxiv.org/pdf/2305.16459v1.pdf)) — covers sample size for correlated data and relative treatment effects.

---

## 5. Measurement Windows

### 5.1 Minimum Duration Rules

Infrastructure experiments must run long enough to capture:

| Cycle | Minimum Duration | Rationale |
|-------|-----------------|-----------|
| **Diurnal cycle** | 24 hours | Workload varies by time of day |
| **Weekly cycle** | 7 days | Weekday vs. weekend patterns |
| **Monthly cycle** | 28+ days | Billing cycles, batch jobs |
| **Seasonal variation** | Context-dependent | Holiday traffic, weather (cooling) |

> **Rule of thumb**: Run for at least **one full week** to capture weekday/weekend variation. Extend to **two weeks** for high-variance metrics or small effect sizes.

> **Source**: Statsig recommends: "Enforce a minimum exposure window so you cover typical usage cycles. A practical rule is at least one full week to catch weekday and weekend patterns." ([Statsig](https://www.statsig.com/perspectives/sequentialtestingreduceabtime))

### 5.2 Duration Calculation from Power Analysis

Given a fixed number of servers, the required duration is:

```
Duration = n_required / (n_servers × measurements_per_unit_time)

Adjusted for autocorrelation:
Duration = n_required / (n_servers × effective_measurements_per_unit_time)

Example:
  Need 126 effective measurements per group
  Have 10 servers per group
  Effective measurements per server per day ≈ 4 (hourly aggregates, ρ ≈ 0.5)
  Duration = 126 / (10 × 4) ≈ 3.2 days → round up to 7 days (full week)
```

### 5.3 Warm-up and Cool-down Periods

```
┌──────────┬─────────────────────────────┬──────────┐
│ WARM-UP  │     MEASUREMENT WINDOW      │ COOL-DOWN│
│ (discard)│     (data used for test)     │ (discard)│
│ 1-4 hrs  │     7-28 days               │ 1-4 hrs  │
└──────────┴─────────────────────────────┴──────────┘
```

- **Warm-up**: After applying an optimization, caches refill, JIT compilers re-optimize, memory allocators settle. Discard the first 1–4 hours of data.
- **Cool-down**: Before reverting, capture steady-state. Discard data from the revert transition.

### 5.4 Radiance Measurement Window Guidelines

| Optimization Type | Minimum Window | Recommended Window | Warm-up |
|-------------------|---------------|-------------------|---------|
| CPU governor/frequency | 7 days | 14 days | 1 hour |
| Memory allocation policy | 14 days | 28 days | 4 hours |
| I/O scheduler | 7 days | 14 days | 2 hours |
| Container resource limits | 7 days | 14 days | 1 hour |
| Kernel parameters (sysctl) | 7 days | 14 days | 2 hours |
| Cooling setpoint changes | 14 days | 28 days | 4 hours |
| Network buffer tuning | 7 days | 14 days | 1 hour |

---

## 6. Confounding Variables & Controls

### 6.1 Major Confounders in Server Experiments

| Confounder | Impact | Mitigation |
|-----------|--------|------------|
| **Time of day** | Workload varies 2–5× between peak and trough | Ensure equal time coverage; use paired/switchback designs |
| **Day of week** | Weekend traffic differs from weekday | Run full weeks; stratify analysis by day type |
| **Workload mix** | Different applications have different power profiles | Stratify servers by workload type; use CUPED with pre-experiment workload metrics |
| **Hardware heterogeneity** | Different CPU generations have different power characteristics | Stratify randomization by hardware generation; use paired designs |
| **Ambient temperature** | Affects cooling power and CPU throttling | Record ambient temp; include as covariate in analysis |
| **Software deployments** | Code changes during experiment alter workload | Freeze deployments during experiments; or record and adjust |
| **Noisy neighbors** | Co-located VMs/containers affect each other | Use dedicated hardware for experiments; or measure and adjust |
| **Maintenance events** | Reboots, patches, hardware replacements | Exclude affected servers; extend experiment duration |

### 6.2 Blocking and Stratification

**Blocking** groups experimental units into homogeneous blocks before randomization. For server experiments:

```python
def stratified_randomize(servers: List[Server], strata_key: str) -> dict:
    """
    Stratified randomization: within each stratum (e.g., hardware generation),
    randomly assign half to control and half to treatment.
    """
    strata = defaultdict(list)
    for server in servers:
        strata[getattr(server, strata_key)].append(server)
    
    assignments = {}
    for stratum_name, stratum_servers in strata.items():
        random.shuffle(stratum_servers)
        midpoint = len(stratum_servers) // 2
        for s in stratum_servers[:midpoint]:
            assignments[s.id] = 'control'
        for s in stratum_servers[midpoint:]:
            assignments[s.id] = 'treatment'
    
    return assignments

# Example: Stratify by hardware generation
assignments = stratified_randomize(fleet, strata_key='cpu_generation')
```

### 6.3 Difference-in-Differences (DiD)

For infrastructure experiments where randomization is imperfect or impossible, **Difference-in-Differences** provides causal estimates:

```
Treatment Effect = (Y_treatment_post - Y_treatment_pre) - (Y_control_post - Y_control_pre)

Where:
  Y_treatment_post = treatment group metric after optimization
  Y_treatment_pre  = treatment group metric before optimization
  Y_control_post   = control group metric after optimization (unchanged)
  Y_control_pre    = control group metric before optimization
```

This removes time-invariant confounders (hardware differences) and common time trends (seasonal workload changes).

### 6.4 Handling Non-Stationarity

Server workloads are non-stationary. Two approaches:

1. **Normalization**: Express metrics relative to workload
   ```
   Efficiency = Power / Throughput  (watts per request)
   ```
   This creates a stationary metric even when workload varies.

2. **Regression adjustment**: Include workload as a covariate
   ```
   Power_adjusted = Power - β × (Workload - Workload_mean)
   ```
   This is essentially CUPED applied to infrastructure metrics (see §7).

---

## 7. Variance Reduction (CUPED)

### 7.1 What is CUPED?

**CUPED** (Controlled-experiment Using Pre-Experiment Data) uses pre-experiment measurements to reduce metric variance, enabling faster experiments or smaller sample sizes.

> **Source**: Deng, Xu, Kohavi & Walker (Microsoft, 2013), "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data," WSDM '13. ([Paper](https://robotics.stanford.edu/~ronnyk/2013-02CUPEDImprovingSensitivityOfControlledExperiments.pdf))

### 7.2 The CUPED Formula

```
Y_adjusted = Y_post - θ × (X_pre - X̄_pre)

Where:
  Y_post  = post-experiment metric value
  X_pre   = pre-experiment metric value (same metric, measured before experiment)
  X̄_pre  = overall mean of pre-experiment metric
  θ       = Cov(Y_post, X_pre) / Var(X_pre)  (optimal coefficient)

Variance reduction:
  Var(Y_adjusted) = Var(Y_post) × (1 - ρ²)

Where:
  ρ = correlation between pre and post measurements
```

### 7.3 Why CUPED is Powerful for Infrastructure

Server metrics are highly autocorrelated — a server that consumed 400W last week will likely consume ~400W this week (absent changes). This means **ρ is typically 0.7–0.95** for infrastructure metrics.

| Pre-post correlation (ρ) | Variance reduction | Equivalent sample size multiplier |
|--------------------------|-------------------|----------------------------------|
| 0.50 | 25% | 1.33× |
| 0.70 | 51% | 2.04× |
| 0.80 | 64% | 2.78× |
| 0.90 | 81% | 5.26× |
| 0.95 | 90% | 10.0× |

> **Key insight**: With ρ = 0.90 (typical for server power), CUPED gives you the equivalent of **10× more data**. An experiment that would need 100 servers can achieve the same power with just 10 servers.

### 7.4 CUPED++ (Extended Variance Reduction)

Eppo's CUPED++ extends the original by regressing on **multiple** pre-experiment covariates:

```
Y_adjusted = Y_post - β₁×X₁_pre - β₂×X₂_pre - ... - βₖ×Xₖ_pre

Where X₁...Xₖ include:
  - Pre-experiment value of the primary metric
  - Pre-experiment values of related metrics (CPU utilization, request rate, etc.)
  - Server properties (hardware generation, rack location, etc.)
```

> **Source**: Spotify's Confidence platform implements "full regression adjustment" following Negi & Wooldridge (2021), which is more precise than original CUPED. ([Spotify Confidence Docs](https://confidence.spotify.com/docs/stats/variance-reduction))

### 7.5 CUPED Implementation for Radiance

```python
import numpy as np
from sklearn.linear_model import LinearRegression

def cuped_adjustment(
    y_post: np.ndarray,          # Post-experiment metric per server
    x_pre: np.ndarray,           # Pre-experiment metric per server
    group: np.ndarray,           # 0=control, 1=treatment
    additional_covariates: np.ndarray = None  # Optional: CPU gen, rack, etc.
) -> dict:
    """
    CUPED variance reduction for infrastructure experiments.
    
    Returns adjusted treatment effect with reduced variance.
    """
    # Build covariate matrix
    if additional_covariates is not None:
        X = np.column_stack([x_pre, additional_covariates])
    else:
        X = x_pre.reshape(-1, 1)
    
    # Fit separate regressions for control and treatment (CUPED++)
    ctrl_mask = group == 0
    treat_mask = group == 1
    
    reg_ctrl = LinearRegression().fit(X[ctrl_mask], y_post[ctrl_mask])
    reg_treat = LinearRegression().fit(X[treat_mask], y_post[treat_mask])
    
    # Adjusted means (Negi-Wooldridge estimator)
    X_mean = X.mean(axis=0)
    
    y_ctrl_adj = y_post[ctrl_mask].mean() + reg_ctrl.coef_ @ (X_mean - X[ctrl_mask].mean(axis=0))
    y_treat_adj = y_post[treat_mask].mean() + reg_treat.coef_ @ (X_mean - X[treat_mask].mean(axis=0))
    
    # Treatment effect
    effect = y_treat_adj - y_ctrl_adj
    
    # Variance reduction rate
    y_residual_ctrl = y_post[ctrl_mask] - reg_ctrl.predict(X[ctrl_mask])
    y_residual_treat = y_post[treat_mask] - reg_treat.predict(X[treat_mask])
    
    var_original = y_post[ctrl_mask].var() + y_post[treat_mask].var()
    var_adjusted = y_residual_ctrl.var() + y_residual_treat.var()
    variance_reduction = 1 - var_adjusted / var_original
    
    return {
        'adjusted_effect': effect,
        'unadjusted_effect': y_post[treat_mask].mean() - y_post[ctrl_mask].mean(),
        'variance_reduction_rate': variance_reduction,
        'ctrl_adjusted_mean': y_ctrl_adj,
        'treat_adjusted_mean': y_treat_adj
    }
```

---

## 8. Sequential Testing & Early Stopping

### 8.1 The Peeking Problem

If you check your experiment results daily and stop when p < 0.05, your actual false positive rate is **much higher than 5%**. Spotify's analysis shows that with continuous monitoring, the true FPR can exceed 20–30%.

> **Source**: Spotify Engineering: "After we've conducted the first two tests, a false positive can be obtained in the first test or in the second test, given that the first test was negative... The true false positive rate grows quickly, and after repeated tests the experimenter encounters a true false positive rate that severely exceeds the intended 5% rate." ([Spotify Engineering](https://engineering.atspotify.com/2023/03/choosing-sequential-testing-framework-comparisons-and-discussions))

### 8.2 Sequential Testing Methods Compared

Based on Spotify's comprehensive Monte Carlo comparison (100,000 replications):

| Method | FPR Control | Power (0.2σ effect) | Requires n estimate | Data mode |
|--------|------------|---------------------|--------------------|-----------| 
| **Group Sequential Test (GST)** | ✅ Exact | **90%** (best) | Yes | Batch |
| **mSPRT** (Optimizely/Netflix) | ✅ Conservative | 72–77% | No (but helps) | Streaming |
| **GAVI** (Eppo) | ✅ Conservative | 72–76% | No (but helps) | Streaming |
| **Bonferroni** | ✅ Conservative | 62–75% | No | Batch |
| **Corrected-alpha** (Statsig) | ❌ Inflated (6–7%) | N/A | No | Any |
| **Fixed-sample t-test** (no peeking) | ✅ Exact | ~90% | Yes | Batch |

> **Source**: Schultzberg & Ankargren (Spotify, 2023), "Choosing a Sequential Testing Framework — Comparisons and Discussions" ([Spotify Engineering](https://engineering.atspotify.com/2023/03/choosing-sequential-testing-framework-comparisons-and-discussions)). Simulation code: [GitHub](https://github.com/MSchultzberg/SeqTestBlog/blob/main/20230321_sim_blogg.R)

### 8.3 Recommendation for Radiance: Group Sequential Test (GST)

**Why GST**: Radiance experiments collect data in daily batches (not streaming). We can estimate the expected sample size from fleet size and planned duration. GST provides the **highest power** in this setting.

**How GST works**: 

1. Before the experiment, specify the maximum sample size and number of planned interim analyses (e.g., daily checks for 14 days = 14 analyses)
2. Use an **alpha spending function** that allocates the total α = 0.05 across the interim analyses
3. At each analysis, compare the test statistic to a boundary that accounts for all previous looks
4. If the statistic crosses the **efficacy boundary** → stop and declare significant
5. If the statistic crosses the **futility boundary** → stop and declare no effect
6. Otherwise → continue collecting data

**Alpha spending functions**:

```
O'Brien-Fleming (conservative early, aggressive late):
  α(t) = 2 × [1 - Φ(z_{α/2} / √t)]
  
  Good for: Protecting against early false positives while maintaining
  high power at the planned end of the experiment.

Pocock (uniform spending):
  α(t) = α × ln(1 + (e-1) × t)
  
  Good for: When early stopping for efficacy is a priority.

Power family (Lan-DeMets):
  α(t) = α × t^ρ  (ρ=2 for quadratic, ρ=3 for cubic)
  
  Good for: Flexible spending; ρ=3 is very conservative early.
```

> **Recommendation**: Use **O'Brien-Fleming** spending for Radiance. It spends very little alpha early (protecting against false positives from noisy early data) while maintaining near-full power at the planned end.

### 8.4 Always Valid Inference (Fallback)

When you **cannot** estimate the sample size in advance (e.g., experiment on a dynamically scaling fleet), use the **mSPRT** (mixture Sequential Probability Ratio Test):

```
Always Valid p-value at time n:
  p_n = inf_{m ≤ n} [1 / Λ_m]

Where Λ_m is the likelihood ratio mixed over a prior on the effect size:
  Λ_n = ∫ L(θ; data_n) / L(0; data_n) × h(θ) dθ

For normal data with known variance:
  Λ_n = √(τ²/(n + τ²)) × exp(n² × X̄² / (2σ² × (n + τ²)))

Where τ² is the mixing parameter (set based on expected effect size).
```

> **Source**: Johari, Pekelis & Walsh (2015), "Always Valid Inference: Bringing Sequential Analysis to A/B Testing" ([arXiv:1512.04922](https://arxiv.org/abs/1512.04922))

### 8.5 Practical Sequential Testing Implementation

```python
from scipy import stats
import numpy as np

class GroupSequentialTest:
    """
    Group Sequential Test with O'Brien-Fleming alpha spending.
    Designed for Radiance infrastructure experiments.
    """
    
    def __init__(self, max_n: int, n_analyses: int, alpha: float = 0.05):
        self.max_n = max_n
        self.n_analyses = n_analyses
        self.alpha = alpha
        self.analyses_done = 0
        self.alpha_spent = 0.0
    
    def obrien_fleming_boundary(self, information_fraction: float) -> float:
        """
        O'Brien-Fleming spending function.
        Returns the cumulative alpha spent at this information fraction.
        """
        if information_fraction <= 0:
            return 0.0
        z = stats.norm.ppf(1 - self.alpha / 2) / np.sqrt(information_fraction)
        return 2 * (1 - stats.norm.cdf(z))
    
    def analyze(self, control: np.ndarray, treatment: np.ndarray) -> dict:
        """
        Perform interim analysis. Call at each planned analysis point.
        """
        self.analyses_done += 1
        current_n = len(control) + len(treatment)
        info_fraction = min(current_n / self.max_n, 1.0)
        
        # Alpha to spend at this analysis
        cumulative_alpha = self.obrien_fleming_boundary(info_fraction)
        incremental_alpha = cumulative_alpha - self.alpha_spent
        self.alpha_spent = cumulative_alpha
        
        # Welch's t-test
        t_stat, p_value = stats.ttest_ind(control, treatment, equal_var=False)
        
        # Decision
        if incremental_alpha > 0 and p_value < incremental_alpha:
            decision = 'STOP_SIGNIFICANT'
        elif info_fraction >= 1.0:
            decision = 'STOP_COMPLETE' if p_value < self.alpha else 'STOP_NOT_SIGNIFICANT'
        else:
            decision = 'CONTINUE'
        
        return {
            'analysis_number': self.analyses_done,
            'information_fraction': info_fraction,
            'p_value': p_value,
            'boundary': incremental_alpha,
            'decision': decision,
            'mean_diff': treatment.mean() - control.mean(),
            'alpha_spent_total': self.alpha_spent
        }
```

---

## 9. Multi-Armed Bandits

### 9.1 When Bandits Beat A/B Tests

Classical A/B testing allocates traffic equally (50/50) regardless of accumulating evidence. **Multi-armed bandits** dynamically shift allocation toward better-performing variants, reducing the cost of experimentation.

| Criterion | A/B Test | Multi-Armed Bandit |
|-----------|---------|-------------------|
| **Goal** | Identify the best variant with statistical rigor | Maximize cumulative reward while learning |
| **Allocation** | Fixed (50/50) | Dynamic (shifts toward winner) |
| **Regret** | High (equal allocation to inferior variant) | Low (minimizes time on inferior variant) |
| **Statistical guarantees** | Strong (controlled FPR, power) | Weaker (no fixed-sample guarantees) |
| **Best for** | One-time decisions, regulatory/safety | Continuous optimization, many variants |

> **For Radiance**: Use A/B tests for **validating** optimizations (Experimenter component). Use bandits for **exploring** the optimization space (E-RAD learning).

### 9.2 Thompson Sampling (Recommended for Radiance)

Thompson Sampling is a Bayesian bandit algorithm that naturally balances exploration and exploitation:

```
Algorithm: Thompson Sampling for Server Optimization

For each optimization variant k = 1, ..., K:
  1. Maintain a posterior distribution over the expected reward:
     - For normal rewards: N(μ_k, σ²_k)
     - Prior: N(μ₀, σ²₀)  (e.g., μ₀ = current performance, σ₀ = large)
  
  2. At each decision point:
     a. Sample θ_k ~ Posterior_k for each variant
     b. Select variant k* = argmax(θ_k)
     c. Apply variant k* to the next server/time-window
     d. Observe reward (e.g., -power_consumption for minimization)
     e. Update Posterior_k* with the new observation
```

**Why Thompson Sampling over UCB for infrastructure**:
- Naturally handles non-stationary rewards (server workloads change)
- Better empirical performance in environments with changing reward distributions
- Adaptive Thompson Sampling showed 24% lower cumulative regret than standard UCB in mutation environments

> **Source**: Yu (2025), "Application of Dynamic Multi-Armed Bandit in Real-Time System: Comparative Study of Thompson Sampling and UCB Algorithm," ITM Web of Conferences. ([Paper](https://www.itm-conferences.org/articles/itmconf/pdf/2025/09/itmconf_cseit2025_01029.pdf))

### 9.3 Thompson Sampling Implementation

```python
import numpy as np
from dataclasses import dataclass, field
from typing import List

@dataclass
class BanditArm:
    """One optimization variant."""
    name: str
    # Normal-Normal conjugate model
    mu: float = 0.0          # Posterior mean
    tau: float = 1.0          # Posterior precision (1/variance)
    n_pulls: int = 0
    total_reward: float = 0.0
    
    # Prior parameters
    mu_0: float = 0.0
    tau_0: float = 0.01       # Weak prior (large variance)
    known_variance: float = 1.0  # Observation noise variance

class ThompsonSamplingOptimizer:
    """
    Thompson Sampling for server optimization exploration.
    
    Each arm represents a different optimization configuration.
    Rewards are negative power consumption (higher = better = less power).
    """
    
    def __init__(self, arms: List[BanditArm]):
        self.arms = arms
    
    def select_arm(self) -> int:
        """Sample from each arm's posterior and select the best."""
        samples = []
        for arm in self.arms:
            # Sample from posterior N(mu, 1/tau)
            sample = np.random.normal(arm.mu, 1.0 / np.sqrt(arm.tau))
            samples.append(sample)
        return int(np.argmax(samples))
    
    def update(self, arm_index: int, reward: float):
        """Update posterior after observing reward."""
        arm = self.arms[arm_index]
        arm.n_pulls += 1
        arm.total_reward += reward
        
        # Normal-Normal conjugate update
        precision_obs = 1.0 / arm.known_variance
        arm.tau = arm.tau_0 + arm.n_pulls * precision_obs
        arm.mu = (arm.tau_0 * arm.mu_0 + precision_obs * arm.total_reward) / arm.tau
    
    def get_best_arm(self) -> int:
        """Return the arm with highest posterior mean."""
        return int(np.argmax([arm.mu for arm in self.arms]))
    
    def get_allocation_summary(self) -> dict:
        """Summary of pulls and estimated performance per arm."""
        total_pulls = sum(arm.n_pulls for arm in self.arms)
        return {
            arm.name: {
                'pulls': arm.n_pulls,
                'allocation_pct': arm.n_pulls / max(total_pulls, 1) * 100,
                'estimated_reward': arm.mu,
                'uncertainty': 1.0 / np.sqrt(arm.tau)
            }
            for arm in self.arms
        }

# Example usage for Radiance E-RAD
optimizer = ThompsonSamplingOptimizer([
    BanditArm(name="baseline", mu_0=-400, known_variance=100),
    BanditArm(name="cpu_powersave", mu_0=-400, known_variance=100),
    BanditArm(name="cpu_conservative", mu_0=-400, known_variance=100),
    BanditArm(name="cpu_schedutil", mu_0=-400, known_variance=100),
])

# Each round: select config, apply to server, observe power
for round in range(1000):
    arm_idx = optimizer.select_arm()
    # ... apply optimization, measure power ...
    reward = -observed_power_watts  # negative because we minimize
    optimizer.update(arm_idx, reward)
```

### 9.4 Contextual Bandits for Server Optimization

Standard bandits ignore context (workload type, time of day, hardware). **Contextual bandits** condition the decision on observable features:

```
At each decision point:
  1. Observe context x = [workload_type, time_of_day, cpu_temp, request_rate, ...]
  2. For each arm k, estimate E[reward | x, arm=k] using a model
  3. Select arm with highest estimated reward (+ exploration bonus)
  4. Observe reward, update model
```

This is the natural framework for E-RAD: the optimization should depend on the current server state.

> **Source**: Foo & Chang (2025), "Integrating Multi-Armed Bandit, Active Learning, and Distributed Computing for Scalable Optimization" ([arXiv:2601.00615](https://arxiv.org/html/2601.00615v1)) — proposes ALMAB-DC framework combining bandits with surrogate modeling for expensive black-box optimization.

---

## 10. Decision Criteria & Rollout Rules

### 10.1 The Decision Framework

Every experiment produces a decision through this framework:

```
┌─────────────────────────────────────────────────────────┐
│                    DECISION MATRIX                       │
│                                                          │
│  1. Statistical Significance: p < α (typically 0.05)     │
│  2. Practical Significance: |effect| > MDE               │
│  3. Guardrail Check: No guardrail metric degraded        │
│  4. Confidence Interval: CI excludes zero AND MDE        │
│                                                          │
│  ALL FOUR → SHIP                                         │
│  1+2+3 but not 4 → EXTEND experiment                    │
│  1 but not 2 → STATISTICALLY significant but             │
│                 PRACTICALLY insignificant → DO NOT SHIP  │
│  Guardrail violated → REVERT immediately                 │
│  None → NO EFFECT DETECTED → DO NOT SHIP                │
└─────────────────────────────────────────────────────────┘
```

### 10.2 Effect Size Interpretation

**Cohen's d** for infrastructure metrics:

| Cohen's d | Interpretation | Infrastructure Example |
|-----------|---------------|----------------------|
| 0.01–0.10 | Negligible | < 1% power change |
| 0.10–0.30 | Small | 1–3% power reduction |
| 0.30–0.50 | Medium | 3–8% power reduction |
| 0.50–0.80 | Large | 8–15% power reduction |
| > 0.80 | Very large | > 15% power reduction |

> **Source**: Sullivan & Feinn (2012), "Using Effect Size—or Why the P Value Is Not Enough," J Grad Med Educ. ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3444174/))

**For Radiance**: Set the MDE based on business value:

```
MDE = Cost_of_experiment / (Expected_savings_per_unit × Fleet_size × Time_horizon)

Example:
  Experiment cost: 14 days of suboptimal allocation on 50% of fleet
  Fleet: 1000 servers at $0.10/hr each
  If optimization saves 5% power → $0.005/hr/server
  Annual savings: $0.005 × 1000 × 8760 = $43,800
  
  MDE should be set where annual savings justify the experiment cost.
  For most Radiance experiments: MDE = 3–5% relative change.
```

### 10.3 Confidence Intervals Over p-values

**Always report confidence intervals**, not just p-values. A CI tells you:

1. **Direction**: Is the effect positive or negative?
2. **Magnitude**: How large is the effect?
3. **Precision**: How certain are we about the magnitude?
4. **Significance**: Does the CI exclude zero?

```
Example output:
  Treatment effect: -18.5 watts (95% CI: [-24.2, -12.8])
  Relative effect: -4.6% (95% CI: [-6.1%, -3.2%])
  Cohen's d: 0.42 (medium effect)
  p-value: 0.0003
  
  Interpretation: The optimization reduces power consumption by 
  12.8 to 24.2 watts per server (95% confidence). The entire CI 
  is below zero AND below the MDE of -8 watts. → SHIP.
```

### 10.4 Guardrail Metrics

Guardrails prevent shipping optimizations that improve the primary metric at the cost of something else:

| Guardrail | Threshold | Action if Violated |
|-----------|-----------|-------------------|
| p99 latency | Must not increase > 5% | Revert immediately |
| Error rate | Must not increase > 0.1% absolute | Revert immediately |
| CPU thermal throttling events | Must not increase | Revert immediately |
| Memory OOM events | Must not increase | Revert immediately |
| Disk I/O latency | Must not increase > 10% | Investigate; may continue |

### 10.5 Rollout Decision Checklist

```markdown
## Experiment Rollout Decision

**Experiment**: [name]
**Date**: [date]
**Duration**: [X days]
**Primary metric**: [metric name]

### Statistical Results
- [ ] p-value < 0.05 (or sequential boundary crossed)
- [ ] Effect size > MDE ([X]% vs [MDE]% threshold)
- [ ] 95% CI excludes zero: [lower, upper]
- [ ] 95% CI excludes MDE: [lower, upper] vs MDE

### Guardrail Check
- [ ] p99 latency: [change]% (threshold: < 5%)
- [ ] Error rate: [change]% (threshold: < 0.1%)
- [ ] Thermal events: [count] (threshold: no increase)
- [ ] OOM events: [count] (threshold: no increase)

### Practical Assessment
- [ ] Effect is consistent across server strata (hardware generations)
- [ ] Effect is consistent across time periods (weekday/weekend)
- [ ] No anomalous behavior in secondary metrics
- [ ] Warm-up period was excluded from analysis

### Decision
- [ ] **SHIP**: All criteria met → Roll out to 100% of fleet
- [ ] **EXTEND**: Promising but inconclusive → Run [X] more days
- [ ] **REVERT**: Guardrail violated or negative effect → Revert immediately
- [ ] **NO SHIP**: No significant effect → Archive learnings

**Approved by**: [name]
**Date**: [date]
```

---

## 11. Worked Examples

### 11.1 Example: CPU Governor Optimization

**Scenario**: Test whether switching from `performance` to `schedutil` CPU governor reduces power consumption without degrading latency.

**Setup**:
- Fleet: 200 servers, 2 hardware generations (100 each)
- Stratified randomization: 50 control + 50 treatment per generation
- Primary metric: Average power consumption (watts)
- Guardrail: p99 request latency
- MDE: 5% power reduction
- Pre-experiment CV_between: 0.12
- Pre-post correlation (ρ): 0.88

**Sample size check**:
```python
n_raw = calculate_sample_size(mde_relative=0.05, cv=0.12)  # → 46 per group
# With CUPED (ρ=0.88): n_effective = 46 × (1 - 0.88²) = 46 × 0.226 ≈ 11 per group
# We have 50 per group per stratum → well powered ✓
```

**Duration**: 14 days (2 full weeks to capture weekly patterns)

**Results after 14 days**:

```
Control (n=100 servers):
  Mean power: 398.2 W, SD: 47.8 W

Treatment (n=100 servers):
  Mean power: 379.5 W, SD: 44.1 W

Welch's t-test:
  t = -2.88, p = 0.0044
  Mean difference: -18.7 W
  95% CI: [-31.5, -5.9] W
  Relative effect: -4.7%
  Cohen's d: 0.41

CUPED-adjusted:
  Adjusted mean difference: -19.2 W
  95% CI: [-25.1, -13.3] W  (narrower!)
  p < 0.0001

Guardrail (p99 latency):
  Control: 142 ms, Treatment: 145 ms
  Difference: +2.1% (within 5% threshold) ✓

Bootstrap CI for p99 latency difference:
  95% CI: [-1.2%, +5.4%]
  Upper bound close to threshold → monitor closely
```

**Decision**: SHIP with monitoring. The power reduction is statistically and practically significant. The p99 latency increase is within bounds but near the threshold — implement with enhanced latency monitoring for the first week of full rollout.

### 11.2 Example: Sequential Test with Early Stopping

**Scenario**: Testing a memory page reclaim optimization. Using GST with O'Brien-Fleming spending, planned for 14 daily analyses.

```
Day  | Info Fraction | p-value | OBF Boundary | Decision
-----|---------------|---------|--------------|----------
  1  |     0.07      | 0.42    |   0.00001    | CONTINUE
  2  |     0.14      | 0.18    |   0.0003     | CONTINUE
  3  |     0.21      | 0.08    |   0.002      | CONTINUE
  4  |     0.29      | 0.03    |   0.006      | CONTINUE
  5  |     0.36      | 0.012   |   0.012      | CONTINUE (barely)
  6  |     0.43      | 0.005   |   0.018      | STOP ✓ (p < boundary)
  7  |     ---       | ---     |   ---        | ---
```

**Result**: Experiment stopped at day 6 (instead of 14), saving 8 days. The optimization showed a clear effect that crossed the O'Brien-Fleming boundary. Total alpha spent: 0.018 out of 0.05 budget.

---

## 12. Implementation Guidance for Radiance

### 12.1 Experimenter Component Design

The Experimenter component should implement:

```
┌─────────────────────────────────────────────────────┐
│                 EXPERIMENTER                         │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────┐ │
│  │ Experiment    │  │ Assignment   │  │ Analysis  │ │
│  │ Registry      │  │ Engine       │  │ Engine    │ │
│  │               │  │              │  │           │ │
│  │ - Define exp  │  │ - Stratified │  │ - Welch t │ │
│  │ - Set MDE     │  │   random     │  │ - CUPED   │ │
│  │ - Set metrics │  │ - Paired     │  │ - GST     │ │
│  │ - Set guards  │  │ - Switchback │  │ - Bootstrap│ │
│  └──────────────┘  └──────────────┘  └───────────┘ │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐                 │
│  │ Decision      │  │ Reporting    │                 │
│  │ Engine        │  │ Engine       │                 │
│  │               │  │              │                 │
│  │ - Ship/revert │  │ - CI plots   │                 │
│  │ - Guardrails  │  │ - Power calc │                 │
│  │ - Auto-stop   │  │ - Audit log  │                 │
│  └──────────────┘  └──────────────┘                 │
└─────────────────────────────────────────────────────┘
```

### 12.2 E-RAD Learning Validation

E-RAD uses experiments to validate that its learned optimizations actually work:

```
E-RAD Learning Loop:
  1. E-RAD proposes optimization O based on learned model
  2. Experimenter creates A/B test: Control vs. O
  3. Experiment runs for minimum duration
  4. Analysis Engine evaluates results
  5. If SHIP → E-RAD's model is validated; apply fleet-wide
     If NO SHIP → E-RAD updates model with negative signal
     If REVERT → E-RAD penalizes this optimization strongly
  6. E-RAD proposes next optimization (informed by all prior experiments)
```

### 12.3 Bandit-Experiment Hybrid

For E-RAD's exploration phase, combine bandits with validation:

```
Phase 1: EXPLORATION (Thompson Sampling)
  - E-RAD uses contextual bandits to explore optimization space
  - Each arm = a different configuration
  - Runs on a small subset of fleet (10-20%)
  - Duration: Until one arm clearly dominates (posterior probability > 0.95)

Phase 2: VALIDATION (A/B Test)
  - Best arm from Phase 1 becomes the treatment
  - Full A/B test on representative fleet subset
  - GST with O'Brien-Fleming spending
  - Duration: 7-14 days minimum

Phase 3: ROLLOUT
  - If validated → gradual rollout (10% → 25% → 50% → 100%)
  - Monitor guardrails at each stage
  - Automatic revert if guardrails violated
```

### 12.4 Metric Definitions for Radiance

| Metric | Definition | Type | Aggregation |
|--------|-----------|------|-------------|
| `power_watts` | Server power draw | Primary | Mean per server per hour |
| `pue` | Power Usage Effectiveness | Primary | Facility-level ratio |
| `perf_per_watt` | Requests per watt | Primary | Ratio metric |
| `p50_latency_ms` | Median request latency | Guardrail | Per-server percentile |
| `p99_latency_ms` | 99th percentile latency | Guardrail | Per-server percentile |
| `error_rate` | 5xx responses / total | Guardrail | Per-server proportion |
| `cpu_throttle_events` | Thermal throttling count | Guardrail | Per-server count |
| `oom_events` | Out-of-memory kills | Guardrail | Per-server count |
| `cpu_utilization` | CPU busy percentage | Secondary | Mean per server per hour |
| `memory_utilization` | Memory usage percentage | Secondary | Mean per server per hour |
| `io_wait` | I/O wait percentage | Secondary | Mean per server per hour |

---

## 13. References

### Academic Papers

1. **Deng, Xu, Kohavi & Walker (2013)**. "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data." WSDM '13. [Paper](https://robotics.stanford.edu/~ronnyk/2013-02CUPEDImprovingSensitivityOfControlledExperiments.pdf) — *The original CUPED paper.*

2. **Johari, Pekelis & Walsh (2015)**. "Always Valid Inference: Bringing Sequential Analysis to A/B Testing." [arXiv:1512.04922](https://arxiv.org/abs/1512.04922) — *Foundation for mSPRT and always-valid p-values.*

3. **Lazic et al. (2018)**. "Data center cooling using model-predictive control." NeurIPS 2018. [Paper](https://proceedings.neurips.cc/paper/7638-data-center-cooling-using-model-predictive-control.pdf) — *Google's RL-based data center optimization.*

4. **Howard et al. (2021)**. "Time-uniform, nonparametric, nonasymptotic confidence sequences." Annals of Statistics. [Paper](https://projecteuclid.org/journals/annals-of-statistics/volume-49/issue-2/Time-uniform-nonparametric-nonasymptotic-confidence-sequences/10.1214/20-AOS1991.full) — *Foundation for GAVI sequential testing.*

5. **Deng et al. (2023)**. "From Augmentation to Decomposition: A New Look at CUPED in 2023." [arXiv:2312.02935](https://arxiv.org/abs/2312.02935) — *Modern extensions of CUPED.*

6. **Zhou, Lu & Shallah (Apple, 2023)**. "All about sample-size calculations for A/B testing: novel extensions & practical guide." [arXiv:2305.16459](https://arxiv.org/pdf/2305.16459v1.pdf) — *Comprehensive sample size methodology.*

7. **Wei et al. (LinkedIn, 2025)**. "Beyond Basic A/B Testing: Improving Statistical Efficiency for Business Growth." [arXiv:2505.08128](https://arxiv.org/pdf/2505.08128) — *Advanced variance reduction and efficiency methods.*

8. **Ergin & Koskan (2023)**. "Comparison of Student-t, Welch's t, and Mann-Whitney U Tests in Terms of Type I Error Rate and Test Power." Selcuk J. Agricultural and Food Sciences. [ResearchGate](https://www.researchgate.net/publication/373523075) — *Empirical comparison of test robustness.*

9. **Yu (2025)**. "Application of Dynamic Multi-Armed Bandit in Real-Time System: Comparative Study of Thompson Sampling and UCB Algorithm." ITM Web of Conferences. [Paper](https://www.itm-conferences.org/articles/itmconf/pdf/2025/09/itmconf_cseit2025_01029.pdf) — *Bandit algorithm comparison in dynamic environments.*

10. **Foo & Chang (2025)**. "Integrating Multi-Armed Bandit, Active Learning, and Distributed Computing for Scalable Optimization." [arXiv:2601.00615](https://arxiv.org/html/2601.00615v1) — *ALMAB-DC framework for expensive black-box optimization.*

### Industry Resources

11. **Spotify Engineering (2023)**. "Choosing a Sequential Testing Framework — Comparisons and Discussions." [Blog](https://engineering.atspotify.com/2023/03/choosing-sequential-testing-framework-comparisons-and-discussions) — *Comprehensive comparison of GST, mSPRT, GAVI, Bonferroni.*

12. **Spotify Confidence**. "Variance Reduction (CUPED)." [Docs](https://confidence.spotify.com/docs/stats/variance-reduction) — *Production CUPED implementation details.*

13. **Eppo Docs**. "Running well powered experiments with smaller sample size." [Docs](https://docs.geteppo.com/guides/advanced-experimentation/running-well-powered-experiments/) — *Practical power optimization guide.*

14. **Statsig**. "Mann-Whitney U: Non-parametric A/B testing." [Blog](https://www.statsig.com/perspectives/mannwhitney-nonparametric-abtesting) — *When and how to use non-parametric tests.*

15. **Statsig**. "Sequential testing: Reducing A/B test duration." [Blog](https://www.statsig.com/perspectives/sequentialtestingreduceabtime) — *Practical sequential testing guide.*

16. **DeepMind (2016)**. "DeepMind AI Reduces Google Data Centre Cooling Bill by 40%." [Blog](https://deepmind.google/blog/deepmind-ai-reduces-google-data-centre-cooling-bill-by-40/) — *Landmark data center optimization result.*

17. **Georgiev (2024)**. "Stop AbUsing the Mann-Whitney U Test (MWU)." [Analytics Toolkit](https://blog.analytics-toolkit.com/2024/stop-abusing-the-mann-whitney-u-test-mwu/) — *Why Welch's t-test is often better than Mann-Whitney.*

---

## Appendix A: Quick Reference Card

```
╔══════════════════════════════════════════════════════════╗
║           RADIANCE EXPERIMENT QUICK REFERENCE             ║
╠══════════════════════════════════════════════════════════╣
║                                                           ║
║  BEFORE EXPERIMENT:                                       ║
║  □ Define H₀, H₁, primary metric, guardrails             ║
║  □ Set MDE (typically 3-5% for power metrics)             ║
║  □ Calculate sample size (use CUPED-adjusted estimate)    ║
║  □ Choose design: stratified random (default) or paired   ║
║  □ Collect 7+ days of pre-experiment baseline data        ║
║  □ Pre-register experiment plan                           ║
║                                                           ║
║  DURING EXPERIMENT:                                       ║
║  □ Use GST with O'Brien-Fleming for interim checks        ║
║  □ Check guardrails daily                                 ║
║  □ Do NOT stop early without crossing GST boundary        ║
║  □ Minimum duration: 7 days (14 recommended)              ║
║  □ Exclude warm-up period (1-4 hours)                     ║
║                                                           ║
║  AFTER EXPERIMENT:                                        ║
║  □ Run Welch's t-test + CUPED adjustment                  ║
║  □ Report: effect size, CI, p-value, Cohen's d            ║
║  □ Check all guardrails                                   ║
║  □ Verify consistency across strata                       ║
║  □ Decision: SHIP / EXTEND / REVERT / NO SHIP             ║
║                                                           ║
║  KEY FORMULAS:                                            ║
║  n = 2(z_α/2 + z_β)²σ² / δ²                             ║
║  CUPED: Var_reduced = Var × (1 - ρ²)                     ║
║  Cohen's d = (X̄₁ - X̄₂) / s_pooled                      ║
║                                                           ║
╚══════════════════════════════════════════════════════════╝
```

---

*Document generated for ZON Radiance Optimizer. This reference defines the statistical methodology for the Experimenter component and E-RAD learning validation system.*
