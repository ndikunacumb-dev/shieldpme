"""
plan_guard.py — Décorateur pour protéger les modules selon le plan.

Usage dans les routes :
    from modules.plan_guard import plan_requis, verifier_limite_mois

    @audit_bp.route('/analyser', methods=['POST'])
    @login_required
    @plan_requis('audit')
    def analyser():
        ...
"""
from functools import wraps
from flask import redirect, url_for, flash, request
from flask_login import current_user
from modules.plans import module_autorise, verifier_limite, PLANS
from database.timezone import montreal_now
from datetime import timedelta


def plan_requis(module_key: str):
    """Bloque l'accès si le module n'est pas inclus dans le plan."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if current_user.is_admin:
                return f(*args, **kwargs)

            autorise, message = module_autorise(current_user, module_key)
            if not autorise:
                flash(f'🔒 {message}', 'warning')
                return redirect(url_for('billing.tarifs'))

            return f(*args, **kwargs)
        return decorated
    return decorator


def verifier_limite_mois(module_key: str, count: int):
    """
    Vérifie si la limite mensuelle est atteinte.
    Retourne True si on peut continuer, False si limite atteinte.
    """
    if current_user.is_admin:
        return True

    dans_limite, message = verifier_limite(current_user, module_key, count)
    if not dans_limite:
        flash(f'📊 {message}', 'warning')
        return False
    return True


def compter_ce_mois(model_class, company_id: int) -> int:
    """Compte les enregistrements du mois en cours pour une entreprise."""
    debut_mois = montreal_now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return model_class.query.filter(
        model_class.company_id == company_id,
        model_class.created_at >= debut_mois
    ).count()
