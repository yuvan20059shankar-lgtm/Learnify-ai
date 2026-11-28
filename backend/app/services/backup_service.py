"""
Learnify AI 2.0 - Automated Backup & Disaster Recovery Service
Supports PostgreSQL (pg_dump/pg_restore) and SQLite hot-backup, plus uploads/ archive,
SHA-256 manifest verification, optional Fernet encryption, retention pruning, and safe target restoration.
Never logs passwords, tokens, or API keys.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from app.core.config import settings
from app.services.document_service import UPLOAD_DIR

DEFAULT_BACKUP_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backups"))


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _encrypt_file_if_configured(path: str, encryption_key: Optional[str]) -> tuple[str, bool]:
    if not encryption_key:
        return path, False
    from cryptography.fernet import Fernet

    fernet = Fernet(encryption_key.encode("utf-8"))
    with open(path, "rb") as f:
        encrypted = fernet.encrypt(f.read())
    enc_path = f"{path}.enc"
    with open(enc_path, "wb") as f:
        f.write(encrypted)
    os.remove(path)
    return enc_path, True


def _decrypt_file_if_needed(path: str, encryption_key: Optional[str], out_path: str) -> str:
    if not path.endswith(".enc"):
        return path
    if not encryption_key:
        raise ValueError("BACKUP_ENCRYPTION_KEY is required to decrypt encrypted backup.")
    from cryptography.fernet import Fernet

    fernet = Fernet(encryption_key.encode("utf-8"))
    with open(path, "rb") as f:
        decrypted = fernet.decrypt(f.read())
    with open(out_path, "wb") as f:
        f.write(decrypted)
    return out_path


def _sqlite_path_from_url(db_url: str) -> str:
    # sqlite:///./learnify2.db or sqlite:///D:/path/to.db
    raw = db_url.replace("sqlite:///", "", 1)
    return os.path.abspath(raw)


def _prune_retention(backup_root: str, tier: str, keep: int) -> List[str]:
    removed: List[str] = []
    if not os.path.exists(backup_root):
        return removed
    dirs = sorted(
        [
            os.path.join(backup_root, d)
            for d in os.listdir(backup_root)
            if d.startswith("backup_") and d.endswith(f"_{tier}") and os.path.isdir(os.path.join(backup_root, d))
        ],
        reverse=True,
    )
    for old_dir in dirs[keep:]:
        shutil.rmtree(old_dir, ignore_errors=True)
        removed.append(os.path.basename(old_dir))
    return removed


def _record_status(backup_root: str, entry: Dict[str, Any]) -> None:
    os.makedirs(backup_root, exist_ok=True)
    status_file = os.path.join(backup_root, "backup_status.json")
    history: List[Dict[str, Any]] = []
    if os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []
    history.insert(0, entry)
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(history[:50], f, indent=2)


def create_backup(
    tier: str = "daily",
    backup_root: str = DEFAULT_BACKUP_ROOT,
    database_url: Optional[str] = None,
    uploads_dir: str = UPLOAD_DIR,
    encryption_key: Optional[str] = None,
    daily_keep: int = 7,
    weekly_keep: int = 4,
) -> Dict[str, Any]:
    """Create a verified database + uploads backup bundle with optional encryption and retention pruning."""
    tier_clean = "weekly" if tier == "weekly" else "daily"
    db_url = database_url or settings.DATABASE_URL
    enc_key = encryption_key if encryption_key is not None else os.environ.get("BACKUP_ENCRYPTION_KEY", "").strip() or None
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bundle_name = f"backup_{ts}_{tier_clean}"
    bundle_dir = os.path.join(backup_root, bundle_name)
    os.makedirs(bundle_dir, exist_ok=True)

    try:
        # 1. Database backup
        if db_url.startswith("sqlite:///"):
            src_db = _sqlite_path_from_url(db_url)
            if not os.path.exists(src_db):
                raise FileNotFoundError(f"SQLite database not found: {src_db}")
            db_backup_path = os.path.join(bundle_dir, "database.sqlite")
            src_conn = sqlite3.connect(src_db)
            dst_conn = sqlite3.connect(db_backup_path)
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
            db_engine = "sqlite"
        elif db_url.startswith("postgresql"):
            db_backup_path = os.path.join(bundle_dir, "database.dump")
            parsed = urlparse(db_url.replace("+psycopg2", ""))
            env = os.environ.copy()
            if parsed.password:
                env["PGPASSWORD"] = parsed.password
            cmd = [
                "pg_dump",
                "-Fc",
                "-h", parsed.hostname or "localhost",
                "-p", str(parsed.port or 5432),
                "-U", parsed.username or "postgres",
                "-d", parsed.path.lstrip("/"),
                "-f", db_backup_path,
            ]
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"pg_dump failed with exit code {proc.returncode}")
            db_engine = "postgresql"
        else:
            raise ValueError("Unsupported DATABASE_URL scheme for backup.")

        db_final_path, db_encrypted = _encrypt_file_if_configured(db_backup_path, enc_key)
        db_checksum = _sha256_file(db_final_path)

        # 2. Uploads archive
        uploads_tar_path = os.path.join(bundle_dir, "uploads.tar.gz")
        with tarfile.open(uploads_tar_path, "w:gz") as tar:
            if os.path.exists(uploads_dir):
                tar.add(uploads_dir, arcname="uploads")
        uploads_final_path, uploads_encrypted = _encrypt_file_if_configured(uploads_tar_path, enc_key)
        uploads_checksum = _sha256_file(uploads_final_path)

        manifest = {
            "bundle": bundle_name,
            "tier": tier_clean,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "success",
            "db_engine": db_engine,
            "db_file": os.path.basename(db_final_path),
            "db_sha256": db_checksum,
            "db_size_bytes": os.path.getsize(db_final_path),
            "uploads_file": os.path.basename(uploads_final_path),
            "uploads_sha256": uploads_checksum,
            "uploads_size_bytes": os.path.getsize(uploads_final_path),
            "encrypted": db_encrypted and uploads_encrypted,
        }
        with open(os.path.join(bundle_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        keep = weekly_keep if tier_clean == "weekly" else daily_keep
        pruned = _prune_retention(backup_root, tier_clean, keep)
        manifest["pruned"] = pruned
        _record_status(backup_root, {
            "bundle": bundle_name,
            "tier": tier_clean,
            "created_at": manifest["created_at"],
            "status": "success",
            "encrypted": manifest["encrypted"],
            "db_size_bytes": manifest["db_size_bytes"],
            "uploads_size_bytes": manifest["uploads_size_bytes"],
        })
        return manifest
    except Exception as exc:
        _record_status(backup_root, {
            "bundle": bundle_name,
            "tier": tier_clean,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "failed",
            "error": str(exc)[:200],
        })
        raise


def restore_backup_to_target(
    bundle_dir: str,
    target_db_path: Optional[str] = None,
    target_database_url: Optional[str] = None,
    target_uploads_parent: Optional[str] = None,
    encryption_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Verify SHA-256 checksums and restore database + uploads to an explicit target."""
    manifest_path = os.path.join(bundle_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        raise FileNotFoundError("Backup manifest.json not found.")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    enc_key = encryption_key if encryption_key is not None else os.environ.get("BACKUP_ENCRYPTION_KEY", "").strip() or None

    db_file = os.path.join(bundle_dir, manifest["db_file"])
    uploads_file = os.path.join(bundle_dir, manifest["uploads_file"])

    if _sha256_file(db_file) != manifest["db_sha256"]:
        raise ValueError("Database backup checksum verification failed.")
    if _sha256_file(uploads_file) != manifest["uploads_sha256"]:
        raise ValueError("Uploads archive checksum verification failed.")

    tmp_dec_files: List[str] = []
    try:
        dec_db = db_file
        if db_file.endswith(".enc"):
            dec_db = os.path.join(bundle_dir, "_tmp_restore_db")
            _decrypt_file_if_needed(db_file, enc_key, dec_db)
            tmp_dec_files.append(dec_db)

        if target_db_path and manifest["db_engine"] == "sqlite":
            os.makedirs(os.path.dirname(os.path.abspath(target_db_path)), exist_ok=True)
            shutil.copy2(dec_db, target_db_path)
        elif target_database_url and manifest["db_engine"] == "postgresql":
            parsed = urlparse(target_database_url.replace("+psycopg2", ""))
            env = os.environ.copy()
            if parsed.password:
                env["PGPASSWORD"] = parsed.password
            cmd = [
                "pg_restore",
                "--clean",
                "--if-exists",
                "-h", parsed.hostname or "localhost",
                "-p", str(parsed.port or 5432),
                "-U", parsed.username or "postgres",
                "-d", parsed.path.lstrip("/"),
                dec_db,
            ]
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"pg_restore failed with exit code {proc.returncode}")

        if target_uploads_parent:
            dec_uploads = uploads_file
            if uploads_file.endswith(".enc"):
                dec_uploads = os.path.join(bundle_dir, "_tmp_restore_uploads.tar.gz")
                _decrypt_file_if_needed(uploads_file, enc_key, dec_uploads)
                tmp_dec_files.append(dec_uploads)
            os.makedirs(target_uploads_parent, exist_ok=True)
            with tarfile.open(dec_uploads, "r:gz") as tar:
                tar.extractall(path=target_uploads_parent, filter="data")
    finally:
        for tmp in tmp_dec_files:
            if os.path.exists(tmp):
                os.remove(tmp)

    return {"status": "restored", "bundle": manifest["bundle"], "verified_checksums": True}
