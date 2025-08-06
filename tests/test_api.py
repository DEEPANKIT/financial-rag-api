import os
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

UPLOADS_DIR = os.path.join("data", "uploads")

def test_upload_and_list_and_delete_document():
    # Clean uploads dir before test
    if os.path.exists(UPLOADS_DIR):
        for f in os.listdir(UPLOADS_DIR):
            os.remove(os.path.join(UPLOADS_DIR, f))
    # Upload a TXT file (valid for all extractors)
    file_content = b"Hello, this is a test document."
    files = {"file": ("testdoc.txt", io.BytesIO(file_content), "text/plain")}
    response = client.post("/api/v1/documents/upload", files=files)
    assert response.status_code == 200
    data = response.json()
    doc_id = data["document_id"]
    # List documents
    list_resp = client.get("/api/v1/documents/list")
    assert list_resp.status_code == 200
    docs = list_resp.json()
    assert any(d["document_id"] == doc_id for d in docs)
    # Delete document
    del_resp = client.delete(f"/api/v1/documents/{doc_id}")
    assert del_resp.status_code == 200
    # List again, should not find doc
    list_resp2 = client.get("/api/v1/documents/list")
    assert list_resp2.status_code == 200
    docs2 = list_resp2.json()
    assert not any(d["document_id"] == doc_id for d in docs2) 