"""Hak akses per PERAN pada jalur operasional (SQL sungguhan). HANYA untuk DB uji (nama DB mengandung 'test').

Melengkapi test_rights.py (yang memakai tiruan database) dan test_two_operator_conflict.py (yang berfokus pada balapan).
Yang diuji di sini, dengan Postgres sungguhan dan pengguna sesi yang dipaksa (rights.force):
* viewer tidak dapat mencatat keputusan;
* operator 2 tidak dapat mengoreksi keputusan operator 1 (not_owner); operator 1 dapat mengoreksi miliknya sendiri;
* admin dapat mengoreksi keputusan operator mana pun;
* operator tidak dapat VOID (admin_only); admin dapat VOID, lalu koreksi setelah VOID ditolak;
* argumen `actor` yang tidak sama dengan pengguna sesi ditolak (actor_mismatch);
* operator 2 yang terlambat pada rekomendasi yang sudah diputuskan ditolak (already_handled), data tidak berubah;
* jejak audit mencatat pelaku yang benar.

Tidak menguji tampilan (UI) dan tidak menguji kebersamaan waktu (itu di test_two_operator_conflict.py).
"""
import uuid

import pytest

import rights
from test_decision_db import _publish, _setup

OP1 = ("uji_operator1", "operator")
OP2 = ("uji_operator2", "operator")
VIEWER = ("uji_viewer", "viewer")
ADMIN = ("admin", "admin")          # sama dengan pelaku bawaan _setup/_publish di test_decision_db.py


@pytest.fixture(autouse=True)
def _hanya_db_uji(pgdb):
    """Pengaman: berhenti jika database bukan database uji (nama mengandung 'test')."""
    with pgdb.transaction() as cur:
        cur.execute("SELECT current_database() AS db")
        nama = cur.fetchone()["db"]
    assert "test" in nama, f"BERHENTI: tes ini hanya untuk DB uji, bukan '{nama}'"


def _kunci():
    return f"peran-{uuid.uuid4().hex}"


def _siap(repo):
    """Satu rekomendasi PUBLISHED. Penerbitan dilakukan sebagai admin (seperti jalur nyata), lalu pelaku diganti per langkah."""
    rights.force(ADMIN)
    _setup(repo)
    out = _publish(repo)
    return out["rec_id"]


def _baris(repo, rec_id):
    return repo.db_query("SELECT id, username, record_status, supersedes_id, edited_by, voided_by, void_reason "
                         "FROM decisions WHERE rec_id=%s ORDER BY id", (int(rec_id),))


def _status_rek(repo, rec_id):
    return repo.db_query("SELECT status FROM recommendation_runs WHERE rec_id=%s", (int(rec_id),))[0]["status"]


def _kode(exc_info):
    return exc_info.value.args[0]


def test_viewer_tidak_boleh_mencatat_keputusan(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(VIEWER)
    with pytest.raises(PermissionError) as e:
        repo.record_decision(rid, VIEWER[0], "APPROVE", 10.0, None, "uji", _kunci())
    assert _kode(e) == "page_forbidden"
    assert _baris(repo, rid) == [], "tidak boleh ada keputusan yang tersimpan"
    assert _status_rek(repo, rid) == "PUBLISHED", "rekomendasi harus tetap menunggu"


def test_actor_palsu_ditolak(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP2)
    with pytest.raises(PermissionError) as e:
        repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())     # mengaku sebagai operator 1
    assert _kode(e) == "actor_mismatch"
    assert _baris(repo, rid) == []
    assert _status_rek(repo, rid) == "PUBLISHED"


def test_operator2_terlambat_ditolak_data_tidak_berubah(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP1)
    did, dup = repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())
    assert not dup
    rights.force(OP2)
    with pytest.raises(repo.DecisionError) as e:
        repo.record_decision(rid, OP2[0], "APPROVE", 12.0, None, "uji", _kunci())      # kunci berbeda = klik orang lain
    assert e.value.code == "already_handled"
    baris = _baris(repo, rid)
    assert len(baris) == 1 and int(baris[0]["id"]) == did and baris[0]["username"] == OP1[0]
    assert _status_rek(repo, rid) == "DECIDED"


def test_operator2_tidak_boleh_mengoreksi_keputusan_operator1(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP1)
    did, _ = repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())
    rights.force(OP2)
    with pytest.raises(PermissionError) as e:
        repo.supersede_decision(did, OP2[0], "DELAY", 0.0, 0.0, "uji", "bukan milik saya")
    assert _kode(e) == "not_owner"
    baris = _baris(repo, rid)
    assert len(baris) == 1 and baris[0]["record_status"] == "ACTIVE", "keputusan operator 1 harus utuh"


def test_operator_boleh_mengoreksi_keputusannya_sendiri(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP1)
    did, _ = repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())
    baru = repo.supersede_decision(did, OP1[0], "DELAY", 0.0, 0.0, "uji", "salah input")
    assert baru and baru != did
    baris = {int(b["id"]): b for b in _baris(repo, rid)}
    assert baris[did]["record_status"] == "SUPERSEDED"
    assert baris[baru]["record_status"] == "ACTIVE" and int(baris[baru]["supersedes_id"]) == did
    assert baris[baru]["edited_by"] == OP1[0]


def test_admin_boleh_mengoreksi_keputusan_operator(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP1)
    did, _ = repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())
    rights.force(ADMIN)
    baru = repo.supersede_decision(did, ADMIN[0], "DELAY", 0.0, 0.0, "uji", "koreksi admin")
    baris = {int(b["id"]): b for b in _baris(repo, rid)}
    assert baris[did]["record_status"] == "SUPERSEDED"
    assert baris[baru]["record_status"] == "ACTIVE"
    assert baris[baru]["edited_by"] == ADMIN[0]
    assert baris[baru]["username"] == OP1[0], "pemilik asli rekaman tetap operator 1"


def test_operator_tidak_boleh_void_admin_boleh_lalu_koreksi_ditolak(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP1)
    did, _ = repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())

    with pytest.raises(PermissionError) as e:                                         # pemilik sendiri pun tidak boleh VOID
        repo.void_decision(did, OP1[0], "ingin hapus")
    assert _kode(e) == "admin_only"
    assert _baris(repo, rid)[0]["record_status"] == "ACTIVE"

    rights.force(ADMIN)
    assert repo.void_decision(did, ADMIN[0], "input salah petak") is True
    b = _baris(repo, rid)[0]
    assert b["record_status"] == "VOID" and b["voided_by"] == ADMIN[0] and b["void_reason"] == "input salah petak"

    for pelaku in (OP1, ADMIN):                                                       # setelah VOID tidak ada koreksi
        rights.force(pelaku)
        with pytest.raises(repo.DecisionError) as e2:
            repo.supersede_decision(did, pelaku[0], "DELAY", 0.0, 0.0, "uji", "terlambat")
        assert e2.value.code == "not_active"
    assert len(_baris(repo, rid)) == 1, "VOID tidak menghapus dan koreksi gagal tidak menambah baris"


def test_jejak_audit_mencatat_pelaku_yang_benar(pgdb):
    repo = pgdb
    rid = _siap(repo)
    rights.force(OP1)
    did, _ = repo.record_decision(rid, OP1[0], "APPROVE", 10.0, None, "uji", _kunci())
    rights.force(ADMIN)
    repo.void_decision(did, ADMIN[0], "uji audit")
    rows = repo.db_query("SELECT username, action FROM audit_log WHERE action IN ('decision','decision_void') ORDER BY id")
    pasangan = [(r["action"], r["username"]) for r in rows]
    assert ("decision", OP1[0]) in pasangan
    assert ("decision_void", ADMIN[0]) in pasangan
