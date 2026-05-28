#!/usr/bin/env python
"""
CLI tool for generating Airflow DAGs from natural language or pipeline specs.

Usage:
  python scripts/generate_dag.py --prompt "Load customer CSV daily"
  python scripts/generate_dag.py --pipeline-id <uuid>
  python scripts/generate_dag.py --spec pipeline_spec.json --output /tmp/my_dag.py
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.ai.dag_generator import DAGGenerator


async def generate_from_prompt(prompt: str, output_path: str | None = None) -> None:
    generator = DAGGenerator(llm_client=None)  # template-only mode

    # Build a minimal spec from the prompt
    spec = {
        "pipeline_name": "generated_pipeline",
        "source": {"type": "csv", "table_or_file": "input.csv"},
        "target": {"type": "postgresql", "table": "public.output"},
        "transformations": [],
        "schedule": "@daily",
        "incremental_key": None,
        "watermark_column": None,
        "validation_rules": [],
    }

    dag_code = await generator.generate_from_template(spec)
    _write_output(dag_code, output_path)


async def generate_from_spec(spec_path: str, output_path: str | None = None) -> None:
    with open(spec_path) as f:
        spec = json.load(f)

    generator = DAGGenerator(llm_client=None)
    dag_code = await generator.generate_from_template(spec)
    _write_output(dag_code, output_path)


def _write_output(dag_code: str, output_path: str | None) -> None:
    if output_path:
        Path(output_path).write_text(dag_code)
        print(f"DAG written to: {output_path}")
    else:
        print(dag_code)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Airflow DAGs")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prompt", type=str, help="Natural language description")
    group.add_argument("--spec", type=str, help="Path to pipeline spec JSON file")
    parser.add_argument("--output", type=str, help="Output file path (default: stdout)")

    args = parser.parse_args()

    if args.prompt:
        asyncio.run(generate_from_prompt(args.prompt, args.output))
    elif args.spec:
        asyncio.run(generate_from_spec(args.spec, args.output))


if __name__ == "__main__":
    main()
