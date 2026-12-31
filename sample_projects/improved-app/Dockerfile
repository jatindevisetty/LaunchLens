# Improved synthetic fixture. A real release should also pin a verified digest.
FROM python:3.13-slim
WORKDIR /app
RUN groupadd --gid 10001 appuser && useradd --uid 10001 --gid appuser appuser
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["flask", "--app", "app", "run", "--host=0.0.0.0", "--port=8000"]
