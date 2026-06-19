from modules.plan_guard import plan_requis, verifier_limite_mois, compter_ce_mois
from flask import Blueprint, session, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.models import db, PolicyDocument
from modules.policy_generator import PolicyGeneratorService
from modules.pdf_generator import generer_pdf_politique
from modules.email_sender import EmailService

policy_bp = Blueprint('policy', __name__, url_prefix='/policy')
service = PolicyGeneratorService()
email_service = EmailService()


@policy_bp.route('/')
@login_required
@plan_requis('policy')
def index():
    documents = PolicyDocument.query.filter_by(
        company_id=current_user.id
    ).order_by(PolicyDocument.created_at.desc()).all()
    return render_template('policy/formulaire.html',
                           types=service.get_types(),
                           documents=documents,
                           email_configure=email_service.est_configure())


@policy_bp.route('/generer', methods=['POST'])
@login_required
def generer():
    type_politique = request.form.get('type_politique', 'securite_informatique')
    outils = request.form.get('outils', '')

    infos = {
        'name': current_user.name,
        'sector': current_user.sector or 'Services',
        'employees': current_user.employees or 5,
        'province': current_user.province or 'Quebec',
        'domain': current_user.domain or 'notre site web',
        'outils': outils or 'Gmail, ordinateurs Windows',
    }

    contenu = service.generer_politique(infos, type_politique)
    titre = service.get_types().get(type_politique, type_politique)

    doc = PolicyDocument(
        company_id=current_user.id,
        type=type_politique,
        title=titre,
        content=contenu
    )
    db.session.add(doc)
    db.session.commit()

    # Envoi email automatique si coché
    envoyer = request.form.get('envoyer_email') == 'on'
    if envoyer and email_service.est_configure():
        try:
            langue = session.get('langue', 'fr')
            pdf_bytes = generer_pdf_politique(titre, contenu, current_user.name, current_user.email, langue)
            corps_html = f"""<html><body style="font-family:Arial,sans-serif;background:#f8fafc;padding:24px">
<div style="max-width:560px;margin:0 auto;background:#fff;border-radius:8px;border:1px solid #e2e8f0;overflow:hidden">
  <div style="background:#0f172a;padding:24px;text-align:center">
    <h1 style="color:#fff;margin:0;font-size:20px">ShieldPME</h1>
    <p style="color:#93c5fd;margin:6px 0 0">Document de politique genere</p>
  </div>
  <div style="padding:24px">
    <p>Bonjour <strong>{current_user.name}</strong>,</p>
    <p>Votre document <strong>{titre}</strong> a ete genere avec succes.</p>
    <p>Il est joint a cet email en format PDF, pret a etre imprime et signe.</p>
    <p style="color:#94a3b8;font-size:12px;margin-top:24px">Equipe ShieldPME</p>
  </div>
</div></body></html>"""

            resultat = email_service.envoyer_avec_pdf(
                destinataire=current_user.email,
                sujet=f"[ShieldPME] {titre}",
                corps_html=corps_html,
                pdf_bytes=pdf_bytes,
                nom_fichier=f"ShieldPME_{type_politique}.pdf"
            )
            if resultat['succes']:
                flash(f"Document envoye par email a {current_user.email}", 'success')
            else:
                flash(f"Email non envoye : {resultat['message']}", 'warning')
        except Exception as e:
            flash(f"Erreur email : {str(e)}", 'warning')

    return render_template('policy/resultat.html', doc=doc,
                           email_configure=email_service.est_configure())


@policy_bp.route('/voir/<int:doc_id>')
@login_required
def voir(doc_id):
    doc = PolicyDocument.query.filter_by(
        id=doc_id, company_id=current_user.id
    ).first_or_404()
    return render_template('policy/resultat.html', doc=doc,
                           email_configure=email_service.est_configure())


@policy_bp.route('/envoyer-email/<int:doc_id>', methods=['POST'])
@login_required
def envoyer_email(doc_id):
    doc = PolicyDocument.query.filter_by(
        id=doc_id, company_id=current_user.id
    ).first_or_404()
    if not email_service.est_configure():
        flash('Email non configure. Ajoutez GMAIL_ADDRESS et GMAIL_APP_PASSWORD dans .env', 'warning')
        return redirect(url_for('policy.voir', doc_id=doc_id))
    try:
        pdf_bytes = generer_pdf_politique(doc.title, doc.content,
                                          current_user.name, current_user.email)
        corps_html = f"""<html><body style="font-family:Arial,sans-serif;padding:24px">
<h2>ShieldPME - {doc.title}</h2>
<p>Bonjour {current_user.name}, voici votre document en piece jointe PDF.</p>
</body></html>"""

        resultat = email_service.envoyer_avec_pdf(
            destinataire=current_user.email,
            sujet=f"[ShieldPME] {doc.title}",
            corps_html=corps_html,
            pdf_bytes=pdf_bytes,
            nom_fichier=f"ShieldPME_{doc.type}.pdf"
        )
        if resultat['succes']:
            flash(f"Document envoye a {current_user.email}", 'success')
        else:
            flash(f"Erreur : {resultat['message']}", 'warning')
    except Exception as e:
        flash(f"Erreur : {str(e)}", 'error')
    return redirect(url_for('policy.voir', doc_id=doc_id))


@policy_bp.route('/supprimer/<int:doc_id>', methods=['POST'])
@login_required
def supprimer(doc_id):
    doc = PolicyDocument.query.filter_by(
        id=doc_id, company_id=current_user.id
    ).first_or_404()
    db.session.delete(doc)
    db.session.commit()
    flash('Document supprime.', 'success')
    return redirect(url_for('policy.index'))
