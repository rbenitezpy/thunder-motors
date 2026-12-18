
from flask import Flask, render_template
from pathlib import Path
import sqlite3

app = Flask(__name__)

# Base de datos local de THUNDER MOTORS
BASE_DIR = Path(__file__).resolve().parent
CARPETA_DATOS = BASE_DIR / "instance"
CARPETA_DATOS.mkdir(exist_ok=True)

DATABASE = CARPETA_DATOS / "thunder_motors.db"


def conectar_db():
    conexion = sqlite3.connect(DATABASE)
    conexion.row_factory = sqlite3.Row
    return conexion


def inicializar_db():
    conexion = conectar_db()

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE,
            nombre TEXT NOT NULL,
            marca TEXT,
            categoria TEXT NOT NULL,
            descripcion TEXT,
            precio INTEGER NOT NULL DEFAULT 0,
            stock INTEGER NOT NULL DEFAULT 0,
            imagen TEXT,
            activo INTEGER NOT NULL DEFAULT 1,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conexion.commit()
    conexion.close()


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/catalogo")
def catalogo():
    conexion = conectar_db()

    productos = conexion.execute("""
        SELECT *
        FROM productos
        WHERE activo = 1
        ORDER BY nombre ASC
    """).fetchall()

    conexion.close()

    return {
        "total": len(productos),
        "productos": [dict(producto) for producto in productos]
    }


# Crear la base de datos al iniciar la aplicación
inicializar_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
