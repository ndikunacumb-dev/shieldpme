"""
i18n.py — Système de traduction simple (FR / EN / ES).
Utilise des fichiers JSON dans le dossier translations/.
"""
import json, os
from flask import session, request

LANGUES_DISPO = {
    'fr': {'label': 'Français', 'flag': '🇫🇷'},
    'en': {'label': 'English',  'flag': '🇨🇦'},
    'es': {'label': 'Español',  'flag': '🇪🇸'},
}

_cache: dict = {}

def _charger(langue: str) -> dict:
    if langue not in _cache:
        path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'translations', f'{langue}.json'
        )
        try:
            with open(path, encoding='utf-8') as f:
                _cache[langue] = json.load(f)
        except FileNotFoundError:
            _cache[langue] = {}
    return _cache[langue]


def get_langue() -> str:
    """Retourne la langue active depuis la session (défaut: fr)."""
    return session.get('langue', 'fr')


def t(cle: str, langue: str = None) -> str:
    """Traduit une clé. Fallback sur le français si clé manquante."""
    lng = langue or get_langue()
    traductions = _charger(lng)
    if cle in traductions:
        return traductions[cle]
    # Fallback français
    fr = _charger('fr')
    return fr.get(cle, cle)


def init_app(app):
    """Injecte la fonction t() et les infos de langue dans tous les templates."""
    @app.context_processor
    def inject_i18n():
        lng = get_langue()
        return {
            't':              t,
            'langue_actuelle': lng,
            'langues_dispo':  LANGUES_DISPO,
        }
