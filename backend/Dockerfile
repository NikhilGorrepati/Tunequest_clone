# 1. Use an official Python runtime
FROM python:3.11-slim

# 2. Set the working directory inside the container
WORKDIR /code

# 3. Copy requirements and install them
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy the rest of the backend code
COPY . .

# 5. Open port 8000
EXPOSE 8000

# 6. Command to run the app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]