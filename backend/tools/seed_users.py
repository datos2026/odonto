import sys
import os

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app import app
from models import User, db
from werkzeug.security import generate_password_hash

DEFAULT_USERS = [
    {"nombre": "admin", "password": "admin123", "nivel": 2},
    {"nombre": "operador", "password": "operador123", "nivel": 1},
]


def seed_users():
    with app.app_context():
        db.create_all()
        created = []
        for u in DEFAULT_USERS:
            existing = User.query.filter_by(nombre=u["nombre"]).first()
            if existing:
                print(f"Usuario '{u['nombre']}' ya existe, se omite")
                continue
            user = User(
                nombre=u["nombre"],
                password_hash=generate_password_hash(u["password"]),
                nivel=u["nivel"],
            )
            db.session.add(user)
            created.append(u["nombre"])
        if created:
            db.session.commit()
            print(f"Usuarios creados: {', '.join(created)}")
        else:
            print("No se creo ningun usuario nuevo")

        print("\nUsuarios en la base de datos:")
        for user in User.query.all():
            print(f"  - {user.nombre} (nivel {user.nivel})")


if __name__ == "__main__":
    seed_users()
