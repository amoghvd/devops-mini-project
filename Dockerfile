# Counter app image. One file, standard library only, so there is
# nothing to install: the image is just Python plus app.py.
FROM python:3.12-slim
WORKDIR /app
COPY app/app.py .
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health')"
CMD ["python", "app.py"]
