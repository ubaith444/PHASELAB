"""CLI for PHASELAB dataset registry management (M3)."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from phaselab.datasets.manifest import DatasetManifest


def _cmd_register(args: argparse.Namespace) -> int:
    manifest = DatasetManifest(
        dataset_id=args.dataset_id,
        dataset_version=args.version,
        description=args.description or "",
        changelog=[args.changelog] if args.changelog else [],
    )
    out_path = Path(args.output)
    manifest.save_json(out_path, overwrite=args.overwrite)
    print(f"Registered dataset '{manifest.dataset_id}' v{manifest.dataset_version} -> {out_path}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    manifest = DatasetManifest.load_json(args.manifest)
    errors = manifest.validate_entries(root_dir=args.root_dir)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print(
        f"VALID: '{manifest.dataset_id}' v{manifest.dataset_version} ({len(manifest.entries)} entries)"
    )
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    directory = Path(args.dir)
    if not directory.is_dir():
        print(f"Directory not found: {directory}", file=sys.stderr)
        return 1
    files = sorted(directory.glob("*.json"))
    if not files:
        print("No dataset manifests found.")
        return 0
    for f in files:
        try:
            m = DatasetManifest.load_json(f)
            print(f"{m.dataset_id}\tv{m.dataset_version}\t{len(m.entries)} entries\t{f.name}")
        except Exception as exc:
            print(f"INVALID\t{f.name}\t{exc}", file=sys.stderr)
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    manifest = DatasetManifest.load_json(args.manifest)
    splits = Counter(e.split.value for e in manifest.entries)
    summary = {
        "dataset_id": manifest.dataset_id,
        "dataset_version": manifest.dataset_version,
        "description": manifest.description,
        "entry_count": len(manifest.entries),
        "splits": dict(splits),
        "changelog": manifest.changelog,
    }
    print(json.dumps(summary, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="phaselab-dataset", description="PHASELAB Dataset Registry CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_reg = sub.add_parser("register", help="Register a new dataset manifest version")
    p_reg.add_argument("--dataset-id", required=True)
    p_reg.add_argument("--version", required=True)
    p_reg.add_argument("--output", required=True)
    p_reg.add_argument("--description", default="")
    p_reg.add_argument("--changelog", default="")
    p_reg.add_argument("--overwrite", action="store_true")
    p_reg.set_defaults(func=_cmd_register)

    p_val = sub.add_parser("validate", help="Validate a dataset manifest and optional video checksums")
    p_val.add_argument("--manifest", required=True)
    p_val.add_argument("--root-dir", default=None)
    p_val.set_defaults(func=_cmd_validate)

    p_list = sub.add_parser("list", help="List dataset manifests in a directory")
    p_list.add_argument("--dir", required=True)
    p_list.set_defaults(func=_cmd_list)

    p_insp = sub.add_parser("inspect", help="Inspect a dataset manifest summary")
    p_insp.add_argument("--manifest", required=True)
    p_insp.set_defaults(func=_cmd_inspect)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
