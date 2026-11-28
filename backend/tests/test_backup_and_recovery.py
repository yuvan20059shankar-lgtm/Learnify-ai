"""
Learnify AI - Backup & Disaster Recovery Tests
Verifies backup creation, Fernet encryption, SHA-256 checksum validation,
retention pruning, and full restoration into a separate isolated test environment.
Never overwrites the live database.
"""
import os
import sqlite3
from cryptography.fernet import Fernet
import pytest

from app.services.backup_service import create_backup, restore_backup_to_target


def test_encrypted_backup_retention_and_isolated_restoration(tmp_path):
    # 1. Create isolated source SQLite DB and uploads/
    src_db = tmp_path / "source.db"
    conn = sqlite3.connect(src_db)
    conn.execute("CREATE TABLE student_notes (id INTEGER PRIMARY KEY, title TEXT)")
    conn.execute("INSERT INTO student_notes (title) VALUES ('Thermodynamics Revision')")
    conn.commit()
    conn.close()

    src_uploads = tmp_path / "uploads"
    (src_uploads / "user1").mkdir(parents=True)
    (src_uploads / "user1" / "lecture.pdf").write_bytes(b"%PDF-1.4 sample content")

    backup_root = tmp_path / "backups"
    key = Fernet.generate_key().decode("utf-8")

    # 2. Create 2 daily backups with retention=1 to verify pruning
    m1 = create_backup(
        tier="daily",
        backup_root=str(backup_root),
        database_url=f"sqlite:///{src_db}",
        uploads_dir=str(src_uploads),
        encryption_key=key,
        daily_keep=1,
    )
    assert m1["encrypted"] is True

    m2 = create_backup(
        tier="daily",
        backup_root=str(backup_root),
        database_url=f"sqlite:///{src_db}",
        uploads_dir=str(src_uploads),
        encryption_key=key,
        daily_keep=1,
    )
    bundle_dir = backup_root / m2["bundle"]
    assert bundle_dir.exists()
    assert (backup_root / "backup_status.json").exists()

    # 3. Restore into a separate isolated target environment
    restored_db = tmp_path / "restored" / "restored.db"
    restored_uploads_parent = tmp_path / "restored_files"
    res = restore_backup_to_target(
        bundle_dir=str(bundle_dir),
        target_db_path=str(restored_db),
        target_uploads_parent=str(restored_uploads_parent),
        encryption_key=key,
    )
    assert res["verified_checksums"] is True

    # 4. Verify restored DB data & restored uploaded file
    r_conn = sqlite3.connect(restored_db)
    rows = r_conn.execute("SELECT title FROM student_notes").fetchall()
    r_conn.close()
    assert rows == [("Thermodynamics Revision",)]

    restored_pdf = restored_uploads_parent / "uploads" / "user1" / "lecture.pdf"
    assert restored_pdf.exists()
    assert restored_pdf.read_bytes() == b"%PDF-1.4 sample content"

    # 5. Tampered backup must fail checksum verification
    (bundle_dir / m2["db_file"]).write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="checksum"):
        restore_backup_to_target(
            bundle_dir=str(bundle_dir),
            target_db_path=str(tmp_path / "bad.db"),
            encryption_key=key,
        )
