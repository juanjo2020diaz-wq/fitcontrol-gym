from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import json
import os
import uuid

app = Flask(__name__)

# Clave interna de seguridad de Flask.
# Puedes cambiar este texto por cualquier frase larga y difícil de adivinar.
app.secret_key = "fitcontrol_gym_clave_segura_2026"

# Credenciales del administrador.
# Puedes cambiarlas si vas a compartir el sistema con otras personas.
ADMIN_USUARIO = "admin"
ADMIN_PASSWORD = "admin123"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

CLIENTES_FILE = os.path.join(DATA_DIR, "clientes.json")
COACHES_FILE = os.path.join(DATA_DIR, "coaches.json")
RESERVAS_FILE = os.path.join(DATA_DIR, "reservas.json")

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MEMBRESIAS = ["Básico", "Premium", "Mensual", "Trimestral", "Anual"]
ESTADOS_PAGO = ["Pagado", "Pendiente", "Vencido"]


# =========================
# FUNCIONES DE ARCHIVOS JSON
# =========================

def asegurar_archivos():
    os.makedirs(DATA_DIR, exist_ok=True)

    for archivo, valor_inicial in [
        (CLIENTES_FILE, {}),
        (COACHES_FILE, {}),
        (RESERVAS_FILE, [])
    ]:
        if not os.path.exists(archivo):
            guardar_json(archivo, valor_inicial)


def cargar_json(archivo, defecto):
    try:
        with open(archivo, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return defecto


def guardar_json(archivo, datos):
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=4, ensure_ascii=False)


def cargar_clientes():
    return cargar_json(CLIENTES_FILE, {})


def guardar_clientes(clientes):
    guardar_json(CLIENTES_FILE, clientes)


def cargar_coaches():
    return cargar_json(COACHES_FILE, {})


def guardar_coaches(coaches):
    guardar_json(COACHES_FILE, coaches)


def cargar_reservas():
    return cargar_json(RESERVAS_FILE, [])


def guardar_reservas(reservas):
    guardar_json(RESERVAS_FILE, reservas)


# =========================
# FUNCIONES DE APOYO
# =========================

def promedio_calificaciones(calificaciones):
    if not calificaciones:
        return 0
    return sum(c["puntos"] for c in calificaciones) / len(calificaciones)


def estrellas(promedio):
    if promedio == 0:
        return "Sin calificaciones"
    llenas = round(promedio)
    vacias = 5 - llenas
    return "★" * llenas + "☆" * vacias


def fecha_actual():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


@app.context_processor
def utilidades_globales():
    return {
        "promedio_calificaciones": promedio_calificaciones,
        "estrellas": estrellas,
        "DIAS": DIAS,
        "MEMBRESIAS": MEMBRESIAS,
        "ESTADOS_PAGO": ESTADOS_PAGO
    }


def usuario_actual():
    return session.get("usuario")


def tipo_actual():
    return session.get("tipo")


def login_requerido(tipo=None):
    def decorador(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "usuario" not in session or "tipo" not in session:
                flash("Primero debes iniciar sesión.", "warning")
                return redirect(url_for("inicio"))

            if tipo is not None and session.get("tipo") != tipo:
                flash("No tienes permiso para entrar a esta sección.", "danger")
                return redirect(url_for("inicio"))

            return func(*args, **kwargs)
        return wrapper
    return decorador


# =========================
# RUTAS GENERALES
# =========================

@app.route("/")
def inicio():
    coaches = cargar_coaches()
    total_coaches = len(coaches)
    total_clientes = len(cargar_clientes())
    total_reservas = len([r for r in cargar_reservas() if r.get("estado") == "Activa"])

    ranking = sorted(
        coaches.items(),
        key=lambda item: promedio_calificaciones(item[1].get("calificaciones", [])),
        reverse=True
    )[:3]

    return render_template(
        "inicio.html",
        total_coaches=total_coaches,
        total_clientes=total_clientes,
        total_reservas=total_reservas,
        ranking=ranking
    )


@app.route("/registro/<tipo>", methods=["GET", "POST"])
def registro(tipo):
    if tipo not in ["cliente", "coach"]:
        flash("Tipo de usuario inválido.", "danger")
        return redirect(url_for("inicio"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "").strip()
        confirmar = request.form.get("confirmar", "").strip()

        if not usuario or not password:
            flash("El usuario y la contraseña son obligatorios.", "warning")
            return redirect(url_for("registro", tipo=tipo))

        if len(password) < 6:
            flash("La contraseña debe tener como mínimo 6 caracteres.", "warning")
            return redirect(url_for("registro", tipo=tipo))

        if password != confirmar:
            flash("Las contraseñas no coinciden.", "warning")
            return redirect(url_for("registro", tipo=tipo))

        clientes = cargar_clientes()
        coaches = cargar_coaches()

        if usuario in clientes or usuario in coaches or usuario == "admin":
            flash("Ese nombre de usuario ya existe.", "warning")
            return redirect(url_for("registro", tipo=tipo))

        password_hash = generate_password_hash(password)

        if tipo == "cliente":
            clientes[usuario] = {
                "password_hash": password_hash,
                "perfil": {
                    "nombre": "",
                    "edad": "",
                    "peso": "",
                    "altura": "",
                    "objetivo": "",
                    "membresia": "Básico",
                    "pago": "Pendiente"
                }
            }
            guardar_clientes(clientes)
        else:
            coaches[usuario] = {
                "password_hash": password_hash,
                "perfil": {
                    "nombre": "",
                    "edad": "",
                    "especialidad": "",
                    "experiencia": "",
                    "descripcion": ""
                },
                "horario": {dia: "No disponible" for dia in DIAS},
                "calificaciones": [],
                "rutinas": {}
            }
            guardar_coaches(coaches)

        flash("Cuenta creada correctamente. Ahora puedes iniciar sesión.", "success")
        return redirect(url_for("login", tipo=tipo))

    return render_template("registro.html", tipo=tipo)


@app.route("/login/<tipo>", methods=["GET", "POST"])
def login(tipo):
    if tipo not in ["cliente", "coach", "admin"]:
        flash("Tipo de usuario inválido.", "danger")
        return redirect(url_for("inicio"))

    clave_intentos = f"intentos_{tipo}"

    if clave_intentos not in session:
        session[clave_intentos] = 0

    if session[clave_intentos] >= 3:
        flash("Has superado los 3 intentos. Cierra y vuelve a abrir el navegador para intentarlo nuevamente.", "danger")
        return render_template("login.html", tipo=tipo, bloqueado=True)

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "").strip()

        acceso_correcto = False

        if tipo == "admin":
            acceso_correcto = usuario == ADMIN_USUARIO and password == ADMIN_PASSWORD
        elif tipo == "cliente":
            clientes = cargar_clientes()
            acceso_correcto = usuario in clientes and check_password_hash(clientes[usuario]["password_hash"], password)
        elif tipo == "coach":
            coaches = cargar_coaches()
            acceso_correcto = usuario in coaches and check_password_hash(coaches[usuario]["password_hash"], password)

        if acceso_correcto:
            session.clear()
            session["usuario"] = usuario
            session["tipo"] = tipo
            flash(f"Bienvenido(a), {usuario}.", "success")

            if tipo == "cliente":
                return redirect(url_for("panel_cliente"))
            if tipo == "coach":
                return redirect(url_for("panel_coach"))
            return redirect(url_for("panel_admin"))

        session[clave_intentos] += 1
        restantes = 3 - session[clave_intentos]
        flash(f"Usuario o contraseña incorrectos. Te quedan {restantes} intento(s).", "danger")

    return render_template("login.html", tipo=tipo, bloqueado=False)


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("inicio"))


# =========================
# CLIENTE
# =========================

@app.route("/cliente")
@login_requerido("cliente")
def panel_cliente():
    coaches = cargar_coaches()
    busqueda = request.args.get("busqueda", "").strip().lower()
    especialidad = request.args.get("especialidad", "").strip().lower()
    ordenar = request.args.get("ordenar", "")

    resultados = []

    for usuario, datos in coaches.items():
        perfil = datos.get("perfil", {})
        nombre = perfil.get("nombre", "")
        esp = perfil.get("especialidad", "")

        coincide_busqueda = (
            not busqueda
            or busqueda in usuario.lower()
            or busqueda in nombre.lower()
            or busqueda in esp.lower()
        )

        coincide_especialidad = not especialidad or especialidad in esp.lower()

        if coincide_busqueda and coincide_especialidad:
            resultados.append((usuario, datos))

    if ordenar == "ranking":
        resultados.sort(
            key=lambda item: promedio_calificaciones(item[1].get("calificaciones", [])),
            reverse=True
        )

    return render_template("cliente_panel.html", coaches=resultados)


@app.route("/cliente/perfil", methods=["GET", "POST"])
@login_requerido("cliente")
def perfil_cliente():
    clientes = cargar_clientes()
    usuario = usuario_actual()

    if request.method == "POST":
        perfil = clientes[usuario].get("perfil", {})
        perfil["nombre"] = request.form.get("nombre", "").strip()
        perfil["edad"] = request.form.get("edad", "").strip()
        perfil["peso"] = request.form.get("peso", "").strip()
        perfil["altura"] = request.form.get("altura", "").strip()
        perfil["objetivo"] = request.form.get("objetivo", "").strip()
        perfil["membresia"] = request.form.get("membresia", "Básico")
        clientes[usuario]["perfil"] = perfil
        guardar_clientes(clientes)
        flash("Perfil actualizado correctamente.", "success")
        return redirect(url_for("perfil_cliente"))

    return render_template("cliente_perfil.html", cliente=clientes[usuario])


@app.route("/cliente/reservar/<coach>", methods=["GET", "POST"])
@login_requerido("cliente")
def reservar(coach):
    coaches = cargar_coaches()

    if coach not in coaches:
        flash("El coach seleccionado no existe.", "danger")
        return redirect(url_for("panel_cliente"))

    if request.method == "POST":
        dia = request.form.get("dia", "").strip()
        hora = request.form.get("hora", "").strip()

        if dia not in DIAS or not hora:
            flash("Completa correctamente el día y la hora.", "warning")
            return redirect(url_for("reservar", coach=coach))

        horario_dia = coaches[coach].get("horario", {}).get(dia, "No disponible")

        if horario_dia == "No disponible":
            flash("El coach no está disponible ese día.", "warning")
            return redirect(url_for("reservar", coach=coach))

        reservas = cargar_reservas()

        duplicada = any(
            r.get("coach") == coach
            and r.get("dia") == dia
            and r.get("hora", "").lower() == hora.lower()
            and r.get("estado") == "Activa"
            for r in reservas
        )

        if duplicada:
            flash("Ese horario ya está reservado con este coach. Elige otro horario.", "danger")
            return redirect(url_for("reservar", coach=coach))

        nueva_reserva = {
            "id": str(uuid.uuid4()),
            "cliente": usuario_actual(),
            "coach": coach,
            "dia": dia,
            "hora": hora,
            "estado": "Activa",
            "fecha_creacion": fecha_actual()
        }

        reservas.append(nueva_reserva)
        guardar_reservas(reservas)

        flash("Reserva registrada correctamente.", "success")
        return redirect(url_for("mis_reservas_cliente"))

    return render_template("reservar.html", coach=coach, datos=coaches[coach])


@app.route("/cliente/reservas")
@login_requerido("cliente")
def mis_reservas_cliente():
    reservas = [
        r for r in cargar_reservas()
        if r.get("cliente") == usuario_actual()
    ]
    coaches = cargar_coaches()
    return render_template("cliente_reservas.html", reservas=reservas, coaches=coaches)


@app.route("/cliente/cancelar-reserva/<reserva_id>", methods=["POST"])
@login_requerido("cliente")
def cancelar_reserva(reserva_id):
    reservas = cargar_reservas()
    encontrado = False

    for reserva in reservas:
        if reserva.get("id") == reserva_id and reserva.get("cliente") == usuario_actual():
            reserva["estado"] = "Cancelada"
            encontrado = True
            break

    if encontrado:
        guardar_reservas(reservas)
        flash("Reserva cancelada correctamente.", "success")
    else:
        flash("No se encontró la reserva.", "danger")

    return redirect(url_for("mis_reservas_cliente"))


@app.route("/cliente/calificar/<coach>", methods=["POST"])
@login_requerido("cliente")
def calificar(coach):
    coaches = cargar_coaches()

    if coach not in coaches:
        flash("El coach no existe.", "danger")
        return redirect(url_for("panel_cliente"))

    try:
        puntos = int(request.form.get("puntos", "0"))
    except ValueError:
        puntos = 0

    comentario = request.form.get("comentario", "").strip()

    if puntos < 1 or puntos > 5:
        flash("La calificación debe ser del 1 al 5.", "warning")
        return redirect(url_for("panel_cliente"))

    coaches[coach].setdefault("calificaciones", []).append({
        "cliente": usuario_actual(),
        "puntos": puntos,
        "comentario": comentario,
        "fecha": fecha_actual()
    })

    guardar_coaches(coaches)
    flash("Calificación registrada correctamente.", "success")
    return redirect(url_for("panel_cliente"))


@app.route("/cliente/rutinas")
@login_requerido("cliente")
def rutinas_cliente():
    coaches = cargar_coaches()
    rutinas = []

    for coach, datos in coaches.items():
        rutinas_coach = datos.get("rutinas", {}).get(usuario_actual(), [])
        for rutina in rutinas_coach:
            rutina_copia = rutina.copy()
            rutina_copia["coach"] = coach
            rutinas.append(rutina_copia)

    return render_template("cliente_rutinas.html", rutinas=rutinas)


@app.route("/cliente/cambiar-password", methods=["GET", "POST"])
@login_requerido("cliente")
def cambiar_password_cliente():
    return cambiar_password("cliente")


# =========================
# COACH
# =========================

@app.route("/coach")
@login_requerido("coach")
def panel_coach():
    coaches = cargar_coaches()
    reservas = [
        r for r in cargar_reservas()
        if r.get("coach") == usuario_actual() and r.get("estado") == "Activa"
    ]
    datos = coaches[usuario_actual()]
    return render_template("coach_panel.html", datos=datos, reservas=reservas)


@app.route("/coach/perfil", methods=["GET", "POST"])
@login_requerido("coach")
def perfil_coach():
    coaches = cargar_coaches()
    usuario = usuario_actual()

    if request.method == "POST":
        perfil = coaches[usuario].get("perfil", {})
        perfil["nombre"] = request.form.get("nombre", "").strip()
        perfil["edad"] = request.form.get("edad", "").strip()
        perfil["especialidad"] = request.form.get("especialidad", "").strip()
        perfil["experiencia"] = request.form.get("experiencia", "").strip()
        perfil["descripcion"] = request.form.get("descripcion", "").strip()
        coaches[usuario]["perfil"] = perfil
        guardar_coaches(coaches)
        flash("Perfil actualizado correctamente.", "success")
        return redirect(url_for("perfil_coach"))

    return render_template("coach_perfil.html", coach=coaches[usuario])


@app.route("/coach/horario", methods=["GET", "POST"])
@login_requerido("coach")
def horario_coach():
    coaches = cargar_coaches()
    usuario = usuario_actual()

    if request.method == "POST":
        horario = {}

        for dia in DIAS:
            no_disponible = request.form.get(f"no_{dia}")
            texto = request.form.get(f"horario_{dia}", "").strip()

            if no_disponible:
                horario[dia] = "No disponible"
            else:
                horario[dia] = texto if texto else "No disponible"

        coaches[usuario]["horario"] = horario
        guardar_coaches(coaches)
        flash("Horario actualizado correctamente.", "success")
        return redirect(url_for("horario_coach"))

    return render_template("coach_horario.html", coach=coaches[usuario])


@app.route("/coach/reservas")
@login_requerido("coach")
def reservas_coach():
    reservas = [
        r for r in cargar_reservas()
        if r.get("coach") == usuario_actual()
    ]
    clientes = cargar_clientes()
    return render_template("coach_reservas.html", reservas=reservas, clientes=clientes)


@app.route("/coach/calificaciones")
@login_requerido("coach")
def calificaciones_coach():
    coaches = cargar_coaches()
    calificaciones = coaches[usuario_actual()].get("calificaciones", [])
    return render_template("coach_calificaciones.html", calificaciones=calificaciones)


@app.route("/coach/rutinas", methods=["GET", "POST"])
@login_requerido("coach")
def asignar_rutina():
    clientes = cargar_clientes()
    coaches = cargar_coaches()
    coach = usuario_actual()

    if request.method == "POST":
        cliente = request.form.get("cliente", "").strip()
        titulo = request.form.get("titulo", "").strip()
        descripcion = request.form.get("descripcion", "").strip()

        if cliente not in clientes:
            flash("Selecciona un cliente válido.", "warning")
            return redirect(url_for("asignar_rutina"))

        if not titulo or not descripcion:
            flash("Completa el título y la descripción de la rutina.", "warning")
            return redirect(url_for("asignar_rutina"))

        coaches[coach].setdefault("rutinas", {}).setdefault(cliente, []).append({
            "titulo": titulo,
            "descripcion": descripcion,
            "fecha": fecha_actual()
        })

        guardar_coaches(coaches)
        flash("Rutina asignada correctamente.", "success")
        return redirect(url_for("asignar_rutina"))

    rutinas = coaches[coach].get("rutinas", {})
    return render_template("coach_rutinas.html", clientes=clientes, rutinas=rutinas)


@app.route("/coach/cambiar-password", methods=["GET", "POST"])
@login_requerido("coach")
def cambiar_password_coach():
    return cambiar_password("coach")


# =========================
# CAMBIAR CONTRASEÑA
# =========================

def cambiar_password(tipo):
    archivo_usuarios = cargar_clientes() if tipo == "cliente" else cargar_coaches()
    usuario = usuario_actual()

    if request.method == "POST":
        actual = request.form.get("actual", "")
        nueva = request.form.get("nueva", "")
        confirmar = request.form.get("confirmar", "")

        if not check_password_hash(archivo_usuarios[usuario]["password_hash"], actual):
            flash("La contraseña actual es incorrecta.", "danger")
            return redirect(request.path)

        if len(nueva) < 6:
            flash("La nueva contraseña debe tener al menos 6 caracteres.", "warning")
            return redirect(request.path)

        if nueva != confirmar:
            flash("Las nuevas contraseñas no coinciden.", "warning")
            return redirect(request.path)

        archivo_usuarios[usuario]["password_hash"] = generate_password_hash(nueva)

        if tipo == "cliente":
            guardar_clientes(archivo_usuarios)
        else:
            guardar_coaches(archivo_usuarios)

        flash("Contraseña actualizada correctamente.", "success")
        return redirect(url_for("panel_cliente" if tipo == "cliente" else "panel_coach"))

    return render_template("cambiar_password.html", tipo=tipo)


# =========================
# ADMINISTRADOR
# =========================

@app.route("/admin")
@login_requerido("admin")
def panel_admin():
    clientes = cargar_clientes()
    coaches = cargar_coaches()
    reservas = cargar_reservas()

    total_calificaciones = sum(len(c.get("calificaciones", [])) for c in coaches.values())

    return render_template(
        "admin_panel.html",
        clientes=clientes,
        coaches=coaches,
        reservas=reservas,
        total_calificaciones=total_calificaciones
    )


@app.route("/admin/pago/<cliente>", methods=["POST"])
@login_requerido("admin")
def actualizar_pago(cliente):
    clientes = cargar_clientes()

    if cliente not in clientes:
        flash("Cliente no encontrado.", "danger")
        return redirect(url_for("panel_admin"))

    nuevo_estado = request.form.get("pago", "Pendiente")

    if nuevo_estado not in ESTADOS_PAGO:
        nuevo_estado = "Pendiente"

    clientes[cliente].setdefault("perfil", {})["pago"] = nuevo_estado
    guardar_clientes(clientes)

    flash("Estado de pago actualizado.", "success")
    return redirect(url_for("panel_admin"))


@app.route("/admin/eliminar/<tipo>/<usuario>", methods=["POST"])
@login_requerido("admin")
def eliminar_usuario(tipo, usuario):
    if tipo == "cliente":
        clientes = cargar_clientes()
        if usuario in clientes:
            del clientes[usuario]
            guardar_clientes(clientes)

            reservas = cargar_reservas()
            reservas = [r for r in reservas if r.get("cliente") != usuario]
            guardar_reservas(reservas)

            flash("Cliente eliminado correctamente.", "success")
    elif tipo == "coach":
        coaches = cargar_coaches()
        if usuario in coaches:
            del coaches[usuario]
            guardar_coaches(coaches)

            reservas = cargar_reservas()
            reservas = [r for r in reservas if r.get("coach") != usuario]
            guardar_reservas(reservas)

            flash("Coach eliminado correctamente.", "success")
    else:
        flash("Tipo de usuario inválido.", "danger")

    return redirect(url_for("panel_admin"))


@app.route("/admin/reserva/cambiar/<reserva_id>", methods=["POST"])
@login_requerido("admin")
def cambiar_estado_reserva(reserva_id):
    reservas = cargar_reservas()
    nuevo_estado = request.form.get("estado", "Activa")

    for reserva in reservas:
        if reserva.get("id") == reserva_id:
            reserva["estado"] = nuevo_estado
            break

    guardar_reservas(reservas)
    flash("Estado de reserva actualizado.", "success")
    return redirect(url_for("panel_admin"))


# =========================
# EJECUCIÓN
# =========================

asegurar_archivos()

if __name__ == "__main__":
    # host="0.0.0.0" permite que otros dispositivos de tu misma red WiFi puedan acceder.
    # debug=False es más seguro cuando otras personas van a entrar al sistema.
    app.run(host="0.0.0.0", port=5000, debug=False)
