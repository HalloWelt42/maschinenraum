"""Grafikgrenze und echte Speicherlage für die Leitstelle (LS-38): Arbeitsmenge der Grafik in der Anmeldung, belegter
Grafikspeicher und Speicherdruck in den Messwerten. Die Ausgabe von ioreg wie auf dem großen Mac (M4 Max 128 GB,
macOS 15.7) am 03.12.2026 gemessen."""

from __future__ import annotations

import pytest

from maschinenraum import messen
from maschinenraum.messen import Messer, grafik_belegt_aus_ioreg
from maschinenraum.protokoll import KnotenAnmeldung, Messwerte, Speicherdruck

GIB = 1024 ** 3
IOREG_GROSSER_MAC = ('+-o AGXAcceleratorG16X  <class AGXAcceleratorG16X, id 0x100000a1b, registered, matched, active, busy 0 (0 ms), retain 104>\n'
                     '    "PerformanceStatistics" = {"In use system memory (driver)"=0,"Alloc system memory"=4717166592,'
                     '"Tiler Utilization %"=0,"recoveryCount"=0,"Renderer Utilization %"=0,"Device Utilization %"=0,'
                     '"Allocated PB Size"=61210624,"In use system memory"=915374080}\n')


def test_belegter_grafikspeicher_nimmt_den_groesseren_wert():
    assert grafik_belegt_aus_ioreg(IOREG_GROSSER_MAC) == pytest.approx(4717166592 / GIB)


def test_belegter_grafikspeicher_zaehlt_mehrere_beschleuniger_zusammen():
    zwei = IOREG_GROSSER_MAC + IOREG_GROSSER_MAC.replace("4717166592", str(2 * GIB))
    assert grafik_belegt_aus_ioreg(zwei) == pytest.approx(4717166592 / GIB + 2)


def test_ohne_leistungswerte_kein_wert_statt_null():
    assert grafik_belegt_aus_ioreg("+-o IOAccelerator\n") is None
    assert grafik_belegt_aus_ioreg('"PerformanceStatistics" = {"Device Utilization %"=3}') is None


def test_messwerte_tragen_grafikspeicher_und_druck(monkeypatch):
    monkeypatch.setattr(messen, "grafik_belegt_gb", lambda: 91.237)
    monkeypatch.setattr(messen, "speicherdruck", lambda: Speicherdruck.WARNUNG)
    w = Messer(5, macmon=False).messen()
    assert w.grafik_belegt_gb == 91.24 and w.speicherdruck == Speicherdruck.WARNUNG


def test_ohne_messung_bleiben_die_felder_leer(monkeypatch):
    monkeypatch.setattr(messen, "grafik_belegt_gb", lambda: None)
    monkeypatch.setattr(messen, "speicherdruck", lambda: None)
    w = Messer(5, macmon=False).messen()
    assert w.grafik_belegt_gb is None and w.speicherdruck is None
    assert "grafik_belegt_gb" not in w.model_dump(exclude_none=True)


def test_druckstufen_des_mac(monkeypatch):
    from dienstkern.messen import Druckstufe, Systemspeicher
    monkeypatch.setattr(messen, "MAC", True)
    for stufe, wort in ((Druckstufe.NORMAL, Speicherdruck.NORMAL), (Druckstufe.WARNUNG, Speicherdruck.WARNUNG),
                        (Druckstufe.KRITISCH, Speicherdruck.KRITISCH)):
        monkeypatch.setattr(messen, "systemspeicher", lambda s=stufe: Systemspeicher(50.0, s))
        assert messen.speicherdruck() == wort
    monkeypatch.setattr(messen, "MAC", False)
    assert messen.speicherdruck() is None


def test_protokoll_bleibt_rueckwaertsvertraeglich():
    """Ältere Leitstellen kennen die Felder nicht (sie ignorieren sie), ältere Agenten senden sie nicht (sie bleiben leer)."""
    alt = KnotenAnmeldung.model_validate({"name": "m", "betriebssystem": "Darwin 15", "architektur": "arm64", "speicher_gb": 128,
                                          "agent_version": "0.27.0"})
    assert alt.grafik_arbeitsmenge_gb is None
    w = Messwerte.model_validate({"speicher_gesamt_gb": 128, "speicher_belegt_gb": 60})
    assert w.grafik_belegt_gb is None and w.speicherdruck is None


@pytest.mark.skipif(not messen.MAC, reason="nur auf dem Mac messbar")
def test_auf_dem_mac_wird_echt_gemessen():
    """Nur lesend: ioreg und sysctl. Lädt nichts, startet nichts."""
    assert (messen.grafik_belegt_gb() or 0) >= 0
    assert messen.speicherdruck() in set(Speicherdruck)
    assert (messen.grafik_arbeitsmenge_gb() or 0) > 0
