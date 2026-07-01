# Test the API with TestClient
import sys
sys.path.insert(0, 'C:\\Users\\izzo\\Documents\\nexus')

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
response = client.post("/api/v1/inspect", json={"message": "Write a Python function to add two numbers"})
print("Status code:", response.status_code)
print("Response:", response.json())