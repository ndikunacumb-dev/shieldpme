"""routes/export.py — Export CSV et rapport PDF global."""
from flask import Blueprint, session, Response, redirect, url_for, flash, request
from flask_login import login_required, current_user
from database.models import (db, Company, AuditReport, LeakAlert,
                              PhishingCampaign, ComplianceCheck)
from modules.csv_export import (audits_csv, fuites_csv, phishing_csv,
                                 conformite_csv, rapport_global_csv)
from modules.pdf_generator import generer_pdf_rapport_global
from modules.risk_score import calculer_score_risque
from modules.email_sender import EmailService
from database.timezone import montreal_now
import datetime

export_bp  = Blueprint('export', __name__, url_prefix='/export')
emailsvc   = EmailService()


def _csv_response(contenu: str, nom: str):
    return Response(
        '\ufeff' + contenu,          # BOM UTF-8 pour Excel
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{nom}"'}
    )


@export_bp.route('/csv/audits')
@login_required
def csv_audits():
    return _csv_response(audits_csv(current_user.id),
                         f'ShieldPME_Audits_{datetime.date.today()}.csv')


@export_bp.route('/csv/fuites')
@login_required
def csv_fuites():
    return _csv_response(fuites_csv(current_user.id),
                         f'ShieldPME_Fuites_{datetime.date.today()}.csv')


@export_bp.route('/csv/phishing')
@login_required
def csv_phishing():
    return _csv_response(phishing_csv(current_user.id),
                         f'ShieldPME_Phishing_{datetime.date.today()}.csv')


@export_bp.route('/csv/conformite')
@login_required
def csv_conformite():
    return _csv_response(conformite_csv(current_user.id),
                         f'ShieldPME_Conformite_{datetime.date.today()}.csv')


@export_bp.route('/csv/global')
@login_required
def csv_global():
    return _csv_response(rapport_global_csv(current_user.id),
                         f'ShieldPME_Global_{current_user.name}_{datetime.date.today()}.csv')


@export_bp.route('/pdf/global')
@login_required
def pdf_global():
    company    = Company.query.get_or_404(current_user.id)
    risk_data  = calculer_score_risque(current_user.id)
    audits     = AuditReport.query.filter_by(company_id=current_user.id)\
                             .order_by(AuditReport.created_at.desc()).all()
    fuites     = LeakAlert.query.filter_by(company_id=current_user.id)\
                          .order_by(LeakAlert.detected_at.desc()).all()
    campagnes  = PhishingCampaign.query.filter_by(company_id=current_user.id).all()
    conformite = ComplianceCheck.query.filter_by(company_id=current_user.id)\
                                 .order_by(ComplianceCheck.created_at.desc()).all()
    politiques = []

    langue = session.get('langue', 'fr')
    pdf_bytes = generer_pdf_rapport_global(
        company, risk_data, audits, fuites, campagnes, conformite, politiques, langue
    )
    nom = f'ShieldPME_Rapport_{company.name.replace(" ","_")}_{datetime.date.today()}.pdf'
    return Response(pdf_bytes, mimetype='application/pdf',
                    headers={'Content-Disposition': f'attachment; filename="{nom}"'})


@export_bp.route('/pdf/global/email', methods=['POST'])
@login_required
def pdf_global_email():
    """Envoie le rapport global par email."""
    if not emailsvc.est_configure():
        flash('Email non configuré. Ajoutez GMAIL_ADDRESS dans .env', 'warning')
        return redirect(url_for('dashboard.index'))

    company   = Company.query.get_or_404(current_user.id)
    risk_data = calculer_score_risque(current_user.id)
    audits    = AuditReport.query.filter_by(company_id=current_user.id).all()
    fuites    = LeakAlert.query.filter_by(company_id=current_user.id).all()
    campagnes = PhishingCampaign.query.filter_by(company_id=current_user.id).all()
    conformite= ComplianceCheck.query.filter_by(company_id=current_user.id).all()

    pdf_bytes = generer_pdf_rapport_global(
        company, risk_data, audits, fuites, campagnes, conformite, []
    )
    score = risk_data.get('score', 0)
    corps = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<div style="background:#0f172a;padding:24px;border-radius:8px 8px 0 0;text-align:center">
  <h1 style="color:#fff;margin:0">🛡 ShieldPME</h1>
  <p style="color:#93c5fd;margin:6px 0 0">Rapport de sécurité global</p>
</div>
<div style="background:#f8fafc;padding:24px;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px">
  <p>Bonjour <strong>{company.name}</strong>,</p>
  <p>Voici votre rapport de sécurité global ShieldPME.</p>
  <div style="text-align:center;padding:16px;background:#f1f5f9;border:1px solid #e2e8f0;border-radius:6px;margin:16px 0">
    <div style="font-size:32px;font-weight:bold">{score}/100</div>
    <div style="color:#64748b">Score de risque global — {risk_data.get('niveau','')}</div>
  </div>
  <p>Le rapport complet (audits, fuites, conformité) est en pièce jointe.</p>
  <p style="color:#94a3b8;font-size:12px">— Équipe ShieldPME</p>
</div>
</body></html>"""

    r = emailsvc.envoyer_avec_pdf(
        current_user.email,
        f'[ShieldPME] Rapport global — Risque {score}/100',
        corps, pdf_bytes,
        f'ShieldPME_Rapport_{company.name.replace(" ","_")}.pdf'
    )
    flash(f'Rapport envoyé à {current_user.email}' if r['succes'] else r['message'],
          'success' if r['succes'] else 'warning')
    return redirect(url_for('dashboard.index'))


# ── Admin : export CSV de toutes les entreprises ──────────────────────────
@export_bp.route('/admin/csv/entreprises')
@login_required
def admin_csv_entreprises():
    if not current_user.is_admin:
        from flask import abort; abort(403)
    from modules.csv_export import rapport_global_csv
    import csv, io
    companies = Company.query.order_by(Company.created_at.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['Nom', 'Email', 'Secteur', 'Employés', 'Province',
                'Plan', 'Statut', 'Email vérifié', 'Inscription',
                'Nb audits', 'Dernier score', 'Nb fuites'])
    for c in companies:
        last = AuditReport.query.filter_by(company_id=c.id)\
                          .order_by(AuditReport.created_at.desc()).first()
        nb_f = LeakAlert.query.filter_by(company_id=c.id).count()
        nb_a = AuditReport.query.filter_by(company_id=c.id).count()
        from database.timezone import to_montreal
        w.writerow([
            c.name, c.email, c.sector or '', c.employees or '',
            c.province or '', c.plan,
            'Actif' if c.is_active_acc else 'Suspendu',
            'Oui' if c.email_verified else 'Non',
            to_montreal(c.created_at).strftime('%d/%m/%Y') if c.created_at else '',
            nb_a, last.score if last else '', nb_f,
        ])
    return _csv_response(buf.getvalue(),
                         f'ShieldPME_Entreprises_{datetime.date.today()}.csv')
