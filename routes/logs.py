from modules.plan_guard import plan_requis, verifier_limite_mois, compter_ce_mois
from flask import Blueprint, session, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.models import db, LogAnalysis
from modules.logs_analyzer import LogsAnalyzerService
from modules.pdf_generator import generer_pdf_logs
from modules.email_sender import EmailService
import json

logs_bp = Blueprint('logs', __name__, url_prefix='/logs')
service = LogsAnalyzerService()
email_service = EmailService()

@logs_bp.route('/')
@login_required
@plan_requis('logs')
def index():
    analyses = LogAnalysis.query.filter_by(company_id=current_user.id).order_by(LogAnalysis.created_at.desc()).limit(10).all()
    return render_template('logs/upload.html', sources=service.get_sources(),
                           analyses=analyses, email_configure=email_service.est_configure())

@logs_bp.route('/analyser', methods=['POST'])
@login_required
def analyser():
    contenu = request.form.get('contenu_logs', '').strip()
    type_source = request.form.get('type_source', 'general')
    if not contenu or len(contenu) < 10:
        flash('Veuillez coller le contenu de vos logs.', 'error')
        return redirect(url_for('logs.index'))

    rapport = service.analyser(contenu, type_source)
    analyse = LogAnalysis(company_id=current_user.id, source_type=type_source,
                          niveau_alerte=rapport.get('niveau_alerte', 'Inconnu'),
                          rapport_json=json.dumps(rapport, ensure_ascii=False))
    db.session.add(analyse)
    db.session.commit()

    envoyer = request.form.get('envoyer_email') == 'on'
    source_label = service.get_sources().get(type_source, type_source)
    if envoyer and email_service.est_configure():
        try:
            langue = session.get('langue', 'fr')
            pdf_bytes = generer_pdf_logs(rapport, source_label, current_user.name, current_user.email, langue)
            niveau = rapport.get('niveau_alerte', '')
            corps_html = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<h2>ShieldPME — Analyse de logs</h2>
<p>Bonjour <strong>{current_user.name}</strong>,</p>
<p>L'analyse de vos logs ({source_label}) est terminee.</p>
<div style="font-size:18px;font-weight:bold;text-align:center;padding:14px;background:#f5f5f5;border:1px solid #ccc;border-radius:4px">Niveau d'alerte : {niveau}</div>
<p>{rapport.get('resume','')}</p>
<p style="color:#999;font-size:12px">Le rapport PDF est en piece jointe.<br>— Equipe ShieldPME</p>
</body></html>"""
            r = email_service.envoyer_avec_pdf(current_user.email,
                f"[ShieldPME] Analyse de logs — Alerte : {niveau}", corps_html, pdf_bytes,
                f"ShieldPME_Logs_{type_source}.pdf")
            flash(f"Rapport envoye a {current_user.email}" if r['succes'] else r['message'],
                  'success' if r['succes'] else 'warning')
        except Exception as e:
            flash(f"Erreur email : {e}", 'warning')

    return render_template('logs/analyse.html', analyse=analyse, rapport=rapport,
                           source_label=source_label, email_configure=email_service.est_configure())

@logs_bp.route('/envoyer-email/<int:analyse_id>', methods=['POST'])
@login_required
def envoyer_email(analyse_id):
    analyse = LogAnalysis.query.filter_by(id=analyse_id, company_id=current_user.id).first_or_404()
    rapport = json.loads(analyse.rapport_json)
    source_label = service.get_sources().get(analyse.source_type, analyse.source_type)
    try:
        langue = session.get('langue', 'fr')
        pdf_bytes = generer_pdf_logs(rapport, source_label, current_user.name, current_user.email, langue)
        corps_html = f"<html><body><h2>ShieldPME — Logs {analyse.niveau_alerte}</h2><p>{rapport.get('resume','')}</p></body></html>"
        r = email_service.envoyer_avec_pdf(current_user.email,
            f"[ShieldPME] Logs — {analyse.niveau_alerte}", corps_html, pdf_bytes, "ShieldPME_Logs.pdf")
        flash(f"Envoye a {current_user.email}" if r['succes'] else r['message'],
              'success' if r['succes'] else 'warning')
    except Exception as e:
        flash(f"Erreur : {e}", 'error')
    return redirect(url_for('logs.index'))
