import anthropic
import json
import os


QUESTIONS_AUDIT = [
    {"id": 1, "categorie": "Mots de passe", "question": "Utilisez-vous des mots de passe uniques pour chaque service?"},
    {"id": 2, "categorie": "Mots de passe", "question": "Avez-vous un gestionnaire de mots de passe (Bitwarden, 1Password)?"},
    {"id": 3, "categorie": "Accès", "question": "Activez-vous l'authentification à deux facteurs (2FA) sur vos comptes importants?"},
    {"id": 4, "categorie": "Sauvegardes", "question": "Faites-vous des sauvegardes régulières de vos données importantes?"},
    {"id": 5, "categorie": "Sauvegardes", "question": "Vos sauvegardes sont-elles stockées hors site ou dans le cloud?"},
    {"id": 6, "categorie": "Mises à jour", "question": "Mettez-vous à jour régulièrement vos logiciels et systèmes d'exploitation?"},
    {"id": 7, "categorie": "Formation", "question": "Vos employés ont-ils reçu une formation sur le phishing et les arnaques en ligne?"},
    {"id": 8, "categorie": "Réseau", "question": "Avez-vous un réseau WiFi séparé pour les visiteurs/clients?"},
    {"id": 9, "categorie": "Incidents", "question": "Avez-vous une procédure documentée en cas de cyberattaque?"},
    {"id": 10, "categorie": "Données", "question": "Savez-vous exactement quelles données personnelles vous collectez sur vos clients?"},
]


class AuditService:
    """Service d'audit de sécurité cybersécurité pour PME."""

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY', '')
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    def get_questions(self):
        return QUESTIONS_AUDIT

    def analyser_reponses(self, reponses: dict, infos_entreprise: dict) -> dict:
        """
        Analyse les réponses du questionnaire et retourne un rapport structuré.
        reponses = {'1': 'oui', '2': 'non', '3': 'partiel', ...}
        """
        if not self.client:
            return self._rapport_demo(reponses)

        reponses_texte = ""
        for q in QUESTIONS_AUDIT:
            rep = reponses.get(str(q['id']), 'non répondu')
            reponses_texte += f"- [{q['categorie']}] {q['question']} → {rep}\n"

        prompt = f"""Tu es un expert en cybersécurité pour PME canadiennes.

Analyse ces réponses d'audit de sécurité :
Entreprise : {infos_entreprise.get('name', 'PME')}
Secteur : {infos_entreprise.get('sector', 'Non précisé')}
Employés : {infos_entreprise.get('employees', 'Non précisé')}

Réponses :
{reponses_texte}

Génère un rapport JSON structuré avec EXACTEMENT ce format (sans markdown, JSON pur) :
{{
  "score": <nombre entre 0 et 100>,
  "niveau": "<Critique|Faible|Moyen|Bon|Excellent>",
  "resume": "<2-3 phrases résumant la situation>",
  "points_forts": ["<point fort 1>", "<point fort 2>"],
  "risques": [
    {{
      "priorite": "<Critique|Haute|Moyenne|Basse>",
      "probleme": "<description du problème>",
      "action": "<action concrète à prendre>",
      "cout_estime": "<Gratuit|Moins de 50$|50-200$|200$+>"
    }}
  ],
  "prochaines_etapes": ["<étape 1 cette semaine>", "<étape 2 ce mois>", "<étape 3 ce trimestre>"]
}}"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            return json.loads(message.content[0].text)
        except Exception as e:
            return self._rapport_demo(reponses)

    def _rapport_demo(self, reponses: dict) -> dict:
        """Rapport de démonstration quand la clé API n'est pas configurée."""
        oui = sum(1 for v in reponses.values() if v == 'oui')
        partiel = sum(1 for v in reponses.values() if v == 'partiel')
        score = (oui * 10) + (partiel * 5)
        score = min(score, 100)

        if score >= 80:
            niveau = "Bon"
        elif score >= 50:
            niveau = "Moyen"
        elif score >= 30:
            niveau = "Faible"
        else:
            niveau = "Critique"

        return {
            "score": score,
            "niveau": niveau,
            "resume": f"Votre score de sécurité est de {score}/100 (niveau {niveau}). "
                      "Configurez votre clé ANTHROPIC_API_KEY pour une analyse détaillée par IA.",
            "points_forts": ["Vous avez complété l'audit — c'est déjà un bon début"],
            "risques": [
                {
                    "priorite": "Haute",
                    "probleme": "Analyse IA non disponible (clé API manquante)",
                    "action": "Ajoutez votre clé ANTHROPIC_API_KEY dans le fichier .env",
                    "cout_estime": "~15$/mois"
                }
            ],
            "prochaines_etapes": [
                "Configurer la clé API Claude pour l'analyse complète",
                "Relancer l'audit pour obtenir des recommandations personnalisées",
                "Former vos employés à la cybersécurité"
            ]
        }
