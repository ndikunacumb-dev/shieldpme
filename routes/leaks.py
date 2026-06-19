from flask import Blueprint, render_template, request, redirect, url_for, flash, session
import re

def _strip(text):
    """Nettoie le HTML dune chaine pour stockage propre en BDD."""
    if not text: return ""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = text.replace('&amp;','&').replace('&lt;','<').replace('&gt;','>')
    text = text.replace('&quot;','"'  ).replace('&nbsp;',' ')
    return re.sub(r' +', ' ', text).strip()

from flask_login import login_required, current_user
from database.models import db, LeakAlert, LeakSession
from modules.leaks import LeaksService
from modules.pdf_generator import generer_pdf_fuites_session, generer_pdf_fuites_historique
from modules.email_sender import EmailService
from modules.plan_guard import plan_requis
from database.timezone import montreal_now
import json

leaks_bp = Blueprint('leaks', __name__, url_prefix='/leaks')
service  = LeaksService()
emailsvc = EmailService()


@leaks_bp.route('/')
@login_required
@plan_requis('leaks')
def index():
    # Dernière session de vérification
    derniere_session = LeakSession.query.filter_by(
        company_id=current_user.id
    ).order_by(LeakSession.created_at.desc()).first()

    # Alertes de la dernière session
    alertes_session = []
    if derniere_session:
        alertes_session = LeakAlert.query.filter_by(
            session_id=derniere_session.id
        ).order_by(LeakAlert.detected_at.desc()).all()

    # Toutes les sessions (historique)
    sessions = LeakSession.query.filter_by(
        company_id=current_user.id
    ).order_by(LeakSession.created_at.desc()).all()

    # Marquer comme lus
    LeakAlert.query.filter_by(
        company_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()

    return render_template('leaks/monitor.html',
                           derniere_session=derniere_session,
                           alertes_session=alertes_session,
                           sessions=sessions,
                           hibp_configure=service.hibp_configure(),
                           email_configure=emailsvc.est_configure())


@leaks_bp.route('/verifier', methods=['POST'])
@login_required
@plan_requis('leaks')
def verifier():
    emails_raw = request.form.get('emails', '')
    emails = [e.strip().lower() for e in emails_raw.replace(',', '\n').splitlines()
              if e.strip()]

    if not emails:
        flash('Veuillez entrer au moins un email.', 'error')
        return redirect(url_for('leaks.index'))
    if len(emails) > 20:
        flash('Maximum 20 emails par vérification.', 'error')
        return redirect(url_for('leaks.index'))
    if not service.hibp_configure():
        flash('Clé HIBP manquante dans .env — module non disponible.', 'warning')
        return redirect(url_for('leaks.index'))

    # Créer une nouvelle session de vérification
    nouvelle_session = LeakSession(
        company_id=current_user.id,
        emails_verifies=json.dumps(emails),
        nb_emails=len(emails)
    )
    db.session.add(nouvelle_session)
    db.session.flush()  # obtenir l'ID sans commit

    resultats  = service.verifier_plusieurs(emails)
    propres    = []
    compromis  = []
    nb_fuites  = 0

    for email, res in resultats.items():
        statut = res.get('statut', '')

        if statut == 'invalid_key':
            db.session.rollback()
            flash('Clé HIBP invalide (erreur 401). Vérifiez votre .env', 'error')
            return redirect(url_for('leaks.index'))

        if statut in ('error', 'connection_error', 'timeout'):
            flash(f'Erreur pour {email} : {res.get("erreur","")}', 'warning')
            continue

        fuites = res.get('fuites', [])
        if not fuites:
            propres.append(email)
            continue

        compromis.append(email)
        for fuite in fuites:
            # Vérifier si cette fuite existe déjà dans l'historique global
            existe_global = LeakAlert.query.filter_by(
                company_id=current_user.id,
                email_leaked=email,
                source=fuite['source']
            ).first()

            if not existe_global:
                # Nouvelle fuite — créer dans l'historique global ET lier à la session
                alerte = LeakAlert(
                    company_id=current_user.id,
                    session_id=nouvelle_session.id,
                    email_leaked=email,
                    source=fuite['source'],
                    breach_date=fuite.get('date', ''),
                    description=fuite.get('description', ''),
                    donnees_exposees=fuite.get('donnees', ''),
                    gravite=fuite.get('gravite', 'Élevée'),
                    is_read=False
                )
                db.session.add(alerte)
                nb_fuites += 1
            else:
                # Fuite déjà connue — juste lier à la session courante pour l'affichage
                if not existe_global.session_id:
                    existe_global.session_id = nouvelle_session.id

    nouvelle_session.nb_fuites  = nb_fuites
    nouvelle_session.nb_propres = len(propres)
    db.session.commit()

    # Messages de résultats clairs
    if propres:
        flash(f'✅ {len(propres)} email(s) propre(s) — aucune fuite : '
              f'{", ".join(propres[:3])}{"..." if len(propres)>3 else ""}', 'success')
    if nb_fuites > 0:
        flash(f'🚨 {nb_fuites} nouvelle(s) fuite(s) détectée(s) pour '
              f'{len(compromis)} email(s).', 'warning')
    elif compromis:
        flash(f'ℹ️ {len(compromis)} email(s) ont des fuites déjà dans votre historique.', 'info')

    return redirect(url_for('leaks.index'))


@leaks_bp.route('/verifier-mdp', methods=['POST'])
@login_required
def verifier_mdp():
    mdp = request.form.get('mot_de_passe', '').strip()
    if not mdp:
        flash('Veuillez entrer un mot de passe.', 'error')
        return redirect(url_for('leaks.index'))
    res = service.verifier_mot_de_passe(mdp)
    if res['expose']:
        flash(f"🚨 Mot de passe exposé {res['nb_fuites']:,} fois ({res['niveau']}). "
              f"Changez-le immédiatement sur tous vos comptes.", 'error')
    else:
        flash("✅ Ce mot de passe n'a jamais été détecté dans des fuites connues.", 'success')
    return redirect(url_for('leaks.index'))


@leaks_bp.route('/pdf-session/<int:session_id>', methods=['POST'])
@login_required
def pdf_session(session_id):
    """Envoie le PDF uniquement de cette session de vérification."""
    sess = LeakSession.query.filter_by(
        id=session_id, company_id=current_user.id
    ).first_or_404()

    alertes = LeakAlert.query.filter_by(session_id=session_id).all()
    emails  = json.loads(sess.emails_verifies or '[]')
    langue  = session.get('langue', 'fr')

    try:
        pdf = generer_pdf_fuites_session(sess, alertes, emails,
                                          current_user.name, current_user.email, langue)
        corps = _corps_email_session(sess, alertes)
        r = emailsvc.envoyer_avec_pdf(
            current_user.email,
            f'[ShieldPME] Vérification du {sess.created_at.strftime("%d/%m/%Y")} — '
            f'{sess.nb_fuites} fuite(s)',
            corps, pdf,
            f"ShieldPME_Fuites_{sess.created_at.strftime('%Y%m%d_%H%M')}.pdf"
        )
        flash(f'PDF envoyé à {current_user.email}' if r['succes'] else r['message'],
              'success' if r['succes'] else 'warning')
    except Exception as e:
        flash(f'Erreur : {e}', 'error')
    return redirect(url_for('leaks.index'))


@leaks_bp.route('/pdf-historique', methods=['POST'])
@login_required
def pdf_historique():
    """Envoie le PDF de tout l'historique des fuites."""
    toutes = LeakAlert.query.filter_by(
        company_id=current_user.id
    ).order_by(LeakAlert.detected_at.desc()).all()
    sessions = LeakSession.query.filter_by(
        company_id=current_user.id
    ).order_by(LeakSession.created_at.desc()).all()
    langue = session.get('langue', 'fr')

    try:
        pdf = generer_pdf_fuites_historique(sessions, toutes,
                                             current_user.name, current_user.email, langue)
        corps = f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<h2>ShieldPME — Historique complet des fuites</h2>
<p>Bonjour <strong>{current_user.name}</strong>,</p>
<p>Voici l'historique complet de vos vérifications de fuites de données.</p>
<p><strong>{len(toutes)} fuite(s)</strong> enregistrée(s) sur {len(sessions)} vérification(s).</p>
<p style="color:#94a3b8;font-size:12px">Rapport PDF en pièce jointe. — ShieldPME</p>
</body></html>"""
        r = emailsvc.envoyer_avec_pdf(
            current_user.email,
            f'[ShieldPME] Historique complet — {len(toutes)} fuite(s)',
            corps, pdf,
            f"ShieldPME_Historique_Fuites_{current_user.name.replace(' ','_')}.pdf"
        )
        flash(f'Historique envoyé à {current_user.email}' if r['succes'] else r['message'],
              'success' if r['succes'] else 'warning')
    except Exception as e:
        flash(f'Erreur : {e}', 'error')
    return redirect(url_for('leaks.index'))


@leaks_bp.route('/session/<int:session_id>')
@login_required
def voir_session(session_id):
    """Consulter les détails d'une session de vérification passée."""
    sess = LeakSession.query.filter_by(
        id=session_id, company_id=current_user.id
    ).first_or_404()
    alertes = LeakAlert.query.filter_by(session_id=session_id).all()
    emails  = json.loads(sess.emails_verifies or '[]')
    return render_template('leaks/session.html',
                           sess=sess, alertes=alertes, emails=emails,
                           email_configure=emailsvc.est_configure())


@leaks_bp.route('/supprimer-session/<int:session_id>', methods=['POST'])
@login_required
def supprimer_session(session_id):
    sess = LeakSession.query.filter_by(
        id=session_id, company_id=current_user.id
    ).first_or_404()
    # Délier les alertes avant de supprimer la session
    LeakAlert.query.filter_by(session_id=session_id).update({'session_id': None})
    db.session.delete(sess)
    db.session.commit()
    flash('Session supprimée.', 'success')
    return redirect(url_for('leaks.index'))


def _corps_email_session(sess, alertes) -> str:
    nb = len(alertes)
    return f"""<html><body style="font-family:Arial,sans-serif;padding:24px;max-width:560px;margin:0 auto">
<div style="background:#0f172a;padding:24px;border-radius:8px 8px 0 0;text-align:center">
  <h1 style="color:#fff;margin:0">🛡 ShieldPME</h1>
  <p style="color:#93c5fd;margin:6px 0 0">Rapport de vérification de fuites</p>
</div>
<div style="background:#f8fafc;padding:24px;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 8px 8px">
  <p>Bonjour,</p>
  <p>Vérification du <strong>{sess.created_at.strftime('%d/%m/%Y à %H:%M')}</strong></p>
  <div style="display:flex;gap:16px;margin:16px 0">
    <div style="flex:1;text-align:center;padding:12px;background:#f1f5f9;border-radius:6px">
      <div style="font-size:24px;font-weight:bold">{sess.nb_emails}</div>
      <div style="color:#64748b;font-size:12px">emails vérifiés</div>
    </div>
    <div style="flex:1;text-align:center;padding:12px;background:{'#fff5f5' if nb>0 else '#f0fdf4'};border-radius:6px">
      <div style="font-size:24px;font-weight:bold;color:{'#ef4444' if nb>0 else '#22c55e'}">{nb}</div>
      <div style="color:#64748b;font-size:12px">fuite(s) détectée(s)</div>
    </div>
  </div>
  <p style="color:#94a3b8;font-size:12px">Rapport PDF détaillé en pièce jointe.<br>— Équipe ShieldPME</p>
</div></body></html>"""
