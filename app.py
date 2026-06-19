from flask import Flask
from flask_login import LoginManager
from database.models import db, Admin, Company
from database.timezone import to_montreal
from config import config
import os, json


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    db.init_app(app)

    # Filtre Jinja2 heure Montréal
    @app.template_filter('mtl')
    def filtre_montreal(dt, format='%d/%m/%Y à %H:%M'):
        if dt is None: return '—'
        return to_montreal(dt).strftime(format)

    # Filtre fromjson pour les templates
    @app.template_filter('fromjson')
    def filtre_fromjson(s):
        if not s: return []
        try: return json.loads(s)
        except: return []

    # Context processors
    @app.context_processor
    def inject_config():
        return {'config': app.config}

    # i18n
    from modules.i18n import init_app as init_i18n
    init_i18n(app)

    # Flask-Login
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Veuillez vous connecter.'
    login_manager.login_message_category = 'warning'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str):
        if user_id.startswith('a_'):
            return Admin.query.get(int(user_id[2:]))
        elif user_id.startswith('c_'):
            return Company.query.get(int(user_id[2:]))
        return None

    # Blueprints
    from routes.landing    import landing_bp
    from routes.auth       import auth_bp
    from routes.dashboard  import dashboard_bp
    from routes.audit      import audit_bp
    from routes.phishing   import phishing_bp
    from routes.leaks      import leaks_bp
    from routes.compliance import compliance_bp
    from routes.logs       import logs_bp
    from routes.policy     import policy_bp
    from routes.profile    import profile_bp
    from routes.admin      import admin_bp
    from routes.export     import export_bp
    from routes.faq        import faq_bp
    from routes.billing    import billing_bp
    from routes.lang       import lang_bp

    for bp in [auth_bp, dashboard_bp, audit_bp, phishing_bp,
               leaks_bp, compliance_bp, logs_bp, policy_bp,
               profile_bp, admin_bp, export_bp, faq_bp,
               billing_bp, lang_bp, landing_bp]:
        app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app


app = create_app(os.getenv('FLASK_ENV', 'development'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
