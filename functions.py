
from typing import List, Dict, Optional
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

# Importar catálogo actualizado
from catalogo_agropartners_test import portafolio_agropartners_2025, buscar_producto_por_codigo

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

# =============================================================================
# GENERACIÓN DE COTIZACIÓN PDF PROFESIONAL
# =============================================================================

def generar_cotizacion_simulada(datos_cliente: Dict, productos: List[Dict], output_dir: str = "cotizaciones/") -> Dict:
    """
    Genera una cotización en PDF con diseño profesional estilo AgroPartners.
    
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
        filename = f"COT_NEWCHEM_{timestamp}_{cliente_clean[:20]}.pdf"
        filepath = os.path.join(output_dir, filename)
        
        # Crear el documento
        doc = SimpleDocTemplate(
            filepath, 
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=50,
            bottomMargin=40,
            title=f"Cotización New Chem {timestamp}",
            author="New Chem - AgroPartners"
        )
        
        styles = getSampleStyleSheet()
        
        # Estilos personalizados
        title_style = ParagraphStyle(
            'NewChemTitle',
            parent=styles['Title'],
            fontSize=22,
            leading=26,
            alignment=TA_CENTER,
            spaceAfter=15,
            textColor=colors.HexColor("#1B5E20")  # Verde oscuro
        )
        
        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Normal'],
            fontSize=12,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#388E3C"),
            spaceAfter=20
        )
        
        header_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.HexColor("#2E7D32"),
            borderWidth=0,
            borderColor=colors.HexColor("#4CAF50"),
            borderPadding=5
        )
        
        story = []
        
        # Encabezado de la empresa (estilo AgroPartners)
        story.append(Paragraph("NEW CHEM", title_style))
        story.append(Paragraph("AgroPartners - Soluciones Agroindustriales", subtitle_style))
        
        # Información de contacto en tabla
        company_info = Table([
            [Paragraph("📍 Av. Principal #123, Santa Cruz - Bolivia", styles['Normal'])],
            [Paragraph("📞 Tel: +591 700-00000  •  🌐 www.newchem.com", styles['Normal'])],
            [Paragraph("✉️ Email: contacto@newchem.com", styles['Normal'])]
        ], colWidths=[520])
        
        company_info.setStyle(TableStyle([
            ("ALIGN", (0,0), (-1,-1), "CENTER"),
            ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ]))
        
        story.append(company_info)
        story.append(Spacer(1, 15))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#4CAF50")))
        story.append(Spacer(1, 15))
        
        # Título de cotización con número
        cotizacion_num = f"COT-NCH-{timestamp}"
        story.append(Paragraph(f"COTIZACIÓN N° {cotizacion_num}", header_style))
        story.append(Spacer(1, 10))
        
        # Datos del cliente en caja estilizada
        story.append(Paragraph("INFORMACIÓN DEL CLIENTE", header_style))
        
        cliente_data = [
            [
                Paragraph("<b>Cliente/Empresa:</b>", styles['Normal']),
                Paragraph(datos_cliente.get("nombre", ""), styles['Normal']),
                Paragraph("<b>Fecha:</b>", styles['Normal']),
                Paragraph(datetime.now().strftime("%d/%m/%Y"), styles['Normal'])
            ],
            [
                Paragraph("<b>Zona/Región:</b>", styles['Normal']),
                Paragraph(datos_cliente.get("zona", ""), styles['Normal']),
                Paragraph("<b>Teléfono:</b>", styles['Normal']),
                Paragraph(datos_cliente.get("telefono", ""), styles['Normal'])
            ],
            [
                Paragraph("<b>Email:</b>", styles['Normal']),
                Paragraph(datos_cliente.get("email", ""), styles['Normal']),
                Paragraph("<b>Válida hasta:</b>", styles['Normal']),
                Paragraph((datetime.now()).strftime("%d/%m/%Y"), styles['Normal'])
            ]
        ]
        
        cliente_table = Table(cliente_data, colWidths=[100, 140, 100, 140])
        cliente_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#E8F5E8")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#4CAF50")),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(cliente_table)
        story.append(Spacer(1, 20))
        
        # Detalle de productos con diseño mejorado
        story.append(Paragraph("DETALLE DE PRODUCTOS COTIZADOS", header_style))
        
        # Crear tabla de productos
        productos_data = [
            [
                Paragraph("<b>Ítem</b>", styles['Normal']),
                Paragraph("<b>Código</b>", styles['Normal']),
                Paragraph("<b>Producto</b>", styles['Normal']),
                Paragraph("<b>Cantidad</b>", styles['Normal']),
                Paragraph("<b>Precio Unit. (Bs)</b>", styles['Normal']),
                Paragraph("<b>Subtotal (Bs)</b>", styles['Normal'])
            ]
        ]
        
        total_general = 0
        productos_validos = 0
        
        for idx, item in enumerate(productos, 1):
            producto_info = validar_stock_precios_real(item["codigo"], item["cantidad"])
            
            if producto_info["encontrado"]:
                prod = producto_info["producto"]
                precios = producto_info["precios"]
                stock = producto_info["stock"]
                
                # Color de fondo según disponibilidad
                if stock["hay_suficiente"]:
                    status_icon = "✅"
                else:
                    status_icon = "⚠️"
                
                productos_data.append([
                    str(idx),
                    prod["codigo"],
                    f"{prod['nombre']}\n{prod['categoria']} - {prod['descripcion'][:50]}...",
                    f"{item['cantidad']} {prod['unidad']}",
                    f"{precios['precio_unitario_bs']:,.2f}",
                    f"{precios['precio_total_bs']:,.2f} {status_icon}"
                ])
                
                total_general += precios["precio_total_bs"]
                productos_validos += 1
            else:
                productos_data.append([
                    str(idx),
                    item["codigo"],
                    "❌ PRODUCTO NO ENCONTRADO",
                    str(item["cantidad"]),
                    "0.00",
                    "0.00"
                ])
        
        # Fila de total
        productos_data.append([
            "", "", "", "", 
            Paragraph("<b>TOTAL GENERAL:</b>", styles['Normal']),
            Paragraph(f"<b>{total_general:,.2f} Bs</b>", styles['Normal'])
        ])
        
        productos_table = Table(productos_data, colWidths=[30, 60, 180, 80, 80, 90])
        productos_table.setStyle(TableStyle([
            # Encabezados
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2E7D32")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            
            # Datos
            ('TEXTCOLOR', (0, 1), (-1, -2), colors.black),
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # Ítem
            ('ALIGN', (1, 1), (1, -1), 'CENTER'),  # Código
            ('ALIGN', (3, 1), (3, -1), 'CENTER'),  # Cantidad
            ('ALIGN', (4, 1), (-1, -1), 'RIGHT'),  # Precios
            ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            
            # Total
            ('BACKGROUND', (-2, -1), (-1, -1), colors.HexColor("#C8E6C9")),
            ('FONTNAME', (-2, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (-2, -1), (-1, -1), 11),
            
            # Bordes y alternancia
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#4CAF50")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor("#F1F8E9")])
        ]))
        
        story.append(productos_table)
        story.append(Spacer(1, 20))
        
        # Términos y condiciones
        story.append(Paragraph("TÉRMINOS Y CONDICIONES", header_style))
        terminos = [
            "• Precios expresados en Bolivianos (Bs) - Válidos por 15 días calendario",
            "• Forma de pago: Transferencia bancaria (ver datos bancarios abajo)",
            "• Retiro obligatorio en almacén central New Chem - Santa Cruz",
            "• No incluye servicio de transporte ni aplicación técnica",
            "• Productos sujetos a disponibilidad de stock al momento del pedido",
            "• Para asesoría técnica, coordinar visita con ingeniero agrónomo"
        ]
        
        for termino in terminos:
            story.append(Paragraph(termino, styles['Normal']))
        
        story.append(Spacer(1, 15))
        
        # Datos bancarios en caja destacada
        story.append(Paragraph("DATOS BANCARIOS", header_style))
        
        datos_bancarios_table = Table([
            [
                Paragraph("<b>Banco:</b> Banco Ejemplo S.A.", styles['Normal']),
                Paragraph("<b>Titular:</b> New Chem – AgroPartners", styles['Normal'])
            ],
            [
                Paragraph("<b>NIT:</b> 123456789", styles['Normal']),
                Paragraph("<b>Cuenta (Bs):</b> 000-123456-01", styles['Normal'])
            ],
            [
                Paragraph("<b>Cuenta (USD):</b> 000-123456-02", styles['Normal']),
                Paragraph("<b>Email comprobantes:</b> pagos@newchem.com", styles['Normal'])
            ]
        ], colWidths=[260, 260])
        
        datos_bancarios_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#E3F2FD")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#1976D2")),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        
        story.append(datos_bancarios_table)
        story.append(Spacer(1, 20))
        
        # Mensaje de cierre
        story.append(Paragraph(
            "Gracias por su confianza en New Chem. Nuestro equipo técnico está disponible "
            "para brindarle asesoría especializada y garantizar el máximo rendimiento de su cultivo.",
            styles['Normal']
        ))
        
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

# =============================================================================
# PASARELA DE PAGO (PLACEHOLDER PARA IMPLEMENTAR)
# =============================================================================

def generar_qr_pago_real(monto: float, referencia: str = None) -> Dict:
    """
    Genera un QR de pago real (pendiente implementar según pasarela elegida).
    
    Args:
        monto: Monto en Bolivianos
        referencia: Referencia de la transacción
        
    Returns:
        Dict con información del QR generado o error
    """
    try:
        # TODO: Implementar según pasarela de pago seleccionada
        # Opciones en Bolivia: Banco Unión QR, Banco Nacional, etc.
        
        # PLACEHOLDER - Generar ID único mientras tanto
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        transaction_id = f"NCHEM_{timestamp}_{int(monto)}"
        
        return {
            "status": "pending_implementation",
            "mensaje": f"🚧 QR de pago pendiente de implementación",
            "detalles": {
                "transaction_id": transaction_id,
                "monto_bs": monto,
                "referencia": referencia,
                "qr_url": f"https://newchem.com/pago/qr/{transaction_id}",  # URL simulada
                "instrucciones": "Implementar integración con banco según pasarela seleccionada"
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al generar QR: {str(e)}",
            "detalles": None
        }

def confirmar_pago_real(transaction_id: str) -> Dict:
    """
    Confirma un pago en tiempo real (pendiente implementar según pasarela).
    
    Args:
        transaction_id: ID de la transacción a verificar
        
    Returns:
        Dict con estado del pago
    """
    try:
        # TODO: Implementar verificación real con API del banco
        
        return {
            "status": "pending_implementation",
            "mensaje": f"🚧 Verificación de pago pendiente de implementación",
            "detalles": {
                "transaction_id": transaction_id,
                "estado": "pendiente_verificacion",
                "instrucciones": "Implementar webhook de confirmación bancaria"
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "mensaje": f"❌ Error al verificar pago: {str(e)}",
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