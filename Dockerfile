# 1. Usamos una versión oficial y ligera de Python
FROM python:3.12-slim

# 2. Obligamos a Python a mostrar los logs en tiempo real (vital para Railway)
ENV PYTHONUNBUFFERED=1

# 3. Creamos la carpeta de trabajo
WORKDIR /app

# 4. Copiamos la lista de la compra y la instalamos (esto lo hace como root, es correcto)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. SEGURIDAD: Creamos un usuario sin privilegios ("appuser")
RUN addgroup --system appgroup && adduser --system --group appuser

# 6. Copiamos el código fuente (main.py) y le damos la propiedad al usuario seguro
COPY --chown=appuser:appgroup . .

# 7. Cambiamos al usuario seguro para ejecutar la aplicación
USER appuser

# 8. Encendemos el servidor
# Nota: Railway inyecta la variable ${PORT} automáticamente.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]