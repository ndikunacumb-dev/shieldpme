import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY              = os.getenv('FLASK_SECRET_KEY', 'dev-secret-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///shieldpme.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ANTHROPIC_API_KEY       = os.getenv('ANTHROPIC_API_KEY', '')
    HIBP_API_KEY            = os.getenv('HIBP_API_KEY', '')
    SENDGRID_API_KEY        = os.getenv('SENDGRID_API_KEY', '')
    GMAIL_ADDRESS = os.getenv('GMAIL_ADDRESS', '')
    GMAIL_APP_PASSWORD = os.getenv('GMAIL_APP_PASSWORD', '')
    STRIPE_SECRET_KEY       = os.getenv('STRIPE_SECRET_KEY', 'STRIPE_KEY_NOT_CONFIGURED')
    STRIPE_PUBLISHABLE_KEY  = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
    STRIPE_WEBHOOK_SECRET   = os.getenv('STRIPE_WEBHOOK_SECRET', '')
    BASE_URL                = os.getenv('BASE_URL', 'http://localhost:5000')

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production':  ProductionConfig,
    'default':     DevelopmentConfig
}
