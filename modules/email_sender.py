import smtplib, os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders


class EmailService:
    def __init__(self):
        self.gmail_address      = os.getenv('GMAIL_ADDRESS', '')
        self.gmail_app_password = os.getenv('GMAIL_APP_PASSWORD', '')
        self.configured = bool(self.gmail_address and self.gmail_app_password)

    def est_configure(self): return self.configured

    def envoyer_avec_pdf(self, destinataire, sujet, corps_html,
                          pdf_bytes=None, nom_fichier=None):
        if not self.configured:
            return {'succes': False, 'message': 'Gmail non configuré'}
        try:
            msg = MIMEMultipart('mixed')
            msg['From']    = self.gmail_address
            msg['To']      = destinataire
            msg['Subject'] = sujet
            msg.attach(MIMEText(corps_html, 'html', 'utf-8'))

            if pdf_bytes and nom_fichier:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(pdf_bytes)
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename="{nom_fichier}"')
                msg.attach(part)

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(self.gmail_address, self.gmail_app_password)
                server.sendmail(self.gmail_address, destinataire, msg.as_string())
            return {'succes': True, 'message': f'Email envoyé à {destinataire}'}
        except smtplib.SMTPAuthenticationError:
            return {'succes': False, 'message': 'Erreur d\'authentification Gmail'}
        except Exception as e:
            return {'succes': False, 'message': str(e)}
