#!/bin/bash
set -euxo pipefail

# Instalar Docker
dnf install -y docker

# Iniciar Docker y habilitarlo al arrancar
systemctl enable --now docker

# Descargar y ejecutar un contenedor web de prueba
docker run -d \
  --name cc-hito3-web \
  --restart unless-stopped \
  -p 80:80 \
  nginx:alpine
