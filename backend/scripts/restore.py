"""CLI entrypoint for verified Learnify AI 2.0 backup restoration."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.services.backup_service import restore_backup_to_target


def main():
    parser = argparse.ArgumentParser(description="Restore a Learnify AI 2.0 backup bundle.")
    parser.add_argument("--bundle-dir", required=True, help="Path to backup_<ts>_<tier> directory")
    parser.add_argument("--target-db", default=None, help="Target SQLite file path")
    parser.add_argument("--target-db-url", default=None, help="Target PostgreSQL URL")
    parser.add_argument("--target-uploads-parent", default=None, help="Parent directory where uploads/ will be extracted")
    args = parser.parse_args()

    result = restore_backup_to_target(
        bundle_dir=args.bundle_dir,
        target_db_path=args.target_db,
        target_database_url=args.target_db_url,
        target_uploads_parent=args.target_uploads_parent,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
