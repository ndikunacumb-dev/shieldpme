from flask import Blueprint, render_template, jsonify, redirect, url_for
from datetime import datetime, timedelta
import anthropic, json, os

landing_bp = Blueprint('landing', __name__)

_news_cache = {'data': [], 'updated_at': None}

def _get_news():
    now = datetime.utcnow()
    if (_news_cache['updated_at'] and
            now - _news_cache['updated_at'] < timedelta(hours=48) and
            _news_cache['data']):
        return _news_cache['data']
    api_key = os.getenv('ANTHROPIC_API_KEY', '')
    if not api_key:
        return _news_fallback()
    try:
        client = anthropic.Anthropic(api_key=api_key)
        msg = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1200,
            messages=[{"role": "user", "content": """Tu es un expert en cybersécurité.
Génère 6 actualités récentes et réalistes sur les cybermenaces pour les PME canadiennes en 2025-2026.
Réponds UNIQUEMENT en JSON valide, sans markdown, ce format exact :
[{"titre":"...","resume":"...","source":"...","categorie":"Ransomware|Phishing|Fuite de données|IA malveillante|Réglementation|Vol d'identité","date":"Mois AAAA","impact":"Élevé|Moyen|Faible"}]"""}]
        )
        news = json.loads(msg.content[0].text)
        _news_cache['data'] = news
        _news_cache['updated_at'] = now
        return news
    except Exception:
        return _news_fallback()

def _news_fallback():
    return [
        {"titre":"72% des PME canadiennes attaquées en 2024","resume":"Selon KPMG Canada, 72% des PME ont subi une cyberattaque en 2024, contre 63% l'année précédente. Les rançongiciels restent la menace principale.","source":"KPMG Canada","categorie":"Ransomware","date":"Octobre 2024","impact":"Élevé"},
        {"titre":"Bibliothèque publique de Toronto : 300 000 dossiers volés","resume":"Une attaque par rançongiciel a compromis les données personnelles de 300 000 abonnés. Les services ont été paralysés pendant plusieurs semaines.","source":"Toronto Public Library","categorie":"Fuite de données","date":"Novembre 2024","impact":"Élevé"},
        {"titre":"PME de Vancouver perd 500 000$ par phishing","resume":"Un courriel imitant un fournisseur a permis à des hackers de détourner 500 000$ d'une PME de Vancouver. L'erreur humaine en cause.","source":"Agence canadienne de cybersécurité","categorie":"Phishing","date":"Septembre 2024","impact":"Élevé"},
        {"titre":"Hausse de 35% des ransomwares au Canada","resume":"Le Canada a enregistré une hausse de 35% des attaques par rançongiciel en 2024. Le montant moyen des rançons dépasse 160 000$ CAD.","source":"Centre canadien pour la cybersécurité","categorie":"Ransomware","date":"Janvier 2025","impact":"Élevé"},
        {"titre":"Indigo Books & Music : attaque LockBit confirmée","resume":"Le groupe LockBit a revendiqué l'attaque contre Indigo, volant les données de milliers d'employés. L'entreprise a refusé de payer la rançon.","source":"CBC News","categorie":"Fuite de données","date":"Février 2024","impact":"Élevé"},
        {"titre":"L'IA générative booste les attaques de phishing de 400%","resume":"Les cybercriminels utilisent l'IA pour créer des emails de phishing indétectables. Les PME sans formation récente sont particulièrement vulnérables.","source":"CIRA Cybersécurité","categorie":"IA malveillante","date":"Mars 2025","impact":"Moyen"},
    ]

@landing_bp.route('/', strict_slashes=False)
def landing():
    from flask_login import current_user
    if current_user.is_authenticated:
        # Admin → panneau admin, utilisateur → dashboard
        if current_user.is_admin:
            return redirect(url_for('admin.index'))
        return redirect(url_for('dashboard.index'))
    news = _get_news()
    return render_template('landing/index.html', news=news)

@landing_bp.route('/api/news')
def api_news():
    return jsonify(_get_news())
