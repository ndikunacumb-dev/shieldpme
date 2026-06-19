from flask import Blueprint, render_template
from flask_login import login_required

faq_bp = Blueprint('faq', __name__, url_prefix='/aide')

@faq_bp.route('/')
@login_required
def index():
    return render_template('faq/index.html')
