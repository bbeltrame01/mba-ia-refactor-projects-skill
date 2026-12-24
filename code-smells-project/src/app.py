import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.database.connection import close_db, init_db
from src.middlewares.error_handler import register_error_handlers
from src.routes.routes import register_routes


def create_app():
    """Composition root: configuração, banco, rotas e tratamento de erros."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config["SECRET_KEY"] = Settings.SECRET_KEY
    app.config["DEBUG"] = Settings.DEBUG
    CORS(app)

    init_db()
    app.teardown_appcontext(close_db)
    register_routes(app)
    register_error_handlers(app)
    return app
