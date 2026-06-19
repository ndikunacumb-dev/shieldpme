"""
plans.py — Plans tarifaires et restrictions des modules.
"""
import os

def _price(env_key: str) -> str:
    v = os.getenv(env_key, f'{env_key}_NOT_SET')
    return v


PLANS = {
    'free': {
        'nom':          'Gratuit',
        'prix':         0,
        'prix_affiche': 'Gratuit',
        'stripe_price_id': None,
        'couleur':      '#64748b',
        'badge':        'GRATUIT',
        'description':  'Pour découvrir ShieldPME',
        'modules': {
            'audit':      {'actif': True,  'limite': 1,    'unite': 'audit/mois'},
            'phishing':   {'actif': False, 'limite': 0,    'unite': ''},
            'leaks':      {'actif': False, 'limite': 0,    'unite': ''},
            'compliance': {'actif': False, 'limite': 0,    'unite': ''},
            'logs':       {'actif': False, 'limite': 0,    'unite': ''},
            'policy':     {'actif': False, 'limite': 0,    'unite': ''},
        },
        'features': [
            '✓ 1 audit de sécurité par mois',
            '✓ Score de risque global',
            '✓ Tableau de bord',
            '✗ Simulation phishing',
            '✗ Moniteur de fuites',
            '✗ Conformité PIPEDA',
            '✗ Analyse de logs',
            '✗ Générateur de politiques',
        ]
    },

    'pme': {
        'nom':          'PME',
        'prix':         49,
        'prix_affiche': '49$ CAD/mois',
        'stripe_price_id': _price('STRIPE_PRICE_PME'),
        'couleur':      '#4493f8',
        'badge':        'PME',
        'description':  'Pour les PME qui veulent se protéger',
        'modules': {
            'audit':      {'actif': True, 'limite': 5,  'unite': 'audits/mois'},
            'phishing':   {'actif': True, 'limite': 2,  'unite': 'campagnes/mois'},
            'leaks':      {'actif': True, 'limite': 10, 'unite': 'emails vérifiés'},
            'compliance': {'actif': True, 'limite': 3,  'unite': 'éval./mois'},
            'logs':       {'actif': True, 'limite': 10, 'unite': 'analyses/mois'},
            'policy':     {'actif': True, 'limite': 5,  'unite': 'docs/mois'},
        },
        'features': [
            '✓ 5 audits par mois',
            '✓ 2 simulations phishing/mois',
            '✓ 10 emails surveillés (fuites)',
            '✓ 3 évaluations conformité/mois',
            '✓ 10 analyses de logs/mois',
            '✓ 5 politiques générées/mois',
            '✓ Export CSV et PDF',
            '✓ Rapports par email',
        ]
    },

    'pro': {
        'nom':          'Pro',
        'prix':         99,
        'prix_affiche': '99$ CAD/mois',
        'stripe_price_id': _price('STRIPE_PRICE_PRO'),
        'couleur':      '#a371f7',
        'badge':        'PRO',
        'description':  'Pour les PME avec des exigences élevées',
        'modules': {
            'audit':      {'actif': True, 'limite': None, 'unite': 'illimité'},
            'phishing':   {'actif': True, 'limite': None, 'unite': 'illimité'},
            'leaks':      {'actif': True, 'limite': None, 'unite': 'illimité + auto'},
            'compliance': {'actif': True, 'limite': None, 'unite': 'illimité'},
            'logs':       {'actif': True, 'limite': None, 'unite': 'illimité'},
            'policy':     {'actif': True, 'limite': None, 'unite': 'illimité'},
        },
        'features': [
            '✓ Tout illimité',
            '✓ Surveillance HIBP hebdomadaire',
            '✓ Notifications email automatiques',
            '✓ Alertes fuites en temps réel',
            '✓ Rapport mensuel automatique',
            '✓ Export CSV et PDF illimités',
            '✓ Score de risque en temps réel',
            '✓ Support prioritaire',
        ]
    }
}


def get_plan(plan_key: str) -> dict:
    return PLANS.get(plan_key, PLANS['free'])


def module_autorise(company, module_key: str) -> tuple:
    plan_key = company.plan if company.plan in PLANS else 'free'
    plan     = PLANS[plan_key]
    module   = plan['modules'].get(module_key, {'actif': False, 'limite': 0})
    if not module['actif']:
        return False, (f"Ce module nécessite le plan PME (49$/mois) ou Pro (99$/mois). "
                       f"Mettez à niveau votre abonnement.")
    return True, ''


def verifier_limite(company, module_key: str, count_ce_mois: int) -> tuple:
    plan_key = company.plan if company.plan in PLANS else 'free'
    plan     = PLANS[plan_key]
    module   = plan['modules'].get(module_key, {'actif': False, 'limite': 0})
    limite   = module.get('limite')
    if limite is None:
        return True, ''
    if count_ce_mois >= limite:
        return False, (f"Limite atteinte : {limite} {module.get('unite','')} "
                       f"pour le plan {plan['nom']}. Passez au plan supérieur.")
    return True, ''
