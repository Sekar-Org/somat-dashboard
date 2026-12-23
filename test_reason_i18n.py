"""Alasan engine tampil dua bahasa. Teks sumber (Indonesia) tidak berubah; terjemahan hanya saat tampil.
Tes pemindai: setiap kalimat alasan di physics_engine.py / recommendation_service.py HARUS punya terjemahan,
sehingga alasan baru yang lupa diterjemahkan membuat tes gagal."""
import ast
import re
from pathlib import Path

import pytest

import reason_i18n as ri

ROOT = Path(__file__).parent
SOURCES = ("physics_engine.py", "recommendation_service.py")


def _str_value(node):
    """Konstanta string, atau f-string dengan bagian {..} diganti contoh '7' / 'abc'."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(p.value if isinstance(p, ast.Constant) else "7" for p in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _str_value(node.left), _str_value(node.right)
        return None if a is None else a + (b if b is not None else "abc, def")
    return None


def _reason_sentences():
    out = []
    for fn in SOURCES:
        tree = ast.parse((ROOT / fn).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call):
                continue
            f = n.func
            name = getattr(f, "id", None) or getattr(f, "attr", None)
            node = None
            if name == "fail" and n.args:
                node = n.args[-1] if len(n.args) == 2 else (n.args[2] if len(n.args) > 2 else None)
            elif name == "_manual" and len(n.args) > 1:
                node = n.args[1]
            elif name == "append" and ast.unparse(f.value) in ('out["reasons"]', "out['reasons']"):
                node = n.args[0]
            s = _str_value(node) if node is not None else None
            if s and not re.fullmatch(r"\w+", s):          # abaikan variabel `reason` (diteruskan, bukan kalimat)
                out.append((fn, n.lineno, s))
    return out


def test_scanner_finds_the_known_sentences():
    found = _reason_sentences()
    assert len(found) >= 22, f"pemindai hanya menemukan {len(found)} kalimat"


@pytest.mark.parametrize("fn,line,text", _reason_sentences(), ids=lambda v: str(v)[:40])
def test_every_engine_reason_has_an_english_translation(fn, line, text):
    en = ri.to_english(text)
    assert en, f"{fn}:{line} belum diterjemahkan: {text!r} (tambahkan pola di reason_i18n.py)"
    assert en != text


def test_values_are_kept_in_translation():
    assert ri.localize("Pengamatan h terakhir berumur 31.5 jam (batas 24 jam).", "en") == \
        "The latest h observation is 31.5 hours old (limit 24 hours)."
    assert ri.localize("Hujan terukur 12.3 mm sejak h terakhir dibaca; dampaknya pada h tidak direkonstruksi. Baca h baru.",
                       "en").startswith("Measured rain of 12.3 mm")
    assert "mu_dry, area_ha" in ri.localize("Parameter menunggu pengukuran/kalibrasi: mu_dry, area_ha", "en")
    assert "'vegetatif'" in ri.localize("Aturan fase 'vegetatif' belum ditetapkan di protokol.", "en")


def test_indonesian_and_unknown_text_are_returned_unchanged():
    t = "Tidak ada pengamatan h petak yang valid."
    assert ri.localize(t, "id") == t
    assert ri.localize(t) == t                              # di luar sesi Streamlit bahasa default = Indonesia
    unknown = "Kalimat baru yang belum ada terjemahannya."
    assert ri.localize(unknown, "en") == unknown


def test_translation_does_not_change_engine_output():
    """Engine tetap menyimpan alasan berbahasa Indonesia (disimpan di DB dan ikut hash)."""
    import physics_engine as pe
    src = (ROOT / "physics_engine.py").read_text(encoding="utf-8")
    assert "Tidak ada pengamatan h petak yang valid." in src and "reason_i18n" not in src
