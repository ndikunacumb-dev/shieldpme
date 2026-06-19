from modules.plan_guard import plan_requis, verifier_limite_mois, compter_ce_mois
from flask import Blueprint, session, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.models import db, ComplianceCheck
from modules.compliance import ComplianceService
from modules.pdf_generator import generer_pdf_conformite
from modules.email_sender import EmailService
import json

compliance_bp = Blueprint('compliance', __name__, url_prefix='/compliance')
service = ComplianceService()
email_service = EmailService()

@compliance_bp.route('/')
@login_required
@plan_requis('compliance')
def index():
    checks = ComplianceCheck.query.filter_by(company_id=current_user.id).order_by(ComplianceCheck.created_at.desc()).all()
    return render_template('compliance/checklist.html', questions=service.get_questions(),
                           checks=checks, email_configure=email_service.est_configure())

@compliance_bp.route('/analyser', methods=['POST'])
@login_required
def analyser():
    reponses = {str(q['id']): request.form.get(f"q{q['id']}", 'non') for q in service.get_questions()}
    infos = {'name': current_user.name, 'sector': current_user.sector, 'province': current_user.province}
    rapport = service.analyser_conformite(reponses, infos)
    check = ComplianceCheck(company_id=current_user.id, score=rapport.get('score', 0),
                            rapport_json=json.dumps(rapport, ensure_ascii=False))
    db.session.add(check)
    db.session.commit()

    envoyer = request.form.get('envoyer_email') == 'on'
    if envoyer and email_service.est_configure():
        try:
            langue = session.get('langue', 'fr')
            pdf_bytes = generer_pdf_conformite(rapport, current_user.name, current_user.email, langue)
            score = rapport.get('score', 0)
            corps_html = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<h2>ShieldPME — Rapport de conformite</h2>
<p>Bonjour <strong>{current_user.name}</strong>,</p>
<p>Votre evaluation de conformite PIPEDA / Loi 25 est terminee.</p>
<div style="font-size:32px;font-weight:bold;text-align:center;padding:16px;background:#f5f5f5;border:1px solid #ccc;border-radius:4px">{score}/100</div>
<p>{rapport.get('resume','')}</p>
<p style="color:#999;font-size:12px">Le rapport complet est en piece jointe PDF.<br>— Equipe ShieldPME</p>
</body></html>"""
            r = email_service.envoyer_avec_pdf(current_user.email,
                f"[ShieldPME] Rapport de conformite — {score}/100", corps_html, pdf_bytes,
                f"ShieldPME_Conformite_{current_user.name.replace(' ','_')}.pdf")
            flash(f"Rapport envoye a {current_user.email}" if r['succes'] else f"Erreur email : {r['message']}",
                  'success' if r['succes'] else 'warning')
        except Exception as e:
            flash(f"Erreur : {e}", 'warning')

    return render_template('compliance/documents.html', check=check, rapport=rapport,
                           email_configure=email_service.est_configure())

@compliance_bp.route('/envoyer-email/<int:check_id>', methods=['POST'])
@login_required
def envoyer_email(check_id):
    check = ComplianceCheck.query.filter_by(id=check_id, company_id=current_user.id).first_or_404()
    rapport = json.loads(check.rapport_json)
    try:
        langue = session.get('langue', 'fr')
        pdf_bytes = generer_pdf_conformite(rapport, current_user.name, current_user.email, langue)
        score = rapport.get('score', 0)
        corps_html = f"<html><body><h2>ShieldPME — Conformite {score}/100</h2><p>{rapport.get('resume','')}</p></body></html>"
        r = email_service.envoyer_avec_pdf(current_user.email,
            f"[ShieldPME] Rapport de conformite — {score}/100", corps_html, pdf_bytes,
            "ShieldPME_Conformite.pdf")
        flash(f"Envoye a {current_user.email}" if r['succes'] else r['message'],
              'success' if r['succes'] else 'warning')
    except Exception as e:
        flash(f"Erreur : {e}", 'error')
    return redirect(url_for('compliance.index'))
