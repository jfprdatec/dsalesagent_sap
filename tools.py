from typing import List, Dict
from langchain_core.tools import tool
from typing import Optional
import requests

import mimetypes
import os
import tempfile
import uuid

from functions import (
    validar_stock_precios_real,
    generar_cotizacion_simulada,
    generar_qr_pago,
    confirmar_pago,
    calcular_resumen_cotizacion,
    generar_factura,
    generar_orden_compra
)

API_EASY_CONTACT="6jkU1GAKaDCmkiqK81kSaunc"

BASE_RESPONSE_URL = "https://server.dcontact.cloud/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"

from catalogo_agropartners import portafolio_agropartners_2025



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
    Cada vez que se necesite la información de un producto, se llama a esta función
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
    Cuando se pregunte por un producto específico, se llama a esta función.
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

    if not item:
        return "❌ Lo siento, no pude encontrar la imagen que solicitas. Si necesitas información de otro artículo, coméntamelo por favor."

    success = send_file(account_id, conversation_id, item["imagen_url"], access_token)

    if success:
        return f"🖼️ Encontré la foto de **{item['nombre']}**. Si necesitas más información házmelo saber."
    else:
        return f"❌ Lo siento, pero tuve problemas al compartir la imagen de **{item['nombre']}**. Si necesitas información de otro artículo, coméntamelo por favor."


# 5. Validación de stock y precios (simulado)
@tool
def validar_stock_precios(codigo: str, cantidad: int) -> str:
    """
    Consulta real de disponibilidad de inventario y precios del catálogo.
    Utiliza datos reales de stock y precios en Bolivianos. Cuando el usuario pida stock o precios, o quiera comprar cierta cantidad de porductos llama a esta función.
    Despues de validar stock y precios, se puede proceder a generar la cotización.
    """
    resultado = validar_stock_precios_real(codigo, cantidad)
    return resultado["message"]


# 7. Generación de cotización (simulada)
@tool
def generar_cotizacion(account_id:str, conversation_id:str, datos_cliente: Dict, productos: List[Dict]) -> str:
    """
    Genera un documento PDF de cotización profesional con datos reales. Se llama a esta funcion una vez el usuario da su confirmacion en la cotización rápida.
    
    Args:
        account_id (int): ID de la cuenta de Easy Contact. Se obtiene antes del mensaje.
        conversation_id (int): ID de la conversación en Easy Contact. Se encuentra en la parte superior antes del mensaje.
        datos_cliente (dict): Información del cliente en el formato:
            {
                "nombre": str,
                "zona": str,
                "telefono": str,
                "email": str
            }
        productos (list): Lista de productos solicitados en el formato:
            [
                {
                    "codigo": str,
                    "cantidad": float,   # Cantidad expresada en kilogramos (kg), NO en presentaciones
                    "observaciones": str
                }
            ]
    """
    try:
        resultado = generar_cotizacion_simulada(datos_cliente, productos)
        
        if resultado["status"] == "success":
            detalles = resultado["detalles"]
            filepath = resultado["detalles"]["ruta_completa"]  # Aquí está el PDF generado
            
            # 2. Enviar el archivo usando send_file
            exito_envio = send_local_file(
                account_id,
                conversation_id,
                filepath,   # O si necesitas subirlo primero a un servidor accesible, usar esa URL
                access_token="3HEfwgZ9EQoRLJrkmCtUf4rY"
            )
            
            if exito_envio:
                print("✅ Cotizacion enviada correctamente")
            else:
                print("❌ Error al enviar la cotizacion")

            
            return (f"📄 {resultado['mensaje']}\n"
                   f"🏢 Cliente: {detalles['cliente']}\n"
                   f"📋 N° Cotización: {detalles['numero_cotizacion']}\n"
                   f"📦 Productos cotizados: {detalles['productos_cotizados']}/{detalles['productos_solicitados']}\n"
                   f"💰 Total: {detalles['total_formatted']}\n"
                   f"📅 Generado: {detalles['fecha_generacion']}")
        else:
            return resultado["mensaje"]
            
    except Exception as e:
        return f"❌ Error al generar cotización: {str(e)}"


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
def generar_qr_pago_t(monto: float, account_id:str,conversation_id:str ,referencia: str = None,) -> str:
    """
    Genera un QR de pago real. Cuando el cliente acepte la cotización, llama a esta función, No puede ejecutarse a menos que se haya hecho antes una cotización.
    args:
        monto: Monto total a pagar en Bolivianos. Sacalo de la cotización generada.
        referencia: Opcional, referencia de pago o ID de la cotización.
        account_id: ID de la cuenta de Easy Contact, esta antes del mensaje.
        conversation_id: ID de la conversación en Easy Contact, esta en la parte superior antes del mensaje.
    """
    resultado = generar_qr_pago(monto, referencia)

    filepath = resultado["detalles"]["ruta_completa"]  # Aquí está el PDF generado


            # 2. Enviar el archivo usando send_file
    exito_envio = send_local_file(
        account_id,
        conversation_id,
        filepath,   # O si necesitas subirlo primero a un servidor accesible, usar esa URL
        access_token="3HEfwgZ9EQoRLJrkmCtUf4rY"
    )
    
    if exito_envio:
        print("✅ qr enviado correctamente")
    else:
        print("❌ Error al enviar qr")
    
    if resultado["status"] == "success":
        detalles = resultado["detalles"]
        return (f"🚧 {resultado['mensaje']}\n"
               f"💰 Monto: {detalles['monto_bs']:,.2f} Bs\n"
               f"🔗 ID Transacción: {detalles['transaction_id']}\n"
               f"ℹ️ {detalles['instrucciones']}")
    else:
        return resultado["mensaje"]

# 11. Cobro y confirmación (simulada)
@tool
def confirmar_pago_t(transaccion_id: str, account_id: str, conversation_id: str, datos_cliente: Dict, productos: List[Dict]) -> str:
    """
    Confirma un pago cuando el usuario indica que ya se realizó, después de haber recibido el QR o los datos de la empresa. 
    Además, genera automáticamente la factura.

    Args:
        transaccion_id: ID de la transacción que se obtuvo al generar el QR de pago. ej: AGP_20250923193809_4250
        account_id: ID de la cuenta en Easy Contact, está antes del mensaje.
        conversation_id: ID de la conversación en Easy Contact, está en la parte superior antes del mensaje.
        datos_cliente: {"nombre": "", "nit": "", "direccion": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0}]
    """
    from functions import confirmar_pago
    resultado = confirmar_pago(transaccion_id, account_id, conversation_id, datos_cliente, productos)
    return resultado["mensaje"]
    
@tool
def calcular_cotizacion_rapida(productos: List[Dict]) -> str:
    """
    Calcula un resumen rápido de cotización sin generar PDF.
    Útil para dar estimaciones rápidas al cliente.
    Llama a esta función cuando el usuario pida una cotización. una vez confirmada, se llama a generar_cotizacion.
    El precio de cada producto puede estar expresado en base a litros (L) o kilogramos (kg).
        - La cantidad final debe calcularse según la presentación:
            Ejemplo: si son 2 presentaciones de 20L, la cantidad total será 40 litros.
        - El total del producto se calcula como:
            (cantidad_final en L o kg) * (precio unitario por L o kg).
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
def send_pdf_catalog(account_id: str, conversation_id: str) -> str:
    """
    Envía el catálogo PDF completo al usuario mediante Dcontact. Cuando el usuario pida el catálogo completo, llama a esta función.
    """
    pdf_url = "https://drive.google.com/uc?export=download&id=1Qdh9QTzN91EmdCXcYYxhuVW620DJaTTi"

    success = send_file(account_id, conversation_id, pdf_url, API_EASY_CONTACT)

    if success:
        return "📄 Te envié el catálogo completo de productos."
    else:
        return "❌ No pude enviarte el catálogo, intenta más tarde."


@tool
def generar_factura_t(account_id: str, conversation_id: str, datos_cliente: Dict, productos: List[Dict], datos_pago: Dict = None) -> str:
    """
    Genera una factura profesional en PDF para AgroPartners. Esto se envía al cliente una vez confirmado el pago.
    
    Args:
        account_id: ID de la cuenta, esta antes del mensaje.
        conversation_id: ID de la conversación, esta en la parte superior antes del mensaje.
        datos_cliente: {"nombre": "", "nit": "", "direccion": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0}]
        datos_pago: {"metodo": "transferencia", "referencia": "", "fecha_pago": ""}
    """
    try:
        resultado = generar_factura(datos_cliente, productos, datos_pago)

        
        if resultado["status"] == "success":
            filepath = resultado["detalles"]["ruta_completa"]  # Aquí está el PDF generado
            
            # 2. Enviar el archivo usando send_file
            exito_envio = send_local_file(
                account_id,
                conversation_id,
                filepath,   # O si necesitas subirlo primero a un servidor accesible, usar esa URL
                access_token="3HEfwgZ9EQoRLJrkmCtUf4rY"
            )
            
            if exito_envio:
                print("✅ Factura enviada correctamente")
                return("✅ Factura enviada correctamente")
            else:
                print("❌ Error al enviar la factura")
        else:
            print("❌ Error al generar factura:", resultado["mensaje"])
        
        
        # if resultado["status"] == "success":
        #     detalles = resultado["detalles"]
        #     return (f"🧾 {resultado['mensaje']}\n"
        #            f"📄 Archivo: {detalles['archivo']}\n"
        #            f"📋 N° Factura: {detalles['numero_factura']}\n"
        #            f"🏢 Cliente: {detalles['cliente']}\n"
        #            f"📦 Productos facturados: {detalles['productos_facturados']}\n"
        #            f"💰 Subtotal: {detalles['subtotal_bs']:,.2f} Bs\n"
        #            f"💵 Total: {detalles['total_formatted']}\n"
        #            f"📅 Generado: {detalles['fecha_generacion']}")
        # else:
        #     return resultado["mensaje"]
            
    except Exception as e:

        return f"❌ Error al generar factura: {str(e)}"


@tool
def generar_orden_compra_t(account_id: str, conversation_id: str, datos_cliente: Dict, productos: List[Dict], datos_empresa: Dict = None) -> str:
    """
    Genera una orden de compra en PDF.
    Se llama después de aceptar la cotización y antes de proceder al pago.
    
    Args:
        account_id: ID de la cuenta, está antes del mensaje.
        conversation_id: ID de la conversación, está en la parte superior antes del mensaje.
        datos_cliente: {"nombre": "", "nit": "", "direccion": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0}]
        datos_empresa: Opcional - datos de la empresa que emite la orden
    """
    try:
        resultado = generar_orden_compra(datos_cliente, productos, datos_empresa)
        
        if resultado["status"] == "success":
            filepath = resultado["detalles"]["ruta_completa"]
            
            # Enviar el archivo usando send_file
            exito_envio = send_local_file(
                account_id,
                conversation_id,
                filepath,
                access_token="3HEfwgZ9EQoRLJrkmCtUf4rY"
            )
            
            if exito_envio:
                print("✅ Orden de compra enviada correctamente")
            else:
                print("❌ Error al enviar la orden de compra")
                
            detalles = resultado["detalles"]
            return (f"📋 {resultado['mensaje']}\n"
                   f"📄 N° Orden: {detalles['numero_orden']}\n"
                   f"🏢 Cliente: {detalles['cliente']}\n"
                   f"🏭 Proveedor: {detalles['proveedor']}\n"
                   f"📦 Productos: {detalles['productos_en_orden']}\n"
                   f"💰 Total: {detalles['total_formatted']}\n"
                   f"📅 Generado: {detalles['fecha_generacion']}\n\n"
                   f"¿Deseas proceder con el pago de esta orden?")
        else:
            return resultado["mensaje"]
            
    except Exception as e:
        return f"❌ Error al generar orden de compra: {str(e)}"

@tool
def consultar_tracking(ticket_id: str) -> str:
    """Consulta estado de pedido por ticket ID. Cuando el usuario pida estado de su pedido, llama a esta función."""
    from tracking_data import buscar_tracking_por_id
    
    data = buscar_tracking_por_id(ticket_id.upper())
    
    if not data:
        return f"❌ No encontré pedido con ID: {ticket_id}"
    
    estado_emoji = {"EN_PREPARACION": "📦", "LISTO_RECOGER": "✅", "ENTREGADO": "🎉"}
    estado = data.get('estado', 'DESCONOCIDO')
    emoji = estado_emoji.get(estado, "📋")
    
    return (f"{emoji} Pedido {ticket_id}\n"
           f"👤 Cliente: {data.get('cliente', {}).get('nombre', 'N/A')}\n"
           f"📦 Productos: {len(data.get('productos', []))} items\n"
           f"🔄 Estado: {estado.replace('_', ' ')}\n"
           f"📝 {data.get('notas', 'Sin notas')}")

def send_file(account_id: int, conversation_id: int, file_url: str, access_token: str) -> bool:
    """
    Envía cualquier tipo de archivo a Chatwoot / Easy Contact usando /app/tmp y nombres únicos.
    """
    url = f"https://server.dcontact.cloud/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"
    headers = {"api_access_token": access_token}

    try:
        # Descargar archivo
        response = requests.get(file_url, stream=True)
        response.raise_for_status()

        # Detectar MIME y extensión
        mime_type = response.headers.get("Content-Type", "application/octet-stream")
        extension = mimetypes.guess_extension(mime_type) or ".bin"

        # Guardar temporalmente
        tmp_path = f"/app/tmp/{uuid.uuid4()}{extension}"
        with open(tmp_path, "wb") as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)

        # Preparar multipart form
        file_name = os.path.basename(tmp_path)
        data = {
            "message_type": "outgoing",
            "content_type": "text",
            "content": ""
        }
        with open(tmp_path, "rb") as f:
            files = {"attachments[]": (file_name, f, mime_type)}
            res = requests.post(url, headers=headers, data=data, files=files)

        # Eliminar archivo temporal
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

        return res.status_code == 200

    except Exception as e:
        print("Error al enviar archivo:", str(e))
        return False


def send_local_file(account_id: int, conversation_id: int, local_path: str, access_token: str) -> bool:
    """
    Envía un archivo local a Chatwoot / Easy Contact usando /app/tmp y nombres únicos.
    """
    import shutil

    url = f"https://server.dcontact.cloud/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"
    headers = {"api_access_token": access_token}

    try:
        # Detectar MIME y extensión
        mime_type, _ = mimetypes.guess_type(local_path)
        if not mime_type:
            mime_type = "application/octet-stream"

        # Copiar archivo a tmp con nombre único
        tmp_path = f"/app/tmp/{uuid.uuid4()}{os.path.splitext(local_path)[1]}"
        shutil.copy(local_path, tmp_path)

        # Preparar multipart form
        file_name = os.path.basename(tmp_path)
        data = {"message_type": "outgoing", "content": " "}
        with open(tmp_path, "rb") as f:
            files = {"attachments[]": (file_name, f, mime_type)}
            res = requests.post(url, headers=headers, data=data, files=files)
        print(res.status_code, res.text)
        # Eliminar temporal
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

        return res.status_code in (200, 201)

    except Exception as e:
        print("Error al enviar archivo local:", str(e))
        return False






