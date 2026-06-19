import anthropic
import os


class PolicyGeneratorService:
    """Service de génération de politiques de sécurité personnalisées."""

    TYPES_POLITIQUE = {
        'securite_informatique': 'Politique de sécurité informatique',
        'confidentialite': 'Politique de confidentialité (PIPEDA/Loi 25)',
        'incident': 'Procédure de gestion des incidents',
        'teletravail': 'Politique de télétravail sécurisé',
        'mdp': 'Politique de gestion des mots de passe',
    }

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY', '')
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    def get_types(self):
        return self.TYPES_POLITIQUE

    def generer_politique(self, infos_entreprise: dict, type_politique: str) -> str:
        """Génère une politique de sécurité personnalisée."""
        if not self.client:
            return self._politique_demo(infos_entreprise, type_politique)

        nom_politique = self.TYPES_POLITIQUE.get(type_politique, type_politique)

        prompt = f"""Tu es un expert juridique et en cybersécurité spécialisé dans les PME canadiennes.

Génère une {nom_politique} professionnelle et complète pour cette entreprise :

Informations :
- Nom : {infos_entreprise.get('name', 'Notre entreprise')}
- Secteur : {infos_entreprise.get('sector', 'Services')}
- Nombre d'employés : {infos_entreprise.get('employees', 5)}
- Province : {infos_entreprise.get('province', 'Québec')}
- Outils utilisés : {infos_entreprise.get('outils', 'Gmail, ordinateurs Windows')}
- Domaine web : {infos_entreprise.get('domain', 'Notre site web')}

La politique doit :
1. Être rédigée en français, claire et pratique
2. Être conforme à la Loi 25 du Québec et au PIPEDA
3. Inclure des sections avec titres en majuscules
4. Avoir un en-tête avec le nom de l'entreprise et la date
5. Inclure une section signature à la fin
6. Être adaptée à la réalité d'une PME (pas trop technique)
7. Faire entre 600 et 900 mots

Commence directement par la politique, sans introduction."""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            return message.content[0].text
        except Exception as e:
            return self._politique_demo(infos_entreprise, type_politique)

    def _politique_demo(self, infos: dict, type_pol: str) -> str:
        nom = infos.get('name', 'Notre Entreprise')
        return f"""POLITIQUE DE SÉCURITÉ INFORMATIQUE
{nom.upper()}

Date d'entrée en vigueur : {__import__('datetime').date.today().strftime('%d/%m/%Y')}
Version : 1.0

────────────────────────────────────────

NOTE : Ceci est un document de démonstration.
Configurez votre clé ANTHROPIC_API_KEY pour générer une politique complète et personnalisée.

1. OBJECTIF
Cette politique établit les règles de sécurité informatique pour protéger les données
et systèmes de {nom}.

2. MOTS DE PASSE
- Utiliser un gestionnaire de mots de passe
- Mots de passe de minimum 12 caractères
- Activer l'authentification à deux facteurs (2FA)

3. SAUVEGARDES
- Sauvegardes quotidiennes automatiques
- Copies hors-site ou dans le cloud
- Test de restauration mensuel

4. INCIDENTS
En cas d'incident, contacter immédiatement le responsable informatique
et documenter l'événement.

────────────────────────────────────────
Signature : _______________  Date : _______________"""
