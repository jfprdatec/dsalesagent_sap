import json
import os
from datetime import datetime
from typing import Dict, List, Optional

TRACKING_FILE = "tracking_data.json"

def cargar_trackings() -> List[Dict]:
    """Carga trackings desde archivo JSON"""
    if os.path.exists(TRACKING_FILE):
        try:
            with open(TRACKING_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error cargando trackings: {e}")
            return []
    return []

def guardar_trackings(trackings: List[Dict]) -> bool:
    """Guarda trackings al archivo JSON"""
    try:
        with open(TRACKING_FILE, 'w', encoding='utf-8') as f:
            json.dump(trackings, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error guardando trackings: {e}")
        return False

def agregar_tracking(data: Dict) -> bool:
    """Agrega un nuevo tracking y guarda automáticamente al JSON"""
    try:
        trackings = cargar_trackings()
        trackings.append(data)
        return guardar_trackings(trackings)
    except Exception as e:
        print(f"Error agregando tracking: {e}")
        return False

def buscar_tracking_por_id(ticket_id: str) -> Optional[Dict]:
    """Busca un tracking por ticket_id"""
    try:
        trackings = cargar_trackings()
        for tracking in trackings:
            if tracking.get("ticket_id") == ticket_id:
                return tracking
        return None
    except Exception as e:
        print(f"Error buscando tracking: {e}")
        return None

def actualizar_estado_tracking(ticket_id: str, nuevo_estado: str, notas: str = "") -> bool:
    """Actualiza el estado de un tracking existente"""
    try:
        trackings = cargar_trackings()
        for tracking in trackings:
            if tracking.get("ticket_id") == ticket_id:
                tracking["estado"] = nuevo_estado
                tracking["fecha_actualizacion"] = datetime.now().isoformat()
                if notas:
                    tracking["notas"] = notas
                return guardar_trackings(trackings)
        return False
    except Exception as e:
        print(f"Error actualizando tracking: {e}")
        return False

def listar_todos_trackings() -> List[Dict]:
    """Retorna todos los trackings"""
    return cargar_trackings()

def inicializar_archivo_tracking():
    """Crea el archivo JSON vacío si no existe"""
    if not os.path.exists(TRACKING_FILE):
        return guardar_trackings([])
    return True