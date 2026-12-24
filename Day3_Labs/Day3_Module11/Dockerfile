FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check
COPY api.py 16_check_api.py 06_mcp_server.py agents.py assessment.py connection.py guardrails.py latency.py team.py telemetry.py ticket_tools.py ./
COPY data.json expected_records.json cases.json ./
RUN mkdir -p /app/results && chown 10001:10001 /app/results
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8000","--loop","asyncio"]
