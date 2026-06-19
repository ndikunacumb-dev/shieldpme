from modules.plan_guard import plan_requis, verifier_limite_mois, compter_ce_mois
from flask import Blueprint, session, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.models import db, PhishingCampaign
from modules.phishing import PhishingService
from modules.pdf_generator import generer_pdf_phishing
from modules.email_sender import EmailService
from datetime import datetime
import json

phishing_bp = Blueprint('phishing', __name__, url_prefix='/phishing')
service = PhishingService()
email_service = EmailService()

@phishing_bp.route('/')
@login_required
@plan_requis('phishing')
def index():
    campaigns = PhishingCampaign.query.filter_by(company_id=current_user.id).order_by(PhishingCampaign.created_at.desc()).all()
    return render_template('phishing/setup.html', templates=service.get_templates(),
                           campaigns=campaigns, email_configure=email_service.est_configure())

@phishing_bp.route('/creer', methods=['POST'])
@login_required
def creer():
    nom = request.form.get('nom_campagne', '').strip()
    template_key = request.form.get('template', 'mise_a_jour_salaire')
    emails_raw = request.form.get('emails_employes', '')
    consent_check = request.form.get('consent_checkbox')
    consent_name = request.form.get('consent_name', '').strip()
    consent_role = request.form.get('consent_role', '').strip()

    if not consent_check or not consent_name or not consent_role:
        flash('Le consentement legal est obligatoire.', 'error')
        return redirect(url_for('phishing.index'))

    emails = [e.strip() for e in emails_raw.replace(',', '\n').splitlines() if e.strip()]
    if not emails:
        flash('Veuillez entrer au moins un email.', 'error')
        return redirect(url_for('phishing.index'))

    templates = service.get_templates()
    template = templates.get(template_key, {})
    resultats = service.simuler_resultats(len(emails))

    campaign = PhishingCampaign(
        company_id=current_user.id,
        name=nom or f'Campagne {template.get("nom","")}',
        consent_signed=True, consent_timestamp=datetime.utcnow(),
        template_subject=template.get('sujet',''), template_body=template.get('corps',''),
        emails_list=json.dumps(emails),
        sent_count=resultats['sent'], clicked_count=resultats['clicked'],
        trained_count=resultats['trained'], status='completed'
    )
    db.session.add(campaign)
    db.session.commit()
    flash(f'Simulation terminee : {resultats["taux_clic"]}% de taux de clic.', 'info')
    return redirect(url_for('phishing.resultats', campaign_id=campaign.id))

@phishing_bp.route('/resultats/<int:campaign_id>')
@login_required
def resultats(campaign_id):
    campaign = PhishingCampaign.query.filter_by(id=campaign_id, company_id=current_user.id).first_or_404()
    taux = round((campaign.clicked_count / campaign.sent_count) * 100, 1) if campaign.sent_count > 0 else 0
    return render_template('phishing/resultats.html', campaign=campaign, taux=taux,
                           email_configure=email_service.est_configure())

@phishing_bp.route('/envoyer-email/<int:campaign_id>', methods=['POST'])
@login_required
def envoyer_email(campaign_id):
    campaign = PhishingCampaign.query.filter_by(id=campaign_id, company_id=current_user.id).first_or_404()
    taux = round((campaign.clicked_count / campaign.sent_count) * 100, 1) if campaign.sent_count > 0 else 0
    try:
        langue = session.get('langue', 'fr')
        pdf_bytes = generer_pdf_phishing(campaign, taux, current_user.name, current_user.email, langue)
        corps_html = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<h2>ShieldPME — Rapport de simulation phishing</h2>
<p>Bonjour <strong>{current_user.name}</strong>,</p>
<p>Campagne : <strong>{campaign.name}</strong></p>
<div style="font-size:24px;font-weight:bold;text-align:center;padding:16px;background:#f5f5f5;border:1px solid #ccc;border-radius:4px">{taux}% de taux de clic</div>
<p style="color:#999;font-size:12px">Le rapport complet est en piece jointe PDF.<br>— Equipe ShieldPME</p>
</body></html>"""
        r = email_service.envoyer_avec_pdf(current_user.email,
            f"[ShieldPME] Simulation phishing — {taux}% de clics", corps_html, pdf_bytes,
            f"ShieldPME_Phishing_{campaign.name.replace(' ','_')}.pdf")
        flash(f"Rapport envoye a {current_user.email}" if r['succes'] else r['message'],
              'success' if r['succes'] else 'warning')
    except Exception as e:
        flash(f"Erreur : {e}", 'error')
    return redirect(url_for('phishing.resultats', campaign_id=campaign_id))
