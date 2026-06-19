"""
csv_export.py — Export des données en fichier CSV.
"""
import csv, io, json
from database.models import AuditReport, LeakAlert, PhishingCampaign, \
                            PolicyDocument, ComplianceCheck, LogAnalysis
from database.timezone import to_montreal


def _fmt(dt):
    if dt is None: return ''
    return to_montreal(dt).strftime('%d/%m/%Y %H:%M')


def audits_csv(company_id: int) -> str:
    rows = AuditReport.query.filter_by(company_id=company_id)\
                      .order_by(AuditReport.created_at.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['Date', 'Score', 'Niveau', 'Résumé', 'Nb risques'])
    for r in rows:
        try:
            data = json.loads(r.rapport_json or '{}')
        except Exception:
            data = {}
        w.writerow([
            _fmt(r.created_at), r.score or '', r.niveau or '',
            data.get('resume', '')[:120],
            len(data.get('risques', [])),
        ])
    return buf.getvalue()


def fuites_csv(company_id: int) -> str:
    rows = LeakAlert.query.filter_by(company_id=company_id)\
                    .order_by(LeakAlert.detected_at.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['Date détection', 'Email compromis', 'Source', 'Date fuite', 'Lu'])
    for r in rows:
        w.writerow([
            _fmt(r.detected_at), r.email_leaked or '',
            r.source or '', r.breach_date or '',
            'Oui' if r.is_read else 'Non',
        ])
    return buf.getvalue()


def phishing_csv(company_id: int) -> str:
    rows = PhishingCampaign.query.filter_by(company_id=company_id)\
                           .order_by(PhishingCampaign.created_at.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['Date', 'Nom campagne', 'Envoyés', 'Clics', 'Taux clic %', 'Statut'])
    for r in rows:
        taux = round((r.clicked_count / r.sent_count * 100), 1) if r.sent_count else 0
        w.writerow([_fmt(r.created_at), r.name or '', r.sent_count,
                    r.clicked_count, taux, r.status or ''])
    return buf.getvalue()


def conformite_csv(company_id: int) -> str:
    rows = ComplianceCheck.query.filter_by(company_id=company_id)\
                           .order_by(ComplianceCheck.created_at.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(['Date', 'Score', 'Niveau', 'Résumé'])
    for r in rows:
        try:
            data = json.loads(r.rapport_json or '{}')
        except Exception:
            data = {}
        w.writerow([_fmt(r.created_at), r.score or '',
                    data.get('niveau', ''), data.get('resume', '')[:120]])
    return buf.getvalue()


def rapport_global_csv(company_id: int) -> str:
    """Un CSV complet avec toutes les données de l'entreprise."""
    buf = io.StringIO()
    w = csv.writer(buf)

    w.writerow(['=== AUDITS ==='])
    w.writerow(['Date', 'Score', 'Niveau'])
    for r in AuditReport.query.filter_by(company_id=company_id).all():
        w.writerow([_fmt(r.created_at), r.score, r.niveau])

    w.writerow([])
    w.writerow(['=== FUITES ==='])
    w.writerow(['Date', 'Email', 'Source'])
    for r in LeakAlert.query.filter_by(company_id=company_id).all():
        w.writerow([_fmt(r.detected_at), r.email_leaked, r.source])

    w.writerow([])
    w.writerow(['=== PHISHING ==='])
    w.writerow(['Date', 'Campagne', 'Taux clic %'])
    for r in PhishingCampaign.query.filter_by(company_id=company_id).all():
        taux = round((r.clicked_count / r.sent_count * 100), 1) if r.sent_count else 0
        w.writerow([_fmt(r.created_at), r.name, taux])

    w.writerow([])
    w.writerow(['=== CONFORMITÉ ==='])
    w.writerow(['Date', 'Score'])
    for r in ComplianceCheck.query.filter_by(company_id=company_id).all():
        w.writerow([_fmt(r.created_at), r.score])

    return buf.getvalue()
