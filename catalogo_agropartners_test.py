# Catálogo actualizado con precios en Bolivianos
# Reemplaza el archivo catalogo_agropartners.py existente

portafolio_agropartners_2025 = [
    {
        "codigo": "H-SEAL",
        "nombre": "SEAL",
        "categoria": "Herbicida",
        "descripcion": "Herbicida selectivo de pre y postemergencia, con acción sistémica y de contacto.",
        "cultivos": ["Maíz", "Sorgo"],
        "plagas_objetivo": ["Verdolaga (Quinuilla)", "Malva taporita (Chiori)", "Chiori"],
        "dosis": "3–4 L/ha (Maíz); 3 L/ha (Sorgo)",
        "presentaciones": ["20 L"],
        "precio_bs": 850.00,  # Precio por litro en Bolivianos
        "precio_presentacion": 17000.00,  # 20L x 850 Bs/L
        "stock_disponible": 60,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/seal.jpg"
    },
    {
        "codigo": "H-SINERGY",
        "nombre": "SINERGY",
        "categoria": "Herbicida",
        "descripcion": "Herbicida selectivo postemergente, de rápida absorción y amplio espectro.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Rogelia (Orizahá)", "Cadillo", "Pata de gallina", "Pata de gallo"],
        "dosis": "0.3–0.5 L/ha",
        "presentaciones": ["10 L", "20 L"],
        "precio_bs": 1200.00,
        "precio_presentacion": 12000.00,  # Precio para presentación de 10L
        "stock_disponible": 30,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/sinergy.jpg"
    },
    {
        "codigo": "H-DRIER",
        "nombre": "DRIER",
        "categoria": "Herbicida",
        "descripcion": "Herbicida de contacto y desecante de rápida acción.",
        "cultivos": ["Barbecho químico"],
        "plagas_objetivo": ["Chiori"],
        "dosis": "2 L/ha",
        "presentaciones": ["20 L", "200 L"],
        "precio_bs": 680.00,
        "precio_presentacion": 13600.00,  # 20L x 680 Bs/L
        "stock_disponible": 240,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/drier.jpg"
    },
    {
        "codigo": "H-GLISATO",
        "nombre": "GLISATO",
        "categoria": "Herbicida",
        "descripcion": "Herbicida no selectivo, sistémico y por translocación; buena performance.",
        "cultivos": ["Barbecho químico"],
        "plagas_objetivo": [
            "Rogelia (Torito)",
            "Verdolaga camba",
            "Emilia (Leche leche)",
            "Sanana (Chiori)",
            "Malva taporita",
            "Chupurujume",
            "Maicillo"
        ],
        "dosis": "2.5–3 L/ha",
        "presentaciones": ["20 L", "200 L"],
        "precio_bs": 420.00,
        "precio_presentacion": 8400.00,  # 20L x 420 Bs/L
        "stock_disponible": 400,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/glisato.jpg"
    },
    {
        "codigo": "I-NICOXAM",
        "nombre": "NICOXAM",
        "categoria": "Insecticida/Acaricida",
        "descripcion": "Insecticida de contacto e ingestión con excelente control para chinches.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Chinche verde pequeño"],
        "dosis": "0.2–0.25 L/ha",
        "presentaciones": ["10 L"],
        "precio_bs": 1450.00,
        "precio_presentacion": 14500.00,  # 10L x 1450 Bs/L
        "stock_disponible": 20,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/nicoxam.jpg"
    },
    {
        "codigo": "I-TRENCH",
        "nombre": "TRENCH",
        "categoria": "Insecticida/Acaricida",
        "descripcion": "Insecticida de contacto e ingestión, con fuerte efecto de choque y volteo.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Chinche café (panza verde)", "Mosca barrenadora"],
        "dosis": "0.3–0.4 L/ha",
        "presentaciones": ["10 L"],
        "precio_bs": 1680.00,
        "precio_presentacion": 16800.00,  # 10L x 1680 Bs/L
        "stock_disponible": 50,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/trench.jpg"
    },
    {
        "codigo": "I-MEXIN",
        "nombre": "MEXIN",
        "categoria": "Insecticida/Acaricida",
        "descripcion": "Insecticida–acaricida de contacto e ingestión, eficaz sobre ácaros.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Ácaro"],
        "dosis": "0.11–0.14 L/ha",
        "presentaciones": ["5 L", "10 L"],
        "precio_bs": 2100.00,
        "precio_presentacion": 10500.00,  # 5L x 2100 Bs/L
        "stock_disponible": 50,
        "unidad": "L",
        "imagen_url": "https://tu-servidor.com/imagenes/mexin.jpg"
    },
    {
        "codigo": "I-FENPRONIL",
        "nombre": "FENPRONIL",
        "categoria": "Insecticida/Acaricida",
        "descripcion": "Insecticida de contacto e ingestión con amplio rango de control.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Picudo gris pequeño", "Trips"],
        "dosis": "45–60 g/100 kg de semilla (tratamiento); 80 g/ha (folio)",
        "presentaciones": ["1 kg"],
        "precio_bs": 2800.00,
        "precio_presentacion": 2800.00,  # 1kg x 2800 Bs/kg
        "stock_disponible": 42,
        "unidad": "kg",
        "imagen_url": "https://tu-servidor.com/imagenes/fenpronil.jpg"
    },
    {
        "codigo": "I-NOATO",
        "nombre": "NOATO",
        "categoria": "Insecticida/Acaricida",
        "descripcion": "Insecticida de contacto e ingestión; formulación diferenciada que no tranca boquillas.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Pegador de hoja"],
        "dosis": "0.125–0.2 kg/ha",
        "presentaciones": ["1 kg"],
        "precio_bs": 3200.00,
        "precio_presentacion": 3200.00,  # 1kg x 3200 Bs/kg
        "stock_disponible": 35,
        "unidad": "kg",
        "imagen_url": "https://tu-servidor.com/imagenes/noato.jpg"
    },
    {
        "codigo": "F-LAYER",
        "nombre": "LAYER",
        "categoria": "Fungicida",
        "descripcion": "Fungicida de contacto, preventivo, curativo, erradicante y protector multisitio.",
        "cultivos": ["Soya"],
        "plagas_objetivo": ["Roya Asiática", "Enfermedades de fin de ciclo"],
        "dosis": "2–3 kg/ha",
        "presentaciones": ["20 kg"],
        "precio_bs": 95.00,
        "precio_presentacion": 1900.00,  # 20kg x 95 Bs/kg
        "stock_disponible": 80,
        "unidad": "kg",
        "imagen_url": "https://tu-servidor.com/imagenes/layer.jpg"
    }
]

# Funcion auxiliar para buscar producto por código
def buscar_producto_por_codigo(codigo: str):
    """Busca un producto en el catálogo por su código"""
    codigo = codigo.strip().upper()
    for producto in portafolio_agropartners_2025:
        if producto["codigo"].upper() == codigo:
            return producto
    return None