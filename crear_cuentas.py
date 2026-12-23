import getpass
from app import app, db, Usuario
from werkzeug.security import generate_password_hash

def crear(rol):
    nombre = input(f"Nombre de usuario para {rol}: ").strip()
    clave = getpass.getpass("Contraseña: ")
    with app.app_context():
        if Usuario.query.filter_by(username=nombre).first():
            print("Ese usuario ya existe.")
            return
        db.session.add(Usuario(username=nombre, password_hash=generate_password_hash(clave),
                               role=rol, is_approved=True))
        db.session.commit()
        print(f"Cuenta '{nombre}' creada como {rol}.")

with app.app_context():
    print("Conectado a:", db.engine.dialect.name)
crear('owner')     # la dueña
crear('creator')   # la creadora