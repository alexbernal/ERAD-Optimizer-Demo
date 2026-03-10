# ZON Radiance: Complete Beginner's Guide

**A step-by-step explanation of how everything works together**

---

## Table of Contents

1. [What is ZON Radiance?](#1-what-is-zon-radiance)
2. [The Big Picture](#2-the-big-picture)
3. [Meet the Components](#3-meet-the-components)
4. [How Docker Fits In](#4-how-docker-fits-in)
5. [What is Temporal?](#5-what-is-temporal)
6. [What are Probes?](#6-what-are-probes)
7. [What is the Orchestrator?](#7-what-is-the-orchestrator)
8. [How Data Flows Through the System](#8-how-data-flows-through-the-system)
9. [Real-World Example: Optimizing a Server](#9-real-world-example-optimizing-a-server)
10. [Port Reference](#10-port-reference)
11. [Summary Diagrams](#11-summary-diagrams)

---

## 1. What is ZON Radiance?

**ZON Radiance is a data center optimization platform.**

Imagine you have 100 servers in a data center. Each server:
- Uses electricity (costs money!)
- Generates heat (needs cooling!)
- Has different workloads (some busy, some idle)

**ZON Radiance automatically:**
1. **Monitors** each server (CPU usage, power consumption, temperature)
2. **Analyzes** patterns (this server is idle but using full power!)
3. **Optimizes** settings (reduce power when idle, boost when needed)
4. **Learns** what works (this change saved 15% energy!)

**Goal:** Save energy and money while maintaining performance.

---

## 2. The Big Picture

Think of ZON Radiance like a smart building management system:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                             │
│                           ZON RADIANCE                                      │
│                                                                             │
│    "The Brain"                                                              │
│    ┌─────────────────────────────────────────────────────────┐             │
│    │              ORCHESTRATOR (Central Control)              │             │
│    │                                                          │             │
│    │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐  │             │
│    │  │  Event   │  │ Temporal │  │   A/O    │  │ Supabase│  │             │
│    │  │  Router  │  │ (Tasks)  │  │  Server  │  │  (Data) │  │             │
│    │  │   API    │  │          │  │(Analysis)│  │         │  │             │
│    │  └──────────┘  └──────────┘  └──────────┘  └─────────┘  │             │
│    └─────────────────────────────────────────────────────────┘             │
│                              │                                              │
│                              │  Commands & Data                             │
│                              ▼                                              │
│    "The Eyes & Hands"                                                       │
│    ┌─────────────────────────────────────────────────────────┐             │
│    │                    PROBES (on each server)               │             │
│    │                                                          │             │
│    │  ┌─────────┐     ┌─────────┐     ┌─────────┐            │             │
│    │  │ Server  │     │ Server  │     │ Server  │   ...      │             │
│    │  │   #1    │     │   #2    │     │   #3    │            │             │
│    │  │ [Probe] │     │ [Probe] │     │ [Probe] │            │             │
│    │  └─────────┘     └─────────┘     └─────────┘            │             │
│    └─────────────────────────────────────────────────────────┘             │
│                              │                                              │
│                              │  Metrics & Results                           │
│                              ▼                                              │
│    "The Dashboard"                                                          │
│    ┌─────────────────────────────────────────────────────────┐             │
│    │                 GUI (Customer Dashboard)                 │             │
│    │                                                          │             │
│    │  Shows: Power usage, savings, server health, optimizations │          │
│    └─────────────────────────────────────────────────────────┘             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Meet the Components

### Component Overview

| Component | What It Is | Analogy |
|-----------|-----------|---------|
| **Probe** | Software running ON each server | A smart thermostat in each room |
| **Event Router** | Central API that receives requests | The front desk that routes calls |
| **Temporal** | Task scheduler and workflow engine | A reliable to-do list manager |
| **A/O Server** | Analysis and optimization brain | A data scientist looking at patterns |
| **Supabase** | Database that stores everything | A filing cabinet with all records |
| **GUI** | Web dashboard customers see | The control panel on the wall |
| **Alpha Kernel (AK)** | AI agent that makes decisions | An expert consultant |
| **AgentOne** | Executes commands on probes | The technician who turns dials |

### How They Connect

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│  CUSTOMER                                                                  │
│     │                                                                      │
│     │ Opens browser                                                        │
│     ▼                                                                      │
│  ┌──────┐                                                                  │
│  │ GUI  │ ◄──────── Shows dashboard, charts, controls                     │
│  │:3000 │                                                                  │
│  └──┬───┘                                                                  │
│     │                                                                      │
│     │ Clicks "Optimize Server"                                             │
│     ▼                                                                      │
│  ┌──────────────┐                                                          │
│  │ Event Router │ ◄──────── Receives the request                          │
│  │ API :8000    │                                                          │
│  └──────┬───────┘                                                          │
│         │                                                                  │
│         │ Creates a "task"                                                 │
│         ▼                                                                  │
│  ┌──────────┐                                                              │
│  │ Temporal │ ◄──────── Queues the task, ensures it completes             │
│  │  :7233   │                                                              │
│  └────┬─────┘                                                              │
│       │                                                                    │
│       │ Executes the workflow                                              │
│       ▼                                                                    │
│  ┌──────────────┐                                                          │
│  │ Event Router │ ◄──────── Worker picks up task                          │
│  │   WORKER     │                                                          │
│  └──────┬───────┘                                                          │
│         │                                                                  │
│         │ Sends command                                                    │
│         ▼                                                                  │
│  ┌──────────────┐                                                          │
│  │ Probe MCP    │ ◄──────── Receives command, changes server settings     │
│  │ (on server)  │                                                          │
│  │   :8765      │                                                          │
│  └──────┬───────┘                                                          │
│         │                                                                  │
│         │ Reports result                                                   │
│         ▼                                                                  │
│  ┌──────────┐                                                              │
│  │ Supabase │ ◄──────── Stores the result                                 │
│  │    DB    │                                                              │
│  └──────────┘                                                              │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. How Docker Fits In

### What is Docker?

Docker is like a shipping container for software. Instead of installing software directly on your computer, you put it in a "container" that:
- Has everything it needs to run
- Works the same everywhere
- Can be started/stopped easily

### Our Docker Setup

When you run `docker compose up`, it starts these containers:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DOCKER COMPOSE                                      │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CONTAINER: temporal-db                                              │   │
│  │  Image: postgres:15-alpine                                           │   │
│  │  Port: 5432                                                          │   │
│  │  Purpose: Stores Temporal's task data                                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CONTAINER: temporal                                                 │   │
│  │  Image: temporalio/auto-setup                                        │   │
│  │  Port: 7233 (gRPC - for workers to connect)                         │   │
│  │  Purpose: The task scheduler / workflow engine                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CONTAINER: temporal-ui                                              │   │
│  │  Port: 8080                                                          │   │
│  │  Purpose: Web UI to see running tasks                                │   │
│  │  Access: http://localhost:8080                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CONTAINER: event-router-worker                                      │   │
│  │  Purpose: Runs Temporal workflows (picks up tasks, executes them)   │   │
│  │  Connects to: temporal:7233                                          │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CONTAINER: event-router-api                                         │   │
│  │  Port: 8100 (mapped to internal 8000)                               │   │
│  │  Purpose: REST API for the GUI and external systems                 │   │
│  │  Access: http://localhost:8100                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CONTAINER: gui                                                      │   │
│  │  Port: 3000                                                          │   │
│  │  Purpose: Customer dashboard (React web app)                        │   │
│  │  Access: http://localhost:3000                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  All containers share a network called "radiance-network"                   │
│  so they can talk to each other by container name.                          │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Docker Commands Cheat Sheet

```bash
# Start everything
docker compose up -d

# See running containers
docker compose ps

# View logs
docker compose logs -f event-router-api

# Stop everything
docker compose down

# Stop and delete data (fresh start)
docker compose down -v
```

---

## 5. What is Temporal?

### The Problem Temporal Solves

Imagine you need to:
1. Check server health
2. Decide on optimization
3. Apply the change
4. Wait 5 minutes
5. Verify the change worked
6. Record the result

**Without Temporal:**
- If your code crashes at step 4, you lose everything
- You need to manually track "where was I?"
- Retrying failed steps is complicated

**With Temporal:**
- Each step is recorded
- If it crashes, it picks up where it left off
- Automatic retries with configurable backoff
- You can see progress in the Temporal UI

### Temporal Concepts in Plain English

| Concept | What It Is | Example in ZON Radiance |
|---------|-----------|------------------------|
| **Workflow** | A series of steps that must complete | "Optimize server bizon1" |
| **Activity** | A single step in a workflow | "Send command to probe" |
| **Task Queue** | Where workflows wait to be processed | "agent-coordination" |
| **Worker** | Process that runs workflows | event-router-worker container |
| **Signal** | Message sent to a running workflow | "Pause this optimization" |
| **Query** | Read state from a running workflow | "What's the current status?" |

### How Temporal Works in ZON Radiance

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│                          TEMPORAL IN ACTION                                │
│                                                                            │
│  1. API receives request: "Optimize server bizon1"                        │
│     │                                                                      │
│     ▼                                                                      │
│  2. API creates a Temporal workflow:                                       │
│     ┌──────────────────────────────────────────┐                          │
│     │  WorkflowID: optimize-bizon1-2026-03-04  │                          │
│     │  Type: LocalOptimizerWorkflow            │                          │
│     │  Task Queue: agent-coordination          │                          │
│     └──────────────────────────────────────────┘                          │
│     │                                                                      │
│     ▼                                                                      │
│  3. Temporal puts it in the task queue                                    │
│     │                                                                      │
│     ▼                                                                      │
│  4. Worker picks it up and runs:                                          │
│     ┌────────────────────────────────────────────────────────────────┐    │
│     │  WORKFLOW: LocalOptimizerWorkflow                               │    │
│     │                                                                  │    │
│     │  Step 1: EVALUATE (Activity)                                    │    │
│     │          └─ Query current metrics from Supabase                 │    │
│     │                                                                  │    │
│     │  Step 2: SELECT (Activity)                                      │    │
│     │          └─ Choose best optimization for current state          │    │
│     │                                                                  │    │
│     │  Step 3: EXECUTE (Activity)                                     │    │
│     │          └─ Send command to probe via MCP                       │    │
│     │                                                                  │    │
│     │  Step 4: RECORD (Activity)                                      │    │
│     │          └─ Save result to Supabase                             │    │
│     └────────────────────────────────────────────────────────────────┘    │
│     │                                                                      │
│     ▼                                                                      │
│  5. If any step fails, Temporal automatically retries                     │
│     │                                                                      │
│     ▼                                                                      │
│  6. You can see progress at http://localhost:8080 (Temporal UI)          │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

### Workflows in ZON Radiance

| Workflow | Purpose | When It Runs |
|----------|---------|--------------|
| `LocalOptimizerWorkflow` | Optimize one server | Scheduled or manual trigger |
| `GlobalOptimizerWorkflow` | Optimize entire fleet | Scheduled, coordinates multiple servers |
| `SandboxOptimizerScheduleWorkflow` | Runs optimizer on a schedule | Every 30 minutes |
| `OnboardingWorkflow` | Set up a new server | When new server joins |
| `ProbeCommandWorkflow` | Send single command to probe | Manual or automated |
| `ScatterGatherWorkflow` | Fan out to multiple servers | Fleet-wide operations |

---

## 6. What are Probes?

### What is a Probe?

A **Probe** is software installed on each server you want to optimize. Think of it like a smart thermostat in a room:

| Smart Thermostat | ZON Radiance Probe |
|------------------|-------------------|
| Measures room temperature | Measures CPU usage, power, temperature |
| Reports to central system | Reports metrics to Supabase |
| Can adjust heating/cooling | Can adjust CPU governor, power limits |
| Receives commands from app | Receives commands from orchestrator |

### What's Inside a Probe?

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│                          PROBE (on each server)                            │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  COMPONENT 1: Data Collector                                         │ │
│  │  ─────────────────────────                                           │ │
│  │  • Runs every 30 seconds                                             │ │
│  │  • Collects: CPU %, power watts, temperature, memory, disk, network  │ │
│  │  • Sends metrics to Supabase database                                │ │
│  │                                                                      │ │
│  │  Example data:                                                       │ │
│  │  {                                                                   │ │
│  │    "hostname": "bizon1",                                            │ │
│  │    "cpu_percent": 45.2,                                             │ │
│  │    "power_watts": 420,                                              │ │
│  │    "temp_cpu": 52,                                                  │ │
│  │    "mem_percent": 65.2,                                             │ │
│  │    "timestamp": "2026-03-04T10:30:00Z"                              │ │
│  │  }                                                                   │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  COMPONENT 2: MCP Server (Machine Control Protocol)                  │ │
│  │  ─────────────────────────────────────────────────────               │ │
│  │  • Listens on port 8765                                             │ │
│  │  • Receives commands from orchestrator                              │ │
│  │  • Executes system changes                                          │ │
│  │                                                                      │ │
│  │  Available Commands (Tools):                                         │ │
│  │  ┌────────────────────────────────────────────────────────────────┐ │ │
│  │  │ Tool Name              │ What It Does                          │ │ │
│  │  ├────────────────────────┼───────────────────────────────────────┤ │ │
│  │  │ cpu_get_governor       │ Read current CPU power mode           │ │ │
│  │  │ cpu_set_governor       │ Change CPU power mode (powersave/performance) │ │
│  │  │ cpu_get_frequency      │ Read CPU clock speed                  │ │ │
│  │  │ cpu_set_frequency      │ Set CPU clock speed limits            │ │ │
│  │  │ gpu_set_power_limit    │ Set GPU power cap                     │ │ │
│  │  │ io_get_scheduler       │ Read disk I/O scheduling mode         │ │ │
│  │  │ io_set_scheduler       │ Change disk I/O mode                  │ │ │
│  │  │ power_get_reading      │ Get current power consumption         │ │ │
│  │  │ system_reboot          │ Restart the server                    │ │ │
│  │  └────────────────────────────────────────────────────────────────┘ │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

### How Probes Communicate

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│                       PROBE DATA FLOW                                      │
│                                                                            │
│  OUTBOUND (Probe → Cloud):                                                │
│  ──────────────────────────                                                │
│                                                                            │
│  ┌───────────┐      HTTPS POST         ┌───────────────┐                  │
│  │   Probe   │  ──────────────────────▶│   Supabase    │                  │
│  │   Data    │   every 30 seconds      │  (Database)   │                  │
│  │ Collector │   INSERT INTO           │               │                  │
│  └───────────┘   server_metrics        └───────────────┘                  │
│                                                                            │
│                                                                            │
│  INBOUND (Cloud → Probe):                                                 │
│  ─────────────────────────                                                 │
│                                                                            │
│  ┌───────────────┐     MCP Request      ┌───────────┐                     │
│  │  Orchestrator │ ────────────────────▶│   Probe   │                     │
│  │  (via Temporal│   "Set governor to   │    MCP    │                     │
│  │   workflow)   │    powersave"        │   Server  │                     │
│  └───────────────┘                      └─────┬─────┘                     │
│                                               │                            │
│                                               ▼                            │
│                                         ┌───────────┐                     │
│                                         │  Server   │                     │
│                                         │  (Linux)  │                     │
│                                         │           │                     │
│                                         │ # echo powersave > /sys/...     │
│                                         └───────────┘                     │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

### How to Install a Probe

**On Linux:**
```bash
# 1. Clone the repo
git clone https://github.com/seerintelai/zon-radiance.git
cd zon-radiance/probes

# 2. Install the systemd services
sudo deploy/linux/install.sh

# 3. Configure credentials
sudo nano /etc/zon-radiance/probe/config.json
# Add: SUPABASE_URL, SUPABASE_API_KEY, HOSTNAME

# 4. Start the services
sudo systemctl start zon-collector zon-mcp
```

---

## 7. What is the Orchestrator?

### The Orchestrator is the "Brain"

The Orchestrator is the central control system. It:
1. **Receives requests** from the GUI or API
2. **Schedules tasks** using Temporal
3. **Analyzes data** with the A/O Server
4. **Sends commands** to probes
5. **Stores results** in Supabase

### Orchestrator Components

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│                          ORCHESTRATOR                                      │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  EVENT ROUTER                                                        │ │
│  │  ══════════════                                                      │ │
│  │                                                                      │ │
│  │  What: FastAPI web server + Temporal worker                         │ │
│  │  Port: 8000 (API)                                                   │ │
│  │                                                                      │ │
│  │  Two parts:                                                          │ │
│  │  ┌─────────────────────────┐  ┌─────────────────────────────────┐   │ │
│  │  │       API Server        │  │          Worker                  │   │ │
│  │  │                         │  │                                  │   │ │
│  │  │ • REST endpoints        │  │ • Runs Temporal workflows        │   │ │
│  │  │ • Receives requests     │  │ • Executes activities            │   │ │
│  │  │ • Starts workflows      │  │ • Calls probe MCP                │   │ │
│  │  │ • Returns responses     │  │ • Writes to Supabase             │   │ │
│  │  └─────────────────────────┘  └─────────────────────────────────┘   │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  A/O SERVER (Analysis & Optimization)                               │ │
│  │  ═══════════════════════════════════                                │ │
│  │                                                                      │ │
│  │  What: Python server that analyzes data and suggests optimizations  │ │
│  │  Port: 8765                                                          │ │
│  │                                                                      │ │
│  │  Features:                                                           │ │
│  │  • Clustering - Groups similar server behaviors                     │ │
│  │  • Trend Analysis - Spots patterns over time                        │ │
│  │  • Anomaly Detection - Finds unusual behavior                       │ │
│  │  • A/B Experiments - Tests optimizations scientifically             │ │
│  │  • Suggestions - "bizon1 is idle, try powersave mode"              │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  ALPHA KERNEL (AK)                                                   │ │
│  │  ══════════════════                                                  │ │
│  │                                                                      │ │
│  │  What: AI orchestration agent that routes requests                  │ │
│  │                                                                      │ │
│  │  Think of it as: An expert consultant who decides:                  │ │
│  │  • "This request needs optimization" → Route to optimizer           │ │
│  │  • "This request needs analysis" → Route to A/O Server             │ │
│  │  • "This is a probe command" → Route to AgentOne                   │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  AGENTONE                                                            │ │
│  │  ═════════                                                           │ │
│  │                                                                      │ │
│  │  What: Execution substrate - the "hands" that do the work           │ │
│  │                                                                      │ │
│  │  Process:                                                            │ │
│  │  1. Receives command from AK                                        │ │
│  │  2. Loads optimizer config from Supabase                            │ │
│  │  3. Validates the command is safe                                   │ │
│  │  4. Calls the Probe MCP                                             │ │
│  │  5. Reports result back                                             │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │                                                                      │ │
│  │  SUPABASE                                                            │ │
│  │  ═════════                                                           │ │
│  │                                                                      │ │
│  │  What: Cloud database (PostgreSQL + REST API)                       │ │
│  │                                                                      │ │
│  │  Tables:                                                             │ │
│  │  • server_metrics - Time series data from probes                    │ │
│  │  • server - Registered servers and their config                     │ │
│  │  • events - Audit log of all actions                                │ │
│  │  • optimization_instances - Tracking optimization applications      │ │
│  │  • optimization_ideas - Catalog of available optimizations          │ │
│  │  • local_optimizer - Per-server optimizer config                    │ │
│  │  • global_optimizer - Fleet-wide optimizer config                   │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. How Data Flows Through the System

### Complete Data Flow: From Probe to Dashboard

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│                    COMPLETE DATA FLOW                                      │
│                                                                            │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │  STEP 1: Data Collection (every 30 seconds)                          │ │
│  │                                                                      │ │
│  │  Probe on bizon1:                                                   │ │
│  │  ┌─────────────────────────────────────────────────────────────┐    │ │
│  │  │ Reads: /proc/stat, /proc/meminfo, IPMI power sensors        │    │ │
│  │  │        nvidia-smi (GPU), disk I/O stats, network stats      │    │ │
│  │  │                                                              │    │ │
│  │  │ Creates JSON:                                                │    │ │
│  │  │ {                                                            │    │ │
│  │  │   "host": "bizon1",                                         │    │ │
│  │  │   "ts": "2026-03-04T10:30:00Z",                             │    │ │
│  │  │   "cpu_percent": 45.2,                                      │    │ │
│  │  │   "power_watts": 420.5,                                     │    │ │
│  │  │   "temp_cpu": 52,                                           │    │ │
│  │  │   "mem_percent": 65.2,                                      │    │ │
│  │  │   ...44 more columns...                                     │    │ │
│  │  │ }                                                            │    │ │
│  │  │                                                              │    │ │
│  │  │ Sends: POST https://supabase.co/rest/v1/server_metrics      │    │ │
│  │  └─────────────────────────────────────────────────────────────┘    │ │
│  │                                    │                                 │ │
│  │                                    ▼                                 │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │  STEP 2: Data Storage                                                │ │
│  │                                                                      │ │
│  │  Supabase receives the data and stores it:                          │ │
│  │  ┌─────────────────────────────────────────────────────────────┐    │ │
│  │  │ TABLE: server_metrics                                        │    │ │
│  │  │                                                              │    │ │
│  │  │ id      │ host   │ ts                   │ cpu_percent │ ... │    │ │
│  │  │ ────────┼────────┼──────────────────────┼─────────────┼──── │    │ │
│  │  │ 1000001 │ bizon1 │ 2026-03-04 10:30:00 │ 45.2        │ ... │    │ │
│  │  │ 1000002 │ bizon1 │ 2026-03-04 10:30:30 │ 47.1        │ ... │    │ │
│  │  │ 1000003 │ bizon2 │ 2026-03-04 10:30:15 │ 12.3        │ ... │    │ │
│  │  └─────────────────────────────────────────────────────────────┘    │ │
│  │                                    │                                 │ │
│  │                                    ▼                                 │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │  STEP 3: Analysis (A/O Server)                                      │ │
│  │                                                                      │ │
│  │  A/O Server analyzes the data:                                      │ │
│  │  ┌─────────────────────────────────────────────────────────────┐    │ │
│  │  │                                                              │    │ │
│  │  │ 1. Clustering:                                               │    │ │
│  │  │    "bizon1 is in cluster 'idle_high_power'"                 │    │ │
│  │  │    "bizon2 is in cluster 'idle_low_power'" (good!)          │    │ │
│  │  │                                                              │    │ │
│  │  │ 2. Suggestion:                                               │    │ │
│  │  │    "bizon1 should use powersave governor to match bizon2"   │    │ │
│  │  │                                                              │    │ │
│  │  │ 3. Store suggestion in optimization_ideas                    │    │ │
│  │  │                                                              │    │ │
│  │  └─────────────────────────────────────────────────────────────┘    │ │
│  │                                    │                                 │ │
│  │                                    ▼                                 │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │  STEP 4: Optimization (Temporal Workflow)                           │ │
│  │                                                                      │ │
│  │  Scheduled workflow runs:                                            │ │
│  │  ┌─────────────────────────────────────────────────────────────┐    │ │
│  │  │                                                              │    │ │
│  │  │ LocalOptimizerWorkflow for bizon1:                          │    │ │
│  │  │                                                              │    │ │
│  │  │ 1. EVALUATE: Read current state from server_metrics          │    │ │
│  │  │    → CPU: 45%, Power: 420W, Governor: performance           │    │ │
│  │  │                                                              │    │ │
│  │  │ 2. SELECT: Check optimization_ideas                          │    │ │
│  │  │    → Found: "Set governor to powersave"                     │    │ │
│  │  │                                                              │    │ │
│  │  │ 3. EXECUTE: Send command to probe                            │    │ │
│  │  │    → MCP call: cpu_set_governor("powersave")                │    │ │
│  │  │                                                              │    │ │
│  │  │ 4. RECORD: Store result                                      │    │ │
│  │  │    → optimization_instances: state='verified'               │    │ │
│  │  │                                                              │    │ │
│  │  └─────────────────────────────────────────────────────────────┘    │ │
│  │                                    │                                 │ │
│  │                                    ▼                                 │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐ │
│  │  STEP 5: Display (GUI Dashboard)                                    │ │
│  │                                                                      │ │
│  │  Customer sees in the dashboard:                                    │ │
│  │  ┌─────────────────────────────────────────────────────────────┐    │ │
│  │  │                                                              │    │ │
│  │  │  ┌──────────────────────────────────────────────────────┐   │    │ │
│  │  │  │  BIZON1 STATUS                                        │   │    │ │
│  │  │  │                                                        │   │    │ │
│  │  │  │  Power: 380W (was 420W) ↓ 9.5% savings               │   │    │ │
│  │  │  │  CPU:   45%                                           │   │    │ │
│  │  │  │  Optimization: "Set governor to powersave" ✓          │   │    │ │
│  │  │  │                                                        │   │    │ │
│  │  │  │  [Chart showing power over time]                      │   │    │ │
│  │  │  │                                                        │   │    │ │
│  │  │  └──────────────────────────────────────────────────────┘   │    │ │
│  │  │                                                              │    │ │
│  │  └─────────────────────────────────────────────────────────────┘    │ │
│  │                                                                      │ │
│  └──────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 9. Real-World Example: Optimizing a Server

### Scenario: bizon1 is using too much power when idle

**Step-by-step walkthrough:**

```
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│  HOUR 0: Setup                                                             │
│  ═════════════                                                             │
│                                                                            │
│  • bizon1 has a probe installed and running                               │
│  • Probe is collecting metrics every 30 seconds                           │
│  • Server is idle (5% CPU usage) but using 420W power                     │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│  HOUR 1: Data Collection                                                   │
│  ════════════════════════                                                  │
│                                                                            │
│  Probe sends 120 data points to Supabase (1 every 30 sec for 1 hour)     │
│                                                                            │
│  Pattern emerges:                                                          │
│  • CPU: always 5-10% (idle)                                               │
│  • Power: always 400-430W (high for idle!)                                │
│  • Governor: "performance" (always max speed)                             │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│  HOUR 2: Analysis                                                          │
│  ═══════════════                                                           │
│                                                                            │
│  A/O Server clusters bizon1:                                              │
│  • Cluster: "idle_high_power_performance_mode"                            │
│  • Similar servers in "idle_low_power_powersave_mode" use only 250W      │
│                                                                            │
│  Suggestion generated:                                                     │
│  • "Set CPU governor to powersave" (expected savings: 30-40%)             │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│  HOUR 3: Optimization                                                      │
│  ═══════════════════                                                       │
│                                                                            │
│  Scheduled optimizer workflow runs:                                        │
│                                                                            │
│  1. GUI (or scheduler) triggers:                                          │
│     POST /api/v1/workflows/trigger                                        │
│     {"workflow": "local_optimizer", "hostname": "bizon1"}                │
│                                                                            │
│  2. Temporal starts LocalOptimizerWorkflow                                │
│                                                                            │
│  3. Workflow evaluates bizon1:                                            │
│     • Current: CPU 5%, Power 420W, Governor "performance"                 │
│     • Recommendation: Switch to "powersave"                               │
│                                                                            │
│  4. Workflow sends command to probe:                                       │
│     MCP Request: cpu_set_governor(governor="powersave")                   │
│                                                                            │
│  5. Probe executes:                                                        │
│     # echo powersave > /sys/devices/system/cpu/cpu*/cpufreq/governor     │
│                                                                            │
│  6. Probe confirms: "Governor set to powersave"                           │
│                                                                            │
│  7. Workflow records result:                                               │
│     optimization_instances: state="verified"                              │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                                                                            │
│  HOUR 4: Verification                                                      │
│  ═══════════════════                                                       │
│                                                                            │
│  New metrics coming in:                                                    │
│  • CPU: still 5-10% (unchanged - server still idle)                       │
│  • Power: 260W (down from 420W!) ↓ 38% reduction                         │
│  • Performance: Unchanged (server was idle anyway)                        │
│                                                                            │
│  Dashboard shows:                                                          │
│  ┌────────────────────────────────────────────────────────────────────┐   │
│  │  🎉 BIZON1 OPTIMIZATION SUCCESS                                     │   │
│  │                                                                      │   │
│  │  Before: 420W    After: 260W    Savings: 160W (38%)                │   │
│  │                                                                      │   │
│  │  Daily savings: 3.84 kWh                                            │   │
│  │  Monthly savings: ~115 kWh (~$17 at $0.15/kWh)                      │   │
│  │  Annual savings: ~1,400 kWh (~$210)                                 │   │
│  │                                                                      │   │
│  │  [📊 Power chart showing the drop at hour 3]                        │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 10. Port Reference

| Port | Service | What It Does | How to Access |
|------|---------|--------------|---------------|
| **3000** | GUI Dashboard | Customer web interface | http://localhost:3000 |
| **7233** | Temporal gRPC | Internal: workers connect here | Not for browsers |
| **8080** | Temporal UI | View running workflows | http://localhost:8080 |
| **8000** | Event Router API | REST API (internal port) | Inside Docker network |
| **8100** | Event Router API | REST API (external port) | http://localhost:8100 |
| **8765** | Probe MCP | Probe control interface | On each server |
| **8765** | A/O Server | Analysis API | http://localhost:8765 |
| **5432** | PostgreSQL | Temporal's database | Internal only |

---

## 11. Summary Diagrams

### The Complete System

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                                                                 │
│                            ZON RADIANCE ARCHITECTURE                            │
│                                                                                 │
│   ┌───────────────────────────────────────────────────────────────────────┐    │
│   │                         CUSTOMER LAYER                                 │    │
│   │                                                                        │    │
│   │    [Web Browser] ──────────▶ [GUI :3000] ◀──────── Branded Dashboard  │    │
│   │                                                                        │    │
│   └────────────────────────────────────┬──────────────────────────────────┘    │
│                                        │                                        │
│                                        ▼                                        │
│   ┌───────────────────────────────────────────────────────────────────────┐    │
│   │                         ORCHESTRATOR LAYER                             │    │
│   │                                                                        │    │
│   │  ┌─────────────────┐   ┌─────────────┐   ┌─────────────────────────┐  │    │
│   │  │  Event Router   │   │   Temporal  │   │      A/O Server         │  │    │
│   │  │    API :8100    │◀─▶│    :7233    │   │        :8765            │  │    │
│   │  │                 │   │             │   │                         │  │    │
│   │  │ • REST endpoints│   │ • Schedules │   │ • Clustering            │  │    │
│   │  │ • Auth          │   │ • Retries   │   │ • Suggestions           │  │    │
│   │  │ • Validation    │   │ • Logging   │   │ • Experiments           │  │    │
│   │  └────────┬────────┘   └──────┬──────┘   └─────────────────────────┘  │    │
│   │           │                   │                                        │    │
│   │           └───────┬───────────┘                                        │    │
│   │                   ▼                                                    │    │
│   │  ┌─────────────────────────────────────────────────────────────────┐  │    │
│   │  │                  Event Router WORKER                             │  │    │
│   │  │                                                                  │  │    │
│   │  │  Workflows:              Activities:                            │  │    │
│   │  │  • LocalOptimizer        • evaluate_system_state               │  │    │
│   │  │  • GlobalOptimizer       • select_optimization                 │  │    │
│   │  │  • Scheduler             • execute_via_probe                   │  │    │
│   │  │  • Onboarding            • record_result                       │  │    │
│   │  └─────────────────────────────┬───────────────────────────────────┘  │    │
│   │                                │                                       │    │
│   └────────────────────────────────┼───────────────────────────────────────┘    │
│                                    │                                            │
│                                    ▼                                            │
│   ┌───────────────────────────────────────────────────────────────────────┐    │
│   │                           DATA LAYER                                   │    │
│   │                                                                        │    │
│   │                    ┌────────────────────────┐                          │    │
│   │                    │       SUPABASE         │                          │    │
│   │                    │                        │                          │    │
│   │                    │  • server_metrics      │                          │    │
│   │                    │  • optimization_*      │                          │    │
│   │                    │  • events              │                          │    │
│   │                    │  • server              │                          │    │
│   │                    └────────────────────────┘                          │    │
│   │                                                                        │    │
│   └────────────────────────────────────────────────────────────────────────┘    │
│                                    │                                            │
│                                    ▼                                            │
│   ┌───────────────────────────────────────────────────────────────────────┐    │
│   │                           SERVER LAYER                                 │    │
│   │                                                                        │    │
│   │   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐               │    │
│   │   │   bizon1    │    │   bizon2    │    │   bizon3    │    ...        │    │
│   │   │             │    │             │    │             │               │    │
│   │   │ ┌─────────┐ │    │ ┌─────────┐ │    │ ┌─────────┐ │               │    │
│   │   │ │  PROBE  │ │    │ │  PROBE  │ │    │ │  PROBE  │ │               │    │
│   │   │ │         │ │    │ │         │ │    │ │         │ │               │    │
│   │   │ │ • MCP   │ │    │ │ • MCP   │ │    │ │ • MCP   │ │               │    │
│   │   │ │ • Data  │ │    │ │ • Data  │ │    │ │ • Data  │ │               │    │
│   │   │ └─────────┘ │    │ └─────────┘ │    │ └─────────┘ │               │    │
│   │   └─────────────┘    └─────────────┘    └─────────────┘               │    │
│   │                                                                        │    │
│   └────────────────────────────────────────────────────────────────────────┘    │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### Quick Reference: What Does What?

| If you want to... | Use this component |
|-------------------|-------------------|
| See the dashboard | GUI (http://localhost:3000) |
| Call the API | Event Router (http://localhost:8100) |
| See running tasks | Temporal UI (http://localhost:8080) |
| Collect metrics | Probe Data Collector |
| Control a server | Probe MCP Server |
| Analyze patterns | A/O Server |
| Schedule optimizations | Temporal + Workflows |
| Store data | Supabase |

---

## Glossary

| Term | Definition |
|------|------------|
| **Probe** | Software on each server that collects metrics and accepts commands |
| **MCP** | Machine Control Protocol - how the orchestrator talks to probes |
| **Orchestrator** | The central control system that coordinates everything |
| **Temporal** | Workflow engine that ensures tasks complete reliably |
| **Workflow** | A series of steps that must complete (like a recipe) |
| **Activity** | A single step in a workflow |
| **Event Router** | FastAPI service that receives requests and runs workflows |
| **A/O Server** | Analysis & Optimization - the data science component |
| **Supabase** | Cloud database where all data is stored |
| **GUI** | Web dashboard customers use |
| **Docker** | Container technology that packages our services |
| **Docker Compose** | Tool that starts multiple containers together |

---

*Document created for ZON Radiance onboarding*
