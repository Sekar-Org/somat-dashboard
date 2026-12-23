"""Penjaga agar dashboard SEKAR/SOMAT di Streamlit Community Cloud tidak tidur.

Membuka halaman dengan browser sungguhan (Playwright) supaya terhitung kunjungan.
Jika aplikasi sudah tidur, menekan tombol "Yes, get this app back up!" lalu menunggu
aplikasi menyala. Sukses = elemen aplikasi Streamlit (data-testid="stApp") muncul.
Skrip ini berdiri sendiri: TIDAK dipakai aplikasi dan TIDAK ada di requirements.txt.
"""
import os
import sys
import time

from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

URL = os.environ.get("KEEPALIVE_URL", "https://somat-prototype.streamlit.app")
WAKE_TEXT = "get this app back up"
BOOT_TIMEOUT_S = 240
STAY_S = 25


def app_visible(page):
    """True bila kerangka aplikasi Streamlit terlihat (langsung atau di dalam iframe)."""
    for frame in page.frames:
        try:
            if frame.locator('[data-testid="stApp"]').count() > 0:
                return True
        except Exception:
            continue
    return False


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        try:
            page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
            woke = False
            last_click = 0.0
            deadline = time.time() + BOOT_TIMEOUT_S
            while time.time() < deadline:
                if app_visible(page):
                    print(f"OK: aplikasi menyala (dibangunkan={woke}).")
                    page.wait_for_timeout(STAY_S * 1000)  # tahan koneksi agar terhitung trafik
                    browser.close()
                    return 0
                btn = page.get_by_role("button", name=WAKE_TEXT, exact=False)
                try:
                    if btn.count() > 0 and btn.first.is_visible() and time.time() - last_click > 45:
                        print("Aplikasi tertidur, menekan tombol bangunkan.")
                        btn.first.click()
                        woke = True
                        last_click = time.time()
                except PWTimeout:
                    pass
                page.wait_for_timeout(3000)
            print("GAGAL: aplikasi tidak muncul dalam batas waktu.")
            page.screenshot(path="keepalive_gagal.png", full_page=True)
            browser.close()
            return 1
        except Exception as exc:  # jaringan, timeout, dll.
            print(f"GAGAL: {type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''}")
            try:
                page.screenshot(path="keepalive_gagal.png", full_page=True)
            except Exception:
                pass
            browser.close()
            return 1


if __name__ == "__main__":
    sys.exit(main())
