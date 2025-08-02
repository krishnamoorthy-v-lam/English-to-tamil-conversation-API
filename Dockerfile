# Use an official Python image
FROM python:3.10-slim

# Set environment variable to avoid interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements file (for your own project, if needed)
COPY requirements.txt .

# Install Python dependencies (for your own project, if any)
RUN pip install --no-cache-dir -r requirements.txt

# Clone IndicTransToolkit and install it in editable mode
RUN git clone https://github.com/VarunGumma/IndicTransToolkit.git \
    && pip install --no-cache-dir --editable ./IndicTransToolkit

# Copy your own project files (like app.py)
COPY . .

# Expose port (FastAPI default is 8000)
EXPOSE 8000

# Run the FastAPI app with uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
