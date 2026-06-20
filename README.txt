FITCONTROL GYM - VERSIÓN FUNCIONAL CON FLASK

Esta versión ya no es solo visual. Es una aplicación web funcional hecha con:
- Python
- Flask
- HTML
- CSS
- JSON para guardar datos

FUNCIONES PRINCIPALES

CLIENTE:
- Crear cuenta
- Iniciar sesión
- Editar perfil
- Ver coaches registrados
- Buscar coaches por nombre o especialidad
- Ordenar por mejor calificación
- Ver horarios de coaches
- Reservar una cita con un coach
- Cancelar reservas
- Calificar coaches del 1 al 5
- Dejar comentarios
- Ver rutinas asignadas

COACH:
- Crear cuenta
- Iniciar sesión
- Editar perfil
- Registrar horario semanal
- Marcar días como No disponible
- Ver reservas recibidas
- Ver calificaciones y comentarios
- Asignar rutinas a clientes
- Cambiar contraseña

ADMINISTRADOR:
- Usuario: admin
- Contraseña: admin123
- Ver clientes
- Ver coaches
- Ver reservas
- Ver total de calificaciones
- Actualizar estado de pago de clientes
- Cambiar estado de reservas
- Eliminar clientes o coaches

ARCHIVOS IMPORTANTES:
- app.py
- requirements.txt
- templates/
- static/
- data/

CÓMO EJECUTARLO:

1. Descomprime el archivo ZIP.

2. Abre la terminal o consola dentro de la carpeta del proyecto.

3. Instala Flask:
   pip install -r requirements.txt

4. Ejecuta el programa:
   python app.py

5. Abre el navegador y entra a:
   http://127.0.0.1:5000

NOTA:
Los datos se guardan en la carpeta data:
- clientes.json
- coaches.json
- reservas.json

Mientras no borres esos archivos, la información registrada se mantiene.


ACTUALIZACIÓN PARA USAR EN RED LOCAL

Esta versión fue editada para que otros dispositivos conectados al mismo WiFi puedan acceder.

CÓMO EJECUTAR:

1. Abre Visual Studio Code.
2. Abre la carpeta gym_flask_funcional_red.
3. Abre una terminal.
4. Instala los requisitos si aún no lo hiciste:
   python -m pip install -r requirements.txt

5. Ejecuta:
   python app.py

6. En tu computadora puedes abrir:
   http://127.0.0.1:5000

7. Para que otras personas entren desde la misma red WiFi:
   - En la terminal escribe:
     ipconfig

   - Busca:
     Dirección IPv4

   - Si tu IP aparece, por ejemplo, como:
     192.168.1.25

   - Entonces los demás deben entrar a:
     http://192.168.1.25:5000

IMPORTANTE:
- Los otros dispositivos deben estar conectados al mismo WiFi.
- Si Windows pregunta por permisos de firewall, permite el acceso en redes privadas.
- Esta opción no publica la página en internet. Solo permite acceso dentro de la misma red.
- Para subirla a internet, se necesita una plataforma como Render, Railway o PythonAnywhere.

ADMINISTRADOR:
Usuario: admin
Contraseña: admin123

Puedes cambiar estos datos dentro del archivo app.py, en estas líneas:

ADMIN_USUARIO = "admin"
ADMIN_PASSWORD = "admin123"
