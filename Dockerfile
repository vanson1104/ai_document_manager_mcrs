FROM python:3.12-slim

# Set workdir first
WORKDIR /evoai-chat-ai

# Copy requirements before app (to leverage Docker layer caching)
COPY app /evoai-chat-ai/app
COPY app/config /evoai-chat-ai/config
COPY requirements.txt /evoai-chat-ai
COPY dev.env /evoai-chat-ai/dev.env

# Install dependencies
RUN pip3 install --no-cache-dir -r requirements.txt

ENV env="dev.env"

# Create a group and user
RUN addgroup --system --gid 10000 appadmin
RUN adduser --system --uid 10000 --group appadmin
RUN chown -R appadmin:appadmin /evoai-chat-ai
RUN chmod 777 /evoai-chat-ai
# Tell docker that all future commands should run as the appuser user.

USER appadmin

# Optional: define mountable directories
# VOLUME ["/tmp"]
ENV PYTHONPATH=/evoai-chat-ai/app
CMD ["gunicorn", "app.main:app", "-w", "1", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:80", "--threads", "9", "--timeout", "300"]
