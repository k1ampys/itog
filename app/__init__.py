from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")
    db.init_app(app)

    # Импортируем модели здесь, чтобы избежать циклических импортов
    with app.app_context():
        from app import models

    @app.route("/")
    def index():
        return render_template("index.html")

    return app