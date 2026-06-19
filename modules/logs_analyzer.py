import anthropic
import json
import os


class LogsAnalyzerService:
    """Service d'analyse de logs réseau par IA."""

    SOURCES = {
        'firewall': 'Pare-feu',
        'windows': 'Windows Event Log',
        'linux': 'Linux syslog',
        'router': 'Routeur réseau',
        'apache': 'Serveur Apache/Nginx',
        'general': 'Logs généraux',
    }

    def __init__(self):
        api_key = os.getenv('ANTHROPIC_API_KEY', '')
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else None

    def get_sources(self):
        return self.SOURCES

    def analyser(self, contenu_logs: str, type_source: str = 'general') -> dict:
        """Analyse des logs et retourne un rapport en français simple."""
        if not self.client:
            return self._analyse_demo()

        logs_extraits = contenu_logs[:3000]

        prompt = f"""Tu es un expert en cybersécurité qui explique les logs informatiques à des non-techniciens.

Voici des logs de type "{type_source}" d'une PME canadienne :

```
{logs_extraits}
```

Analyse ces logs et réponds en JSON (sans markdown) avec ce format exact :
{{
  "resume": "<explication en 2-3 phrases en français simple, comme si tu parlais au propriétaire d'une épicerie>",
  "niveau_alerte": "<Aucun|Faible|Moyen|Élevé|Critique>",
  "evenements": [
    {{
      "type": "<type d'événement>",
      "description": "<ce qui s'est passé en langage simple>",
      "gravite": "<Info|Attention|Danger>",
      "action_recommandee": "<que faire concrètement>"
    }}
  ],
  "statistiques": {{
    "connexions_suspectes": <nombre>,
    "erreurs_detectees": <nombre>,
    "ips_etrangeres": <nombre>
  }}
}}"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            return json.loads(message.content[0].text)
        except Exception:
            return self._analyse_demo()

    def _analyse_demo(self) -> dict:
        return {
            "resume": "Analyse de démonstration. Configurez ANTHROPIC_API_KEY pour analyser vos vrais logs.",
            "niveau_alerte": "Aucun",
            "evenements": [
                {
                    "type": "Démonstration",
                    "description": "Ceci est un exemple de résultat d'analyse de logs.",
                    "gravite": "Info",
                    "action_recommandee": "Ajoutez votre clé API Claude dans le fichier .env"
                }
            ],
            "statistiques": {
                "connexions_suspectes": 0,
                "erreurs_detectees": 0,
                "ips_etrangeres": 0
            }
        }
