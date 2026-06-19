from flask import Blueprint, render_template
from flask_login import login_required, current_user
from database.models import AuditReport, LeakAlert, PhishingCampaign, PolicyDocument, ComplianceCheck
from modules.risk_score import calculer_score_risque

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def index():
    last_audit  = AuditReport.query.filter_by(company_id=current_user.id)\
                             .order_by(AuditReport.created_at.desc()).first()
    unread_leaks= LeakAlert.query.filter_by(company_id=current_user.id, is_read=False).count()
    total_leaks = LeakAlert.query.filter_by(company_id=current_user.id).count()
    campaigns   = PhishingCampaign.query.filter_by(company_id=current_user.id).count()
    policies    = PolicyDocument.query.filter_by(company_id=current_user.id).count()
    conformite  = ComplianceCheck.query.filter_by(company_id=current_user.id).count()

    # Score de risque global
    risk = calculer_score_risque(current_user.id)

    return render_template('dashboard/index.html',
                           last_audit=last_audit,
                           unread_leaks=unread_leaks,
                           total_leaks=total_leaks,
                           campaigns=campaigns,
                           policies=policies,
                           conformite=conformite,
                           risk=risk)
