from flask import Flask, request, jsonify
import requests
import openai
import uuid
import os
from dotenv import load_dotenv
from openai import OpenAI
from langsmith.wrappers import wrap_openai
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage
from tools import (
    info_empresa,
    consult_code_catalog,
    send_image_catalog,
    validar_stock_precios,
    generar_cotizacion,
    aceptar_cotizacion,
    generar_qr_pago_t,
    calcular_cotizacion_rapida,
    confirmar_pago_t,
    confirmar_orden,
    send_pdf_catalog,
    generar_factura_t,
    generar_orden_compra_t,
    consultar_tracking
)
from time import sleep
from latitude_sdk import Latitude, LatitudeOptions, RunPromptOptions
import asyncio

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
BASE_RESPONSE_URL = os.getenv("BASE_RESPONSE_URL")
API_ACCESS_TOKEN = os.getenv("API_ACCESS_TOKEN")
WHATSAPP_API_URL = os.getenv("WHATSAPP_API_URL")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

# Configuración de OpenAI y Langchain
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
os.environ["LANGCHAIN_API_KEY"] = LANGSMITH_API_KEY
client = OpenAI()

model = ChatOpenAI(model="gpt-4o-mini-2024-07-18")
memory = MemorySaver()


LATITUDE_API_KEY = os.getenv("LATITUDE_API_KEY")
LATITUDE_PROJECT_ID = int(os.getenv("LATITUDE_PROJECT_ID"))
LATITUDE_PROMPT_SLUG = os.getenv("LATITUDE_PROMPT_SLUG")
LATITUDE_PROMPT_VERSION = os.getenv("LATITUDE_PROMPT_VERSION")

latitude = Latitude(
    LATITUDE_API_KEY,
    LatitudeOptions(project_id=LATITUDE_PROJECT_ID)
)


async def get_system_prompt_from_latitude_async():
    result = await latitude.prompts.run(
        LATITUDE_PROMPT_SLUG,
        RunPromptOptions(
            version_uuid=LATITUDE_PROMPT_VERSION
        )
    )
    return result.response.text



# Intentamos cargar Latitude sin romper la app 
try:

    system_prompt_from_latitude = asyncio.run(get_system_prompt_from_latitude_async())
    print("Prompt de Latitude cargado.")
    print(f"Contenido del prompt: {system_prompt_from_latitude[:100]}...") # Imprime solo el inicio
except Exception as e:
    print("ERROR al llamar a Latitude")
    print(f"Detalle del error: {str(e)}")
    system_prompt_from_latitude = "Eres un asistente virtual de Agropartners."


tools = [
    info_empresa,
    consult_code_catalog,
    send_image_catalog,
    validar_stock_precios,
    generar_cotizacion,
    calcular_cotizacion_rapida,
    aceptar_cotizacion,
    generar_qr_pago_t,
    confirmar_pago_t,
    confirmar_orden,
    send_pdf_catalog,
    generar_factura_t,
    generar_orden_compra_t,
    consultar_tracking
]

agent = create_react_agent(model, tools, checkpointer=memory, state_modifier=system_prompt_from_latitude)

# Inicialización de la aplicación Flask
app = Flask(__name__)
session_ids = {}

@app.route('/', methods=['GET'])
def home():
    return 'Webhook is running as.', 200

@app.route('/webhook', methods=['GET'])
def verify_webhook():
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    if mode == 'subscribe' and token == VERIFY_TOKEN:
        print("webhookverficado")
        return challenge, 200
    return 'Forbidden', 403

def process_message_with_langchain(message_text,sender_id):
    """Invoca el agente de Langchain para procesar el mensaje."""
    config = {"configurable":{"thread_id": sender_id}}
    result = agent.invoke({"messages": [HumanMessage(content=message_text)]}, config=config)
    return result['messages'][-1].content


def process_audio(audio_url, sender_id):
    """Descarga y procesa el archivo de audio con Whisper."""
    try:
        headers = {
            "Authorization": f"Bearer {WHATSAPP_TOKEN}"
        }
        # Descargar el archivo de audio
        audio_response = requests.get(audio_url, headers=headers)
        audio_response.raise_for_status()

        # Guardar el audio en un archivo temporal
        audio_path = f"/tmp/{sender_id}.ogg"
        with open(audio_path, "wb") as audio_file:
            audio_file.write(audio_response.content)

        # Enviar el audio a OpenAI para transcripción
        with open(audio_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        print(transcript.text)

        return transcript.text
    except Exception as e:
        print(f"Error al procesar el archivo de audio: {e}")
        return "No se pudo transcribir el audio."


@app.route('/disparador-agente-ai', methods=['POST'])
def handle_webhook():
    try:
        # Obtener el cuerpo de la solicitud
        data = request.get_json()
        print(data)
        active_agent_bot = data.get("active_agent_bot", False)
        if active_agent_bot is False:
            print("bot desactivado en la conversacion")
            return jsonify({"message": "Ok"}), 200

        # Extraer parámetros necesarios
        account_id = data.get("account", {}).get("id")
        conversation_id = data.get("conversation", {}).get("id")
        content = data.get("content", "")
        message_type = data.get("message_type", "")
        meta = data.get("conversation", {}).get("meta", {})
        assignee = meta.get("assignee", None)
        #Extraer audio si existe
        messages = data.get("conversation", {}).get("messages", [])
        data_url = None

        if messages:
            attachments = messages[0].get("attachments", [])
            if attachments:
                data_url = attachments[0].get("data_url")
                if data_url.startswith("https://www."):
                    data_url = "https://" + data_url[12:]
                    print(data_url)

        print(account_id)
        print(conversation_id)
        print(content)
        print(assignee)
        
        channel = detect_channel(data)
        # Procesar la solicitud y generar una respuesta
        if message_type == "incoming":
            print("generando respuesta")
            if data_url == None:
                message = f"account_id:{account_id}\n conversation_id:{conversation_id}\n channel:{channel}\n {content}"
                agent_response = process_message_with_langchain(message,conversation_id)
            else:
                audio_text = process_easy_audio(data_url, conversation_id)
                message = f"{audio_text}\n {content}"
                agent_response = process_message_with_langchain(message,conversation_id)

            print("respuesta generada")
            print(agent_response)
            # Preparar el cuerpo de la respuesta
            response_body = {
                "content": agent_response,
                "message_type": "outgoing",
                "content_type": "text"
            }

            # Construir el endpoint dinámico
            response_url = BASE_RESPONSE_URL.format(account_id=account_id, conversation_id=conversation_id)
            print(response_url)

            # Encabezados de la solicitud
            headers = {
                "api_access_token": API_ACCESS_TOKEN,
                "Content-type": "application/json"
            }


            
            response = requests.post(response_url, headers=headers, json=response_body)
          

            if response.status_code == 200:
                return jsonify({"status": "success", "message": "Respuesta enviada correctamente."}), 200
            else:
                return jsonify({"status": "error", "message": "No se pudo enviar la respuesta."}), response.status_code
        else:
            return jsonify({"status": "ignored", "message": "Tipo de mensaje no manejado."}), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

def process_easy_audio(audio_url, sender_id):
    retries = 3
    delay = 1

    for attempt in range(retries):
        try:
            audio_response = requests.get(audio_url, timeout=10)
            audio_response.raise_for_status()

            audio_path = f"/tmp/{sender_id}.ogg"
            with open(audio_path, "wb") as audio_file:
                audio_file.write(audio_response.content)

            with open(audio_path, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )

            return transcript.text

        except Exception as e:
            print(f"Error audio (intento {attempt + 1}/{retries}): {e}")

            if attempt < retries - 1:
                sleep(delay)
            else:
                return "No pude procesar el audio, ¿puedes intentar nuevamente?"
#Detectar canal easycontact
def detect_channel(data):
    if data.get("conversation", {}).get("channel") == "Channel::WebWidget":
        type_not_whatsapp = "type_not_whatsapp\n"
        return type_not_whatsapp
    return "type_whatsapp\n"


if __name__ == '__main__':
    # Cloud Run pasará el puerto 8080 aquí automáticamente
    port = int(os.environ.get("PORT", 7000)) 
    print(f"🚀 Servidor arrancando en el puerto: {port}")
    app.run(debug=True, host="0.0.0.0", port=port)