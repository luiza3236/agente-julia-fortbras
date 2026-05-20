# Dockerfile — Empacota o projeto para rodar em qualquer servidor
# Usado para deploy no Railway, Render, VPS, etc.

# Imagem base: Python 3.11 versão enxuta
FROM python:3.11-slim

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Copia e instala dependências primeiro (cache do Docker)
# Se o requirements.txt não mudar, esse passo é pulado no próximo build
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do código
COPY . .

# Cria pastas necessárias para dados persistentes
RUN mkdir -p data/chroma_db

# Porta que o servidor vai escutar
EXPOSE 3000

# Comando para iniciar o servidor
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
