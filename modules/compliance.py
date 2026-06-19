import anthropic
import json
import os


QUESTIONS_CONFORMITE = [
    {"id": 1, "loi": "Loi 25 / PIPEDA", "question": "Avez-vous désigné un responsable de la protection des renseignements personnels?"},
    {"id": 2, "loi": "Loi 25 / PIPEDA", "question": "Avez-vous une politique de confidentialité publiée sur votre site web?"},
    {"id": 3, "loi": "PIPEDA", "question": "Obtenez-vous le consentement explicite avant de collecter des données personnelles?"},
    {"id": 4, "loi": "Loi 25", "question": "Avez-vous réalisé une Évaluation des Facteurs relatifs à la Vie Privée (EFVP)?"},
    {"id": 5, "loi": "Loi 25 / PIPEDA", "question": "Pouvez-vous supprimer les données d'un client sur demande?"},
    {"id": 6, "loi": "Loi 25", "question": "Avez-vous un registre des incidents de confidentialité?"},
    {"id": 7, "loi": "Loi 25 / PIPEDA", "question": "Vos employés sont-ils formés sur la protection des données personnelles?"},
    {"id": 8, "loi": "PIPEDA", "question": "Limitez-vous la collecte de données au strict nécessaire?"},
    {"id": 9, "loi": "Loi 25", "question": "Évaluez-vous les risques avant de confier des données à un tiers fournisseur?"},
    {"id": 10, "loi": "Loi 25 / PIPEDA", "question": "Avez-vous un processus pour signaler une brèche à la Commission d'accès à l'information?"},
]


class ComplianceService:
    """Service de vérification de conformité PIPEDA et Loi 25."""

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY', '')
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    def get_questions(self):
        return QUESTIONS_CONFORMITE

    def analyser_conformite(self, reponses: dict, infos_entreprise: dict) -> dict:
        """Analyse les réponses de conformité et retourne un rapport."""
        if not self.client:
            return self._rapport_demo(reponses)

        reponses_texte = ""
        for q in QUESTIONS_CONFORMITE:
            rep = reponses.get(str(q['id']), 'non répondu')
            reponses_texte += f"- [{q['loi']}] {q['question']} → {rep}\n"

        prompt = f"""Tu es un expert en conformité réglementaire canadienne (PIPEDA et Loi 25 Québec).

Analyse ces réponses de conformité pour :
Entreprise : {infos_entreprise.get('name', 'PME')}
Secteur : {infos_entreprise.get('sector', 'Non précisé')}
Province : {infos_entreprise.get('province', 'Québec')}

Réponses :
{reponses_texte}

Réponds en JSON (sans markdown) avec ce format :
{{
  "score": <nombre entre 0 et 100>,
  "niveau": "<Non conforme|Partiellement conforme|Conforme|Très conforme>",
  "resume": "<2-3 phrases sur la situation de conformité>",
  "lacunes_critiques": ["<lacune 1>", "<lacune 2>"],
  "actions_prioritaires": [
    {{
      "loi": "<Loi 25|PIPEDA>",
      "action": "<action concrète>",
      "delai": "<Immédiat|1 mois|3 mois|6 mois>",
      "risque_amende": "<Oui|Non>"
    }}
  ],
  "points_conformes": ["<point conforme 1>"]
}}"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            return json.loads(message.content[0].text)
        except Exception:
            return self._rapport_demo(reponses)

    def _rapport_demo(self, reponses: dict) -> dict:
        oui = sum(1 for v in reponses.values() if v == 'oui')
        score = oui * 10
        return {
            "score": score,
            "niveau": "Partiellement conforme",
            "resume": "Analyse de démonstration. Ajoutez ANTHROPIC_API_KEY pour un rapport complet.",
            "lacunes_critiques": ["Clé API manquante — analyse incomplète"],
            "actions_prioritaires": [
                {
                    "loi": "Général",
                    "action": "Configurer la clé ANTHROPIC_API_KEY dans .env",
                    "delai": "Immédiat",
                    "risque_amende": "Non"
                }
            ],
            "points_conformes": []
        }
