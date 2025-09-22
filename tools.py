from typing import List, Dict
from langchain_core.tools import tool
from typing import Optional
import requests

import os
import tempfile

from functions import (
    validar_stock_precios_real,
    generar_cotizacion_simulada,
    generar_qr_pago,
    confirmar_pago,
    calcular_resumen_cotizacion,
    generar_factura
)

API_EASY_CONTACT="3HEfwgZ9EQoRLJrkmCtUf4rY"

BASE_RESPONSE_URL = "https://easycontact.top/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"

from catalogo_agropartners import portafolio_agropartners_2025


# 1. Saludo inicial
@tool
def saludo_inicial(nombre_cliente: str = None) -> str:
    """
    Envía un mensaje de bienvenida automático en WhatsApp y Web.
    """
    if nombre_cliente:
        return f"👋 ¡Hola {nombre_cliente}! Bienvenido a AgroPartners. ¿En qué podemos ayudarte hoy?"
    return "👋 ¡Hola! Bienvenido a AgroPartners. ¿En qué podemos ayudarte hoy?"


# 2. Recopilación de datos
@tool
def recopilar_datos(nombre: str = None, ciudad: str = None, zona: str = None, cultivo: str = None) -> str:
    """
    Captura dinámica de nombre, ciudad, zona y cultivo.
    """
    if all([nombre, ciudad, zona, cultivo]):
        return f"✅ Datos registrados: Nombre: {nombre}, Ciudad: {ciudad}, Zona: {zona}, Cultivo: {cultivo}."
    return "Por favor proporcione nombre, ciudad, zona y cultivo para continuar."


# 2.1 Información de la empresa
@tool
def info_empresa() -> str:
    """
    Devuelve datos generales de la empresa: horarios, direcciones, etc.
    """
    return (
        "ℹ️ AgroPartners\n"
        "📍 Dirección: Av. Principal #123, Santa Cruz\n"
        "🕒 Horarios: Lunes a Viernes 8:00 - 18:00, Sábado 8:00 - 13:00\n"
        "📞 Tel: +591 700-00000\n"
        "🌐 www.agropartners.com"
    )


# 3. Presentación de catálogo
@tool
def consult_code_catalog() -> str:
    """
    Devuelve los productos del catálogo de AgroPartners con su código, nombre, categoría, descripción,
    cultivos, plagas objetivo, dosis, presentaciones. 
    Cuando pidan el catálogo o información de un producto, llama a esta función.
    """
    if not portafolio_agropartners_2025:
        return "⚠️ Aún no tengo artículos en el catálogo."

    lista = "\n\n".join([
        (
            f"📌 Código: {item['codigo']}\n"
            f"🔹 Nombre: {item['nombre']}\n"
            f"🏷️ Categoría: {item['categoria']}\n"
            f"📝 Descripción: {item['descripcion']}\n"
            f"🌱 Cultivos: {', '.join(item['cultivos'])}\n"
            f"🐛 Plagas objetivo: {', '.join(item['plagas_objetivo'])}\n"
            f"💧 Dosis: {item['dosis']}\n"
            f"📦 Presentaciones: {', '.join(item['presentaciones'])}\n"
        )
        for item in portafolio_agropartners_2025
    ])
    return f"📑 Catálogo de AgroPartners:\n\n{lista}"

@tool
def send_image_catalog(codigo: str, account_id: str, conversation_id: str) -> str:
    """
    Busca un producto por su código y envía la imagen al usuario mediante la API. Cuando el usuario pida una imagen llama a esta funcion.
     Parámetros:
    ----------
    codigo : str
        - Se busca en el campo `codigo` del catálogo (ej: "H-SEAL").

    account_id : str
        - ID de la cuenta de Easy Contact donde se está atendiendo la conversación.
        - Se encuentra en la parte superior antes del mensaje

    conversation_id : str
        - ID único de la conversación en la cuenta.
        - Se encuentra en la parte superior antes del mensaje.
    """
    access_token = "3HEfwgZ9EQoRLJrkmCtUf4rY"
    codigo = codigo.strip().lower()
    item = next(
        (prod for prod in portafolio_agropartners_2025 if prod["codigo"].lower() == codigo),
        None
    )
    print(item)

    #if not item:
    #    return "❌ Lo siento, no pude encontrar la imagen que solicitas. Si necesitas información de otro artículo, coméntamelo por favor."

    success = send_file(account_id, conversation_id, "https://drive.google.com/uc?export=view&id=1I_MLvPVszgLVwulHy8f0cQurY11D6tV3", access_token)

    if success:
        return f"🖼️ Encontré la foto de **{item['nombre']}**. Si necesitas más información házmelo saber."
    else:
        return f"❌ Lo siento, pero tuve problemas al compartir la imagen de **{item['nombre']}**. Si necesitas información de otro artículo, coméntamelo por favor."





# 4. Armado de carrito
@tool
def armar_carrito(productos: List[str], cantidades: List[int]) -> str:
    """
    Construye un carrito en base a productos y cantidades seleccionadas.
    """
    if len(productos) != len(cantidades):
        return "⚠️ Error: la cantidad de productos y cantidades no coincide."
    carrito = "\n".join([f"- {p}: {c} unidades" for p, c in zip(productos, cantidades)])
    return f"🛒 Tu carrito:\n{carrito}"


# 5. Validación de stock y precios (simulado)
@tool
def validar_stock_precios(codigo: str, cantidad: int) -> str:
    """
    Consulta real de disponibilidad de inventario y precios del catálogo.
    Utiliza datos reales de stock y precios en Bolivianos.
    """
    resultado = validar_stock_precios_real(codigo, cantidad)
    return resultado["message"]


# 7. Generación de cotización (simulada)
@tool
def generar_cotizacion(datos_cliente: Dict, productos: List[Dict]) -> str:
    """
    Genera un documento PDF de cotización profesional con datos reales.
    
    Args:
        datos_cliente: {"nombre": "", "zona": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0, "observaciones": ""}]
    """
    try:
        resultado = generar_cotizacion_simulada(datos_cliente, productos)
        
        if resultado["status"] == "success":
            detalles = resultado["detalles"]
            return (f"📄 {resultado['mensaje']}\n"
                   f"📁 Archivo: {detalles['archivo']}\n"
                   f"🏢 Cliente: {detalles['cliente']}\n"
                   f"📋 N° Cotización: {detalles['numero_cotizacion']}\n"
                   f"📦 Productos cotizados: {detalles['productos_cotizados']}/{detalles['productos_solicitados']}\n"
                   f"💰 Total: {detalles['total_formatted']}\n"
                   f"📅 Generado: {detalles['fecha_generacion']}")
        else:
            return resultado["mensaje"]
            
    except Exception as e:
        return f"❌ Error al generar cotización: {str(e)}"

# 8. Envío de cotización
@tool
def enviar_cotizacion(email: str) -> str:
    """
    Envía la cotización al cliente (simulado).
    """
    return f"✉️ Cotización enviada al correo {email}."


# 9. Aceptación de cotización
@tool
def aceptar_cotizacion(confirmacion: str) -> str:
    """
    Cliente confirma la cotización.
    """
    if confirmacion.lower() == "sí":
        return "✅ Cotización aceptada. Procedemos al pago."
    return "❌ Cotización rechazada."


# 10. Pasarela de pago (simulada)
@tool
def generar_qr_pago(monto: float, referencia: str = None) -> str:
    """
    Genera un QR de pago real (pendiente implementar según pasarela elegida).
    """
    resultado = generar_qr_pago(monto, referencia)
    
    if resultado["status"] == "pending_implementation":
        detalles = resultado["detalles"]
        return (f"🚧 {resultado['mensaje']}\n"
               f"💰 Monto: {detalles['monto_bs']:,.2f} Bs\n"
               f"🔗 ID Transacción: {detalles['transaction_id']}\n"
               f"ℹ️ {detalles['instrucciones']}")
    else:
        return resultado["mensaje"]

# 11. Cobro y confirmación (simulada)
@tool
def confirmar_pago(transaccion_id: str) -> str:
    """
    Procesa y confirma un pago en tiempo real (pendiente implementar según pasarela).
    """
    resultado = confirmar_pago(transaccion_id)
    
    if resultado["status"] == "pending_implementation":
        detalles = resultado["detalles"]
        return (f"🚧 {resultado['mensaje']}\n"
               f"🔍 ID: {detalles['transaction_id']}\n"
               f"📊 Estado: {detalles['estado']}\n"
               f"ℹ️ {detalles['instrucciones']}")
    else:
        return resultado["mensaje"]
    
@tool
def calcular_cotizacion_rapida(productos: List[Dict]) -> str:
    """
    Calcula un resumen rápido de cotización sin generar PDF.
    Útil para dar estimaciones rápidas al cliente.
    """
    try:
        resumen = calcular_resumen_cotizacion(productos)
        
        if resumen["productos_validos"] == 0:
            return "❌ No se encontraron productos válidos para cotizar."
        
        mensaje = f"📊 Resumen de cotización:\n"
        mensaje += f"📦 Productos válidos: {resumen['productos_validos']}/{resumen['total_productos']}\n"
        mensaje += f"💰 Total estimado: {resumen['total_formatted']}\n"
        
        if resumen["productos_sin_stock"] > 0:
            mensaje += f"⚠️ Productos con stock insuficiente: {resumen['productos_sin_stock']}\n"
        
        mensaje += "\n¿Te interesa que genere la cotización oficial en PDF?"
        
        return mensaje
        
    except Exception as e:
        return f"❌ Error al calcular cotización: {str(e)}"


# 12. Confirmación final de orden
@tool
def confirmar_orden(cliente: str, productos: List[str], cantidades: List[int]) -> str:
    """
    Envía confirmación de orden y estado de entrega.
    """
    lista = "\n".join([f"- {p}: {c} unidades" for p, c in zip(productos, cantidades)])
    return f"📦 {cliente}, tu orden fue confirmada:\n{lista}\nEstado: En preparación. 🚚"

# 13. envío de pdf catálogo

@tool
def send_pdf_catalog(account_id: str, conversation_id: str, access_token: str) -> str:
    """
    Envía el catálogo PDF completo al usuario mediante EasyContact.
    """
    pdf_url = "https://drive.google.com/file/d/1Qdh9QTzN91EmdCXcYYxhuVW620DJaTTi/view?usp=drive_link"

    response_url = BASE_RESPONSE_URL.format(account_id=account_id, conversation_id=conversation_id)
    headers = {
        "api_access_token": access_token,
        "Content-type": "application/json"
    }

    response_body = {
        "content": pdf_url,
        "message_type": "outgoing",
        "content_type": "file"
    }

    r = requests.post(response_url, headers=headers, json=response_body)
    if r.status_code == 200:
        return "📄 Te envié el catálogo completo de productos."
    else:
        return "❌ No pude enviarte el catálogo, intenta más tarde."


@tool
def generar_factura(datos_cliente: Dict, productos: List[Dict], datos_pago: Dict = None) -> str:
    """
    Genera una factura profesional en PDF para AgroPartners.
    
    Args:
        datos_cliente: {"nombre": "", "nit": "", "direccion": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0}]
        datos_pago: {"metodo": "transferencia", "referencia": "", "fecha_pago": ""}
    """
    try:
        resultado = generar_factura(datos_cliente, productos, datos_pago)
        
        if resultado["status"] == "success":
            detalles = resultado["detalles"]
            return (f"🧾 {resultado['mensaje']}\n"
                   f"📄 Archivo: {detalles['archivo']}\n"
                   f"📋 N° Factura: {detalles['numero_factura']}\n"
                   f"🏢 Cliente: {detalles['cliente']}\n"
                   f"📦 Productos facturados: {detalles['productos_facturados']}\n"
                   f"💰 Subtotal: {detalles['subtotal_bs']:,.2f} Bs\n"
                   f"💵 Total: {detalles['total_formatted']}\n"
                   f"📅 Generado: {detalles['fecha_generacion']}")
        else:
            return resultado["mensaje"]
            
    except Exception as e:

        return f"❌ Error al generar factura: {str(e)}"


def send_file(account_id: int, conversation_id: int, image_url: str, access_token: str):
    """
    Envía una imagen como mensaje en Chatwoot.
    """
    url = f"https://easycontact.top/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"

    headers = {
        "api_access_token": access_token
    }

    try:
        print("🌐 Descargando imagen desde:", image_url)
        # Descargar imagen remota
        response = requests.get(image_url, stream=True)
        response.raise_for_status()

        # Detectar MIME y extensión
        mime_type = response.headers.get("Content-Type", "image/png")  # por defecto png
        extension = mimetypes.guess_extension(mime_type) or ".png"
        file_name = f"img-{uuid.uuid4()}{extension}"

        # Guardar temporalmente
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as tmp_file:
            for chunk in response.iter_content(1024):
                tmp_file.write(chunk)
            tmp_path = tmp_file.name

        print("📂 Imagen temporal guardada:", tmp_path)

        # Preparar multipart form
        data = {
            "message_type": "outgoing",
            "content_type": "text",
            "content": ""
        }
        files = {
            "attachments[]": (file_name, open(tmp_path, "rb"), mime_type)
        }

        print("📨 Enviando la imagen al chat...")
        res = requests.post(url, headers=headers, data=data, files=files)

        # Eliminar archivo temporal
        os.remove(tmp_path)
        print("🗑️ Imagen temporal eliminada")

        if res.status_code == 200:
            print("✅ Imagen enviada correctamente:", res.json())
            return True
        else:
            print(f"❌ Error {res.status_code}: {res.text}")
            return False

    except Exception as e:
        print("❌ Error al enviar la imagen:", str(e))
        return False
