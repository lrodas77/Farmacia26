FROM python:3.12-slim-bookworm

# Flet se sirve como web pura; Render entrega el puerto por la variable PORT.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    FLET_FORCE_WEB_SERVER=1 \
    MALLOC_ARENA_MAX=2 \
    TZ=America/La_Paz

# Driver ODBC 18 de Microsoft para conectarse a SQL Server (somee.com).
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg tzdata unixodbc \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
      | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
 && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
      > /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY AppFarmacia26/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY AppFarmacia26/ ./

# Bytecode precompilado: reduce el tiempo de importación en el arranque.
RUN python -m compileall -q ./

# Copias .gz listas para servir: evita comprimir 9 MB de WebAssembly con el
# CPU del plan free en la primera visita después de cada despliegue.
RUN python precomprimir_estaticos.py

EXPOSE 10000

CMD ["python", "main.py"]
