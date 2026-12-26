"""Copia los datos de tu computadora (instance/database.db) a una base de datos Postgres en internet.

Uso (en la carpeta donde está app.py):   python subir_datos.py
No borra ni cambia tus datos. Solo escribe en la base de internet si está vacía.
"""
import os
import sys

os.environ.pop('DATABASE_URL', None)     # primero se lee la base de tu computadora

BASE = os.path.abspath(os.path.dirname(__file__))
LOCAL = os.path.join(BASE, 'instance', 'database.db')
if not os.path.exists(LOCAL):
    sys.exit('No encontré instance/database.db. Copia este archivo en la carpeta donde usas tu página.')

from sqlalchemy import create_engine, func, select, text

from app import app, db

url = input('Pega el enlace de conexión de Neon y presiona Enter:\n').strip().strip('"\'')
if url.startswith('postgres://'):
    url = url.replace('postgres://', 'postgresql://', 1)
if not url.startswith('postgresql://'):
    sys.exit('El enlace debe empezar con postgresql://')
destino = create_engine(url.replace('postgresql://', 'postgresql+psycopg://', 1))

with app.app_context():
    tablas = db.metadata.sorted_tables
    datos = {t.name: [dict(f) for f in db.session.execute(select(t)).mappings()] for t in tablas}

# filas que quedaron apuntando a algo ya borrado (Postgres no las acepta)
usuarios = {f['id'] for f in datos['usuario']}
chats = {f['id'] for f in datos['match']}
for f in datos['personaje']:
    if f['usuario_id'] not in usuarios:
        f['usuario_id'] = None
datos['solicitud'] = [f for f in datos['solicitud'] if f['usuario_id'] in usuarios]
datos['mensaje'] = [f for f in datos['mensaje'] if f['match_id'] in chats]

db.metadata.create_all(destino)
with destino.begin() as con:             # todo o nada: si algo falla, no se guarda a medias
    for t in tablas:
        if con.execute(select(func.count()).select_from(t)).scalar():
            sys.exit(f'La base de internet ya tiene datos (tabla {t.name}). No copié nada.')
    for t in tablas:
        if datos[t.name]:
            con.execute(t.insert(), datos[t.name])
        if 'id' in t.c and t.c.id.type.python_type is int:   # para que las cuentas nuevas sigan la numeración
            con.execute(text(
                f"SELECT setval(pg_get_serial_sequence('\"{t.name}\"', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM \"{t.name}\"), 0) + 1, false)"))
        print(f'{t.name}: {len(datos[t.name])} copiados')
print('¡Listo! Tus datos ya están en internet.')
