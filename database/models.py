from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from database.timezone import montreal_now

db = SQLAlchemy()


class Admin(UserMixin, db.Model):
    __tablename__ = 'admins'
    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(200), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at    = db.Column(db.DateTime, default=montreal_now)

    def get_id(self): return f"a_{self.id}"
    @property
    def is_admin(self): return True
    @property
    def is_active(self): return True


class Company(UserMixin, db.Model):
    __tablename__ = 'companies'
    id              = db.Column(db.Integer, primary_key=True)
    name            = db.Column(db.String(200), nullable=False)
    email           = db.Column(db.String(150), unique=True, nullable=False)
    password_hash   = db.Column(db.String(256), nullable=False)
    domain          = db.Column(db.String(100))
    sector          = db.Column(db.String(100))
    employees       = db.Column(db.Integer)
    province        = db.Column(db.String(50), default='Québec')
    plan            = db.Column(db.String(20), default='free')
    is_active_acc   = db.Column(db.Boolean, default=True)
    email_verified  = db.Column(db.Boolean, default=False)       # ← vérification email
    verify_token    = db.Column(db.String(64), nullable=True)    # ← token de vérification
    risk_score      = db.Column(db.Integer, default=None)        # ← score de risque global
    risk_updated_at = db.Column(db.DateTime, default=None)       # ← dernière maj du risque
    created_at      = db.Column(db.DateTime, default=montreal_now)

    def get_id(self): return f"c_{self.id}"
    @property
    def is_admin(self): return False
    @property
    def is_active(self): return self.is_active_acc if self.is_active_acc is not None else True

    audit_reports      = db.relationship('AuditReport',      backref='company', lazy=True, cascade='all, delete-orphan')
    leak_alerts        = db.relationship('LeakAlert',         backref='company', lazy=True, cascade='all, delete-orphan')
    phishing_campaigns = db.relationship('PhishingCampaign', backref='company', lazy=True, cascade='all, delete-orphan')
    policy_documents   = db.relationship('PolicyDocument',   backref='company', lazy=True, cascade='all, delete-orphan')
    compliance_checks  = db.relationship('ComplianceCheck',  backref='company', lazy=True, cascade='all, delete-orphan')
    log_analyses       = db.relationship('LogAnalysis',       backref='company', lazy=True, cascade='all, delete-orphan')


class LoginAttempt(db.Model):
    """Suivi des tentatives de connexion pour le rate limiting."""
    __tablename__ = 'login_attempts'
    id         = db.Column(db.Integer, primary_key=True)
    ip_address = db.Column(db.String(45), nullable=False)
    email      = db.Column(db.String(150))
    success    = db.Column(db.Boolean, default=False)
    attempted_at = db.Column(db.DateTime, default=montreal_now)


class AuditReport(db.Model):
    __tablename__ = 'audit_reports'
    id           = db.Column(db.Integer, primary_key=True)
    company_id   = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    score        = db.Column(db.Integer)
    niveau       = db.Column(db.String(20))
    rapport_json = db.Column(db.Text)
    created_at   = db.Column(db.DateTime, default=montreal_now)


class LeakAlert(db.Model):
    __tablename__ = 'leak_alerts'
    id           = db.Column(db.Integer, primary_key=True)
    company_id   = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    session_id   = db.Column(db.Integer, db.ForeignKey('leak_sessions.id'), nullable=True)
    email_leaked = db.Column(db.String(150))
    source       = db.Column(db.String(200))
    breach_date  = db.Column(db.String(50))
    description  = db.Column(db.Text)
    donnees_exposees = db.Column(db.String(500))  # données exposées dans la fuite
    gravite      = db.Column(db.String(20), default='Élevée')
    is_read      = db.Column(db.Boolean, default=False)
    detected_at  = db.Column(db.DateTime, default=montreal_now)


class PhishingCampaign(db.Model):
    __tablename__ = 'phishing_campaigns'
    id                = db.Column(db.Integer, primary_key=True)
    company_id        = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    name              = db.Column(db.String(200))
    consent_signed    = db.Column(db.Boolean, default=False)
    consent_timestamp = db.Column(db.DateTime)
    template_subject  = db.Column(db.String(300))
    template_body     = db.Column(db.Text)
    emails_list       = db.Column(db.Text)
    sent_count        = db.Column(db.Integer, default=0)
    clicked_count     = db.Column(db.Integer, default=0)
    trained_count     = db.Column(db.Integer, default=0)
    status            = db.Column(db.String(30), default='draft')
    created_at        = db.Column(db.DateTime, default=montreal_now)


class PolicyDocument(db.Model):
    __tablename__ = 'policy_documents'
    id         = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    type       = db.Column(db.String(100))
    title      = db.Column(db.String(200))
    content    = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=montreal_now)


class ComplianceCheck(db.Model):
    __tablename__ = 'compliance_checks'
    id           = db.Column(db.Integer, primary_key=True)
    company_id   = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    score        = db.Column(db.Integer)
    rapport_json = db.Column(db.Text)
    created_at   = db.Column(db.DateTime, default=montreal_now)


class LogAnalysis(db.Model):
    __tablename__ = 'log_analyses'
    id            = db.Column(db.Integer, primary_key=True)
    company_id    = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    source_type   = db.Column(db.String(50))
    niveau_alerte = db.Column(db.String(20))
    rapport_json  = db.Column(db.Text)
    created_at    = db.Column(db.DateTime, default=montreal_now)


class Subscription(db.Model):
    """Suivi des abonnements Stripe."""
    __tablename__ = 'subscriptions'

    id                   = db.Column(db.Integer, primary_key=True)
    company_id           = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    stripe_customer_id   = db.Column(db.String(100))
    stripe_subscription_id = db.Column(db.String(100))
    stripe_session_id    = db.Column(db.String(200))
    plan                 = db.Column(db.String(20), default='free')
    status               = db.Column(db.String(30), default='active')
    current_period_end   = db.Column(db.DateTime)
    cancelled_at         = db.Column(db.DateTime)
    created_at           = db.Column(db.DateTime, default=montreal_now)

    company = db.relationship('Company', backref=db.backref('subscription', uselist=False))


class LeakSession(db.Model):
    """
    Une session de vérification = un groupe d'emails vérifiés en même temps.
    Permet d'afficher les résultats de la dernière vérification séparément
    de l'historique complet.
    """
    __tablename__ = 'leak_sessions'

    id          = db.Column(db.Integer, primary_key=True)
    company_id  = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    emails_verifies = db.Column(db.Text)   # JSON liste des emails vérifiés
    nb_emails   = db.Column(db.Integer, default=0)
    nb_fuites   = db.Column(db.Integer, default=0)
    nb_propres  = db.Column(db.Integer, default=0)
    created_at  = db.Column(db.DateTime, default=montreal_now)

    # Alertes liées à cette session
    alertes = db.relationship('LeakAlert', backref='session', lazy=True,
                               foreign_keys='LeakAlert.session_id')


# Ajouter session_id à LeakAlert via migration manuelle
# (SQLite ne supporte pas ALTER COLUMN, on ajoute dans le modèle)
