from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, jsonify
from flask_login import login_required, current_user
from database.models import (db, Admin, Company, AuditReport, LeakAlert,
                              PhishingCampaign, PolicyDocument, ComplianceCheck, LogAnalysis)
from functools import wraps
from database.timezone import montreal_now, to_montreal
import bcrypt, json
from datetime import timedelta

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated

@admin_bp.route('/')
@login_required
@admin_required
def index():
    total_companies  = Company.query.count()
    total_admins     = Admin.query.count()
    total_audits     = AuditReport.query.count()
    total_fuites     = LeakAlert.query.count()
    total_campagnes  = PhishingCampaign.query.count()
    total_politiques = PolicyDocument.query.count()
    total_conformite = ComplianceCheck.query.count()
    total_logs       = LogAnalysis.query.count()
    fuites_non_lues  = LeakAlert.query.filter_by(is_read=False).count()

    scores = db.session.query(AuditReport.score).all()
    score_moyen = round(sum(s[0] for s in scores if s[0]) / len(scores), 1) if scores else 0

    recent_companies = Company.query.order_by(Company.created_at.desc()).limit(8).all()

    # Données pour graphiques
    # Inscriptions des 8 dernières semaines
    inscriptions = []
    for i in range(7, -1, -1):
        debut = montreal_now() - timedelta(days=(i+1)*7)
        fin   = montreal_now() - timedelta(days=i*7)
        nb = Company.query.filter(Company.created_at >= debut,
                                  Company.created_at < fin).count()
        inscriptions.append({'semaine': f"S-{i}", 'nb': nb})

    # Distribution des scores
    tranches = {'0-29': 0, '30-49': 0, '50-69': 0, '70-89': 0, '90-100': 0}
    for s, in db.session.query(AuditReport.score).all():
        if s is None: continue
        if s < 30:   tranches['0-29'] += 1
        elif s < 50: tranches['30-49'] += 1
        elif s < 70: tranches['50-69'] += 1
        elif s < 90: tranches['70-89'] += 1
        else:        tranches['90-100'] += 1

    # Secteurs
    secteurs_raw = db.session.query(Company.sector, db.func.count(Company.id))\
                             .group_by(Company.sector).all()
    secteurs = {s or 'Non précisé': n for s, n in secteurs_raw}

    return render_template('admin/dashboard.html',
        total_companies=total_companies, total_admins=total_admins,
        total_audits=total_audits, total_fuites=total_fuites,
        total_campagnes=total_campagnes, total_politiques=total_politiques,
        total_conformite=total_conformite, total_logs=total_logs,
        score_moyen=score_moyen, recent_companies=recent_companies,
        fuites_non_lues=fuites_non_lues,
        inscriptions=inscriptions, tranches=tranches, secteurs=secteurs,
    )

@admin_bp.route('/entreprises')
@login_required
@admin_required
def entreprises():
    search = request.args.get('q', '').strip()
    query  = Company.query
    if search:
        query = query.filter(
            Company.name.ilike(f'%{search}%') |
            Company.email.ilike(f'%{search}%') |
            Company.sector.ilike(f'%{search}%')
        )
    companies = query.order_by(Company.created_at.desc()).all()
    data = []
    for c in companies:
        last = AuditReport.query.filter_by(company_id=c.id)\
                          .order_by(AuditReport.created_at.desc()).first()
        data.append({
            'company':       c,
            'nb_audits':     AuditReport.query.filter_by(company_id=c.id).count(),
            'nb_fuites':     LeakAlert.query.filter_by(company_id=c.id).count(),
            'nb_campagnes':  PhishingCampaign.query.filter_by(company_id=c.id).count(),
            'nb_politiques': PolicyDocument.query.filter_by(company_id=c.id).count(),
            'last_score':    last.score if last else None,
            'last_niveau':   last.niveau if last else None,
        })
    return render_template('admin/entreprises.html', data=data, search=search)

@admin_bp.route('/entreprises/<int:company_id>')
@login_required
@admin_required
def fiche_entreprise(company_id):
    company    = Company.query.get_or_404(company_id)
    audits     = AuditReport.query.filter_by(company_id=company_id).order_by(AuditReport.created_at.desc()).all()
    fuites     = LeakAlert.query.filter_by(company_id=company_id).order_by(LeakAlert.detected_at.desc()).all()
    campagnes  = PhishingCampaign.query.filter_by(company_id=company_id).order_by(PhishingCampaign.created_at.desc()).all()
    politiques = PolicyDocument.query.filter_by(company_id=company_id).order_by(PolicyDocument.created_at.desc()).all()
    conformite = ComplianceCheck.query.filter_by(company_id=company_id).order_by(ComplianceCheck.created_at.desc()).all()
    logs       = LogAnalysis.query.filter_by(company_id=company_id).order_by(LogAnalysis.created_at.desc()).all()

    from modules.risk_score import calculer_score_risque
    risk = calculer_score_risque(company_id)

    last_audit_data = None
    if audits:
        try: last_audit_data = json.loads(audits[0].rapport_json)
        except: pass

    return render_template('admin/fiche.html',
        company=company, audits=audits, last_audit_data=last_audit_data,
        fuites=fuites, campagnes=campagnes, politiques=politiques,
        conformite=conformite, logs=logs, risk=risk,
    )

@admin_bp.route('/entreprises/<int:company_id>/suspendre', methods=['POST'])
@login_required
@admin_required
def suspendre(company_id):
    company = Company.query.get_or_404(company_id)
    company.is_active_acc = not company.is_active_acc
    db.session.commit()
    flash(f'Compte {"réactivé" if company.is_active_acc else "suspendu"}.', 'success')
    return redirect(url_for('admin.fiche_entreprise', company_id=company_id))

@admin_bp.route('/entreprises/<int:company_id>/supprimer', methods=['POST'])
@login_required
@admin_required
def supprimer_entreprise(company_id):
    company = Company.query.get_or_404(company_id)
    nom = company.name
    db.session.delete(company)
    db.session.commit()
    flash(f'Entreprise {nom} supprimée.', 'success')
    return redirect(url_for('admin.entreprises'))

@admin_bp.route('/entreprises/<int:company_id>/reset-mdp', methods=['POST'])
@login_required
@admin_required
def reset_mdp(company_id):
    company = Company.query.get_or_404(company_id)
    mdp = request.form.get('nouveau_mdp', '').strip()
    if len(mdp) < 8:
        flash('Mot de passe trop court.', 'error')
        return redirect(url_for('admin.fiche_entreprise', company_id=company_id))
    company.password_hash = bcrypt.hashpw(mdp.encode(), bcrypt.gensalt(12)).decode()
    db.session.commit()
    flash(f'Mot de passe réinitialisé.', 'success')
    return redirect(url_for('admin.fiche_entreprise', company_id=company_id))

@admin_bp.route('/admins')
@login_required
@admin_required
def liste_admins():
    admins = Admin.query.order_by(Admin.created_at.desc()).all()
    return render_template('admin/admins.html', admins=admins)

@admin_bp.route('/creer-admin', methods=['GET', 'POST'])
@login_required
@admin_required
def creer_admin():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        name  = request.form.get('name','').strip()
        mdp   = request.form.get('password','')
        if Admin.query.filter_by(email=email).first() or Company.query.filter_by(email=email).first():
            flash('Email déjà utilisé.', 'error')
            return render_template('admin/creer_admin.html')
        admin = Admin(name=name, email=email,
                      password_hash=bcrypt.hashpw(mdp.encode(), bcrypt.gensalt(12)).decode())
        db.session.add(admin)
        db.session.commit()
        flash(f'Admin {name} créé.', 'success')
        return redirect(url_for('admin.liste_admins'))
    return render_template('admin/creer_admin.html')

@admin_bp.route('/admins/<int:admin_id>/supprimer', methods=['POST'])
@login_required
@admin_required
def supprimer_admin(admin_id):
    if admin_id == current_user.id:
        flash('Impossible de supprimer votre propre compte.', 'error')
        return redirect(url_for('admin.liste_admins'))
    a = Admin.query.get_or_404(admin_id)
    db.session.delete(a)
    db.session.commit()
    flash(f'Admin {a.name} supprimé.', 'success')
    return redirect(url_for('admin.liste_admins'))

@admin_bp.app_errorhandler(403)
def forbidden(e):
    return render_template('admin/403.html'), 403


# ── SURVEILLANCE AUTOMATIQUE (admin seulement) ────────────────────────────
@admin_bp.route('/surveillance')
@login_required
@admin_required
def surveillance():
    return render_template('admin/surveillance.html')


@admin_bp.route('/surveillance/fuites', methods=['POST'])
@login_required
@admin_required
def lancer_fuites():
    from modules.surveillance import surveiller_fuites_pro
    from flask import current_app
    resultats = surveiller_fuites_pro(current_app._get_current_object())
    if resultats:
        flash(f'Surveillance terminée : {len(resultats)} entreprise(s) traitée(s).', 'success')
        for r in resultats:
            flash(r, 'info')
    else:
        flash('Aucune entreprise Pro avec emails à surveiller.', 'info')
    return redirect(url_for('admin.surveillance'))


@admin_bp.route('/surveillance/rapports', methods=['POST'])
@login_required
@admin_required
def lancer_rapports():
    from modules.surveillance import envoyer_rapports_mensuels
    from flask import current_app
    resultats = envoyer_rapports_mensuels(current_app._get_current_object())
    flash(f'Rapports mensuels : {len(resultats)} envoyé(s).', 'success')
    for r in resultats:
        flash(r, 'info')
    return redirect(url_for('admin.surveillance'))


@admin_bp.route('/surveillance/alertes', methods=['POST'])
@login_required
@admin_required
def lancer_alertes():
    from modules.surveillance import alertes_audit_inactif
    from flask import current_app
    resultats = alertes_audit_inactif(current_app._get_current_object())
    flash(f'Alertes inactivité : {len(resultats)} envoyée(s).', 'success')
    for r in resultats:
        flash(r, 'info')
    return redirect(url_for('admin.surveillance'))
