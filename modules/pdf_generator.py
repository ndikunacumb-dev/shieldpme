"""
pdf_generator.py — PDFs simples, noir et blanc, lisibles en français.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, black, white
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 Table, TableStyle, HRFlowable, PageBreak)
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
import io, datetime, json, re


def _strip_html(text: str) -> str:
    """
    Supprime TOUT le HTML dun texte pour ReportLab.
    Gère aussi les balises tronquées (ex: <a hr sans >) qui plantent ReportLab.
    """
    if not text:
        return ""
    # Remplacer les balises de saut par des espaces
    text = re.sub(r'<br\s*/?>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'</?p[^>]*>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'</?li[^>]*>', ' - ', text, flags=re.IGNORECASE)
    # Supprimer toutes les balises HTML complètes
    text = re.sub(r'<[^>]+>', '', text)
    # Supprimer les balises tronquées (sans >) — ex: "<a hr", "<em"
    text = re.sub(r'<[^>]*$', '', text)
    text = re.sub(r'^[^<]*>', '', text)
    # Nettoyer les entités HTML
    text = text.replace('&amp;', '&').replace('&lt;', '').replace('&gt;', '')
    text = text.replace('&quot;', '"'  ).replace('&#39;', "'").replace('&nbsp;', ' ')
    # Échapper les < et > résiduels pour ReportLab (caractères invalides dans Paragraph)
    text = text.replace('<', '').replace('>', '')
    # Nettoyer les espaces multiples et les espaces en début/fin
    text = re.sub(r' +', ' ', text).strip()
    return text

W, H = A4
NOIR   = HexColor('#111111')
GRIS1  = HexColor('#333333')
GRIS2  = HexColor('#666666')
GRIS3  = HexColor('#999999')
FOND_L = HexColor('#f5f5f5')
FOND_M = HexColor('#eeeeee')
BLANC  = HexColor('#ffffff')
BORD   = HexColor('#cccccc')

def styles():
    return {
        'titre':    ParagraphStyle('titre',    fontSize=20, leading=26, textColor=NOIR,
                                   fontName='Helvetica-Bold', alignment=TA_CENTER, spaceAfter=4),
        'sous':     ParagraphStyle('sous',     fontSize=11, leading=15, textColor=GRIS2,
                                   fontName='Helvetica', alignment=TA_CENTER, spaceAfter=2),
        'meta':     ParagraphStyle('meta',     fontSize=9,  leading=13, textColor=GRIS3,
                                   fontName='Helvetica', alignment=TA_CENTER),
        'section':  ParagraphStyle('section',  fontSize=12, leading=17, textColor=NOIR,
                                   fontName='Helvetica-Bold', spaceBefore=14, spaceAfter=5),
        'corps':    ParagraphStyle('corps',    fontSize=10, leading=15, textColor=GRIS1,
                                   fontName='Helvetica', spaceAfter=5, alignment=TA_JUSTIFY),
        'puce':     ParagraphStyle('puce',     fontSize=10, leading=15, textColor=GRIS1,
                                   fontName='Helvetica', leftIndent=14, spaceAfter=3),
        'mono':     ParagraphStyle('mono',     fontSize=9,  leading=13, textColor=GRIS1,
                                   fontName='Courier', leftIndent=12, spaceAfter=3),
        'signe':    ParagraphStyle('signe',    fontSize=10, leading=15, textColor=GRIS1,
                                   fontName='Helvetica', spaceAfter=8),
    }

def sp(n=1): return Spacer(1, n * 0.4 * cm)

def entete(titre_doc, sous_titre, entreprise, date_str):
    S = styles()
    data = [
        [Paragraph("SHIELDPME", ParagraphStyle('logo', fontSize=10, fontName='Helvetica-Bold',
                                               textColor=GRIS2, alignment=TA_CENTER))],
        [Paragraph(titre_doc, S['titre'])],
        [Paragraph(sous_titre, S['sous'])],
        [Paragraph(f"{entreprise}  |  {date_str}", S['meta'])],
    ]
    t = Table(data, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ('TOPPADDING',    (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LINEBELOW',     (0,-1), (-1,-1), 0.8, BORD),
    ]))
    return t

def boite_score(score, niveau):
    if score >= 70: symbole = "SATISFAISANT"
    elif score >= 40: symbole = "A AMELIORER"
    else: symbole = "INSUFFISANT"

    data = [
        [Paragraph(f"{score} / 100", ParagraphStyle('sc', fontSize=34, fontName='Helvetica-Bold',
                                                    textColor=NOIR, alignment=TA_CENTER))],
        [Paragraph(niveau.upper(), ParagraphStyle('niv', fontSize=11, fontName='Helvetica-Bold',
                                                  textColor=GRIS2, alignment=TA_CENTER))],
        [Paragraph(symbole, ParagraphStyle('sym', fontSize=9, fontName='Helvetica',
                                           textColor=GRIS3, alignment=TA_CENTER))],
    ]
    t = Table(data, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
        ('BOX',           (0,0), (-1,-1), 1, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('ALIGN',         (0,0), (-1,-1), 'CENTER'),
    ]))
    return t

def boite_info(lignes, fond=FOND_L):
    S = styles()
    data = [[Paragraph(l, S['puce'])] for l in lignes]
    t = Table(data, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), fond),
        ('BOX',           (0,0), (-1,-1), 0.5, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING',   (0,0), (-1,-1), 10),
        ('ROWBACKGROUNDS',(0,0), (-1,-1), [FOND_L, FOND_M]),
    ]))
    return t

def tableau_risques(risques):
    S = styles()
    ent = [Paragraph(x, ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold',
                                       textColor=BLANC, alignment=TA_LEFT))
           for x in ["Priorite", "Probleme identifie", "Action recommandee", "Cout"]]
    rows = [ent]
    for r in risques:
        rows.append([
            Paragraph(r.get('priorite',''),    ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
            Paragraph(r.get('probleme',''),    ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
            Paragraph(r.get('action',''),      ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
            Paragraph(r.get('cout_estime',''), ParagraphStyle('td', fontSize=9, fontName='Courier',   textColor=GRIS1)),
        ])
    t = Table(rows, colWidths=[2.5*cm, 5.5*cm, 5.5*cm, 2*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,0), NOIR),
        ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
        ('GRID',          (0,0), (-1,-1), 0.3, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING',   (0,0), (-1,-1), 6),
        ('VALIGN',        (0,0), (-1,-1), 'TOP'),
    ]))
    return t

def pied_page(entreprise, titre_doc, date_str):
    data = [[
        Paragraph("ShieldPME", ParagraphStyle('f1', fontSize=8, fontName='Helvetica-Bold', textColor=GRIS2)),
        Paragraph(titre_doc,   ParagraphStyle('f2', fontSize=8, fontName='Helvetica', textColor=GRIS3, alignment=TA_CENTER)),
        Paragraph(date_str,    ParagraphStyle('f3', fontSize=8, fontName='Helvetica', textColor=GRIS3, alignment=TA_RIGHT)),
    ]]
    t = Table(data, colWidths=[4*cm, 8.5*cm, 3*cm])
    t.setStyle(TableStyle([
        ('LINEABOVE',     (0,0), (-1,-1), 0.5, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING',   (0,0), (-1,-1), 0),
    ]))
    return t


# ─── PDF AUDIT ────────────────────────────────────────────────────────────────
def generer_pdf_audit(rapport: dict, company_name: str, company_email: str,
                       langue: str = 'fr') -> bytes:
    """PDF du rapport d'audit en langage simple, dans la langue choisie."""
    from modules.i18n import _charger
    tr = _charger(langue)
    def t(k): return tr.get(k, k)

    buf = io.BytesIO()
    S   = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(t('pdf_audit_title'), t('pdf_audit_subtitle'), company_name, date_str))
    story.append(sp())

    # Score avec explication selon le niveau
    score  = rapport.get('score', 0)
    niveau = rapport.get('niveau', '').lower()
    if score >= 90:   niveau_texte = t('pdf_audit_excellent')
    elif score >= 70: niveau_texte = t('pdf_audit_good')
    elif score >= 50: niveau_texte = t('pdf_audit_medium')
    elif score >= 30: niveau_texte = t('pdf_audit_low')
    else:             niveau_texte = t('pdf_audit_critical')

    story.append(boite_score(score, rapport.get('niveau', '')))
    story.append(sp(0.5))

    # Explication du niveau en langage simple
    data_niv = [[Paragraph(niveau_texte, ParagraphStyle('niv', fontSize=10,
                fontName='Helvetica-Bold', textColor=NOIR))]]
    t_niv = Table(data_niv, colWidths=[W-4*cm])
    t_niv.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
        ('TOPPADDING',    (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING',   (0,0), (-1,-1), 14),
        ('BOX',           (0,0), (-1,-1), 0.5, BORD),
    ]))
    story.append(t_niv)
    story.append(sp())

    # Résumé
    story.append(Paragraph(t('pdf_audit_summary'), S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    resume = _strip_html(rapport.get('resume', ''))
    story.append(Paragraph(resume, S['corps']))
    story.append(sp())

    # Points forts
    if rapport.get('points_forts'):
        story.append(Paragraph(t('pdf_audit_strengths'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        story.append(boite_info([f"+ {_strip_html(p)}" for p in rapport['points_forts']]))
        story.append(sp())

    # Risques - tableau clair sans jargon
    if rapport.get('risques'):
        story.append(Paragraph(t('pdf_audit_risks'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))

        header = [Paragraph(t(x), ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC))
                  for x in ['pdf_audit_priority', 'pdf_audit_problem', 'pdf_audit_action', 'pdf_audit_cost']]
        rows = [header]
        for r in rapport['risques']:
            rows.append([
                Paragraph(_strip_html(r.get('priorite','')), ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                Paragraph(_strip_html(r.get('probleme','')), ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1, leading=13)),
                Paragraph(_strip_html(r.get('action','')),   ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1, leading=13)),
                Paragraph(_strip_html(r.get('cout_estime','')), ParagraphStyle('td', fontSize=9, fontName='Courier', textColor=GRIS1)),
            ])
        t_obj = Table(rows, colWidths=[2.5*cm, 5*cm, 5.5*cm, 2.5*cm])
        t_obj.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(t_obj)
        story.append(sp())

    # Plan d'action
    if rapport.get('prochaines_etapes'):
        story.append(Paragraph(t('pdf_audit_steps'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        story.append(boite_info([f"{i}. {_strip_html(e)}" for i, e in enumerate(rapport['prochaines_etapes'], 1)]))
        story.append(sp())

    # Note de bas de page
    story.append(Paragraph(t('pdf_audit_help'), ParagraphStyle('help', fontSize=8,
                  fontName='Helvetica', textColor=GRIS3, leading=12)))
    story.append(sp(2))
    story.append(pied_page(company_name, t('pdf_audit_title'), date_str))
    doc.build(story)
    return buf.getvalue()



# ─── PDF POLITIQUE ────────────────────────────────────────────────────────────
def generer_pdf_politique(titre: str, contenu: str,
                          company_name: str, company_email: str,
                          langue: str = 'fr') -> bytes:
    from modules.i18n import _charger
    tr = _charger(langue)
    def t(k): return tr.get(k, k)
    buf = io.BytesIO()
    S = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(titre, "Document genere par ShieldPME", company_name, date_str))
    story.append(sp())

    for ligne in contenu.split('\n'):
        l = ligne.strip()
        if not l:
            story.append(sp(0.25))
        elif l.isupper() and len(l) > 3 and not l.startswith('-'):
            story.append(Paragraph(l, S['section']))
            story.append(HRFlowable(width=W-4*cm, thickness=0.4, color=BORD))
            story.append(sp(0.2))
        elif l.startswith(('- ', '* ', '• ', '→ ')):
            story.append(Paragraph(l, S['puce']))
        elif len(l) > 1 and l[0].isdigit() and l[1] in '.).':
            story.append(Paragraph(l, S['puce']))
        else:
            story.append(Paragraph(l, S['corps']))

    story.append(sp(2))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    story.append(Paragraph(t('pdf_policy_signature'), S['section']))
    for champ in [t('pdf_policy_name') + " : " + "_"*42,
                  t('pdf_policy_title_field') + " : " + "_"*39,
                  t('pdf_policy_date_field') + " : " + "_"*49,
                  t('pdf_policy_signature_field') + " : " + "_"*44]:
        story.append(Paragraph(champ, S['signe']))

    story.append(sp(2))
    story.append(pied_page(company_name, titre, date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF CONFORMITE ───────────────────────────────────────────────────────────
def generer_pdf_conformite(rapport: dict, company_name: str, company_email: str,
                            langue: str = 'fr') -> bytes:
    buf = io.BytesIO()
    S = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(t('pdf_compliance_title'), t('pdf_compliance_subtitle'), company_name, date_str))
    story.append(sp())
    story.append(boite_score(rapport.get('score', 0), rapport.get('niveau', '')))
    story.append(sp())

    story.append(Paragraph(t('pdf_compliance_what'), S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    story.append(Paragraph(_strip_html(rapport.get('resume', '')), S['corps']))
    story.append(sp())

    if rapport.get('lacunes_critiques'):
        story.append(Paragraph(t('pdf_compliance_gaps'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        story.append(boite_info([f"- {l}" for l in rapport['lacunes_critiques']]))
        story.append(sp())

    if rapport.get('actions_prioritaires'):
        story.append(Paragraph(t('pdf_compliance_actions'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        header = [Paragraph(x, ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold',
                                              textColor=BLANC))
                  for x in ["Loi", "Action requise", "Delai", "Risque amende"]]
        rows = [header]
        for a in rapport['actions_prioritaires']:
            rows.append([
                Paragraph(a.get('loi',''),          ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                Paragraph(a.get('action',''),        ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(a.get('delai',''),         ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(a.get('risque_amende',''), ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
            ])
        t = Table(rows, colWidths=[2.5*cm, 8*cm, 2.5*cm, 2.5*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(t)

    if rapport.get('points_conformes'):
        story.append(sp())
        story.append(Paragraph(t('pdf_compliance_ok'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        story.append(boite_info([f"+ {p}" for p in rapport['points_conformes']]))

    story.append(sp(2))
    story.append(pied_page(company_name, "Rapport de conformite PIPEDA / Loi 25", date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF LOGS ─────────────────────────────────────────────────────────────────
def generer_pdf_logs(rapport: dict, source_label: str,
                     company_name: str, company_email: str,
                     langue: str = 'fr') -> bytes:
    buf = io.BytesIO()
    S = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(t('pdf_logs_title'), t('pdf_logs_subtitle'), company_name, date_str))
    story.append(sp())

    niveau = rapport.get('niveau_alerte', 'Inconnu')
    data_niv = [[Paragraph(f"Niveau d'alerte : {niveau.upper()}",
                           ParagraphStyle('niv', fontSize=14, fontName='Helvetica-Bold',
                                          textColor=NOIR, alignment=TA_CENTER))]]
    t = Table(data_niv, colWidths=[W-4*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
        ('BOX',           (0,0), (-1,-1), 1, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 12),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(t)
    story.append(sp())

    story.append(Paragraph(t('pdf_logs_what_found'), S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    story.append(Paragraph(rapport.get('resume', ''), S['corps']))
    story.append(sp())

    stats = rapport.get('statistiques', {})
    if stats:
        story.append(Paragraph(t('pdf_logs_stats'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        story.append(boite_info([
            f"Connexions suspectes detectees : {stats.get('connexions_suspectes', 0)}",
            f"Erreurs detectees : {stats.get('erreurs_detectees', 0)}",
            f"Adresses IP etrangeres : {stats.get('ips_etrangeres', 0)}",
        ]))
        story.append(sp())

    if rapport.get('evenements'):
        story.append(Paragraph(t('pdf_logs_events'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        header = [Paragraph(x, ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold',
                                              textColor=BLANC))
                  for x in ["Type", "Description", "Gravite", "Action"]]
        rows = [header]
        for e in rapport['evenements']:
            rows.append([
                Paragraph(e.get('type',''),               ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                Paragraph(e.get('description',''),        ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(e.get('gravite',''),            ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                Paragraph(e.get('action_recommandee',''), ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
            ])
        t = Table(rows, colWidths=[2.5*cm, 5.5*cm, 2*cm, 5.5*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(t)

    story.append(sp(2))
    story.append(pied_page(company_name, "Rapport d'analyse de logs", date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF FUITES ───────────────────────────────────────────────────────────────
def generer_pdf_fuites(alertes: list, company_name: str, company_email: str) -> bytes:
    buf = io.BytesIO()
    S = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete("Rapport de surveillance des fuites",
                        "Fuites de donnees detectees — ShieldPME", company_name, date_str))
    story.append(sp())

    nb = len(alertes)
    data_nb = [[Paragraph(f"{nb} fuite(s) detectee(s)",
                           ParagraphStyle('nb', fontSize=16, fontName='Helvetica-Bold',
                                          textColor=NOIR, alignment=TA_CENTER))]]
    t = Table(data_nb, colWidths=[W-4*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
        ('BOX',           (0,0), (-1,-1), 1, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 12),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(t)
    story.append(sp())

    if alertes:
        story.append(Paragraph("Detail des fuites", S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))

        header = [Paragraph(x, ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold',
                                              textColor=BLANC))
                  for x in ["Email compromis", "Source", "Date", "Gravite"]]
        rows = [header]
        for a in alertes:
            rows.append([
                Paragraph(a.email_leaked or '', ParagraphStyle('td', fontSize=9, fontName='Courier', textColor=NOIR)),
                Paragraph(a.source or '',       ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(a.breach_date or '',  ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph("Elevee",             ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
            ])
        t = Table(rows, colWidths=[5*cm, 4*cm, 2.5*cm, 2*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(t)
        story.append(sp())

        story.append(Paragraph("Actions recommandees immediatement", S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        story.append(boite_info([
            "1. Changer immediatement les mots de passe des comptes compromis",
            "2. Activer l'authentification a deux facteurs (2FA) sur tous les comptes",
            "3. Verifier si les memes mots de passe sont utilises ailleurs",
            "4. Informer les employes concernes par les fuites",
            "5. Surveiller les acces inhabituels sur les prochains jours",
        ]))
    else:
        story.append(Paragraph("Aucune fuite detectee pour les emails surveilles.", S['corps']))

    story.append(sp(2))
    story.append(pied_page(company_name, "Rapport de surveillance des fuites", date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF PHISHING ─────────────────────────────────────────────────────────────
def generer_pdf_phishing(campaign, taux: float,
                          company_name: str, company_email: str,
                          langue: str = 'fr') -> bytes:
    from modules.i18n import _charger
    tr = _charger(langue)
    def t(k): return tr.get(k, k)
    buf = io.BytesIO()
    S = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(t('pdf_phishing_title'), t('pdf_phishing_subtitle') + f" : {campaign.name}", company_name, date_str))
    story.append(sp())

    data_stats = [[
        Paragraph(f"{campaign.sent_count}\nEnvoyes",
                  ParagraphStyle('s1', fontSize=14, fontName='Helvetica-Bold',
                                 textColor=NOIR, alignment=TA_CENTER, leading=20)),
        Paragraph(f"{campaign.clicked_count}\nOnt clique",
                  ParagraphStyle('s2', fontSize=14, fontName='Helvetica-Bold',
                                 textColor=NOIR, alignment=TA_CENTER, leading=20)),
        Paragraph(f"{taux}%\nTaux de clic",
                  ParagraphStyle('s3', fontSize=14, fontName='Helvetica-Bold',
                                 textColor=NOIR, alignment=TA_CENTER, leading=20)),
        Paragraph(f"{campaign.trained_count}\nFormes",
                  ParagraphStyle('s4', fontSize=14, fontName='Helvetica-Bold',
                                 textColor=NOIR, alignment=TA_CENTER, leading=20)),
    ]]
    t = Table(data_stats, colWidths=[(W-4*cm)/4]*4)
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
        ('BOX',           (0,0), (-1,-1), 1, BORD),
        ('INNERGRID',     (0,0), (-1,-1), 0.3, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('ALIGN',         (0,0), (-1,-1), 'CENTER'),
        ('VALIGN',        (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t)
    story.append(sp())

    story.append(Paragraph(t('pdf_phishing_what'), S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    if taux > 30:
        interpretation = t('pdf_phishing_high').replace('{taux}', str(taux))
    elif taux > 15:
        interpretation = t('pdf_phishing_medium').replace('{taux}', str(taux))
    else:
        interpretation = t('pdf_phishing_good').replace('{taux}', str(taux))
    story.append(Paragraph(interpretation, S['corps']))
    story.append(sp())

    story.append(Paragraph(t('pdf_phishing_recommendations'), S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    story.append(boite_info([f"{i}. {t(f'pdf_phishing_rec_{i}')}" for i in range(1, 6)]))

    story.append(sp(2))
    story.append(pied_page(company_name, "Rapport de simulation phishing", date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF RAPPORT GLOBAL ───────────────────────────────────────────────────────
def generer_pdf_rapport_global(company, risk_data: dict,
                                audits, fuites, campagnes,
                                conformite, politiques,
                                langue: str = 'fr') -> bytes:
    from modules.i18n import _charger
    tr = _charger(langue)
    def t(k): return tr.get(k, k)
    """PDF complet de l'entreprise : toutes les données en un seul document."""
    buf = io.BytesIO()
    S = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    # En-tête
    story.append(entete("Rapport de sécurité global",
                        "Synthèse complète — ShieldPME",
                        company.name, date_str))
    story.append(sp())

    # Score de risque global
    score_r = risk_data.get('score', 0)
    niveau_r = risk_data.get('niveau', 'Inconnu')
    data_risk = [[Paragraph(
        f"Score de risque global : {score_r}/100 — {niveau_r}",
        ParagraphStyle('rk', fontSize=14, fontName='Helvetica-Bold',
                       textColor=NOIR, alignment=TA_CENTER))]]
    t = Table(data_risk, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
        ('BOX',           (0,0), (-1,-1), 1.5, BORD),
        ('TOPPADDING',    (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
    ]))
    story.append(t)
    story.append(sp())

    # Informations entreprise
    story.append(Paragraph("Informations de l'entreprise", S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    infos = [
        f"Nom : {company.name}",
        f"Secteur : {company.sector or 'Non précisé'}",
        f"Employés : {company.employees or 'Non précisé'}",
        f"Province : {company.province or 'Non précisé'}",
        f"Email : {company.email}",
    ]
    story.append(boite_info(infos))
    story.append(sp())

    # Composantes du risque
    if risk_data.get('composantes'):
        story.append(Paragraph("Détail du score de risque", S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        header = [Paragraph(x, ParagraphStyle('th', fontSize=9,
                  fontName='Helvetica-Bold', textColor=BLANC))
                  for x in ["Composante", "Valeur", "Contribution au risque"]]
        rows = [header]
        for key, c in risk_data['composantes'].items():
            rows.append([
                Paragraph(c['label'], ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(c['valeur'], ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                Paragraph(f"+{c['contribution']} pts", ParagraphStyle('td', fontSize=9, fontName='Courier', textColor=NOIR)),
            ])
        t = Table(rows, colWidths=[5*cm, 5*cm, 5.5*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
        ]))
        story.append(t)
        story.append(sp())

    # Audits
    if audits:
        story.append(Paragraph(f"Audits de sécurité ({len(audits)})", S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        header = [Paragraph(x, ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC))
                  for x in ["Date", "Score", "Niveau"]]
        rows = [header]
        for a in audits[:10]:
            rows.append([
                Paragraph(a.created_at.strftime('%d/%m/%Y') if a.created_at else '—',
                          ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(f"{a.score}/100",
                          ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                Paragraph(a.niveau or '—',
                          ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
            ])
        t = Table(rows, colWidths=[4*cm, 4*cm, 7.5*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
        ]))
        story.append(t)
        story.append(sp())

    # Fuites
    story.append(Paragraph(f"Fuites de données ({len(fuites)})", S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    if fuites:
        header = [Paragraph(x, ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC))
                  for x in ["Email compromis", "Source", "Date fuite"]]
        rows = [header]
        for f in fuites[:15]:
            rows.append([
                Paragraph(f.email_leaked or '—', ParagraphStyle('td', fontSize=8, fontName='Courier', textColor=NOIR)),
                Paragraph(f.source or '—',       ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                Paragraph(f.breach_date or '—',  ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
            ])
        t = Table(rows, colWidths=[6*cm, 5*cm, 4.5*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NOIR),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
            ('GRID',          (0,0), (-1,-1), 0.3, BORD),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 6),
        ]))
        story.append(t)
    else:
        story.append(Paragraph("Aucune fuite détectée.", S['corps']))
    story.append(sp())

    # Conformité
    if conformite:
        story.append(Paragraph("Dernière évaluation de conformité", S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        try:
            import json
            data_c = json.loads(conformite[0].rapport_json or '{}')
            story.append(boite_info([
                f"Score : {conformite[0].score}/100",
                f"Niveau : {data_c.get('niveau', '—')}",
                f"Résumé : {data_c.get('resume', '—')[:200]}",
            ]))
        except Exception:
            story.append(Paragraph(f"Score : {conformite[0].score}/100", S['corps']))
        story.append(sp())

    # Pied de page
    story.append(sp(2))
    story.append(pied_page(company.name, "Rapport de sécurité global", date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF FUITES — SESSION COURANTE ───────────────────────────────────────────
def generer_pdf_fuites_session(sess, alertes: list, emails: list,
                                company_name: str, company_email: str,
                                langue: str = 'fr') -> bytes:
    """PDF pour une seule session de vérification."""
    from modules.i18n import _charger
    tr = _charger(langue)
    def t(k): return tr.get(k, k)

    buf = io.BytesIO()
    S   = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(t('pdf_verification_report'),
                        t('pdf_generated_by'), company_name,
                        sess.created_at.strftime('%d/%m/%Y à %H:%M')))
    story.append(sp())

    # Résumé chiffré
    nb_fuites  = len(alertes)
    nb_propres = sess.nb_emails - len(set(a.email_leaked for a in alertes))
    data_res = [[
        Paragraph(f"{sess.nb_emails}", ParagraphStyle('n', fontSize=28, fontName='Helvetica-Bold', textColor=NOIR, alignment=TA_CENTER)),
        Paragraph(f"{nb_fuites}", ParagraphStyle('n', fontSize=28, fontName='Helvetica-Bold', textColor=NOIR if nb_fuites==0 else HexColor('#c0392b'), alignment=TA_CENTER)),
        Paragraph(f"{max(0,nb_propres)}", ParagraphStyle('n', fontSize=28, fontName='Helvetica-Bold', textColor=HexColor('#27ae60'), alignment=TA_CENTER)),
    ]]
    data_lab = [[
        Paragraph(t('pdf_emails_verified'), ParagraphStyle('l', fontSize=9, fontName='Helvetica', textColor=GRIS2, alignment=TA_CENTER)),
        Paragraph(t('pdf_breaches_found'),  ParagraphStyle('l', fontSize=9, fontName='Helvetica', textColor=GRIS2, alignment=TA_CENTER)),
        Paragraph(t('pdf_clean_emails'),    ParagraphStyle('l', fontSize=9, fontName='Helvetica', textColor=GRIS2, alignment=TA_CENTER)),
    ]]
    for data in [data_res, data_lab]:
        t_obj = Table(data, colWidths=[(W-4*cm)/3]*3)
        t_obj.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,-1), FOND_L),
            ('TOPPADDING',    (0,0), (-1,-1), 10),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('INNERGRID',     (0,0), (-1,-1), 0.3, BORD),
            ('BOX',           (0,0), (-1,-1), 0.5, BORD),
        ]))
        story.append(t_obj)
    story.append(sp())

    # Emails vérifiés
    story.append(Paragraph(t('pdf_emails_verified'), S['section']))
    story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
    story.append(sp(0.3))
    emails_avec_statut = []
    emails_compromis_set = set(a.email_leaked for a in alertes)
    for email in emails:
        statut = '✗ ' + t('pdf_breaches_found') if email in emails_compromis_set else '✓ ' + t('pdf_clean_emails')
        emails_avec_statut.append(f"{email}   —   {statut}")
    story.append(boite_info(emails_avec_statut))
    story.append(sp())

    if alertes:
        story.append(Paragraph(t('pdf_details'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))

        # Grouper par email
        groupes = {}
        for a in alertes:
            groupes.setdefault(a.email_leaked, []).append(a)

        for email, fuites_email in groupes.items():
            # En-tête de groupe email
            email_header = Table(
                [[Paragraph(f"📧  {email}", ParagraphStyle('eh', fontSize=11,
                   fontName='Helvetica-Bold', textColor=BLANC))]],
                colWidths=[W-4*cm]
            )
            email_header.setStyle(TableStyle([
                ('BACKGROUND',    (0,0), (-1,-1), NOIR),
                ('TOPPADDING',    (0,0), (-1,-1), 8),
                ('BOTTOMPADDING', (0,0), (-1,-1), 8),
                ('LEFTPADDING',   (0,0), (-1,-1), 12),
            ]))
            story.append(email_header)

            # Tableau des fuites pour cet email
            header_row = [
                Paragraph(t('pdf_source'),       ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC)),
                Paragraph(t('pdf_breach_date'),  ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC)),
                Paragraph(t('pdf_severity'),     ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC)),
                Paragraph(t('pdf_data'),         ParagraphStyle('th', fontSize=9, fontName='Helvetica-Bold', textColor=BLANC)),
            ]
            rows = [header_row]
            for f in fuites_email:
                # Description complète sans troncature — nettoyage HTML obligatoire
                desc    = _strip_html(f.description or '')
                donnees = _strip_html(f.donnees_exposees or '')

                rows.append([
                    Paragraph(f.source or '—',
                               ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold', textColor=NOIR)),
                    Paragraph(f.breach_date or '—',
                               ParagraphStyle('td', fontSize=9, fontName='Helvetica', textColor=GRIS1)),
                    Paragraph(f.gravite or t('leaks_high'),
                               ParagraphStyle('td', fontSize=9, fontName='Helvetica-Bold',
                               textColor=HexColor('#c0392b') if 'lev' in (f.gravite or '').lower() or 'high' in (f.gravite or '').lower() else HexColor('#e67e22'))),
                    Paragraph(donnees if donnees else desc if desc else '—',
                               ParagraphStyle('td', fontSize=8, fontName='Helvetica', textColor=GRIS1, leading=12)),
                ])

                # Description longue sur une ligne séparée si disponible
                if desc and len(_strip_html(desc)) > 50:
                    rows.append([
                        Paragraph('', ParagraphStyle('empty', fontSize=1)),
                        Paragraph('', ParagraphStyle('empty', fontSize=1)),
                        Paragraph('', ParagraphStyle('empty', fontSize=1)),
                        Paragraph(f"Description : {_strip_html(desc)}",
                                   ParagraphStyle('desc', fontSize=8, fontName='Helvetica',
                                   textColor=GRIS2, leading=12)),
                    ])

            t_obj = Table(rows, colWidths=[3.5*cm, 2.5*cm, 2*cm, W-4*cm-8*cm])
            t_obj.setStyle(TableStyle([
                ('BACKGROUND',    (0,0), (-1,0), HexColor('#2c3e50')),
                ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
                ('GRID',          (0,0), (-1,-1), 0.3, BORD),
                ('TOPPADDING',    (0,0), (-1,-1), 5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ('LEFTPADDING',   (0,0), (-1,-1), 6),
                ('VALIGN',        (0,0), (-1,-1), 'TOP'),
                ('SPAN',          (1,0), (1,0)),
            ]))
            story.append(t_obj)
            story.append(sp(0.5))

        story.append(sp())

        # Actions recommandées
        story.append(Paragraph(t('pdf_actions'), S['section']))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))
        actions = [t(f'pdf_action_{i}') for i in range(1, 6)]
        story.append(boite_info([f"{i}. {a}" for i, a in enumerate(actions, 1)]))
    else:
        story.append(Paragraph(t('pdf_no_breaches'), S['corps']))

    story.append(sp(2))
    story.append(pied_page(company_name, t('pdf_verification_report'), date_str))
    doc.build(story)
    return buf.getvalue()


# ─── PDF FUITES — HISTORIQUE COMPLET ─────────────────────────────────────────
def generer_pdf_fuites_historique(sessions: list, toutes_alertes: list,
                                   company_name: str, company_email: str,
                                   langue: str = 'fr') -> bytes:
    """PDF de tout l'historique des vérifications."""
    from modules.i18n import _charger
    tr = _charger(langue)
    def t(k): return tr.get(k, k)

    buf = io.BytesIO()
    S   = styles()
    date_str = datetime.date.today().strftime('%d %B %Y')
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=1.5*cm, bottomMargin=2*cm)
    story = []

    story.append(entete(t('pdf_history_report'), t('pdf_generated_by'),
                        company_name, date_str))
    story.append(sp())

    # Résumé global
    emails_uniques = len(set(a.email_leaked for a in toutes_alertes))
    story.append(boite_info([
        f"{t('pdf_emails_verified')} uniques : {emails_uniques}",
        f"{t('pdf_breaches_found')} totales  : {len(toutes_alertes)}",
        f"Nombre de vérifications effectuées : {len(sessions)}",
    ]))
    story.append(sp())

    # Chaque session
    for sess in sessions:
        story.append(Paragraph(
            f"Vérification du {sess.created_at.strftime('%d/%m/%Y à %H:%M')} "
            f"— {sess.nb_emails} email(s), {sess.nb_fuites} fuite(s)",
            S['section']
        ))
        story.append(HRFlowable(width=W-4*cm, thickness=0.5, color=BORD))
        story.append(sp(0.3))

        alertes_sess = [a for a in toutes_alertes if a.session_id == sess.id]
        try:
            emails_sess = json.loads(sess.emails_verifies or '[]')
        except Exception:
            emails_sess = []

        if not alertes_sess:
            story.append(Paragraph(t('pdf_no_breaches'), S['corps']))
        else:
            header_row = [
                Paragraph(t('pdf_email'),       ParagraphStyle('th', fontSize=8, fontName='Helvetica-Bold', textColor=BLANC)),
                Paragraph(t('pdf_source'),      ParagraphStyle('th', fontSize=8, fontName='Helvetica-Bold', textColor=BLANC)),
                Paragraph(t('pdf_breach_date'), ParagraphStyle('th', fontSize=8, fontName='Helvetica-Bold', textColor=BLANC)),
                Paragraph(t('pdf_severity'),    ParagraphStyle('th', fontSize=8, fontName='Helvetica-Bold', textColor=BLANC)),
            ]
            rows = [header_row]
            for a in alertes_sess:
                rows.append([
                    Paragraph(a.email_leaked or '—', ParagraphStyle('td', fontSize=8, fontName='Courier', textColor=NOIR)),
                    Paragraph(a.source or '—',       ParagraphStyle('td', fontSize=8, fontName='Helvetica', textColor=GRIS1)),
                    Paragraph(a.breach_date or '—',  ParagraphStyle('td', fontSize=8, fontName='Helvetica', textColor=GRIS1)),
                    Paragraph(a.gravite or t('leaks_high'), ParagraphStyle('td', fontSize=8, fontName='Helvetica-Bold', textColor=HexColor('#c0392b'))),
                ])
            t_obj = Table(rows, colWidths=[5*cm, 4*cm, 2.5*cm, 2*cm])
            t_obj.setStyle(TableStyle([
                ('BACKGROUND',    (0,0), (-1,0), NOIR),
                ('ROWBACKGROUNDS',(0,1), (-1,-1), [BLANC, FOND_L]),
                ('GRID',          (0,0), (-1,-1), 0.3, BORD),
                ('TOPPADDING',    (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ('LEFTPADDING',   (0,0), (-1,-1), 5),
                ('VALIGN',        (0,0), (-1,-1), 'TOP'),
            ]))
            story.append(t_obj)
        story.append(sp(0.5))

    story.append(sp(2))
    story.append(pied_page(company_name, t('pdf_history_report'), date_str))
    doc.build(story)
    return buf.getvalue()
