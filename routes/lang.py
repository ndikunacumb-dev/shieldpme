from flask import Blueprint, session, redirect, request, url_for

lang_bp = Blueprint('lang', __name__, url_prefix='/langue')

LANGUES_DISPO = ['fr', 'en', 'es']

@lang_bp.route('/<code>')
def changer(code):
    if code in LANGUES_DISPO:
        session['langue'] = code
        session.permanent = True
    # Retourner à la page précédente
    retour = request.referrer or url_for('dashboard.index')
    return redirect(retour)
