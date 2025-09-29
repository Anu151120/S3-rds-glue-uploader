# Use Python 3.9 slim image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the ETL script into container
COPY s3_to_rds_with_glue_fallback.py .

# Run the script on container startup
CMD ["python", "s3_to_rds_with_glue_fallback.py"]
