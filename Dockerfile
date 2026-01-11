# Dockerfile
FROM python:3.9-slim

# Définir le répertoire de travail
WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copier les fichiers de dépendances
COPY Backend/requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copier tout le projet
COPY . /app/

# Créer les répertoires nécessaires
RUN mkdir -p /app/uploads && \
    chmod -R 755 /app && \
    chmod -R 755 /app/uploads

# Variable d'environnement pour Python
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Port exposé
EXPOSE 5000

# Commande pour démarrer l'application
CMD ["python", "Backend/app.py"]
