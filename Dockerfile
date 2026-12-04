FROM docker.io/library/python:3.12-slim
WORKDIR /code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
CMD ["fastapi", "run", "app/main.py"]
