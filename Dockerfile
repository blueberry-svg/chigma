FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /data

ENV DATA_FILE=/data/todos.json
ENV FLASK_ENV=production

EXPOSE 5000

CMD ["python", "app.py"]