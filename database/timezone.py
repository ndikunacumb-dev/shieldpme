"""
timezone.py — Heure de Montréal pour toute l'application.

Compatible Windows, Mac et Linux.
Sur Windows : nécessite  pip install tzdata
"""
from datetime import datetime, timezone, timedelta

# Essayer zoneinfo (Python 3.9+)
try:
    from zoneinfo import ZoneInfo
    MONTREAL_TZ = ZoneInfo("America/Montreal")
    _USE_ZONEINFO = True
except Exception:
    # Fallback si tzdata n'est pas installé
    MONTREAL_TZ = None
    _USE_ZONEINFO = False


def _offset_montreal() -> timedelta:
    """
    Calcule le décalage exact UTC→Montréal selon la saison.
    EDT (été)  : UTC-4  (2e dimanche de mars → 1er dimanche de novembre)
    EST (hiver): UTC-5
    """
    now_utc = datetime.now(timezone.utc)
    year = now_utc.year

    # 2e dimanche de mars = début heure d'été
    mars1 = datetime(year, 3, 1, tzinfo=timezone.utc)
    debut_ete = mars1 + timedelta(days=(6 - mars1.weekday()) % 7 + 7)
    debut_ete = debut_ete.replace(hour=7)  # 2h locale = 7h UTC

    # 1er dimanche de novembre = fin heure d'été
    nov1 = datetime(year, 11, 1, tzinfo=timezone.utc)
    fin_ete = nov1 + timedelta(days=(6 - nov1.weekday()) % 7)
    fin_ete = fin_ete.replace(hour=6)  # 2h locale = 6h UTC

    if debut_ete <= now_utc < fin_ete:
        return timedelta(hours=-4)  # EDT (heure d'été)
    return timedelta(hours=-5)      # EST (heure d'hiver)


def montreal_now() -> datetime:
    """Retourne l'heure actuelle à Montréal (sans tzinfo, pour SQLite)."""
    if _USE_ZONEINFO:
        return datetime.now(MONTREAL_TZ).replace(tzinfo=None)
    # Fallback manuel
    utc_now = datetime.now(timezone.utc)
    return (utc_now + _offset_montreal()).replace(tzinfo=None)


def to_montreal(dt: datetime) -> datetime:
    """Convertit une datetime vers l'heure de Montréal."""
    if dt is None:
        return None
    if _USE_ZONEINFO:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(MONTREAL_TZ).replace(tzinfo=None)
    # Fallback manuel
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (dt + _offset_montreal()).replace(tzinfo=None)
