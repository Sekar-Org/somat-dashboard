"""reason_i18n.py - terjemahan Inggris untuk kalimat ALASAN yang dihasilkan engine (physics_engine, recommendation_service).

Engine menyimpan alasan dalam bahasa Indonesia (disimpan di database dan ikut hash input), jadi teks sumber TIDAK diubah.
Terjemahan dilakukan hanya saat TAMPIL: localize(text) mengembalikan teks asli bila bahasa Indonesia atau bila kalimat
tidak dikenal (tidak ada informasi yang hilang). Fungsi murni; bahasa dibaca dari i18n.current_lang().
"""
from __future__ import annotations

import re

from i18n import current_lang

_P = [
    (r"Tidak ada pengamatan h petak yang valid\.", "There is no valid h observation for this plot."),
    (r"Waktu pengamatan h berada di masa depan\.", "The h observation time is in the future."),
    (r"Pengamatan h terakhir berumur (?P<a>[\d.]+) jam \(batas (?P<b>[\d.]+) jam\)\.",
     "The latest h observation is {a} hours old (limit {b} hours)."),
    (r"Aturan fase '(?P<p>.*)' belum ditetapkan di protokol\.", "The phase rule '{p}' has not been set in the protocol."),
    (r"Aturan fase belum ditetapkan di protokol untuk waktu keputusan/air tiba\.",
     "The phase rule has not been set in the protocol for the decision time / water arrival time."),
    (r"Parameter menunggu pengukuran/kalibrasi: (?P<l>.+)", "Parameters awaiting measurement/calibration: {l}"),
    (r"Parameter di luar domain yang sah: (?P<l>.+)", "Parameters outside the valid domain: {l}"),
    (r"ET0/prakiraan belum tersedia\.", "ET0/forecast is not available yet."),
    (r"Waktu tunggu L melebihi horizon prakiraan yang tersedia\.", "Lead time L exceeds the available forecast horizon."),
    (r"Durasi belum dapat dihitung: debit ke petak belum diberikan; volume hanya untuk pengisian\.",
     "Duration cannot be computed yet: the plot discharge has not been provided; the volume covers the refill only."),
    (r"Durasi belum dapat dihitung: debit ke petak belum ditetapkan; volume hanya untuk pengisian\.",
     "Duration cannot be computed yet: the plot discharge has not been set; the volume covers the refill only."),
    (r"Debit ke petak tidak cukup untuk mengimbangi kehilangan; target tidak tercapai\.",
     "The plot discharge is not enough to offset the losses; the target is not reached."),
    (r"Durasi belum dapat dihitung: horizon ET0 tidak mencukupi sampai target tercapai\.",
     "Duration cannot be computed yet: the ET0 horizon is too short for the target to be reached."),
    (r"Ada irigasi \(keputusan/pelaksanaan\) sejak h terakhir dibaca; keadaan petak tidak dapat direkonstruksi\. Baca h baru\.",
     "There has been irrigation (a decision or an execution) since h was last read; the plot state cannot be "
     "reconstructed. Read a new h."),
    (r"Hujan terukur (?P<x>[\d.]+) mm sejak h terakhir dibaca; dampaknya pada h tidak direkonstruksi\. Baca h baru\.",
     "Measured rain of {x} mm since h was last read; its effect on h is not reconstructed. Read a new h."),
    (r"Hujan sejak h dibaca tidak dapat dipastikan \(cakupan rain gauge tidak lengkap\); "
     r"bagian masa lalu dihitung dengan skenario tanpa hujan eksplisit\.",
     "Rain since h was read cannot be confirmed (rain gauge coverage is incomplete); the past part is computed "
     "with an explicit no-rain scenario."),
    (r"Data (?P<w>.+) untuk (?P<t>.+) belum lengkap; lintasan h tidak dihitung \(hari tidak dilewati\)\.",
     "{w} data for {t} is incomplete; the h trajectory is not computed (no day is skipped)."),
    (r"Profil petak belum dibuat/disetujui \(Admin > Petak & Parameter\)\.",
     "The plot profile has not been created/approved (Admin > Plots & Parameters)."),
    (r"Siklus tanam aktif belum diisi; fase dan Kc tidak dapat ditentukan\.",
     "No active crop cycle has been entered; the phase and Kc cannot be determined."),
]
_RULES = [(re.compile(p, re.S), en) for p, en in _P]


def to_english(text):
    """Terjemahan Inggris kalimat engine yang dikenal; None bila tidak dikenal."""
    s = str(text).strip()
    for rx, en in _RULES:
        m = rx.fullmatch(s)
        if m:
            return en.format(**m.groupdict())
    return None


def localize(text, lang=None):
    """Teks alasan dalam bahasa aktif. Indonesia/tidak dikenal -> teks asli (tidak pernah menghilangkan informasi)."""
    lang = lang or current_lang()
    if lang != "en":
        return text
    return to_english(text) or text
