from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.models import db, Admin, Company
import bcrypt

profile_bp = Blueprint('profile', __name__, url_prefix='/profile')


@profile_bp.route('/')
@login_required
def index():
    return render_template('profile/index.html')


@profile_bp.route('/modifier-infos', methods=['POST'])
@login_required
def modifier_infos():
    # Les admins ne peuvent modifier que leur nom
    if current_user.is_admin:
        current_user.name = request.form.get('name', '').strip() or current_user.name
        db.session.commit()
        flash('Nom mis à jour.', 'success')
        return redirect(url_for('profile.index'))

    # Entreprise
    name     = request.form.get('name', '').strip()
    sector   = request.form.get('sector', '')
    employees= request.form.get('employees', '')
    domain   = request.form.get('domain', '').strip()
    province = request.form.get('province', '')

    if not name:
        flash('Le nom est requis.', 'error')
        return redirect(url_for('profile.index'))

    current_user.name     = name
    current_user.sector   = sector
    current_user.domain   = domain
    current_user.province = province
    if employees.isdigit():
        current_user.employees = int(employees)
    db.session.commit()
    flash('Informations mises à jour.', 'success')
    return redirect(url_for('profile.index'))


@profile_bp.route('/changer-email', methods=['POST'])
@login_required
def changer_email():
    nouvel_email = request.form.get('email', '').strip().lower()
    password     = request.form.get('password_confirm', '')

    if not nouvel_email:
        flash('Email invalide.', 'error')
        return redirect(url_for('profile.index'))

    if not bcrypt.checkpw(password.encode('utf-8'),
                          current_user.password_hash.encode('utf-8')):
        flash('Mot de passe incorrect.', 'error')
        return redirect(url_for('profile.index'))

    # Vérifier dans les deux tables
    pris = Admin.query.filter_by(email=nouvel_email).first() or \
           Company.query.filter_by(email=nouvel_email).first()
    if pris and pris.get_id() != current_user.get_id():
        flash('Cet email est déjà utilisé.', 'error')
        return redirect(url_for('profile.index'))

    current_user.email = nouvel_email
    db.session.commit()
    flash('Email mis à jour.', 'success')
    return redirect(url_for('profile.index'))


@profile_bp.route('/changer-mot-de-passe', methods=['POST'])
@login_required
def changer_mot_de_passe():
    ancien       = request.form.get('ancien_mdp', '')
    nouveau      = request.form.get('nouveau_mdp', '')
    confirmation = request.form.get('confirmation_mdp', '')

    if not bcrypt.checkpw(ancien.encode('utf-8'),
                          current_user.password_hash.encode('utf-8')):
        flash('Ancien mot de passe incorrect.', 'error')
        return redirect(url_for('profile.index'))

    if len(nouveau) < 8:
        flash('Le nouveau mot de passe doit contenir au moins 8 caractères.', 'error')
        return redirect(url_for('profile.index'))

    if nouveau != confirmation:
        flash('Les deux mots de passe ne correspondent pas.', 'error')
        return redirect(url_for('profile.index'))

    current_user.password_hash = bcrypt.hashpw(
        nouveau.encode('utf-8'), bcrypt.gensalt(12)
    ).decode('utf-8')
    db.session.commit()
    flash('Mot de passe changé avec succès.', 'success')
    return redirect(url_for('profile.index'))


@profile_bp.route('/supprimer-compte', methods=['POST'])
@login_required
def supprimer_compte():
    if current_user.is_admin:
        flash('Un administrateur ne peut pas supprimer son propre compte depuis ici.', 'error')
        return redirect(url_for('profile.index'))

    password = request.form.get('password_delete', '')
    if not bcrypt.checkpw(password.encode('utf-8'),
                          current_user.password_hash.encode('utf-8')):
        flash('Mot de passe incorrect. Compte non supprimé.', 'error')
        return redirect(url_for('profile.index'))

    from flask_login import logout_user
    user = current_user._get_current_object()
    logout_user()
    db.session.delete(user)
    db.session.commit()
    flash('Votre compte a été supprimé définitivement.', 'info')
    return redirect(url_for('auth.login'))
