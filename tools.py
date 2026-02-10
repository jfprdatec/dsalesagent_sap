from typing import List, Dict
from langchain_core.tools import tool
from typing import Optional
import requests

import mimetypes
import os
import tempfile
import uuid

from functions import (
    validar_stock_precios_datec,
    calcular_resumen_cotizacion_datec
)

from catalogo_datec import catalogo_datec, buscar_producto_por_codigo_o_parte, buscar_productos_por_texto



# 2.1 Información de la empresa
@tool
def info_empresa() -> str:
    """
    Devuelve datos generales de la empresa: horarios, direcciones, etc.
    """
    return (
        "ℹ️ DATEC LTDA\n"
        "📍 Ciudad: Santa Cruz\n"
        "🕒 Horarios: 8:00 - 17:30\n"
        "📞 WhatsApp: 7777777\n"
        "✉️ ventas@datec.com.bo\n"
        "🌐 www.datec.com.bo"
    )


# 3. Presentación de catálogo
@tool
def consult_code_catalog() -> str:
    """
    Devuelve los productos del catálogo de DATEC con su código, parte, marca, categoría y descripción. 
    Cuando pidan el catálogo o información de un producto, llama a esta función.
    Cada vez que se necesite la información de un producto, se llama a esta función
    """
    if not catalogo_datec:
        return "⚠️ Aún no tengo artículos en el catálogo."

    lista = "\n\n".join([
        (
            f"📌 Código: {item['codigo']}\n"
            f"🔹 Nro. Parte: {item['nro_parte']}\n"
            f"🏷️ Marca: {item['marca']}\n"
            f"🗂️ Categoría: {item['categoria']}\n"
            f"📝 Descripción: {item['descripcion']}\n"
            f"🔗 Datasheet: {item['datasheet_url'] or 'No disponible'}\n"
        )
        for item in catalogo_datec
    ])
    return f"📑 Catálogo de DATEC:\n\n{lista}"


@tool
def buscar_producto(texto: str) -> str:
    """
    Busca productos por texto en descripción o número de parte.
    """
    resultados = buscar_productos_por_texto(texto)
    if not resultados:
        return "No encontré coincidencias con ese texto."
    lista = "\n\n".join([
        (
            f"📌 Código: {item['codigo']}\n"
            f"🔹 Nro. Parte: {item['nro_parte']}\n"
            f"🏷️ Marca: {item['marca']}\n"
            f"🗂️ Categoría: {item['categoria']}\n"
            f"📝 Descripción: {item['descripcion']}\n"
            f"🔗 Datasheet: {item['datasheet_url'] or 'No disponible'}\n"
        )
        for item in resultados
    ])
    return f"🔎 Resultados:\n\n{lista}"

@tool
def enviar_datasheet(codigo_o_parte: str) -> str:
    """
    Devuelve el link del datasheet para un código o número de parte.
    """
    item = buscar_producto_por_codigo_o_parte(codigo_o_parte)
    if not item:
        return "No encontré ese código o número de parte."
    if not item["datasheet_url"]:
        return f"No tengo datasheet para {item['descripcion']}."
    return f"🔗 Datasheet {item['descripcion']}: {item['datasheet_url']}"


# 5. Validación de stock y precios (simulado)
@tool
def validar_stock_precios(codigo: str, cantidad: int, tipo_cliente: str) -> str:
    """
    Consulta disponibilidad y precios en Bs según tipo de cliente (externo, corporativo o canal).
    Cuando el usuario pida stock o precios, o quiera comprar cierta cantidad de productos, llama a esta función.
    """
    resultado = validar_stock_precios_datec(codigo, cantidad, tipo_cliente)
    return resultado["message"]


# 7. Generación de cotización (simulada)
@tool
def generar_cotizacion(datos_cliente: Dict, productos: List[Dict], tipo_cliente: str) -> str:
    """
    Genera un resumen para cotización formal (sin PDF).
    Solicita datos mínimos: empresa, contacto, correo y ciudad.
    """
    resumen = calcular_resumen_cotizacion_datec(productos, tipo_cliente)
    if not resumen.get("ok"):
        return resumen.get("message", "No pude generar la cotización.")

    datos_min = ["empresa", "contacto", "correo", "ciudad"]
    faltantes = [k for k in datos_min if not datos_cliente.get(k)]
    faltantes_txt = ", ".join(faltantes) if faltantes else "ninguno"

    lineas = "\n".join(
        [f"- {i['descripcion']} x{i['cantidad']} = {i['subtotal_bs']:,.2f} Bs" for i in resumen["items"]]
    )
    return (
        f"📋 Resumen de cotización (DATEC)\n"
        f"Tipo cliente: {resumen['tipo_cliente'].capitalize()}\n"
        f"{lineas}\n"
        f"Total estimado: {resumen['total_formatted']}\n\n"
        f"Para emitir la cotización formal necesito: empresa, contacto, correo y ciudad.\n"
        f"Faltantes: {faltantes_txt}."
    )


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
    return "Por el momento no generamos QR de pago desde este canal. La cotización formal incluirá medios de pago."

    filepath = resultado["detalles"]["ruta_completa"]  # Aquí está el PDF generado


            # 2. Enviar el archivo usando send_file
    exito_envio = send_local_file(
        account_id,
        conversation_id,
        filepath,   # O si necesitas subirlo primero a un servidor accesible, usar esa URL
        access_token="7Gk7RJxUYAQCG3HAwXJwHtZt"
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
    return "Cuando confirmemos la cotización formal, te indicaremos el proceso de pago."
    
@tool
def calcular_cotizacion_rapida(productos: List[Dict], tipo_cliente: str) -> str:
    """
    Calcula un resumen rápido de cotización sin generar PDF.
    Útil para dar estimaciones rápidas al cliente.
    """
    resumen = calcular_resumen_cotizacion_datec(productos, tipo_cliente)
    if not resumen.get("ok"):
        return resumen.get("message", "No pude calcular la cotización.")

    if not resumen["items"]:
        return "❌ No se encontraron productos válidos para cotizar."

    lineas = "\n".join(
        [f"- {i['descripcion']} x{i['cantidad']} = {i['subtotal_bs']:,.2f} Bs" for i in resumen["items"]]
    )

    mensaje = (
        f"📊 Resumen de cotización (DATEC)\n"
        f"Tipo cliente: {resumen['tipo_cliente'].capitalize()}\n"
        f"{lineas}\n"
        f"💰 Total estimado: {resumen['total_formatted']}\n\n"
        f"¿Te interesa que genere la cotización formal? Si sí, necesito empresa, contacto, correo y ciudad."
    )
    return mensaje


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
def send_pdf_catalog() -> str:
    """
    Responde con un mensaje indicando que el catálogo se comparte por link.
    """
    return "Compárteme la línea o el producto específico y te envío el datasheet o ficha técnica correspondiente."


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
        return "La factura se genera una vez confirmada la orden y el pago en la cotización formal."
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
        return "La orden de compra se gestiona en la cotización formal."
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
    url = f"https://dev.dcontact.cloud/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"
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

    url = f"https://dev.dcontact.cloud/api/v1/accounts/{account_id}/conversations/{conversation_id}/messages"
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









