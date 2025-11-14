# Azure AI Agent Connectivity Test - Dockerfile
# This container is designed to run in Azure Container Instances within a VNet
# to test connectivity to private network resources

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    iputils-ping \
    dnsutils \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the test script
COPY test_agent_connectivity.py .

# Create a directory for any output files
RUN mkdir -p /app/output

# Set environment variables for Python
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Make the script executable
RUN chmod +x test_agent_connectivity.py

# Default command - keeps container running for interactive testing
# Users can exec into the container and run the script manually
CMD ["/bin/bash", "-c", "echo 'Azure AI Agent Connectivity Test Container Ready' && echo 'To run the test, exec into the container and run:' && echo 'python test_agent_connectivity.py' && echo '' && echo 'Make sure to set environment variables:' && echo '  PROJECT_ENDPOINT' && echo '  MODEL_DEPLOYMENT_NAME' && echo '' && tail -f /dev/null"]
