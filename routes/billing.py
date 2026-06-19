"""
routes/billing.py — Gestion des abonnements Stripe.
"""
import os, stripe
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify, current_app)
from flask_login import login_required, current_user
from database.models import db, Company, Subscription
from database.timezone import montreal_now
from modules.plans import PLANS, get_plan

billing_bp = Blueprint('billing', __name__, url_prefix='/billing')

def _stripe():
    stripe.api_key = os.getenv('STRIPE_SECRET_KEY', '')
    return stripe


# ── PAGE TARIFICATION (publique) ─────────────────────────────────────────────
@billing_bp.route('/tarifs')
def tarifs():
    return render_template('billing/tarifs.html', plans=PLANS)


# ── PORTAIL CLIENT (connecté) ─────────────────────────────────────────────────
@billing_bp.route('/mon-abonnement')
@login_required
def mon_abonnement():
    if current_user.is_admin:
        return redirect(url_for('admin.index'))
    plan_actuel = get_plan(current_user.plan)
    sub = Subscription.query.filter_by(company_id=current_user.id).first()
    return render_template('billing/abonnement.html',
                           plans=PLANS,
                           plan_actuel=plan_actuel,
                           plan_key=current_user.plan,
                           sub=sub)


# ── CHECKOUT STRIPE ───────────────────────────────────────────────────────────
@billing_bp.route('/checkout/<plan_key>')
@login_required
def checkout(plan_key):
    if plan_key not in PLANS or plan_key == 'free':
        flash('Plan invalide.', 'error')
        return redirect(url_for('billing.tarifs'))

    plan = PLANS[plan_key]
    sk   = os.getenv('STRIPE_SECRET_KEY', '')

    if not sk or sk.startswith('STRIPE_') or 'YOUR' in sk:
        # MODE DÉMO — simule un paiement réussi sans Stripe
        _activer_plan(current_user.id, plan_key, stripe_session_id='DEMO')
        flash(f'✅ Plan {plan["nom"]} activé (mode démonstration — Stripe non configuré).', 'success')
        return redirect(url_for('dashboard.index'))

    s = _stripe()
    price_id = plan.get('stripe_price_id', '')

    if not price_id or price_id.startswith('STRIPE_'):
        flash('ID de prix Stripe non configuré. Activez le mode démo ou configurez Stripe.', 'warning')
        return redirect(url_for('billing.tarifs'))

    try:
        session = s.checkout.Session.create(
            payment_method_types=['card'],
            mode='subscription',
            customer_email=current_user.email,
            metadata={'company_id': str(current_user.id), 'plan': plan_key},
            line_items=[{'price': price_id, 'quantity': 1}],
            success_url=url_for('billing.succes', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=url_for('billing.tarifs', _external=True),
        )
        return redirect(session.url, code=303)
    except Exception as e:
        flash(f'Erreur Stripe : {str(e)}', 'error')
        return redirect(url_for('billing.tarifs'))


# ── MODE DÉMO (activation sans Stripe) ───────────────────────────────────────
@billing_bp.route('/demo-activer/<plan_key>', methods=['POST'])
@login_required
def demo_activer(plan_key):
    """Active un plan en mode démonstration (sans Stripe)."""
    if plan_key not in PLANS:
        flash('Plan invalide.', 'error')
        return redirect(url_for('billing.tarifs'))

    _activer_plan(current_user.id, plan_key, stripe_session_id='DEMO')
    plan = PLANS[plan_key]
    flash(f'✅ Plan {plan["nom"]} activé en mode démonstration.', 'success')
    return redirect(url_for('dashboard.index'))


# ── SUCCÈS PAIEMENT ───────────────────────────────────────────────────────────
@billing_bp.route('/succes')
@login_required
def succes():
    session_id = request.args.get('session_id', '')
    sk = os.getenv('STRIPE_SECRET_KEY', '')

    if sk and not sk.startswith('STRIPE_'):
        try:
            s       = _stripe()
            session = s.checkout.Session.retrieve(session_id)
            plan_key = session.metadata.get('plan', 'pme')
            cid      = int(session.metadata.get('company_id', current_user.id))
            _activer_plan(cid, plan_key,
                          stripe_customer_id=session.customer,
                          stripe_subscription_id=session.subscription,
                          stripe_session_id=session_id)
        except Exception as e:
            flash(f'Erreur lors de l\'activation : {e}', 'error')
            return redirect(url_for('dashboard.index'))

    flash('✅ Abonnement activé avec succès ! Tous vos modules sont maintenant disponibles.', 'success')
    return redirect(url_for('dashboard.index'))


# ── WEBHOOK STRIPE ────────────────────────────────────────────────────────────
@billing_bp.route('/webhook', methods=['POST'])
def webhook():
    """Reçoit les événements Stripe (renouvellement, annulation, etc.)."""
    payload    = request.get_data()
    sig_header = request.headers.get('Stripe-Signature', '')
    secret     = os.getenv('STRIPE_WEBHOOK_SECRET', '')

    if not secret:
        return jsonify({'status': 'no webhook secret'}), 200

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, secret)
    except Exception:
        return jsonify({'error': 'Invalid signature'}), 400

    if event['type'] == 'customer.subscription.deleted':
        sub_id = event['data']['object']['id']
        sub = Subscription.query.filter_by(stripe_subscription_id=sub_id).first()
        if sub:
            sub.status = 'cancelled'
            sub.cancelled_at = montreal_now()
            company = Company.query.get(sub.company_id)
            if company:
                company.plan = 'free'
            db.session.commit()

    elif event['type'] == 'invoice.payment_succeeded':
        sub_id = event['data']['object'].get('subscription')
        if sub_id:
            sub = Subscription.query.filter_by(stripe_subscription_id=sub_id).first()
            if sub:
                sub.status = 'active'
                db.session.commit()

    elif event['type'] == 'invoice.payment_failed':
        sub_id = event['data']['object'].get('subscription')
        if sub_id:
            sub = Subscription.query.filter_by(stripe_subscription_id=sub_id).first()
            if sub:
                sub.status = 'past_due'
                db.session.commit()

    return jsonify({'status': 'ok'}), 200


# ── ANNULER L'ABONNEMENT ──────────────────────────────────────────────────────
@billing_bp.route('/annuler', methods=['POST'])
@login_required
def annuler():
    sub = Subscription.query.filter_by(company_id=current_user.id).first()
    sk  = os.getenv('STRIPE_SECRET_KEY', '')

    if sub and sub.stripe_subscription_id and sk and not sk.startswith('STRIPE_'):
        try:
            _stripe().Subscription.cancel(sub.stripe_subscription_id)
        except Exception as e:
            flash(f'Erreur Stripe : {e}', 'error')
            return redirect(url_for('billing.mon_abonnement'))

    # Rétrograder au plan gratuit
    current_user.plan = 'free'
    if sub:
        sub.status       = 'cancelled'
        sub.cancelled_at = montreal_now()
    db.session.commit()
    flash('Abonnement annulé. Votre compte revient au plan gratuit.', 'info')
    return redirect(url_for('billing.mon_abonnement'))


# ── HELPER ────────────────────────────────────────────────────────────────────
def _activer_plan(company_id: int, plan_key: str,
                   stripe_customer_id=None, stripe_subscription_id=None,
                   stripe_session_id=None):
    """Active le plan dans la BDD."""
    from datetime import timedelta
    company = Company.query.get(company_id)
    if not company:
        return

    company.plan = plan_key

    sub = Subscription.query.filter_by(company_id=company_id).first()
    if not sub:
        sub = Subscription(company_id=company_id)
        db.session.add(sub)

    sub.plan                   = plan_key
    sub.status                 = 'active'
    sub.current_period_end     = montreal_now() + timedelta(days=30)
    if stripe_customer_id:
        sub.stripe_customer_id = stripe_customer_id
    if stripe_subscription_id:
        sub.stripe_subscription_id = stripe_subscription_id
    if stripe_session_id:
        sub.stripe_session_id  = stripe_session_id

    db.session.commit()
