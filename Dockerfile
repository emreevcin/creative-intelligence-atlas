FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY creative/ creative/
RUN mkdir demo && chown 10001:10001 demo
USER 10001:10001
ENTRYPOINT ["python", "-m", "creative"]
