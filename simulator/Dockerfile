FROM python:3.12-slim
RUN useradd --system --uid 10001 sim
WORKDIR /app
COPY sensor_sim.py .
USER sim
ENTRYPOINT ["python", "sensor_sim.py"]
