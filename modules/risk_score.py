"""
risk_score.py — Calcule un score de risque global pour une entreprise.

Algorithme (100 = risque maximum, 0 = risque minimum) :

  Composante          Poids   Logique
  ─────────────────────────────────────────────────────
  Score d'audit        40%    inverse (100-score) / 100
  Fuites de données    25%    min(nb_fuites / 5, 1)
  Taux phishing        20%    taux_clic_moyen / 100
  Conformité           15%    inverse du score conformité
  Ancienneté audit      bonus  +10 si aucun audit en 30j
"""
from database.models import db, AuditReport, LeakAlert, PhishingCampaign, ComplianceCheck
from database.timezone import montreal_now
from datetime import timedelta


def calculer_score_risque(company_id: int) -> dict:
    """
    Retourne un dict :
      score       : int 0-100 (0=sûr, 100=critique)
      niveau      : str
      couleur     : str (CSS var)
      composantes : dict des détails
    """
    composantes = {}

    # ── 1. Audit (40%) ────────────────────────────────────────────
    dernier_audit = AuditReport.query.filter_by(company_id=company_id)\
                               .order_by(AuditReport.created_at.desc()).first()
    if dernier_audit:
        score_audit = dernier_audit.score or 50
        risque_audit = (100 - score_audit) / 100
        # Bonus si audit trop vieux (> 30 jours)
        age = (montreal_now() - dernier_audit.created_at).days if dernier_audit.created_at else 999
        bonus_age = 0.10 if age > 30 else 0
        composantes['audit'] = {
            'label': 'Dernier audit',
            'valeur': f"{score_audit}/100",
            'contribution': round((risque_audit + bonus_age) * 40)
        }
    else:
        risque_audit = 0.75  # Pas d'audit = risque élevé
        bonus_age    = 0.10
        composantes['audit'] = {
            'label': 'Dernier audit',
            'valeur': 'Aucun audit',
            'contribution': round((risque_audit + bonus_age) * 40)
        }

    # ── 2. Fuites (25%) ───────────────────────────────────────────
    nb_fuites = LeakAlert.query.filter_by(company_id=company_id).count()
    risque_fuites = min(nb_fuites / 5, 1.0)
    composantes['fuites'] = {
        'label': 'Fuites détectées',
        'valeur': f"{nb_fuites} fuite(s)",
        'contribution': round(risque_fuites * 25)
    }

    # ── 3. Phishing (20%) ─────────────────────────────────────────
    campagnes = PhishingCampaign.query.filter_by(company_id=company_id).all()
    if campagnes:
        taux_total = sum(
            (c.clicked_count / c.sent_count) if c.sent_count > 0 else 0
            for c in campagnes
        ) / len(campagnes)
    else:
        taux_total = 0.30  # Inconnu = supposer 30%
    risque_phishing = taux_total
    composantes['phishing'] = {
        'label': 'Taux phishing moyen',
        'valeur': f"{round(taux_total*100)}%",
        'contribution': round(risque_phishing * 20)
    }

    # ── 4. Conformité (15%) ───────────────────────────────────────
    derniere_conformite = ComplianceCheck.query.filter_by(company_id=company_id)\
                                          .order_by(ComplianceCheck.created_at.desc()).first()
    if derniere_conformite:
        score_conf = derniere_conformite.score or 50
        risque_conf = (100 - score_conf) / 100
        composantes['conformite'] = {
            'label': 'Conformité PIPEDA',
            'valeur': f"{score_conf}/100",
            'contribution': round(risque_conf * 15)
        }
    else:
        risque_conf = 0.70
        composantes['conformite'] = {
            'label': 'Conformité PIPEDA',
            'valeur': 'Non évaluée',
            'contribution': round(risque_conf * 15)
        }

    # ── Score final ───────────────────────────────────────────────
    score_final = min(100, sum(c['contribution'] for c in composantes.values()))

    if score_final >= 70:
        niveau  = 'Critique'
        couleur = 'var(--danger, #f85149)'
        emoji   = '🔴'
    elif score_final >= 45:
        niveau  = 'Élevé'
        couleur = 'var(--warn, #d29922)'
        emoji   = '🟠'
    elif score_final >= 25:
        niveau  = 'Modéré'
        couleur = 'var(--accent, #4493f8)'
        emoji   = '🟡'
    else:
        niveau  = 'Faible'
        couleur = 'var(--success, #3fb950)'
        emoji   = '🟢'

    return {
        'score':       score_final,
        'niveau':      niveau,
        'couleur':     couleur,
        'emoji':       emoji,
        'composantes': composantes,
    }
