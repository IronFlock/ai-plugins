FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY web web

# The live view answers on UI_PORT (main.py); the container is healthy while it does.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8080/', timeout=3)"]

# Exec form, so the program is PID 1 and gets the stop signal; -u, so every
# print reaches the app's log at once.
CMD ["python", "-u", "main.py"]
