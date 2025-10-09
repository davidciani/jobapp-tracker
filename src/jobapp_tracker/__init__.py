import toml
from flask import Flask


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_file(
        "config_debug.toml", load=toml.load
    )  # Load config from src/config.py

    # Import and register blueprints here
    from jobapp_tracker.views import main_bp

    app.register_blueprint(main_bp)

    return app
