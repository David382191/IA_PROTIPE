from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from datetime import datetime
import os
import psycopg2
from psycopg2 import Error
import ollama

app = Flask(__name__)

# ---------------- Funciones ---------------- #

def get_db():
    try:
        connection = psycopg2.connect(
            host="dpg-d5sm0dc9c44c739csnhg-a.oregon-postgres.render.com",
            port="5432",
            user="admin",
            password="x9Hw2ZP0vV0LN74kWwSXufApbqhbO2nO",
            dbname="chatbot_db_z5tb",
            sslmode="require"   # 🔑 ESTA LÍNEA
        )
        return connection

    except Error as e:
        print(f"Error al conectar a PostgreSQL: {e}")
        return None
####################################################################333
def obtener_conversacion():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT ID_CONVERSACION FROM CONVERSACION ORDER BY ID_CONVERSACION DESC LIMIT 1")
    fila = cursor.fetchone()
    if fila:
        id_conv = fila[0]
    else:
        cursor.execute("INSERT INTO CONVERSACION (usuario, fecha_hora) VALUES (%s, %s) RETURNING ID_CONVERSACION",
                       ("usuario_principal", datetime.now()))
        id_conv = cursor.fetchone()[0]
        conn.commit()
    cursor.close()
    conn.close()
    return id_conv
##########################################################################3
def guardar_mensaje(id_conv, remitente, contenido):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO MENSAJE (id_conversacion, remitente, contenido, fecha_hora) VALUES (%s, %s, %s, %s)",
        (id_conv, remitente, contenido, datetime.now())
    )
    conn.commit()
    cursor.close()
    conn.close()
#########################################################################
def buscar_palabra_clave(texto_usuario):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT respuesta_designada FROM PALABRA_CLAVE WHERE palabra ILIKE %s LIMIT 1;"
    cursor.execute(query, (f"%{texto_usuario}%",))
    resultado = cursor.fetchone()
    cursor.close()
    conn.close()
    if resultado:
        return resultado[0]
    return None

# ---------------- Endpoint ---------------- #

@app.route("/bot", methods=["POST"])
def whatsapp_bot():
    mensaje_usuario = request.form.get("Body", "").strip()

    # Obtener conversación
    id_conv = obtener_conversacion()

    # Guardar mensaje del usuario
    guardar_mensaje(id_conv, "usuario", mensaje_usuario)

    # Buscar palabra clave
    respuesta = buscar_palabra_clave(mensaje_usuario)

    # Si no hay palabra clave → IA
    if not respuesta:
        respuesta = responder_con_llama(mensaje_usuario)

    # Guardar respuesta del bot
    guardar_mensaje(id_conv, "bot", respuesta)

    # Responder a Twilio
    resp = MessagingResponse()
    resp.message(respuesta)

    return str(resp)

#############################################################################
def responder_con_llama(texto):
    respuesta = ollama.chat(
        model="llama3.2:1b",
        messages=[{"role": "user", "content": texto}]
    )
    # Para la versión reciente de Ollama
    return respuesta["message"]["content"]

#############################################################################

# ---------------- Ejecutar ---------------- #

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
