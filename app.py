
from flask import Flask, render_template, request, redirect, session
from pathlib import Path
import sqlite3
import secrets

app = Flask(__name__)

# Base de datos local de THUNDER MOTORS
BASE_DIR = Path(__file__).resolve().parent
CARPETA_DATOS = BASE_DIR / "instance"
CARPETA_DATOS.mkdir(exist_ok=True)

DATABASE = CARPETA_DATOS / "thunder_motors.db"
ARCHIVO_CLAVE = CARPETA_DATOS / "secret_key.txt"
ARCHIVO_PASSWORD = CARPETA_DATOS / "admin_password.txt"

# Crear una clave privada persistente para las sesiones
if not ARCHIVO_CLAVE.exists():
    ARCHIVO_CLAVE.write_text(secrets.token_hex(32))

app.secret_key = ARCHIVO_CLAVE.read_text().strip()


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


@app.route("/admin")
def admin():
    if not session.get("administrador"):
        return render_template(
            "admin.html",
            sesion_activa=False,
            error=None
        )

    conexion = conectar_db()
    productos = conexion.execute("""
        SELECT *
        FROM productos
        ORDER BY nombre ASC
    """).fetchall()
    conexion.close()

    return render_template(
        "admin.html",
        sesion_activa=True,
        productos=productos,
        mensaje=request.args.get("mensaje")
    )


@app.route("/admin/login", methods=["POST"])
def admin_login():
    if not ARCHIVO_PASSWORD.exists():
        return render_template(
            "admin.html",
            sesion_activa=False,
            error="Falta configurar la contraseña de administrador."
        )

    password_correcta = ARCHIVO_PASSWORD.read_text().strip()
    password_ingresada = request.form.get("password", "")

    if password_correcta and secrets.compare_digest(
        password_ingresada, password_correcta
    ):
        session.clear()
        session["administrador"] = True
        return redirect("/admin")

    return render_template(
        "admin.html",
        sesion_activa=False,
        error="La contraseña ingresada es incorrecta."
    )


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect("/admin")


@app.route("/admin/producto/guardar", methods=["POST"])
def guardar_producto():
    if not session.get("administrador"):
        return redirect("/admin")

    codigo = request.form.get("codigo", "").strip() or None
    nombre = request.form.get("nombre", "").strip()
    marca = request.form.get("marca", "").strip()
    categoria = request.form.get("categoria", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    imagen = request.form.get("imagen", "").strip()

    try:
        precio = int(request.form.get("precio", "0"))
        stock = int(request.form.get("stock", "0"))
    except ValueError:
        return redirect("/admin?mensaje=Precio%20o%20stock%20inv%C3%A1lido")

    if not nombre or not categoria or precio < 0 or stock < 0:
        return redirect("/admin?mensaje=Revis%C3%A1%20los%20datos%20obligatorios")

    conexion = conectar_db()

    try:
        conexion.execute("""
            INSERT INTO productos
            (codigo, nombre, marca, categoria, descripcion,
             precio, stock, imagen)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            codigo, nombre, marca, categoria, descripcion,
            precio, stock, imagen
        ))

        conexion.commit()

    except sqlite3.IntegrityError:
        conexion.close()
        return redirect("/admin?mensaje=Ese%20c%C3%B3digo%20ya%20existe")

    conexion.close()
    return redirect("/admin?mensaje=Producto%20guardado%20correctamente")


@app.route("/admin/producto/editar/<int:producto_id>", methods=["POST"])
def editar_producto(producto_id):
    if not session.get("administrador"):
        return redirect("/admin")

    codigo = request.form.get("codigo", "").strip() or None
    nombre = request.form.get("nombre", "").strip()
    marca = request.form.get("marca", "").strip()
    categoria = request.form.get("categoria", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    imagen = request.form.get("imagen", "").strip()

    try:
        precio = int(request.form.get("precio", "0"))
        stock = int(request.form.get("stock", "0"))
    except ValueError:
        return redirect("/admin?mensaje=Precio%20o%20stock%20inv%C3%A1lido")

    if not nombre or not categoria or precio < 0 or stock < 0:
        return redirect("/admin?mensaje=Revis%C3%A1%20los%20datos")

    conexion = conectar_db()

    try:
        resultado = conexion.execute("""
            UPDATE productos
            SET codigo=?, nombre=?, marca=?, categoria=?,
                descripcion=?, precio=?, stock=?, imagen=?
            WHERE id=?
        """, (
            codigo, nombre, marca, categoria, descripcion,
            precio, stock, imagen, producto_id
        ))

        if resultado.rowcount == 0:
            conexion.close()
            return redirect("/admin?mensaje=Producto%20no%20encontrado")

        conexion.commit()

    except sqlite3.IntegrityError:
        conexion.close()
        return redirect("/admin?mensaje=Ese%20c%C3%B3digo%20ya%20existe")

    conexion.close()
    return redirect("/admin?mensaje=Producto%20actualizado%20correctamente")

# Crear la base de datos al iniciar la aplicación
inicializar_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
