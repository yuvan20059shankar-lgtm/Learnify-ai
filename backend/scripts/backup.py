"""CLI entrypoint for scheduled daily/weekly Learnify AI 2.0 backups."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.services.backup_service import DEFAULT_BACKUP_ROOT, create_backup


def main():
    parser = argparse.ArgumentParser(description="Create a Learnify AI 2.0 database + uploads backup.")
    parser.add_argument("--tier", choices=["daily", "weekly"], default="daily")
    parser.add_argument("--output-dir", default=DEFAULT_BACKUP_ROOT)
    args = parser.parse_args()

    manifest = create_backup(tier=args.tier, backup_root=args.output_dir)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
