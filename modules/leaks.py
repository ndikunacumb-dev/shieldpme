"""
leaks.py — Moniteur de fuites de données avec diagnostic complet.
"""
import requests
import hashlib
import os
import time


class LeaksService:

    HIBP_URL = "https://haveibeenpwned.com/api/v3"

    def __init__(self):
        self.hibp_key = os.getenv('HIBP_API_KEY', '').strip()
        # Supprimer les guillemets accidentels autour de la clé
        self.hibp_key = self.hibp_key.strip('"').strip("'")
        self.hibp_headers = {
            'hibp-api-key': self.hibp_key,
            'User-Agent':   'ShieldPME-SecurityApp/1.0'
        }

    def hibp_configure(self) -> bool:
        return bool(self.hibp_key)

    # ─── DIAGNOSTIC COMPLET ───────────────────────────────────────────────────
    def tester_connexion(self) -> dict:
        """
        Teste la connexion HIBP et retourne un rapport détaillé.
        Utilise les emails de test officiels de HIBP :
          - account-exists@hibp-integration-testing.com  → doit retourner des fuites
          - nobody@hibp-integration-testing.com          → doit retourner vide (404)
        """
        resultat = {
            'cle_presente':  bool(self.hibp_key),
            'cle_longueur':  len(self.hibp_key),
            'cle_apercu':    self.hibp_key[:8] + '...' if len(self.hibp_key) > 8 else self.hibp_key,
            'api_accessible': False,
            'cle_valide':    False,
            'test_fuite':    None,
            'test_propre':   None,
            'code_erreur':   None,
            'message':       '',
            'statut_final':  'inconnu'
        }

        if not self.hibp_key:
            resultat['message']      = 'Aucune clé HIBP_API_KEY trouvée dans le fichier .env'
            resultat['statut_final'] = 'no_key'
            return resultat

        # Test 1 — Email qui DOIT avoir des fuites
        email_test_fuite = 'account-exists@hibp-integration-testing.com'
        try:
            url  = f"{self.HIBP_URL}/breachedaccount/{email_test_fuite}"
            resp = requests.get(url, headers=self.hibp_headers, timeout=10)
            resultat['api_accessible'] = True

            if resp.status_code == 200:
                fuites = resp.json()
                resultat['cle_valide']   = True
                resultat['test_fuite']   = f"✅ OK — {len(fuites)} fuite(s) trouvée(s)"
                resultat['statut_final'] = 'ok'

            elif resp.status_code == 401:
                resultat['code_erreur']  = 401
                resultat['message']      = ('Clé invalide (erreur 401). '
                                            'Vérifiez que vous avez copié la clé '
                                            'complète depuis haveibeenpwned.com/API/Key')
                resultat['statut_final'] = 'invalid_key'
                return resultat

            elif resp.status_code == 403:
                resultat['code_erreur']  = 403
                resultat['message']      = ('Accès refusé (erreur 403). '
                                            'Votre abonnement est peut-être en attente '
                                            'de confirmation.')
                resultat['statut_final'] = 'forbidden'
                return resultat

            elif resp.status_code == 429:
                resultat['code_erreur']  = 429
                resultat['message']      = 'Trop de requêtes (erreur 429). Attendez 1 minute.'
                resultat['statut_final'] = 'rate_limit'
                return resultat

            elif resp.status_code == 404:
                # Bizarre — cet email devrait avoir des fuites
                resultat['test_fuite']   = '⚠️ Email de test sans fuite (inattendu)'
                resultat['cle_valide']   = True  # La clé marche quand même

            else:
                resultat['code_erreur']  = resp.status_code
                resultat['message']      = f'Code HTTP inattendu : {resp.status_code}'
                resultat['statut_final'] = 'error'
                return resultat

        except requests.exceptions.ConnectionError:
            resultat['message']      = 'Impossible de joindre haveibeenpwned.com. Vérifiez votre connexion internet.'
            resultat['statut_final'] = 'connection_error'
            return resultat
        except requests.exceptions.Timeout:
            resultat['message']      = "L'API HIBP ne répond pas (timeout). Réessayez dans quelques minutes."
            resultat['statut_final'] = 'timeout'
            return resultat
        except Exception as e:
            resultat['message']      = f'Erreur inattendue : {str(e)}'
            resultat['statut_final'] = 'error'
            return resultat

        # Test 2 — Email qui NE doit PAS avoir de fuite
        time.sleep(1.5)  # Respecter le rate limit HIBP
        email_test_propre = 'nobody@hibp-integration-testing.com'
        try:
            url  = f"{self.HIBP_URL}/breachedaccount/{email_test_propre}"
            resp = requests.get(url, headers=self.hibp_headers, timeout=10)
            if resp.status_code == 404:
                resultat['test_propre'] = '✅ OK — Email propre confirmé (404)'
            elif resp.status_code == 200:
                resultat['test_propre'] = '⚠️ Email propre avec fuites (inattendu)'
            else:
                resultat['test_propre'] = f'Code {resp.status_code}'
        except Exception:
            resultat['test_propre'] = 'Non vérifié'

        if resultat['statut_final'] == 'ok':
            resultat['message'] = (
                'Connexion HIBP fonctionnelle ! '
                'La clé est valide et les vérifications marchent.'
            )

        return resultat

    # ─── VÉRIFICATION EMAIL ───────────────────────────────────────────────────
    def verifier_email(self, email: str) -> dict:
        """
        Vérifie un email et retourne un dict avec fuites ET statut détaillé.
        Retourne : {'fuites': list, 'source': str, 'statut': str, 'erreur': str}
        """
        email = email.strip().lower()

        if not self.hibp_key:
            return {
                'fuites':  [],
                'source':  'aucune',
                'statut':  'no_key',
                'erreur':  'Clé HIBP_API_KEY manquante dans .env'
            }

        try:
            url  = f"{self.HIBP_URL}/breachedaccount/{email}?truncateResponse=false"
            resp = requests.get(url, headers=self.hibp_headers, timeout=10)

            if resp.status_code == 200:
                fuites = [
                    {
                        'source':      b.get('Name', 'Inconnu'),
                        'date':        b.get('BreachDate', 'Inconnue'),
                        'description': (b.get('Description') or '')[:300],
                        'donnees':     ', '.join(b.get('DataClasses', []))[:250],
                        'gravite':     'Élevée' if any(
                            d in b.get('DataClasses', [])
                            for d in ['Passwords', 'Credit card numbers',
                                      'Bank account numbers', 'Social security numbers']
                        ) else 'Moyenne',
                        'origine':     'HaveIBeenPwned'
                    }
                    for b in resp.json()
                ]
                return {'fuites': fuites, 'source': 'HIBP', 'statut': 'ok', 'erreur': ''}

            elif resp.status_code == 404:
                return {'fuites': [], 'source': 'HIBP', 'statut': 'clean',
                        'erreur': ''}

            elif resp.status_code == 401:
                return {'fuites': [], 'source': 'HIBP', 'statut': 'invalid_key',
                        'erreur': 'Clé API invalide (401)'}

            elif resp.status_code == 429:
                time.sleep(2)
                return self.verifier_email(email)  # Retry une fois

            else:
                return {'fuites': [], 'source': 'HIBP', 'statut': 'error',
                        'erreur': f'Code HTTP {resp.status_code}'}

        except requests.exceptions.ConnectionError:
            return {'fuites': [], 'source': 'HIBP', 'statut': 'connection_error',
                    'erreur': 'Impossible de joindre HIBP'}
        except Exception as e:
            return {'fuites': [], 'source': 'HIBP', 'statut': 'error',
                    'erreur': str(e)}

    def verifier_plusieurs(self, emails: list) -> dict:
        """Vérifie plusieurs emails avec délai entre chaque."""
        resultats = {}
        for i, email in enumerate(emails):
            email = email.strip().lower()
            if not email:
                continue
            resultats[email] = self.verifier_email(email)
            if i < len(emails) - 1:
                time.sleep(1.5)  # Respecter le rate limit HIBP (10 req/min)
        return resultats

    # ─── VÉRIFICATION MOT DE PASSE (GRATUIT) ─────────────────────────────────
    def verifier_mot_de_passe(self, mot_de_passe: str) -> dict:
        """Vérifie un mot de passe via k-anonymité HIBP (100% gratuit)."""
        try:
            sha1    = hashlib.sha1(mot_de_passe.encode('utf-8')).hexdigest().upper()
            prefix  = sha1[:5]
            suffixe = sha1[5:]

            resp = requests.get(
                f"https://api.pwnedpasswords.com/range/{prefix}",
                headers={'User-Agent': 'ShieldPME-App'},
                timeout=8
            )
            if resp.status_code != 200:
                return {'expose': False, 'nb_fuites': 0, 'niveau': 'Inconnu'}

            for ligne in resp.text.splitlines():
                parts = ligne.split(':')
                if len(parts) == 2 and parts[0] == suffixe:
                    nb = int(parts[1])
                    if nb > 100000:   niveau = 'Extrêmement dangereux'
                    elif nb > 10000:  niveau = 'Très dangereux'
                    elif nb > 1000:   niveau = 'Dangereux'
                    elif nb > 100:    niveau = 'Risqué'
                    else:             niveau = 'Faible risque'
                    return {'expose': True, 'nb_fuites': nb, 'niveau': niveau}

            return {'expose': False, 'nb_fuites': 0, 'niveau': 'Sûr'}
        except Exception:
            return {'expose': False, 'nb_fuites': 0, 'niveau': 'Inconnu'}
