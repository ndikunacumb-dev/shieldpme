"""
Script à exécuter UNE SEULE FOIS pour créer ton compte administrateur.
    python creer_admin.py
Supprime ce fichier après utilisation.
"""
from app import app
from database.models import db, Admin, Company
import bcrypt

ADMIN_EMAIL    = "admin@shieldpme.ca"
ADMIN_PASSWORD = "MotDePasseAdmin2026!"
ADMIN_NOM      = "Administrateur"

with app.app_context():
    db.create_all()
    if Company.query.filter_by(email=ADMIN_EMAIL).first():
        print(f"⚠️  Email déjà dans la table companies. Choisissez un autre email.")
        exit(1)
    existant = Admin.query.filter_by(email=ADMIN_EMAIL).first()
    if existant:
        print(f"ℹ️  Admin déjà créé : {ADMIN_EMAIL}")
    else:
        hashed = bcrypt.hashpw(ADMIN_PASSWORD.encode(), bcrypt.gensalt(12)).decode()
        db.session.add(Admin(name=ADMIN_NOM, email=ADMIN_EMAIL, password_hash=hashed))
        db.session.commit()
        print(f"✅ Admin créé dans la table 'admins'")
        print(f"   Email        : {ADMIN_EMAIL}")
        print(f"   Mot de passe : {ADMIN_PASSWORD}")
        print(f"   URL admin    : http://localhost:5000/admin")
        print(f"\n⚠️  Supprimez ce fichier !")
