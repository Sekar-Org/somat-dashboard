"""Regresi: data demo harus bisa dibangun pada SEMUA jam (dulu gagal pada WIB 20:00-00:59).

Penyebab lama: hujan skenario "hari ini" dihitung per tanggal kalender WIB; pada jam malam hampir tidak ada hujan tersisa dalam
jendela prediksi sehingga skenario RAIN_HOLD (DEMO-P03) tidak dapat dicapai mesin dan pemuatan demo melempar RuntimeError.
"""
from datetime import datetime, timezone

import pytest

import demo_data
import demo_weather as dw

TZ = dw.TZ


def _anchor_wib(hour: int) -> datetime:
    return datetime(2026, 11, 24, hour, 0, tzinfo=TZ).astimezone(timezone.utc)


@pytest.mark.parametrize("wib_hour", [19, 20, 21, 22, 23, 0, 1])
def test_build_rows_tidak_gagal_di_jam_malam(wib_hour):
    rows = demo_data.build_rows(_anchor_wib(wib_hour), "t")
    assert rows["plots"] and rows["recommendation_runs"]


def test_varian_hujan_malam_hanya_untuk_wib_20_sampai_00():
    late = [h for h in range(24) if demo_data.late_anchor(_anchor_wib(h))]
    assert late == [0, 20, 21, 22, 23]


def test_varian_hujan_hanya_menyentuh_today_heavy():
    a = _anchor_wib(22)
    assert demo_data.spec_weather("DEMO-P03", "2026-11-24", a)["rain"] == "TODAY_HEAVY_LATE"
    for pid in ("DEMO-P01", "DEMO-P02", "DEMO-P04", "DEMO-P05", "DEMO-P06"):
        assert demo_data.spec_weather(pid, "2026-11-24", a)["rain"] == demo_data.SPEC_BY_ID[pid]["rain"]
    # tanpa jangkar (atau di siang hari) perilaku lama tidak berubah
    assert demo_data.spec_weather("DEMO-P03", "2026-11-24")["rain"] == "TODAY_HEAVY"
    assert demo_data.spec_weather("DEMO-P03", "2026-11-24", _anchor_wib(10))["rain"] == "TODAY_HEAVY"
