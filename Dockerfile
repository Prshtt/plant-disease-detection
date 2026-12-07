FROM python:3.10-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ && rm -rf /var/lib/apt/lists/*

# Install PyTorch CPU first (largest dependency)
RUN pip install --no-cache-dir \
    torch==2.0.1+cpu \
    torchvision==0.15.2+cpu \
    --extra-index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
RUN pip install --no-cache-dir \
    Flask==2.3.3 \
    Werkzeug==2.3.7 \
    gunicorn==21.2.0 \
    Jinja2==3.1.2 \
    MarkupSafe==2.1.3 \
    itsdangerous==2.1.2 \
    click==8.1.7 \
    numpy==1.24.4 \
    pandas==2.0.3 \
    Pillow==10.0.1 \
    python-dateutil==2.8.2 \
    pytz==2023.3 \
    six==1.16.0 \
    gdown==5.1.0

# Copy app files
COPY Flask\ Deployed\ App/ .

# Create uploads folder
RUN mkdir -p static/uploads

# HF Spaces runs on port 7860
EXPOSE 7860

CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:7860", "--timeout", "300", "--workers", "1"]
