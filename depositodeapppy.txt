from flask import Flask, render_template, request
from twilio.twiml.messaging_response import MessagingResponse
import mysql.connector
import ollama
from datetime import datetime


app = Flask(__name__)

# ---------------------------------------
#  CONEXIÓN A LA BD
# ---------------------------------------
def get_db():
    return mysql.connector.connect(
        host="localhost",
        port="3306",
        user="root",
        password="12345",
        database="chatbot_secretaria"
    )

#############################################################################
def guardar_mensaje(id_conversacion, remitente, contenido):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO MENSAJE (ID_CONVERSACION, Remitente, Contenido, Fecha_hora)
        VALUES (%s, %s, %s, %s)
    """, (id_conversacion, remitente, contenido, datetime.now()))

    conn.commit()
    cursor.close()
    conn.close()

#############################################################################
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
def buscar_palabra_clave(texto_usuario):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT Respuesta_designada 
        FROM PALABRA_CLAVE 
        WHERE %s LIKE CONCAT('%', Palabra, '%');
    """

    cursor.execute(query, (texto_usuario,))
    resultado = cursor.fetchone()

    cursor.close()
    conn.close()

    if resultado:
        return resultado["Respuesta_designada"]
    
    return None
#############################################################################
def obtener_conversacion():
    conn = get_db()
    cursor = conn.cursor()

    # Ver si hay alguna conversación en curso
    cursor.execute("SELECT ID_CONVERSACION FROM CONVERSACION ORDER BY ID_CONVERSACION DESC LIMIT 1")
    fila = cursor.fetchone()

    if fila:
        id_conv = fila[0]
    else:
        # Crear una nueva conversación
        cursor.execute("""
            INSERT INTO CONVERSACION (Usuario, Fecha_hora)
            VALUES (%s, %s)
        """, ("usuario_principal", datetime.now()))
        conn.commit()
        id_conv = cursor.lastrowid

    cursor.close()
    conn.close()
    return id_conv
#############################################################################
def responder_con_llama(texto):
    respuesta = ollama.chat(
        model="llama3.2:1b",
        messages=[{"role": "user", "content": texto}]
    )
    return respuesta["message"]["content"]
#############################################################################

if __name__ == "__main__":
    app.run(debug=True)
