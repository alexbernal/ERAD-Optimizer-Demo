# ERAD Process - Server Optimization Intelligence

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/alexbernal/ERAD-Optimizer-Demo?quickstart=1)

## Overview

The **ERAD Process** (Exploration, Research, Analysis, Deployment) is a complete machine learning pipeline for server power optimization. It transforms raw server metrics into continuously improving optimization intelligence.

```
PHASE 1: DATA COLLECTION & STATE DISCOVERY
         Probes → Metrics → K-Means Clustering → State Classification
                                    ↓
PHASE 2: ADAPTIVE CLUSTERING
         Rolling K-Means → Drift Detection → State Evolution
                                    ↓
PHASE 3: POLICY GENERATION
         States + Server Attributes + Research → Policies
                                    ↓
PHASE 4: EXPERIMENTATION
         Policies → A/B Testing → Saga Pattern → Goal Optimization
                                    ↓
PHASE 4.5: POLICY PROPOSAL
         Experiment Results → New Policy Proposals → Validation
                                    ↓
PHASE 5: CONTINUOUS LEARNING
         Bayesian Scoring → Pattern Discovery → Knowledge Synthesis
                                    ↓
PHASE 6: RECURSIVE LEARNING
         ZON Master DB → Cross-Customer Learning → Network Effect
                                    ↓
                        [LOOPS BACK TO PHASE 1]
```

## Quick Start with GitHub Codespaces

1. **Click the button above** or go to: `https://codespaces.new/alexbernal/ERAD-Optimizer-Demo`

2. **Wait for environment setup** (~2-3 minutes)

3. **Open the notebook**:
   - In VS Code: Open `ERAD_Data_Science/ERAD_Process_Notebook.ipynb`
   - Or run in terminal: `jupyter lab`

4. **Run cells** to explore each phase!

## Project Structure

```
ERAD-Optimizer-Demo/
├── ERAD_Data_Science/
│   ├── ERAD_Process_Notebook.ipynb  # Main notebook (110 cells)
│   ├── intelligence_layer.py         # Supporting module
│   └── data/                          # Sample data files
├── Policy_Library/                    # 1,250 JSON policies
│   ├── cpu_general/                   # Intel/AMD CPU policies
│   ├── amd_epyc/                      # AMD EPYC specific
│   ├── gpu_training/                  # NVIDIA training GPUs
│   ├── gpu_inference/                 # Inference optimized
│   ├── edge_compact/                  # Edge computing
│   ├── storage_nvme/                  # NVMe storage
│   ├── storage_hdd/                   # HDD storage
│   └── POLICY_DATA_DICTIONARY.md      # Policy reference
├── ERAD Research/                     # Architecture docs
│   ├── ERAD_PROCESS_BLUEPRINT.md
│   ├── ERAD_DECISIONS.md
│   └── ERAD_SUPABASE_SCHEMA_SPEC.md
├── requirements.txt
└── .devcontainer/                     # Codespaces config
```

## Key Components

### Phase 4: Experimentation System
- `ExperimentConfig` - A/B test configuration
- `ABTestManager` - Experiment orchestration with Saga pattern
- `ThompsonSamplingBandit` - Multi-armed bandit for continuous optimization
- `GuardrailMonitor` - Real-time safety monitoring

### Phase 4.5: Policy Proposal
- `PolicyProposal` - Proposed policy from experiments
- `PolicyProposalEngine` - Extract proposals from results
- `PolicyProposalValidator` - Validate against library

### Phase 5: Continuous Learning
- `BayesianScorer` - Bayesian effectiveness tracking
- `PatternDiscovery` - Find success/failure patterns
- `FailureAnalyzer` - Root cause analysis
- `KnowledgeSynthesizer` - Create actionable insights

### Phase 6: Recursive Learning
- `ZONMasterDBClient` - Cross-customer learning API
- `RecursiveLearningEngine` - Main learning loop
- `LearningApplicator` - Apply network learnings locally

## Optimization Goals

| Goal | Primary Metric | Use Case |
|------|----------------|----------|
| `power_efficiency` | Watts saved | Cost-conscious datacenters |
| `performance` | Throughput/Latency | HFT, real-time apps |
| `carbon_reduction` | kg CO₂ saved | ESG-focused enterprises |
| `cost_optimization` | $ saved | Cloud providers |
| `latency_slo` | SLO compliance % | SaaS, API providers |

## Server States

| State | CPU Range | Description |
|-------|-----------|-------------|
| `deep_idle` | < 3% | Maintenance windows, standby |
| `light` | 3-15% | Background tasks, monitoring |
| `moderate` | 15-50% | Normal business hours |
| `heavy` | 50-85% | Batch processing, high util |
| `burst` | > 85% | Peak demand, ML training |

## License

Proprietary - ZON Technologies

## Contact

For questions about this demo, contact the ZON team.
