# Imagen base de Python 3.9 o superior
FROM python:3.9-slim

# Establecer el directorio de trabajo en el contenedor
WORKDIR /app

# Copiar los archivos necesarios al contenedor
COPY . /app

# Crear carpeta temporal con permisos de escritura para todos
RUN mkdir -p /app/tmp && chmod 777 /app/tmp

# Instalar las dependencias del proyecto
RUN pip install --no-cache-dir -r requirements.txt

# Exponer el puerto 7000
EXPOSE 7000

# Comando para ejecutar la aplicación
CMD ["python", "app.py"]