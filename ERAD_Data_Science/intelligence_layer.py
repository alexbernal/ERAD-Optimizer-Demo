"""
ERAD Intelligence Layer
=======================
Persistent recursive self-learning for the ERAD Process Notebook.

Responsibilities:
  1. Save each section's key DataFrames to versioned Parquet files
  2. Load past run history for context at notebook start
  3. Synthesize learnings: what worked, what didn't, what changed
  4. Update KNOWLEDGE.md with new findings and next-run recommendations
  5. Suggest hyperparameter adjustments based on run history

Usage (in notebook):
    from intelligence_layer import IntelligenceLayer
    intel = IntelligenceLayer()
    intel.print_context()          # at start: show what past runs learned
    intel.save_section(...)        # after each section
    intel.synthesize_and_learn()   # at end: write everything back
"""

from __future__ import annotations

import json
import os
import warnings
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

# ── Paths ──────────────────────────────────────────────────────────────────
_THIS_FILE = Path(__file__).resolve()
_DATA_SCIENCE_DIR = _THIS_FILE.parent
_KNOWLEDGE_DIR = _THIS_FILE.parent.parent / "knowledge"
_RUNS_DIR = _KNOWLEDGE_DIR / "runs"
_LEARNINGS_DIR = _KNOWLEDGE_DIR / "learnings"
_KNOWLEDGE_MD = _KNOWLEDGE_DIR / "KNOWLEDGE.md"


# ── Main Class ─────────────────────────────────────────────────────────────
class IntelligenceLayer:
    """
    Drop-in intelligence harness for the ERAD Process Notebook.

    One instance per notebook execution. Collects section outputs,
    compares against history, and writes learnings back to disk.
    """

    def __init__(self, run_id: Optional[str] = None):
        self.run_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = _RUNS_DIR / self.run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)

        self.metadata: Dict[str, Any] = {
            "run_id": self.run_id,
            "started_at": datetime.now().isoformat(),
            "sections": {},
            "scores": {},
            "config_used": {},
            "findings": [],
            "warnings": [],
        }

        self.past_runs: List[Dict] = self._load_past_runs()
        print(f"[Intelligence] Run ID: {self.run_id}")
        print(f"[Intelligence] Knowledge dir: {_KNOWLEDGE_DIR}")
        print(f"[Intelligence] Past runs loaded: {len(self.past_runs)}")

    # ── Section Save ───────────────────────────────────────────────────────

    def save_section(
        self,
        section_name: str,
        df: pd.DataFrame,
        scores: Optional[Dict[str, Any]] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Path:
        """
        Save a section's DataFrame to a versioned Parquet file.

        Args:
            section_name: e.g. "s0_raw_data", "s1_clustering", "s3_policies"
            df:           The DataFrame to persist
            scores:       Key numeric scores for this section (silhouette, etc.)
            extra:        Any extra metadata to record (non-DataFrame artifacts)

        Returns:
            Path to the saved Parquet file
        """
        parquet_path = self.run_dir / f"{section_name}.parquet"
        df.to_parquet(parquet_path, index=True, compression="snappy")

        section_meta = {
            "parquet": str(parquet_path),
            "rows": len(df),
            "columns": list(df.columns),
            "saved_at": datetime.now().isoformat(),
        }
        if scores:
            section_meta["scores"] = scores
            self.metadata["scores"].update(scores)
        if extra:
            section_meta["extra"] = _json_safe(extra)

        self.metadata["sections"][section_name] = section_meta
        self._save_metadata()

        delta = self._compare_section(section_name, scores or {})
        print(f"[{section_name}] Saved {len(df):,} rows → {parquet_path.name}")
        if delta:
            for line in delta:
                print(f"  {line}")

        return parquet_path

    def save_dict_as_parquet(
        self,
        section_name: str,
        records: List[Dict],
        scores: Optional[Dict[str, Any]] = None,
    ) -> Path:
        """Save a list of dicts (e.g. centroids, policies) as Parquet."""
        df = pd.DataFrame(records)
        return self.save_section(section_name, df, scores=scores)

    # ── Context Loader ─────────────────────────────────────────────────────

    def print_context(self) -> None:
        """Print past-run context at notebook start so you know what was learned."""
        print("=" * 60)
        print("ERAD INTELLIGENCE — SESSION CONTEXT")
        print("=" * 60)

        if not self.past_runs:
            print("  No past runs found. This is Run #1 — establishing baselines.")
            print("  Default config will be used. Results will seed future runs.")
            print("=" * 60)
            return

        last = self.past_runs[-1]
        print(f"  Last run:    {last.get('run_id')} ({last.get('started_at', '')[:10]})")
        print(f"  Total runs:  {len(self.past_runs)}")

        scores = last.get("scores", {})
        if scores:
            print("\n  Last run scores:")
            for k, v in scores.items():
                print(f"    {k}: {v}")

        recommendations = self._get_recommendations()
        if recommendations:
            print("\n  Recommendations for this run:")
            for rec in recommendations:
                print(f"    → {rec}")

        findings = last.get("findings", [])
        if findings:
            print("\n  Last run findings:")
            for f in findings[:5]:
                print(f"    • {f}")

        print("=" * 60)

    def get_hyperparameter_hints(self) -> Dict[str, Any]:
        """
        Return data-driven hyperparameter suggestions based on run history.

        Returns a dict you can use to override notebook constants:
            hints = intel.get_hyperparameter_hints()
            N_STATES = hints.get('n_states', N_STATES)
        """
        if not self.past_runs:
            return {}

        hints = {}

        # Suggest n_states based on silhouette history
        silhouettes = [
            r["scores"].get("silhouette_score")
            for r in self.past_runs
            if r.get("scores", {}).get("silhouette_score") is not None
        ]
        if len(silhouettes) >= 3:
            trend = silhouettes[-1] - silhouettes[-3]
            if trend < -0.05:
                # Silhouette degrading — try fewer states
                last_n = self.past_runs[-1].get("config_used", {}).get("n_states", 5)
                hints["n_states"] = max(3, last_n - 1)
                hints["_reason_n_states"] = f"Silhouette trend: {trend:+.3f} — reducing states"
            elif trend > 0.05 and silhouettes[-1] > 0.4:
                # Silhouette improving — can try more states
                last_n = self.past_runs[-1].get("config_used", {}).get("n_states", 5)
                hints["n_states"] = min(8, last_n + 1)
                hints["_reason_n_states"] = f"Silhouette trend: {trend:+.3f} — exploring more states"

        # Suggest drift threshold based on drift event frequency
        drift_counts = [
            r["scores"].get("drift_events_count", 0) for r in self.past_runs[-3:]
        ]
        if drift_counts and sum(drift_counts) == 0:
            hints["drift_threshold_minor"] = max(0.5, 1.0 - 0.1 * len(self.past_runs))
            hints["_reason_drift"] = "No drift detected recently — tightening threshold"

        return hints

    # ── Final Synthesis ────────────────────────────────────────────────────

    def synthesize_and_learn(
        self,
        extra_findings: Optional[List[str]] = None,
        config_used: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Run at end of notebook. Synthesizes learnings and updates KNOWLEDGE.md.

        Args:
            extra_findings: Any manual observations to record
            config_used:    The hyperparameters used this run (for tracking)
        """
        self.metadata["finished_at"] = datetime.now().isoformat()
        if config_used:
            self.metadata["config_used"] = config_used

        # Generate findings
        findings = list(extra_findings or [])
        findings += self._auto_findings()
        self.metadata["findings"] = findings
        self._save_metadata()

        # Update KNOWLEDGE.md
        self._update_knowledge_md()

        # Write learnings file
        self._write_learnings_file(findings)

        print("\n[Intelligence] Synthesis complete.")
        print(f"  Findings recorded: {len(findings)}")
        print(f"  Knowledge updated: {_KNOWLEDGE_MD}")
        print(f"  Run artifacts:     {self.run_dir}")
        if findings:
            print("\n  This run's key findings:")
            for f in findings[:5]:
                print(f"    • {f}")

    # ── Internal ───────────────────────────────────────────────────────────

    def _load_past_runs(self) -> List[Dict]:
        runs = []
        if not _RUNS_DIR.exists():
            return runs
        for run_dir in sorted(_RUNS_DIR.iterdir()):
            meta_path = run_dir / "run_metadata.json"
            if meta_path.exists():
                try:
                    with open(meta_path) as f:
                        runs.append(json.load(f))
                except Exception:
                    pass
        return runs

    def _save_metadata(self) -> None:
        meta_path = self.run_dir / "run_metadata.json"
        with open(meta_path, "w") as f:
            json.dump(self.metadata, f, indent=2, default=str)

    def _compare_section(self, section_name: str, scores: Dict) -> List[str]:
        """Compare current section scores against last run. Returns delta lines."""
        if not self.past_runs or not scores:
            return []

        last_scores = self.past_runs[-1].get("scores", {})
        lines = []
        for k, v in scores.items():
            if k in last_scores and isinstance(v, (int, float)):
                prev = last_scores[k]
                if isinstance(prev, (int, float)) and prev != 0:
                    delta = v - prev
                    pct = (delta / abs(prev)) * 100
                    arrow = "↑" if delta > 0 else "↓"
                    lines.append(f"{arrow} {k}: {prev:.4f} → {v:.4f} ({pct:+.1f}%)")
        return lines

    def _get_recommendations(self) -> List[str]:
        """Read next-run recommendations from KNOWLEDGE.md."""
        if not _KNOWLEDGE_MD.exists():
            return []
        content = _KNOWLEDGE_MD.read_text()
        recs = []
        in_rec_section = False
        for line in content.splitlines():
            if "## Next Run Recommendations" in line:
                in_rec_section = True
                continue
            if in_rec_section:
                if line.startswith("## "):
                    break
                if line.strip().startswith("-"):
                    recs.append(line.strip().lstrip("- "))
        return recs

    def _auto_findings(self) -> List[str]:
        """Auto-generate findings from scores in this run."""
        findings = []
        scores = self.metadata.get("scores", {})

        sil = scores.get("silhouette_score")
        if sil is not None:
            if sil >= 0.5:
                findings.append(f"Strong clustering quality: silhouette={sil:.3f} (≥0.5)")
            elif sil >= 0.25:
                findings.append(f"Acceptable clustering: silhouette={sil:.3f} (0.25–0.5)")
            else:
                findings.append(
                    f"WARN: Poor clustering quality: silhouette={sil:.3f} — consider n_states adjustment"
                )

        drift = scores.get("drift_events_count")
        if drift is not None:
            if drift == 0:
                findings.append("No drift detected — model is stable on this dataset")
            elif drift > 5:
                findings.append(
                    f"High drift activity ({drift} events) — data distribution may be shifting"
                )

        policies = scores.get("policies_generated")
        if policies:
            findings.append(f"Policy matrix generated: {policies} state/goal combinations")

        # Compare vs last run
        if self.past_runs:
            last_sil = self.past_runs[-1].get("scores", {}).get("silhouette_score")
            if sil is not None and last_sil is not None:
                delta = sil - last_sil
                if abs(delta) > 0.02:
                    direction = "improved" if delta > 0 else "degraded"
                    findings.append(f"Clustering {direction} vs last run: Δsilhouette={delta:+.3f}")

        return findings

    def _update_knowledge_md(self) -> None:
        """Rewrite the Run History table and next-run recommendations in KNOWLEDGE.md."""
        if not _KNOWLEDGE_MD.exists():
            return

        content = _KNOWLEDGE_MD.read_text()
        scores = self.metadata.get("scores", {})

        # Build new run history row
        new_row = (
            f"| {self.run_id} "
            f"| {self.metadata.get('started_at', '')[:10]} "
            f"| {scores.get('silhouette_score', '-')} "
            f"| {scores.get('n_states_found', '-')} "
            f"| {scores.get('drift_events_count', '-')} "
            f"| {scores.get('policies_generated', '-')} "
            f"| {self.metadata['findings'][0] if self.metadata['findings'] else '-'} |"
        )

        # Replace placeholder row if first run
        if "_none yet_" in content:
            content = content.replace(
                "| _none yet_ | | | | | | |",
                new_row,
            )
        else:
            # Append after last row in the table
            marker = "---\n\n## Hyperparameter Tuning Log"
            if marker in content:
                content = content.replace(
                    marker,
                    f"{new_row}\n\n{marker}",
                )

        # Update total runs count
        total = len(self.past_runs) + 1
        import re
        content = re.sub(r"_Total runs: \d+_", f"_Total runs: {total}_", content)
        content = re.sub(
            r"_Last updated:.*_",
            f"_Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}_",
            content,
        )

        # Update next-run recommendations
        hints = self.get_hyperparameter_hints()
        findings = self.metadata.get("findings", [])
        recs = []
        for k, v in hints.items():
            if not k.startswith("_"):
                reason = hints.get(f"_reason_{k}", "")
                recs.append(f"- Adjust `{k}` → `{v}` ({reason})")
        for f in findings:
            if "WARN" in f:
                recs.append(f"- Address: {f}")
        if not recs:
            recs = [f"- Run {total + 1}: Continue with current config — results are stable."]

        rec_block = "\n".join(recs)
        content = re.sub(
            r"## Next Run Recommendations\n[\s\S]*?(?=\n---|\n##|$)",
            f"## Next Run Recommendations\n\n{rec_block}\n\n",
            content,
        )

        _KNOWLEDGE_MD.write_text(content)

    def _write_learnings_file(self, findings: List[str]) -> None:
        """Write a per-run learnings file to knowledge/learnings/."""
        learnings_path = _LEARNINGS_DIR / f"{self.run_id}_learnings.md"
        lines = [
            f"# Run {self.run_id} — Learnings\n",
            f"_Generated: {datetime.now().isoformat()}_\n",
            "\n## Findings\n",
        ]
        for f in findings:
            lines.append(f"- {f}\n")

        scores = self.metadata.get("scores", {})
        if scores:
            lines.append("\n## Scores\n")
            for k, v in scores.items():
                lines.append(f"- `{k}`: {v}\n")

        config = self.metadata.get("config_used", {})
        if config:
            lines.append("\n## Config Used\n")
            for k, v in config.items():
                lines.append(f"- `{k}`: {v}\n")

        sections = self.metadata.get("sections", {})
        if sections:
            lines.append("\n## Artifacts\n")
            for name, meta in sections.items():
                lines.append(f"- `{name}`: {meta.get('rows', '?')} rows → `{Path(meta.get('parquet', '')).name}`\n")

        learnings_path.write_text("".join(lines))


# ── Helpers ────────────────────────────────────────────────────────────────

def _json_safe(obj: Any) -> Any:
    """Recursively make an object JSON-serializable."""
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    try:
        json.dumps(obj)
        return obj
    except (TypeError, ValueError):
        return str(obj)


def load_section_parquet(section_name: str, run_id: Optional[str] = None) -> Optional[pd.DataFrame]:
    """
    Load a section's Parquet from a specific run (or latest run).

    Args:
        section_name: e.g. "s1_clustering"
        run_id:       Specific run ID or None for latest

    Returns:
        DataFrame or None if not found
    """
    if run_id:
        path = _RUNS_DIR / run_id / f"{section_name}.parquet"
        return pd.read_parquet(path) if path.exists() else None

    # Find latest run with this section
    if not _RUNS_DIR.exists():
        return None
    for run_dir in sorted(_RUNS_DIR.iterdir(), reverse=True):
        path = run_dir / f"{section_name}.parquet"
        if path.exists():
            return pd.read_parquet(path)
    return None


def compare_runs(section_name: str, n_runs: int = 5) -> Optional[pd.DataFrame]:
    """
    Load a section Parquet from the last N runs and return a comparison summary.
    Useful for cross-run analysis in the notebook.
    """
    if not _RUNS_DIR.exists():
        return None
    summaries = []
    for run_dir in sorted(_RUNS_DIR.iterdir(), reverse=True)[:n_runs]:
        path = run_dir / f"{section_name}.parquet"
        meta_path = run_dir / "run_metadata.json"
        if path.exists():
            df = pd.read_parquet(path)
            row = {"run_id": run_dir.name, "rows": len(df)}
            if meta_path.exists():
                with open(meta_path) as f:
                    meta = json.load(f)
                row.update(meta.get("scores", {}))
            summaries.append(row)
    return pd.DataFrame(summaries) if summaries else None
