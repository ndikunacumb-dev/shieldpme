from flask import Blueprint, session, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.models import db, AuditReport
from modules.audit import AuditService
from modules.pdf_generator import generer_pdf_audit
from modules.email_sender import EmailService
from modules.plan_guard import plan_requis, verifier_limite_mois, compter_ce_mois
import json

audit_bp = Blueprint('audit', __name__, url_prefix='/audit')
service  = AuditService()
emailsvc = EmailService()


@audit_bp.route('/')
@login_required
@plan_requis('audit')
def index():
    rapports = AuditReport.query.filter_by(company_id=current_user.id)\
                           .order_by(AuditReport.created_at.desc()).all()
    nb_mois = compter_ce_mois(AuditReport, current_user.id)
    return render_template('audit/questionnaire.html',
                           questions=service.get_questions(),
                           rapports=rapports,
                           email_configure=emailsvc.est_configure(),
                           nb_mois=nb_mois)


@audit_bp.route('/analyser', methods=['POST'])
@login_required
@plan_requis('audit')
def analyser():
    # Vérifier la limite mensuelle
    nb_mois = compter_ce_mois(AuditReport, current_user.id)
    if not verifier_limite_mois('audit', nb_mois):
        return redirect(url_for('billing.tarifs'))

    reponses = {str(q['id']): request.form.get(f"q{q['id']}", 'non')
                for q in service.get_questions()}
    infos = {'name': current_user.name, 'sector': current_user.sector,
             'employees': current_user.employees}
    rapport = service.analyser_reponses(reponses, infos)

    audit = AuditReport(company_id=current_user.id, score=rapport.get('score', 0),
                        niveau=rapport.get('niveau', 'Inconnu'),
                        rapport_json=json.dumps(rapport, ensure_ascii=False))
    db.session.add(audit)
    db.session.commit()

    envoyer = request.form.get('envoyer_email') == 'on'
    if envoyer and emailsvc.est_configure():
        try:
            langue = session.get('langue', 'fr')
            pdf    = generer_pdf_audit(rapport, current_user.name, current_user.email, langue)
            score  = rapport.get('score', 0)
            couleur= '#3fb950' if score>=70 else '#d29922' if score>=40 else '#f85149'
            corps  = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<div style="background:#0f172a;padding:24px;border-radius:8px 8px 0 0;text-align:center">
  <h1 style="color:#fff;margin:0">🛡 ShieldPME</h1>
  <p style="color:#93c5fd;margin:6px 0 0">Rapport d'audit de sécurité</p>
</div>
<div style="background:#f8fafc;padding:24px;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px">
  <p>Bonjour <strong>{current_user.name}</strong>,</p>
  <div style="font-size:36px;font-weight:bold;text-align:center;padding:16px;color:{couleur}">{score}/100</div>
  <p>{rapport.get('resume','')}</p>
  <p style="color:#94a3b8;font-size:12px">Rapport PDF en pièce jointe.<br>— Équipe ShieldPME</p>
</div></body></html>"""
            r = emailsvc.envoyer_avec_pdf(current_user.email,
                f"[ShieldPME] Rapport d'audit — {score}/100",
                corps, pdf, f"ShieldPME_Audit_{current_user.name.replace(' ','_')}.pdf")
            if r['succes']: flash(f'Rapport envoyé à {current_user.email}', 'success')
            else:           flash(f'Email non envoyé : {r["message"]}', 'warning')
        except Exception as e:
            flash(f'Erreur email : {e}', 'warning')

    return redirect(url_for('audit.rapport', audit_id=audit.id))


@audit_bp.route('/rapport/<int:audit_id>')
@login_required
def rapport(audit_id):
    audit = AuditReport.query.filter_by(id=audit_id,
                                         company_id=current_user.id).first_or_404()
    return render_template('audit/rapport.html',
                           audit=audit,
                           rapport=json.loads(audit.rapport_json),
                           email_configure=emailsvc.est_configure())


@audit_bp.route('/envoyer-email/<int:audit_id>', methods=['POST'])
@login_required
def envoyer_email(audit_id):
    audit   = AuditReport.query.filter_by(id=audit_id,
                                           company_id=current_user.id).first_or_404()
    rapport = json.loads(audit.rapport_json)
    try:
        pdf   = generer_pdf_audit(rapport, current_user.name, current_user.email)
        score = rapport.get('score', 0)
        corps = f"<html><body><h2>ShieldPME — Audit {score}/100</h2><p>{rapport.get('resume','')}</p></body></html>"
        r = emailsvc.envoyer_avec_pdf(current_user.email,
            f"[ShieldPME] Rapport audit — {score}/100",
            corps, pdf, "ShieldPME_Audit.pdf")
        flash(f'Envoyé à {current_user.email}' if r['succes'] else r['message'],
              'success' if r['succes'] else 'warning')
    except Exception as e:
        flash(f'Erreur : {e}', 'error')
    return redirect(url_for('audit.rapport', audit_id=audit_id))
