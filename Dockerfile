FROM python:3.13.2-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY app.py ./app.py
COPY test_app.py ./test_app.py
RUN useradd --create-home --uid 10001 appuser
USER 10001:10001
EXPOSE 8080
CMD ["python", "app.py"]
