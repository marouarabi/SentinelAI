FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements-advanced.txt ./
RUN pip install --no-cache-dir -r requirements.txt langgraph
COPY sentinel ./sentinel
COPY results ./results
EXPOSE 8000
CMD ["uvicorn","sentinel.api:app","--host","0.0.0.0","--port","8000"]
