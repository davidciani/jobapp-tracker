# Use an official lightweight Python image
FROM python:3.14-slim

# Copy the uv binary from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set the working directory inside the container
WORKDIR /app

# Copy the pyproject.toml and lockfile (if generated)
COPY pyproject.toml uv.lock* README.md  ./

# 2. COPY THE SOURCE DIRECTORY BEFORE INSTALLING
COPY src/ ./src/

# Install the dependencies using uv
# We use --system to install directly into the container's Python environment
RUN uv pip install --system -e .

# Copy the rest of the application code
COPY . .

# Expose the port Uvicorn will run on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "jobapp_tracker.main:app", "--host", "0.0.0.0", "--port", "8000"]