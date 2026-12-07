# Immagine meteoam-proxy: buildata da Komodo (builder NAS) e pubblicata su Docker Hub come gmaestripieri/meteoam-proxy
FROM python:3.12-slim

# utente non root allineato a PUID/PGID delle VM
RUN groupadd -g 1000 app && useradd -r -u 1000 -g 1000 app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
COPY app.py .

USER app
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
