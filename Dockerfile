FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Railway injects PORT automatically — default to 8000
ENV PORT=8000
ENV HOST=0.0.0.0
ENV MCP_TRANSPORT=streamable-http

# Expose the port
EXPOSE 8000

# Start the MCP server
CMD ["python", "server.py"]
