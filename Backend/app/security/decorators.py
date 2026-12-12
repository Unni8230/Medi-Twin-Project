from functools import wraps

from flask_jwt_extended import get_jwt_identity, jwt_required

from app.errors import api_error
from app.extensions import db
from app.models.user import User


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user = db.session.get(User, get_jwt_identity())
            if user is None or not user.is_active:
                return api_error("unauthorized", "Authentication is required.", 401)
            if user.role not in roles:
                return api_error("forbidden", "You do not have access to this resource.", 403)
            return view(*args, **kwargs)

        return wrapper

    return decorator
