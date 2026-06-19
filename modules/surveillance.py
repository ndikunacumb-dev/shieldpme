"""
surveillance.py — Tâches automatiques pour le plan Pro.

- Surveillance HIBP hebdomadaire
- Notification mensuelle de rapport
- Alerte si aucun audit depuis 30 jours

Ces fonctions sont appelées via /admin/lancer-surveillance (route admin)
ou peuvent être planifiées avec un cron job en production.
"""
import os
from datetime import timedelta
from database.timezone import montreal_now
from modules.leaks import LeaksService
from modules.email_sender import EmailService
from modules.risk_score import calculer_score_risque


leaks_svc = LeaksService()
email_svc = EmailService()


def surveiller_fuites_pro(app):
    """
    Pour chaque entreprise Pro : vérifie toutes ses adresses email connues
    dans HaveIBeenPwned et envoie une alerte si de nouvelles fuites sont trouvées.
    """
    with app.app_context():
        from database.models import db, Company, LeakAlert
        from modules.plans import PLANS

        companies_pro = Company.query.filter_by(plan='pro').all()
        resultats = []

        for company in companies_pro:
            # Récupère tous les emails surveillés (leaks existants)
            emails_existants = db.session.query(LeakAlert.email_leaked)\
                                         .filter_by(company_id=company.id)\
                                         .distinct().all()
            emails = [e[0] for e in emails_existants if e[0]]

            if not emails:
                continue

            nouvelles = 0
            for email in emails:
                fuites = leaks_svc.verifier_email(email)
                for fuite in fuites:
                    existe = LeakAlert.query.filter_by(
                        company_id=company.id,
                        email_leaked=email,
                        source=fuite['source']
                    ).first()
                    if not existe:
                        db.session.add(LeakAlert(
                            company_id=company.id,
                            email_leaked=email,
                            source=fuite['source'],
                            breach_date=fuite['date'],
                            description=fuite['description'],
                            is_read=False
                        ))
                        nouvelles += 1

            if nouvelles > 0:
                db.session.commit()
                _envoyer_alerte_fuite(company, nouvelles)
                resultats.append(f"{company.name}: {nouvelles} nouvelle(s) fuite(s)")

        return resultats


def envoyer_rapports_mensuels(app):
    """
    Pour chaque entreprise Pro : envoie un rapport mensuel automatique
    avec le score de risque, les fuites et l'état des audits.
    """
    with app.app_context():
        from database.models import Company, AuditReport, LeakAlert
        from modules.pdf_generator import generer_pdf_rapport_global
        from database.models import ComplianceCheck, PhishingCampaign

        if not email_svc.est_configure():
            return ["Email non configuré — rapports non envoyés"]

        companies_pro = Company.query.filter_by(plan='pro').all()
        resultats = []

        for company in companies_pro:
            risk      = calculer_score_risque(company.id)
            audits    = AuditReport.query.filter_by(company_id=company.id).all()
            fuites    = LeakAlert.query.filter_by(company_id=company.id).all()
            campagnes = PhishingCampaign.query.filter_by(company_id=company.id).all()
            conformite= ComplianceCheck.query.filter_by(company_id=company.id).all()

            pdf = generer_pdf_rapport_global(
                company, risk, audits, fuites, campagnes, conformite, []
            )
            score = risk.get('score', 0)
            corps = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<div style="background:#0f172a;padding:24px;border-radius:8px 8px 0 0;text-align:center">
  <h1 style="color:#fff;margin:0">🛡 ShieldPME</h1>
  <p style="color:#93c5fd;margin:6px 0 0">Rapport mensuel automatique — Plan Pro</p>
</div>
<div style="background:#f8fafc;padding:24px;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px">
  <p>Bonjour <strong>{company.name}</strong>,</p>
  <p>Voici votre rapport mensuel de sécurité automatique.</p>
  <div style="text-align:center;padding:16px;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:6px;margin:16px 0">
    <div style="font-size:32px;font-weight:bold">{score}/100</div>
    <div style="color:#64748b">Score de risque — {risk.get('niveau','')}</div>
  </div>
  <ul style="color:#334155;font-size:13px">
    <li>Audits effectués : {len(audits)}</li>
    <li>Fuites détectées : {len(fuites)}</li>
    <li>Campagnes phishing : {len(campagnes)}</li>
  </ul>
  <p style="color:#94a3b8;font-size:12px">Rapport PDF complet en pièce jointe.<br>— Équipe ShieldPME</p>
</div></body></html>"""

            r = email_svc.envoyer_avec_pdf(
                company.email,
                f"[ShieldPME] Rapport mensuel — Risque {score}/100",
                corps, pdf,
                f"ShieldPME_Rapport_Mensuel_{company.name.replace(' ','_')}.pdf"
            )
            resultats.append(f"{company.name}: {'envoyé' if r['succes'] else r['message']}")

        return resultats


def alertes_audit_inactif(app):
    """
    Pour les entreprises PME et Pro : envoie une alerte si aucun audit
    n'a été fait depuis plus de 30 jours.
    """
    with app.app_context():
        from database.models import Company, AuditReport

        if not email_svc.est_configure():
            return ["Email non configuré"]

        companies = Company.query.filter(
            Company.plan.in_(['pme', 'pro'])
        ).all()
        resultats = []
        seuil = montreal_now() - timedelta(days=30)

        for company in companies:
            dernier = AuditReport.query.filter_by(company_id=company.id)\
                                  .order_by(AuditReport.created_at.desc()).first()
            if dernier and dernier.created_at and dernier.created_at >= seuil:
                continue  # Audit récent, pas d'alerte

            corps = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<div style="background:#0f172a;padding:20px;border-radius:8px 8px 0 0;text-align:center">
  <h1 style="color:#fff;margin:0;font-size:18px">🛡 ShieldPME — Rappel</h1>
</div>
<div style="background:#fff8ed;padding:24px;border:1px solid #fde68a;border-top:none;border-radius:0 0 8px 8px">
  <p>Bonjour <strong>{company.name}</strong>,</p>
  <p>⚠️ Vous n'avez pas effectué d'audit de sécurité depuis plus de <strong>30 jours</strong>.</p>
  <p>Un audit régulier est essentiel pour détecter de nouvelles vulnérabilités.</p>
  <div style="text-align:center;margin:20px 0">
    <a href="{os.getenv('BASE_URL','http://localhost:5000')}/audit/" 
       style="background:#3b82f6;color:#fff;padding:12px 24px;border-radius:6px;text-decoration:none;font-weight:600">
      Lancer un audit maintenant
    </a>
  </div>
  <p style="color:#94a3b8;font-size:12px">— Équipe ShieldPME</p>
</div></body></html>"""

            r = email_svc.envoyer_avec_pdf(company.email,
                '[ShieldPME] Rappel — Audit de sécurité requis',
                corps, None, None)
            resultats.append(f"{company.name}: alerte {'envoyée' if r['succes'] else 'erreur'}")

        return resultats
