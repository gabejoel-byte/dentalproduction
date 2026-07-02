from flask import Blueprint, jsonify, request

from services.db import get_db, get_settings_dict

bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@bp.get("")
def get_settings():
    db = get_db()
    return jsonify(get_settings_dict(db))


@bp.put("")
def update_settings():
    data = request.get_json(force=True)
    db = get_db()
    for key, value in data.items():
        db.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
    db.commit()
    return jsonify(get_settings_dict(db))
