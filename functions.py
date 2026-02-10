from typing import List, Dict, Optional
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import qrcode
from PIL import Image, ImageDraw, ImageFont
import io
import base64

# Importar catálogo actualizado
from catalogo_agropartners_test import portafolio_agropartners_2025, buscar_producto_por_codigo
from catalogo_datec import catalogo_datec, buscar_producto_por_codigo_o_parte, buscar_productos_por_texto
from tracking_data import agregar_tracking, buscar_tracking_por_id


# =============================================================================
# DATEC - VALIDACIÃ“N DE STOCK Y PRECIOS
# =============================================================================

def _normalizar_tipo_cliente(tipo_cliente: str) -> str:
    if not tipo_cliente:
        return ""
    t = tipo_cliente.strip().lower()
    if "externo" in t or "no registrado" in t:
        return "externo"
    if "corpor" in t:
        return "corporativo"
    if "canal" in t or "partner" in t:
        return "canal"
    return ""


def validar_stock_precios_datec(codigo: str, cantidad: int, tipo_cliente: str) -> Dict:
    """
    ValidaciÃ³n de stock y precios para DATEC.
    Retorna precio en Bs por tipo de cliente. Stock sujeto a confirmaciÃ³n.
    """
    tipo = _normalizar_tipo_cliente(tipo_cliente)
    if not tipo:
        return {
            "ok": False,
            "message": "Para cotizar necesito tu tipo de cliente: Externo, Corporativo o Canal."
        }

    producto = buscar_producto_por_codigo_o_parte(codigo)
    if not producto:
        return {
            "ok": False,
            "message": f"âŒ No encontrÃ© el producto con cÃ³digo o parte: {codigo}"
        }

    precio_unit = producto["precios_bs"][tipo]
    total = precio_unit * cantidad
    return {
        "ok": True,
        "producto": producto,
        "precios": {
            "precio_unitario_bs": precio_unit,
            "precio_total_bs": total,
            "precio_total_formatted": f"{total:,.2f} Bs"
        },
        "message": (
            f"âœ… {producto['descripcion']}\n"
            f"â€¢ Tipo cliente: {tipo.capitalize()}\n"
            f"â€¢ Precio unitario: {precio_unit:,.2f} Bs\n"
            f"â€¢ Total ({cantidad}): {total:,.2f} Bs\n"
            f"â€¢ Stock: sujeto a confirmaciÃ³n en cotizaciÃ³n"
        )
    }


def calcular_resumen_cotizacion_datec(productos: List[Dict], tipo_cliente: str) -> Dict:
    """
    Calcula resumen de cotizaciÃ³n para DATEC sin generar PDF.
    """
    tipo = _normalizar_tipo_cliente(tipo_cliente)
    if not tipo:
        return {
            "ok": False,
            "message": "Para cotizar necesito tu tipo de cliente: Externo, Corporativo o Canal."
        }

    total_bs = 0.0
    items = []
    no_encontrados = 0

    for item in productos:
        codigo = item.get("codigo") or item.get("nro_parte") or ""
        cantidad = int(item.get("cantidad", 0))
        producto = buscar_producto_por_codigo_o_parte(codigo)
        if not producto:
            no_encontrados += 1
            continue
        precio_unit = producto["precios_bs"][tipo]
        subtotal = precio_unit * cantidad
        total_bs += subtotal
        items.append({
            "codigo": producto["codigo"],
            "nro_parte": producto["nro_parte"],
            "descripcion": producto["descripcion"],
            "cantidad": cantidad,
            "precio_unitario_bs": precio_unit,
            "subtotal_bs": subtotal
        })

    return {
        "ok": True,
        "tipo_cliente": tipo,
        "total_bs": total_bs,
        "total_formatted": f"{total_bs:,.2f} Bs",
        "items": items,
        "no_encontrados": no_encontrados
    }

# =============================================================================
# VALIDACIÓN DE STOCK Y PRECIOS REAL
# =============================================================================

def validar_stock_precios_real(codigo: str, cantidad: int) -> Dict:
    """
    Validación real de stock y precios usando el catálogo con precios en Bs.
    
    Args:
        codigo: Código del producto (ej: "H-SEAL")
        cantidad: Cantidad solicitada
        
    Returns:
        Dict con información completa del producto, stock y precios
    """
    try:
        # Buscar producto en catálogo
        producto = buscar_producto_por_codigo(codigo)
        
        if not producto:
            return {
                "status": "error",
                "message": f"❌ No encontré el producto con código {codigo}.",
                "encontrado": False
            }
        
        # Verificar stock disponible
        stock_actual = producto["stock_disponible"]
        hay_stock = cantidad <= stock_actual
        
        # Calcular precios en Bolivianos
        precio_unitario = producto["precio_bs"]
        precio_total = precio_unitario * cantidad
        
        # Construir respuesta
        resultado = {
            "status": "success" if hay_stock else "warning",
            "encontrado": True,
            "producto": {
                "codigo": producto["codigo"],
                "nombre": producto["nombre"],
                "categoria": producto["categoria"],
                "descripcion": producto["descripcion"],
                "unidad": producto["unidad"],
                "dosis": producto["dosis"],
                "cultivos": producto["cultivos"]
            },
            "precios": {
                "precio_unitario_bs": precio_unitario,
                "cantidad_solicitada": cantidad,
                "precio_total_bs": precio_total,
                "precio_total_formatted": f"{precio_total:,.2f} Bs"
            },
            "stock": {
                "disponible": stock_actual,
                "solicitado": cantidad,
                "hay_suficiente": hay_stock,
                "faltante": max(0, cantidad - stock_actual)
            }
        }
        
        # Mensaje formateado
        if hay_stock:
            mensaje = (f"✅ **{producto['nombre']}** disponible\n"
                      f"📦 Stock: {stock_actual} {producto['unidad']} (solicitado: {cantidad})\n"
                      f"💰 Precio: {precio_unitario:,.2f} Bs/{producto['unidad']}\n"
                      f"💵 Total: **{precio_total:,.2f} Bs**")
        else:
            faltante = cantidad - stock_actual
            mensaje = (f"⚠️ **{producto['nombre']}** - Stock insuficiente\n"
                      f"📦 Disponible: {stock_actual} {producto['unidad']}\n"
                      f"❗ Faltante: {faltante} {producto['unidad']}\n"
                      f"💰 Precio: {precio_unitario:,.2f} Bs/{producto['unidad']}")
        
        resultado["message"] = mensaje
        return resultado
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"❌ Error al validar producto: {str(e)}",
            "encontrado": False
        }


def generar_cotizacion_simulada(datos_cliente: Dict, productos: List[Dict], output_dir: str = "cotizaciones/") -> Dict:
    """
    Genera una cotización en PDF con el diseño específico de AgroPartners.
    
    Args:
        datos_cliente: {"nombre": "", "zona": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0, "observaciones": ""}]
        output_dir: Directorio donde guardar el PDF
        
    Returns:
        Dict con información del PDF generado
    """
    try:
        # Crear directorio si no existe
        os.makedirs(output_dir, exist_ok=True)
        
        # Generar nombre de archivo único
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        cliente_clean = "".join(c for c in datos_cliente.get("nombre", "cliente") if c.isalnum() or c in (' ', '-', '_')).strip()
        filename = f"COT_AGROPARTNERS_{timestamp}_{cliente_clean[:20]}.pdf"
        filepath = os.path.join(output_dir, filename)
        
        # Crear el documento
        doc = SimpleDocTemplate(
            filepath, 
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=50,
            bottomMargin=40,
            title=f"Cotización AgroPartners {timestamp}",
            author="AgroPartners"
        )
        
        styles = getSampleStyleSheet()
        
        # Estilos personalizados similar al PDF de ejemplo
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Title'],
            alignment=TA_CENTER,
            fontSize=24,
            leading=28,
            spaceAfter=15,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        )
        
        company_style = ParagraphStyle(
            'CompanyStyle',
            parent=styles['Normal'],
            alignment=TA_CENTER,
            fontSize=16,
            leading=20,
            spaceAfter=8,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        )
        
        contact_style = ParagraphStyle(
            'ContactStyle',
            parent=styles['Normal'],
            alignment=TA_CENTER,
            fontSize=10,
            spaceAfter=20,
            textColor=colors.black
        )
        
        box_label = ParagraphStyle(
            'BoxLabel',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        )
        
        box_value = ParagraphStyle(
            'BoxValue',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.black
        )
        
        story = []
        
        # Título principal
        story.append(Paragraph("COTIZACIÓN", title_style))
        story.append(Spacer(1, 10))
        
        # Información de la empresa
        story.append(Paragraph("New Chem", company_style))
        story.append(Paragraph("Av. Tecnológica 123, Santa Cruz - Bolivia", contact_style))
        story.append(Paragraph("Tel: +591 3 333 3333 • Email: contacto@newchem.com.bo", contact_style))
        story.append(Spacer(1, 20))
        
        # Generar número de cotización
        cotizacion_num = f"COT-{timestamp}"
        
        # Caja de información (similar al PDF ejemplo)
        info_data = [
            [
                Paragraph("<b>N° Cotización</b>", box_label),
                Paragraph(cotizacion_num, box_value),
                Paragraph("<b>Fecha</b>", box_label),
                Paragraph(datetime.now().strftime("%d/%m/%Y"), box_value)
            ],
            [
                Paragraph("<b>Cliente</b>", box_label),
                Paragraph(datos_cliente.get("nombre", ""), box_value),
                Paragraph("<b>Atención</b>", box_label),
                Paragraph(datos_cliente.get("contacto", "Sr./Sra. Cliente"), box_value)
            ],
            [
                Paragraph("<b>Validez de la oferta</b>", box_label),
                Paragraph("30 días", box_value),
                Paragraph("<b>Moneda</b>", box_label),
                Paragraph("BOB", box_value)
            ]
        ]
        
        info_table = Table(info_data, colWidths=[120, 160, 120, 120])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F5F5F5")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 25))
        
        # Tabla de productos (similar al formato del PDF ejemplo)
        productos_header = [
            Paragraph("<b>Item</b>", styles['Normal']),
            Paragraph("<b>Descripción</b>", styles['Normal']),
            Paragraph("<b>Cantidad</b>", styles['Normal']),
            Paragraph("<b>Precio Unitario</b>", styles['Normal']),
            Paragraph("<b>Total</b>", styles['Normal'])
        ]
        
        productos_data = [productos_header]
        total_general = 0
        productos_validos = 0
        
        for idx, item in enumerate(productos, 1):
            producto_info = validar_stock_precios_real(item["codigo"], item["cantidad"])
            
            if producto_info["encontrado"]:
                prod = producto_info["producto"]
                precios = producto_info["precios"]
                
                # Formatear descripción del producto
                descripcion = f"{prod['nombre']} - {prod['categoria']}"
                
                productos_data.append([
                    str(idx),
                    descripcion,
                    f"{item['cantidad']} {prod['unidad']}",
                    f"BOB {precios['precio_unitario_bs']:,.2f}",
                    f"BOB {precios['precio_total_bs']:,.2f}"
                ])
                
                total_general += precios["precio_total_bs"]
                productos_validos += 1
            else:
                productos_data.append([
                    str(idx),
                    "PRODUCTO NO ENCONTRADO",
                    str(item["cantidad"]),
                    "BOB 0.00",
                    "BOB 0.00"
                ])
        
        productos_table = Table(productos_data, colWidths=[50, 250, 70, 80, 70])
        productos_table.setStyle(TableStyle([
            # Encabezado
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1565C0")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            
            # Contenido
            ('GRID', (0, 0), (-1, -1), 0.25, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0F8FF")]),
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # Item
            ('ALIGN', (2, 1), (-1, -1), 'CENTER'),  # Cantidad, precios
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(productos_table)
        story.append(Spacer(1, 20))
        
        # Totales (similar al formato del PDF ejemplo)
        totales_data = [
            [Paragraph("<b>Subtotal</b>", box_label), Paragraph(f"BOB {total_general:,.2f}", box_value)],
            [Paragraph("<b>Impuestos</b>", box_label), Paragraph("No incluidos", box_value)],
            [Paragraph("<b>Total</b>", box_label), Paragraph(f"<b>BOB {total_general:,.2f}</b>", styles['Normal'])]
        ]
        
        totales_table = Table(totales_data, colWidths=[120, 100], hAlign='RIGHT')
        totales_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#E8F5E8")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#4CAF50")),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(totales_table)
        story.append(Spacer(1, 30))
        
        # Notas
        nota_text = ("Gracias por su preferencia. Esta cotización es válida por 30 días. "
                    "Precios en Bolivianos. Productos sujetos a disponibilidad de stock.")
        
        nota_style = ParagraphStyle(
            'NotaStyle',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor("#455A64"),
            spaceAfter=30
        )
        
        story.append(Paragraph(f"<i>Notas:</i> {nota_text}", nota_style))
        
        # Firmas
        firma_table = Table([
            ["______________________________", "______________________________"],
            [Paragraph("Firma y Sello New Chem", styles['Normal']), 
             Paragraph("Firma del Cliente", styles['Normal'])]
        ], colWidths=[260, 260])
        
        firma_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(firma_table)
        
        # Construir PDF
        doc.build(story)
        
        return {
            "status": "success",
            "mensaje": f"📄 Cotización generada exitosamente",
            "detalles": {
                "archivo": filename,
                "ruta_completa": filepath,
                "cliente": datos_cliente.get("nombre", "Sin nombre"),
                "numero_cotizacion": cotizacion_num,
                "productos_cotizados": productos_validos,
                "productos_solicitados": len(productos),
                "total_bs": total_general,
                "total_formatted": f"{total_general:,.2f} Bs",
                "fecha_generacion": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al generar cotización: {str(e)}",
            "detalles": None
        }

def generar_qr_pago(monto: float, referencia: str = None, output_dir: str = "qr_pagos/") -> Dict:
    """
    Genera un QR de pago con imagen personalizada para AgroPartners.
    
    Args:
        monto: Monto en Bolivianos
        referencia: Referencia de la transacción
        output_dir: Directorio donde guardar la imagen
        
    Returns:
        Dict con información del QR generado
    """
    try:
        # Crear directorio si no existe
        os.makedirs(output_dir, exist_ok=True)
        
        # Generar datos únicos
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        transaction_id = f"AGP_{timestamp}_{int(monto)}"
        
        # Datos para el QR (formato simple para pruebas)
        qr_data = {
            "empresa": "New Chem",
            "monto": monto,
            "moneda": "BOB",
            "referencia": referencia or f"Pago-{timestamp}",
            "transaction_id": transaction_id,
            "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "cuenta": "000-123456-01"
        }
        
        # Convertir a string para QR
        qr_string = f"New Chem|{monto}BOB|{qr_data['referencia']}|{transaction_id}|{qr_data['fecha']}"
        
        # Generar QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=4,
        )
        qr.add_data(qr_string)
        qr.make(fit=True)
        
        # Crear imagen del QR
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Crear imagen final con diseño
        img_width, img_height = 400, 500
        final_image = Image.new('RGB', (img_width, img_height), 'white')
        draw = ImageDraw.Draw(final_image)
        
        # Intentar cargar fuente, si no usar la default
        try:
            title_font = ImageFont.truetype("arial.ttf", 20)
            normal_font = ImageFont.truetype("arial.ttf", 14)
            small_font = ImageFont.truetype("arial.ttf", 12)
        except:
            title_font = ImageFont.load_default()
            normal_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        # Título
        title = "NEW CHEM"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((img_width - title_width) // 2, 20), title, fill="green", font=title_font)
        
        # Subtítulo
        subtitle = "Código QR de Pago"
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=normal_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        draw.text(((img_width - subtitle_width) // 2, 50), subtitle, fill="black", font=normal_font)
        
        # Información del pago
        info_y = 80
        info_lines = [
            f"Monto: {monto:,.2f} Bs",
            f"Fecha: {qr_data['fecha']}",
            f"Ref: {qr_data['referencia']}",
            f"ID: {transaction_id}"
        ]
        
        for line in info_lines:
            line_bbox = draw.textbbox((0, 0), line, font=small_font)
            line_width = line_bbox[2] - line_bbox[0]
            draw.text(((img_width - line_width) // 2, info_y), line, fill="black", font=small_font)
            info_y += 20
        
        # Insertar QR en el centro
        qr_size = 200
        qr_resized = qr_image.resize((qr_size, qr_size))
        qr_x = (img_width - qr_size) // 2
        qr_y = 180
        final_image.paste(qr_resized, (qr_x, qr_y))
        
        # Instrucciones
        instructions_y = qr_y + qr_size + 20
        instructions = [
            "Escanea con tu app bancaria",
            "o billetera digital",
            "para realizar el pago"
        ]
        
        for instruction in instructions:
            inst_bbox = draw.textbbox((0, 0), instruction, font=small_font)
            inst_width = inst_bbox[2] - inst_bbox[0]
            draw.text(((img_width - inst_width) // 2, instructions_y), instruction, fill="gray", font=small_font)
            instructions_y += 16
        
        # Guardar imagen
        filename = f"QR_PAGO_AGP_{timestamp}.png"
        filepath = os.path.join(output_dir, filename)
        final_image.save(filepath)
        
        return {
            "status": "success",
            "mensaje": f"🔲 QR de pago generado exitosamente",
            "detalles": {
                "archivo": filename,
                "ruta_completa": filepath,
                "transaction_id": transaction_id,
                "monto_bs": monto,
                "referencia": qr_data['referencia'],
                "fecha_generacion": qr_data['fecha'],
                "qr_data": qr_data,
                "instrucciones": "Presentar QR al cliente para escanear con app bancaria"
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al generar QR: {str(e)}",
            "detalles": None
        }


def generar_factura(datos_cliente: Dict, productos: List[Dict], datos_pago: Dict = None, output_dir: str = "facturas/") -> Dict:
    """
    Genera una factura profesional en PDF estilo boliviano para AgroPartners.
    
    Args:
        datos_cliente: {"nombre": "", "nit": "", "direccion": "", "telefono": "", "email": ""}
        productos: [{"codigo": "", "cantidad": 0, "precio_unitario": 0}]
        datos_pago: {"metodo": "transferencia", "referencia": "", "fecha_pago": ""}
        output_dir: Directorio donde guardar el PDF
        
    Returns:
        Dict con información del PDF generado
    """
    try:
        # Crear directorio si no existe
        os.makedirs(output_dir, exist_ok=True)
        
        # Generar datos únicos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Número de factura
        factura_num = f"{len(os.listdir(output_dir)) + 1:010d}"
        filename = f"FACTURA_AGP_{factura_num}_{timestamp}.pdf"
        filepath = os.path.join(output_dir, filename)
        
        # Crear documento
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            leftMargin=15*mm,
            rightMargin=15*mm,
            topMargin=12*mm,
            bottomMargin=12*mm,
            title=f"Factura New Chem {factura_num}",
            author="New Chem S.R.L."
        )
        
        styles = getSampleStyleSheet()
        
        # Estilos para factura boliviana
        lbl = ParagraphStyle('lbl', parent=styles['Normal'], fontSize=8.3, textColor=colors.black)
        val = ParagraphStyle('val', parent=styles['Normal'], fontSize=8.3)
        bold = ParagraphStyle('bold', parent=styles['Normal'], fontSize=8.3, fontName='Helvetica-Bold')
        tiny = ParagraphStyle('tiny', parent=styles['Normal'], fontSize=7.3, textColor=colors.HexColor("#37474F"))
        
        elements = []
        
        # Encabezado empresa vs datos fiscales
        left_rows = [
            [Paragraph("<b>New Chem S.R.L.</b>", styles['Heading3'])],
            [Paragraph("CASA MATRIZ", bold)],
            [Paragraph("Av. Tecnológica 123, Santa Cruz - Bolivia", val)],
            [Paragraph("Teléfono: +591 3 333 3333", val)],
            [Spacer(1, 2)],
            [Paragraph("Sucursal Principal Santa Cruz", val)],
        ]
        left_block = Table(left_rows, colWidths=[95*mm])
        
        right_rows = [
            [Paragraph("<b>FACTURA</b>", styles['Heading2'])],
            [Paragraph("Con derecho a crédito fiscal", val)],
            [Paragraph("<b>NIT:</b> 123456789", val)],
            [Paragraph(f"<b>FACTURA No:</b> {factura_num}", val)],
            [Paragraph("<b>CÓD. AUTORIZACIÓN:</b>", val)],
            [Paragraph("A1B2C3D4E5F6789012345678901234567890", tiny)],
            [Paragraph("12345678901234567890", tiny)],
        ]
        right_block = Table(right_rows, colWidths=[80*mm])
        
        header = Table([[left_block, right_block]], colWidths=[95*mm, 80*mm])
        header.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP")]))
        elements.append(header)
        elements.append(Spacer(1, 3))
        elements.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#B0BEC5")))
        elements.append(Spacer(1, 3))
        
        # Términos crediticios
        terms = Table([
            [Paragraph("<b>Término Crediticio:</b> Contado", val),
             Paragraph(f"<b>Fecha:</b> {datetime.now().strftime('%d/%m/%Y')}", val)]
        ], colWidths=[95*mm, 80*mm])
        elements.append(terms)
        elements.append(Spacer(1, 2))
        
        # Datos del cliente
        meses = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio",
                "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
        fecha_actual = datetime.now()
        fecha_literal = f"{fecha_actual.day} de {meses[fecha_actual.month]} de {fecha_actual.year}"
        
        client_info = Table([
            [Paragraph(f"<b>Lugar y fecha:</b> Santa Cruz, {fecha_literal}", val),
             Paragraph(f"<b>NIT/CI:</b> {datos_cliente.get('nit', 'S/N')}", val)],
            [Paragraph(f"<b>Señor(es):</b> {datos_cliente.get('nombre', '')}", val),
             Paragraph(f"<b>Código Cliente:</b> {datos_cliente.get('codigo', 'N/A')}", val)],
        ], colWidths=[120*mm, 55*mm])
        client_info.setStyle(TableStyle([("BOTTOMPADDING", (0,0), (-1,-1), 2)]))
        elements.append(client_info)
        elements.append(Spacer(1, 2))
        
        # Tabla de detalle estilo boliviano
        col_widths_mm = [15, 21, 72, 12, 23, 15, 22]
        col_widths = [w*mm for w in col_widths_mm]
        
        header_row = [
            Paragraph("<b>CANTIDAD</b>", lbl),
            Paragraph("<b>COD. INT.</b>", lbl),
            Paragraph("<b>CONCEPTO</b>", lbl),
            Paragraph("<b>UM</b>", lbl),
            Paragraph("<b>P. UNIT.</b>", lbl),
            Paragraph("<b>DSCTO (%)</b>", lbl),
            Paragraph("<b>SUBTOTAL</b>", lbl),
        ]
        
        rows = [header_row]
        subtotal_general = 0
        
        for item in productos:
            producto_info = validar_stock_precios_real(item["codigo"], item["cantidad"])
            
            if producto_info["encontrado"]:
                prod = producto_info["producto"]
                precio_unit = producto_info["precios"]["precio_unitario_bs"]
                subtotal_item = precio_unit * item["cantidad"]
                subtotal_general += subtotal_item
                
                concepto = f"{prod['nombre']} - {prod['categoria']}"
                if len(concepto) > 60:
                    concepto = concepto[:57] + "..."
                
                rows.append([
                    Paragraph(str(item["cantidad"]), val),
                    Paragraph(prod["codigo"], val),
                    Paragraph(concepto, val),
                    Paragraph(prod["unidad"], val),
                    Paragraph(f"{precio_unit:,.2f}", val),
                    Paragraph("0.00", val),
                    Paragraph(f"{subtotal_item:,.2f}", val)
                ])
        
        tabla = Table(rows, colWidths=col_widths)
        tabla.setStyle(TableStyle([
            ("GRID", (0,0), (-1,-1), 0.5, colors.HexColor("#B0BEC5")),
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#ECEFF1")),
            ("ALIGN", (0,0), (-1,0), "CENTER"),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("ALIGN", (0,1), (1,-1), "CENTER"),
            ("ALIGN", (3,1), (6,-1), "CENTER"),
            ("LEFTPADDING", (2,1), (2,-1), 3),
            ("RIGHTPADDING", (2,1), (2,-1), 3),
            ("TOPPADDING", (0,1), (-1,-1), 3.5),
            ("BOTTOMPADDING", (0,1), (-1,-1), 3.5),
        ]))
        elements.append(tabla)
        elements.append(Spacer(1, 4))
        
        # Totales
        descuento = 0.00
        total_final = subtotal_general - descuento
        
        # Función básica para convertir números a texto
        def numero_a_literal(numero):
            try:
                entero = int(numero)
                decimales = int((numero - entero) * 100)
                
                if entero == 0:
                    return f"CERO {decimales:02d}/100 Bolivianos"
                elif entero < 1000:
                    return f"{entero} {decimales:02d}/100 Bolivianos"
                else:
                    return f"{entero:,} {decimales:02d}/100 Bolivianos".replace(",", " MIL ")
            except:
                return f"{numero:,.0f} BOLIVIANOS"
        
        literal = numero_a_literal(total_final)
        
        totals = Table([
            [Paragraph(f"<b>T/C Venta:</b> 6.96", val), 
             Paragraph(f"<b>SubTotal Bs:</b> {subtotal_general:,.2f}", val)],
            [Paragraph(f"<b>Descuento Bs:</b> {descuento:,.2f}", val), 
             Paragraph(f"<b>Total Bs:</b> {total_final:,.2f}", val)],
            [Paragraph(f"<b>Importe base para Crédito Fiscal:</b> {total_final:,.2f}", val), 
             Paragraph("", val)],
        ], colWidths=[95*mm, 80*mm])
        elements.append(totals)
        elements.append(Spacer(1, 3))
        
        elements.append(Table([[Paragraph(f"<b>Son:</b> {literal}", val)]], colWidths=[175*mm]))
        elements.append(Spacer(1, 2))
        
        if datos_pago:
            elements.append(Table([[Paragraph(f"Método de pago: {datos_pago.get('metodo', 'Transferencia')} - Ref: {datos_pago.get('referencia', 'N/A')}", val)]], colWidths=[175*mm]))
        
        elements.append(Spacer(1, 5))
        
        # Leyendas legales bolivianas
        elements.append(Paragraph('"ESTA FACTURA CONTRIBUYE AL DESARROLLO DEL PAÍS, EL USO ILÍCITO DE ÉSTA SERÁ SANCIONADO DE ACUERDO A LEY".', tiny))
        elements.append(Paragraph('LEY N° 453: EL PROVEEDOR DEBERÁ ENTREGAR EL PRODUCTO EN LAS MODALIDADES Y TÉRMINOS OFERTADOS O CONVENIDOS.', tiny))
        elements.append(Spacer(1, 2.5))
        elements.append(Paragraph('ESTE DOCUMENTO ES LA REPRESENTACIÓN GRÁFICA DE UN DOCUMENTO FISCAL DIGITAL EMITIDO EN UNA MODALIDAD DE FACTURACIÓN EN LÍNEA.', tiny))
        
        # Construir PDF
        doc.build(elements)
        
        return {
            "status": "success",
            "mensaje": f"🧾 Factura generada exitosamente",
            "detalles": {
                "archivo": filename,
                "ruta_completa": filepath,
                "numero_factura": factura_num,
                "cliente": datos_cliente.get("nombre", "Sin nombre"),
                "subtotal_bs": subtotal_general,
                "descuento_bs": descuento,
                "total_bs": total_final,
                "total_formatted": f"{total_final:,.2f} Bs",
                "fecha_generacion": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                "productos_facturados": len([p for p in productos if validar_stock_precios_real(p["codigo"], p["cantidad"])["encontrado"]])
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al generar factura: {str(e)}",
            "detalles": None
        }

def confirmar_pago(transaction_id: str, account_id: str, conversation_id: str, datos_cliente: Dict, productos: List[Dict]) -> Dict:
    """SIMULA confirmación de pago y genera factura + ticket"""
    try:
        import time
        time.sleep(2)  # Simular procesamiento
        
        datos_pago = {
            "metodo": "Transferencia/QR",
            "referencia": transaction_id,
            "fecha_pago": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        }
        
        # Generar factura
        resultado_factura = generar_factura(datos_cliente, productos, datos_pago)
        
        if resultado_factura["status"] == "success":
            # Importar send_local_file aquí para evitar problemas circulares
            from tools import send_local_file
            
            # Enviar factura
            filepath = resultado_factura["detalles"]["ruta_completa"]
            send_local_file(account_id, conversation_id, filepath, "3HEfwgZ9EQoRLJrkmCtUf4rY")
            
            # Generar ticket visual Y guardar en tracking
            ticket_resultado = generar_ticket_seguimiento(datos_cliente, productos, transaction_id, conversation_id)
            
            # Enviar ticket al cliente
            if ticket_resultado["status"] == "success":
                ticket_filepath = ticket_resultado["detalles"]["ruta_completa"]
                send_local_file(account_id, conversation_id, ticket_filepath, "3HEfwgZ9EQoRLJrkmCtUf4rY")
            
            return {
                "status": "success",
                "mensaje": f"✅ ¡Pago confirmado!\n💳 Transacción: {transaction_id}\n🧾 Factura enviada\n🎫 Ticket: {ticket_resultado['ticket_id']}\n📦 Pedido en preparación"
            }
        else:
            return {"status": "error", "mensaje": f"⚠️ Error al generar factura"}
            
    except Exception as e:
        return {"status": "error", "mensaje": f"❌ Error: {str(e)}"}


def generar_orden_compra(datos_cliente: Dict, productos: List[Dict], datos_empresa: Dict = None, output_dir: str = "ordenes_compra/") -> Dict:
    try:
        # Crear directorio si no existe
        os.makedirs(output_dir, exist_ok=True)
        
        # Generar datos únicos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        cliente_clean = "".join(c for c in datos_cliente.get("nombre", "cliente") if c.isalnum() or c in (' ', '-', '_')).strip()
        
        # Número de orden de compra
        orden_num = f"OC-AGP-{timestamp}"
        filename = f"ORDEN_COMPRA_{orden_num}_{cliente_clean[:15]}.pdf"
        filepath = os.path.join(output_dir, filename)
        
        # Crear documento
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            leftMargin=20*mm,
            rightMargin=20*mm,
            topMargin=15*mm,
            bottomMargin=15*mm,
            title=f"Orden de Compra {orden_num}",
            author="New Chem S.R.L."
        )
        
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'OrdenTitleStyle',
            parent=styles['Title'],
            alignment=TA_CENTER,
            fontSize=16,
            leading=20,
            spaceAfter=15,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        )
        
        header_style = ParagraphStyle(
            'HeaderStyle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        )
        
        normal_style = ParagraphStyle(
            'NormalStyle',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.black
        )
        
        small_style = ParagraphStyle(
            'SmallStyle',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.black
        )
        
        elements = []
        
        logo_table = Table([
            [Paragraph("New Chem", normal_style), Paragraph("ORDEN DE COMPRA", title_style)]
        ], colWidths=[40*mm, 140*mm])
        
        logo_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (0,0), colors.HexColor("#F0F0F0")),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN', (1,0), (1,0), 'CENTER'),
            ('FONTNAME', (0,0), (0,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (0,0), 10),
        ]))
        
        elements.append(logo_table)
        elements.append(Spacer(1, 10))
        
        empresa_data = [
            [
                Paragraph("<b>NOMBRE DE LA EMPRESA:</b>", header_style),
                Paragraph("", normal_style),
                Paragraph("<b>ORDEN DE COMPRA N°:</b>", header_style),
                Paragraph(orden_num, normal_style)
            ],
            [
                Paragraph("<b>NIT N°:</b>", header_style),
                Paragraph(datos_empresa.get("nit", "N/A") if datos_empresa else "123456789", normal_style),
                Paragraph("<b>FECHA:</b>", header_style),
                Paragraph(datetime.now().strftime("%d/%m/%Y"), normal_style)
            ],
            [
                Paragraph("<b>DIRECCIÓN FISCAL:</b>", header_style),
                Paragraph(datos_empresa.get("direccion", "Dirección Fiscal") if datos_empresa else "Santa Cruz - Bolivia", normal_style),
                Paragraph("<b>EMAIL:</b>", header_style),
                Paragraph(datos_empresa.get("email", "email@empresa.com") if datos_empresa else datos_cliente.get("email", ""), normal_style)
            ],
            [
                Paragraph("<b>TELÉFONO:</b>", header_style),
                Paragraph(datos_empresa.get("telefono", "+591 700-00000") if datos_empresa else datos_cliente.get("telefono", ""), normal_style),
                Paragraph("", normal_style),
                Paragraph("", normal_style)
            ]
        ]
        
        empresa_table = Table(empresa_data, colWidths=[40*mm, 60*mm, 40*mm, 40*mm])
        empresa_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 5),
            ('RIGHTPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        
        elements.append(empresa_table)
        elements.append(Spacer(1, 10))
        
        # Datos del proveedor (AgroPartners)
        proveedor_data = [
            [
                Paragraph("<b>PROVEEDOR:</b>", header_style),
                Paragraph("New Chem S.R.L.", normal_style),
                Paragraph("<b>CORREO:</b>", header_style),
                Paragraph("contacto@newchem.com", normal_style)
            ],
            [
                Paragraph("<b>NIT N°:</b>", header_style),
                Paragraph("123456789", normal_style),
                Paragraph("<b>TELÉFONO:</b>", header_style),
                Paragraph("+591 3 333 3333", normal_style)
            ],
            [
                Paragraph("<b>DIRECCIÓN:</b>", header_style),
                Paragraph("Av. Tecnológica 123, Santa Cruz - Bolivia", normal_style),
                Paragraph("<b>CONTACTO VENTAS:</b>", header_style),
                Paragraph("New Chem Ventas", normal_style)
            ],
            [
                Paragraph("", normal_style),
                Paragraph("", normal_style),
                Paragraph("<b>FAX:</b>", header_style),
                Paragraph("N/A", normal_style)
            ]
        ]
        
        proveedor_table = Table(proveedor_data, colWidths=[40*mm, 60*mm, 40*mm, 40*mm])
        proveedor_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 5),
            ('RIGHTPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        
        elements.append(proveedor_table)
        elements.append(Spacer(1, 8))
        
        # Nota de despacho
        nota_empresa = datos_cliente.get("nombre", "nuestra Empresa")
        nota_text = f"Favor despachar a Nombre de {nota_empresa} el siguiente material:"
        
        elements.append(Paragraph(nota_text, normal_style))
        elements.append(Spacer(1, 10))
        
        productos_header = [
            Paragraph("<b>ÍTEM</b>", small_style),
            Paragraph("<b>PRODUCTO</b>", small_style),
            Paragraph("<b>CANTIDAD</b>", small_style),
            Paragraph("<b>UNIDAD</b>", small_style),
            Paragraph("<b>PRECIO<br/>UNITARIO</b>", small_style),
            Paragraph("<b>VALOR TOTAL</b>", small_style)
        ]
        
        productos_data = [productos_header]
        subtotal_general = 0
        productos_procesados = 0
        
        for idx, item in enumerate(productos, 1):
            producto_info = validar_stock_precios_real(item["codigo"], item["cantidad"])
            
            if producto_info["encontrado"]:
                prod = producto_info["producto"]
                precio_unit = producto_info["precios"]["precio_unitario_bs"]
                valor_total = precio_unit * item["cantidad"]
                subtotal_general += valor_total
                
                productos_data.append([
                    str(idx),
                    f"{prod['nombre']} - {prod['categoria']}",
                    str(item["cantidad"]),
                    prod["unidad"],
                    f"{precio_unit:,.2f}",
                    f"{valor_total:,.2f}"
                ])
                productos_procesados = idx
            else:
                productos_data.append([
                    str(idx),
                    "PRODUCTO NO ENCONTRADO",
                    str(item["cantidad"]),
                    "N/A",
                    "0.00",
                    "0.00"
                ])
                productos_procesados = idx
        
        filas_minimas = max(5, productos_procesados + 3)
        filas_actuales = len(productos_data) - 1  # -1 por el header
        
        for i in range(filas_actuales + 1, filas_minimas + 1):
            productos_data.append([str(i), "", "", "", "", ""])
        
        productos_table = Table(productos_data, colWidths=[15*mm, 70*mm, 20*mm, 20*mm, 25*mm, 30*mm])
        productos_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#E0E0E0")),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('ALIGN', (0,0), (0,-1), 'CENTER'),  # ÍTEM centrado
            ('ALIGN', (2,0), (-1,-1), 'CENTER'),  # Cantidad, unidad, precios centrados
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 3),
            ('RIGHTPADDING', (0,0), (-1,-1), 3),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ]))
        
        elements.append(productos_table)
        elements.append(Spacer(1, 5))
        
        # Observaciones
        obs_table = Table([
            [Paragraph("<b>Observaciones y/o Comentarios:</b>", normal_style), "", "", ""]
        ], colWidths=[45*mm, 45*mm, 45*mm, 45*mm])
        
        obs_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('SPAN', (0,0), (-1,0)),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 15),
            ('BOTTOMPADDING', (0,0), (-1,-1), 15),
        ]))
        
        elements.append(obs_table)
        elements.append(Spacer(1, 5))
        
        # Totales
        iva_tasa = 0.00  # Sin IVA por defecto
        iva_monto = subtotal_general * iva_tasa
        total_final = subtotal_general + iva_monto
        
        totales_data = [
            ["", "", "", f"SUBTOTAL:", f"{subtotal_general:,.2f}"],
            ["", "", "", f"I.V.A. {iva_tasa*100:.0f}%:", f"{iva_monto:,.2f}"],
            ["", "", "", f"TOTAL A PAGAR:", f"{total_final:,.2f}"]
        ]
        
        totales_table = Table(totales_data, colWidths=[45*mm, 45*mm, 30*mm, 30*mm, 30*mm])
        totales_table.setStyle(TableStyle([
            ('GRID', (3,0), (-1,-1), 0.5, colors.black),
            ('FONTNAME', (3,0), (-1,-1), 'Helvetica-Bold'),
            ('ALIGN', (3,0), (-1,-1), 'CENTER'),
            ('VALIGN', (3,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (3,0), (-1,-1), 5),
            ('RIGHTPADDING', (3,0), (-1,-1), 5),
            ('TOPPADDING', (3,0), (-1,-1), 4),
            ('BOTTOMPADDING', (3,0), (-1,-1), 4),
        ]))
        
        elements.append(totales_table)
        elements.append(Spacer(1, 10))
        
        # Firmas y fechas - SIN fila vacía en el medio
        firma_data = [
            [
                Paragraph("<b>Requerido por:</b>", normal_style),
                Paragraph("<b>Revisado por:</b>", normal_style),
                Paragraph("<b>Aprobado por:</b>", normal_style),
                Paragraph(f"<b>N° de requisición:</b><br/>{orden_num}", small_style)
            ],
            [
                Paragraph("<b>Fecha:</b>", normal_style),
                Paragraph("<b>Fecha:</b>", normal_style),
                Paragraph("<b>Fecha:</b>", normal_style),
                ""
            ]
        ]
        
        firma_table = Table(firma_data, colWidths=[45*mm, 45*mm, 45*mm, 45*mm], rowHeights=[20*mm, 8*mm])
        firma_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING', (0,0), (-1,-1), 5),
            ('RIGHTPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        
        elements.append(firma_table)
        
        # Construir PDF
        doc.build(elements)
        
        return {
            "status": "success",
            "mensaje": f"📋 Orden de compra generada exitosamente",
            "detalles": {
                "archivo": filename,
                "ruta_completa": filepath,
                "numero_orden": orden_num,
                "cliente": datos_cliente.get("nombre", "Sin nombre"),
                "proveedor": "New Chem S.R.L.",
                "subtotal_bs": subtotal_general,
                "iva_bs": iva_monto,
                "total_bs": total_final,
                "total_formatted": f"{total_final:,.2f} Bs",
                "fecha_generacion": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                "productos_en_orden": len([p for p in productos if validar_stock_precios_real(p["codigo"], p["cantidad"])["encontrado"]])
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al generar orden de compra: {str(e)}",
            "detalles": None
        }

# =============================================================================
# FUNCIONES AUXILIARES
# =============================================================================

def calcular_resumen_cotizacion(productos: List[Dict]) -> Dict:
    """Calcula resumen de una cotización sin generar PDF"""
    total_bs = 0
    productos_validos = 0
    productos_sin_stock = 0
    
    for item in productos:
        resultado = validar_stock_precios_real(item["codigo"], item["cantidad"])
        if resultado["encontrado"]:
            productos_validos += 1
            total_bs += resultado["precios"]["precio_total_bs"]
            if not resultado["stock"]["hay_suficiente"]:
                productos_sin_stock += 1
    
    return {
        "total_productos": len(productos),
        "productos_validos": productos_validos,
        "productos_sin_stock": productos_sin_stock,
        "total_bs": total_bs,
        "total_formatted": f"{total_bs:,.2f} Bs"
    }

def generar_ticket_seguimiento(datos_cliente: Dict, productos: List[Dict], transaction_id: str, conversation_id: str, output_dir: str = "tickets/") -> Dict:
    """Genera ticket visual y guarda tracking en la base de datos"""
    try:
        os.makedirs(output_dir, exist_ok=True)
        
        # Generar ID único del ticket
        ticket_id = f"AGP-{conversation_id[-6:].upper()}-{datetime.now().strftime('%m%d')}"
        
        # Crear imagen del ticket
        img_width, img_height = 400, 600
        ticket_image = Image.new('RGB', (img_width, img_height), 'white')
        draw = ImageDraw.Draw(ticket_image)
        
        # Fuentes
        try:
            title_font = ImageFont.truetype("arial.ttf", 16)
            normal_font = ImageFont.truetype("arial.ttf", 12)
            small_font = ImageFont.truetype("arial.ttf", 10)
        except:
            title_font = ImageFont.load_default()
            normal_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
        
        y_pos = 20
        
        # Título del ticket
        title = "TICKET DE SEGUIMIENTO"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((img_width - title_width) // 2, y_pos), title, fill="black", font=title_font)
        y_pos += 35
        
        # Logo/Empresa
        company = " NEW CHEM"
        company_bbox = draw.textbbox((0, 0), company, font=normal_font)
        company_width = company_bbox[2] - company_bbox[0]
        draw.text(((img_width - company_width) // 2, y_pos), company, fill="green", font=normal_font)
        y_pos += 25
        
        # Dirección
        address = "Av. Tecnológica 123, Santa Cruz"
        address_bbox = draw.textbbox((0, 0), address, font=small_font)
        address_width = address_bbox[2] - address_bbox[0]
        draw.text(((img_width - address_width) // 2, y_pos), address, fill="gray", font=small_font)
        y_pos += 30
        
        # Línea separadora
        draw.line([(50, y_pos), (img_width-50, y_pos)], fill="black", width=1)
        y_pos += 20
        
        # Información del ticket
        info_lines = [
            f"Ticket ID: {ticket_id}",
            f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            f"Cliente: {datos_cliente.get('nombre', 'N/A')}",
            f"Transacción: {transaction_id}",
            "",
            "PRODUCTOS:"
        ]
        
        for line in info_lines:
            if line:
                draw.text((30, y_pos), line, fill="black", font=small_font)
            y_pos += 18
        
        # Lista de productos
        total_items = 0
        for item in productos:
            producto_info = validar_stock_precios_real(item["codigo"], item["cantidad"])
            if producto_info["encontrado"]:
                prod = producto_info["producto"]
                producto_line = f"• {item['cantidad']} {prod['unidad']} - {prod['nombre']}"
                if len(producto_line) > 45:
                    producto_line = producto_line[:42] + "..."
                draw.text((40, y_pos), producto_line, fill="black", font=small_font)
                total_items += item["cantidad"]
                y_pos += 16
        
        y_pos += 10
        
        # Estado
        estado_lines = [
            f"Total items: {total_items}",
            "Estado: EN PREPARACIÓN",
            "",
            "Recoger en:",
            "Av. Tecnológica 123",
            "Lun-Vie: 8:00-18:00",
            "Sáb: 8:00-13:00"
        ]
        
        for line in estado_lines:
            color = "green" if "EN PREPARACIÓN" in line else "black"
            weight = title_font if "Estado:" in line else small_font
            draw.text((30, y_pos), line, fill=color, font=weight)
            y_pos += 16
        
        # Código de barras simulado
        y_pos += 20
        barcode_y = y_pos
        for i in range(0, img_width-60, 3):
            if i % 6 == 0:
                draw.rectangle([30+i, barcode_y, 32+i, barcode_y+30], fill="black")
        
        y_pos += 50
        
        # Mensaje final
        thank_msg = "¡Gracias por tu compra!"
        thank_bbox = draw.textbbox((0, 0), thank_msg, font=normal_font)
        thank_width = thank_bbox[2] - thank_bbox[0]
        draw.text(((img_width - thank_width) // 2, y_pos), thank_msg, fill="black", font=normal_font)
        
        # Guardar imagen
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"TICKET_{ticket_id}_{timestamp}.png"
        filepath = os.path.join(output_dir, filename)
        ticket_image.save(filepath)
        
        # Guardar en tracking_database (como agregar producto al catálogo)
        tracking_data = {
            "ticket_id": ticket_id,
            "conversation_id": conversation_id,
            "transaction_id": transaction_id,
            "cliente": datos_cliente,
            "productos": productos,
            "estado": "EN_PREPARACION",
            "fecha_creacion": datetime.now().isoformat(),
            "fecha_actualizacion": datetime.now().isoformat(),
            "notas": "Pedido en preparación - listo para recoger"
        }
        
        agregar_tracking(tracking_data)
        
        return {
            "status": "success",
            "mensaje": "🎫 Ticket de seguimiento generado",
            "ticket_id": ticket_id,
            "detalles": {
                "archivo": filename,
                "ruta_completa": filepath,
                "fecha_generacion": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al generar ticket: {str(e)}",
            "ticket_id": None,
            "detalles": None
        }
