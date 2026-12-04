# Odane Guard back-end
#   docker build -t odane-guard .
#   docker run -p 8000:8000 -v "$PWD/models/saved:/app/models/saved" odane-guard
# Train first (python train.py ...) so that models/saved contains the trained models.
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
