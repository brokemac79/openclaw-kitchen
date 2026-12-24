FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt tzdata && mkdir private && chown 10001 private
COPY . .
USER 10001
CMD ["sh","-c","umask 077; python init_kitchen.py && exec waitress-serve --listen=0.0.0.0:5197 server:app"]
