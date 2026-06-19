import json
import os
from datetime import datetime


TEMPLATES_PHISHING = {
    'mise_a_jour_salaire': {
        'nom': 'Mise à jour de salaire',
        'sujet': '[RH] Mise à jour de votre salaire — Action requise',
        'corps': """Bonjour {prenom},

Suite à la révision annuelle des salaires, votre dossier nécessite une mise à jour.

Veuillez confirmer vos informations bancaires via le lien ci-dessous avant le {date_limite} :

→ [Mettre à jour mes informations]

Sans confirmation de votre part, le virement de ce mois pourrait être retardé.

Cordialement,
Service des Ressources Humaines"""
    },
    'it_securite': {
        'nom': 'Alerte sécurité IT',
        'sujet': '[URGENT] Votre mot de passe expire dans 24h',
        'corps': """Bonjour {prenom},

Votre mot de passe d'entreprise expire dans 24 heures.

Pour éviter la perte d'accès à vos outils de travail, veuillez le renouveler immédiatement :

→ [Renouveler mon mot de passe]

Ce lien expire dans 24 heures.

Équipe IT"""
    },
    'livraison_colis': {
        'nom': 'Livraison de colis',
        'sujet': 'Votre colis est en attente de livraison',
        'corps': """Bonjour,

Nous avons tenté de livrer votre colis aujourd'hui mais personne n'était disponible.

Pour reprogrammer votre livraison, veuillez payer les frais de douane de 2,99$ :

→ [Reprogrammer ma livraison]

Votre colis sera retourné si non réclamé dans 5 jours.

Service de livraison"""
    }
}


class PhishingService:
    """Service de simulation de campagnes de phishing (avec consentement obligatoire)."""

    def get_templates(self):
        return TEMPLATES_PHISHING

    def valider_consentement(self, consent_data: dict) -> bool:
        """Valide que le consentement légal est présent et complet."""
        required = ['consent_checkbox', 'consent_name', 'consent_role']
        return all(consent_data.get(k) for k in required)

    def creer_campagne(self, nom: str, template_key: str, emails: list,
                       consent_data: dict) -> dict:
        """Crée une campagne de simulation phishing."""
        if not self.valider_consentement(consent_data):
            raise ValueError("Consentement légal manquant ou incomplet")

        template = TEMPLATES_PHISHING.get(template_key, {})

        return {
            'nom': nom,
            'template_sujet': template.get('sujet', ''),
            'template_corps': template.get('corps', ''),
            'emails_list': json.dumps(emails),
            'consent_signed': True,
            'consent_timestamp': datetime.utcnow(),
            'sent_count': len(emails),
            'clicked_count': 0,
            'trained_count': 0,
            'status': 'sent'
        }

    def simuler_resultats(self, nb_employes: int) -> dict:
        """Simule des résultats réalistes pour la démonstration."""
        import random
        clicked = int(nb_employes * random.uniform(0.25, 0.45))
        trained = clicked
        return {
            'sent': nb_employes,
            'clicked': clicked,
            'trained': trained,
            'taux_clic': round((clicked / nb_employes) * 100, 1) if nb_employes > 0 else 0
        }
