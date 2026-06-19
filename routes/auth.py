import secrets
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from database.models import db, Admin, Company, LoginAttempt
from database.timezone import montreal_now
from modules.email_sender import EmailService
import bcrypt

auth_bp  = Blueprint('auth', __name__, url_prefix='/auth')
emailsvc = EmailService()

MAX_TENTATIVES  = 5    # tentatives max avant blocage
BLOCAGE_MINUTES = 15   # durée du blocage


def _destination(user):
    return url_for('admin.index') if user.is_admin else url_for('dashboard.index')


def _ip():
    return request.headers.get('X-Forwarded-For', request.remote_addr or '0.0.0.0').split(',')[0].strip()


def _est_bloque(ip: str) -> tuple[bool, int]:
    """Vérifie si l'IP est bloquée. Retourne (bloqué, minutes_restantes)."""
    depuis = montreal_now() - timedelta(minutes=BLOCAGE_MINUTES)
    nb = LoginAttempt.query.filter(
        LoginAttempt.ip_address == ip,
        LoginAttempt.success == False,
        LoginAttempt.attempted_at >= depuis
    ).count()
    if nb >= MAX_TENTATIVES:
        derniere = LoginAttempt.query.filter(
            LoginAttempt.ip_address == ip,
            LoginAttempt.success == False
        ).order_by(LoginAttempt.attempted_at.desc()).first()
        if derniere:
            expiry = derniere.attempted_at + timedelta(minutes=BLOCAGE_MINUTES)
            reste = max(0, int((expiry - montreal_now()).total_seconds() / 60))
            return True, reste
    return False, 0


def _enregistrer_tentative(ip: str, email: str, success: bool):
    t = LoginAttempt(ip_address=ip, email=email, success=success)
    db.session.add(t)
    db.session.commit()


def _envoyer_email_verification(company):
    """Envoie l'email de vérification si Gmail est configuré."""
    if not emailsvc.est_configure():
        # Sans Gmail, on active directement
        company.email_verified = True
        db.session.commit()
        return

    token = secrets.token_urlsafe(32)
    company.verify_token = token
    db.session.commit()

    lien = url_for('auth.verifier_email', token=token, _external=True)
    corps = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<div style="background:#0f172a;padding:24px;border-radius:8px 8px 0 0;text-align:center">
  <h1 style="color:#fff;margin:0;font-size:20px">🛡 ShieldPME</h1>
  <p style="color:#93c5fd;margin:6px 0 0">Vérification de votre adresse email</p>
</div>
<div style="background:#f8fafc;padding:24px;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px">
  <p>Bonjour <strong>{company.name}</strong>,</p>
  <p>Cliquez sur le bouton ci-dessous pour activer votre compte ShieldPME :</p>
  <div style="text-align:center;margin:24px 0">
    <a href="{lien}" style="background:#3b82f6;color:#fff;padding:12px 28px;
       border-radius:6px;text-decoration:none;font-weight:600;font-size:15px">
      Vérifier mon email
    </a>
  </div>
  <p style="color:#94a3b8;font-size:12px">
    Ce lien est valide 24 heures.<br>
    Si vous n'avez pas créé de compte, ignorez cet email.
  </p>
</div>
</body></html>"""

    emailsvc.envoyer_avec_pdf(
        destinataire=company.email,
        sujet="[ShieldPME] Vérifiez votre adresse email",
        corps_html=corps,
        pdf_bytes=None,
        nom_fichier=None
    )


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(_destination(current_user))

    ip = _ip()
    bloque, reste = _est_bloque(ip)

    if request.method == 'POST':
        if bloque:
            flash(f'Trop de tentatives. Réessayez dans {reste} minute(s).', 'error')
            return render_template('auth/login.html', bloque=True, reste=reste)

        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user     = Admin.query.filter_by(email=email).first() or \
                   Company.query.filter_by(email=email).first()

        if user and bcrypt.checkpw(password.encode(), user.password_hash.encode()):
            if isinstance(user, Company) and not user.is_active:
                flash('Ce compte est suspendu.', 'error')
                return render_template('auth/login.html')

            # Vérification email
            if isinstance(user, Company) and not user.email_verified:
                flash('Veuillez vérifier votre email avant de vous connecter. '
                      'Vérifiez votre boîte mail.', 'warning')
                return render_template('auth/login.html')

            _enregistrer_tentative(ip, email, True)
            login_user(user, remember=True)
            return redirect(request.args.get('next') or _destination(user))
        else:
            _enregistrer_tentative(ip, email, False)
            bloque2, reste2 = _est_bloque(ip)
            if bloque2:
                flash(f'Compte bloqué pendant {BLOCAGE_MINUTES} minutes après trop de tentatives.', 'error')
            else:
                tentatives = LoginAttempt.query.filter(
                    LoginAttempt.ip_address == ip,
                    LoginAttempt.success == False,
                    LoginAttempt.attempted_at >= montreal_now() - timedelta(minutes=BLOCAGE_MINUTES)
                ).count()
                restantes = MAX_TENTATIVES - tentatives
                flash(f'Email ou mot de passe incorrect. {restantes} tentative(s) restante(s).', 'error')

    return render_template('auth/login.html', bloque=bloque, reste=reste)


@auth_bp.route('/verifier/<token>')
def verifier_email(token):
    company = Company.query.filter_by(verify_token=token).first()
    if not company:
        flash('Lien de vérification invalide ou expiré.', 'error')
        return redirect(url_for('auth.login'))

    company.email_verified = True
    company.verify_token   = None
    db.session.commit()
    flash('Email vérifié avec succès ! Vous pouvez maintenant vous connecter.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/renvoyer-verification', methods=['POST'])
def renvoyer_verification():
    email = request.form.get('email', '').strip().lower()
    company = Company.query.filter_by(email=email, email_verified=False).first()
    if company:
        _envoyer_email_verification(company)
        flash('Email de vérification renvoyé.', 'success')
    else:
        flash('Compte introuvable ou déjà vérifié.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(_destination(current_user))

    if request.method == 'POST':
        name      = request.form.get('name', '').strip()
        email     = request.form.get('email', '').strip().lower()
        password  = request.form.get('password', '')
        sector    = request.form.get('sector', '')
        employees = request.form.get('employees', 5)
        domain    = request.form.get('domain', '').strip()
        province  = request.form.get('province', 'Québec')

        if Admin.query.filter_by(email=email).first() or \
           Company.query.filter_by(email=email).first():
            flash('Cet email est déjà utilisé.', 'error')
            return render_template('auth/register.html')

        if len(password) < 8:
            flash('Le mot de passe doit contenir au moins 8 caractères.', 'error')
            return render_template('auth/register.html')

        hashed  = bcrypt.hashpw(password.encode(), bcrypt.gensalt(12)).decode()
        company = Company(
            name=name, email=email, password_hash=hashed,
            sector=sector,
            employees=int(employees) if str(employees).isdigit() else 5,
            domain=domain, province=province, plan='free',
            email_verified=not emailsvc.est_configure()  # auto-vérifié si pas de Gmail
        )
        db.session.add(company)
        db.session.commit()

        _envoyer_email_verification(company)

        if emailsvc.est_configure():
            flash(f'Compte créé ! Vérifiez votre email ({email}) pour activer votre compte.', 'success')
            return redirect(url_for('auth.login'))
        else:
            login_user(company)
            flash(f'Bienvenue sur ShieldPME, {name} !', 'success')
            return redirect(url_for('dashboard.index'))

    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))
