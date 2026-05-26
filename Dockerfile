FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .

ENV SFC_TOKEN=${SFC_TOKEN}

CMD ["python", "server.py"]
