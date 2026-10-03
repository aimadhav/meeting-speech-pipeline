import base64
import json
import threading
import urllib.request
import urllib.error
from http.server import HTTPServer
from pathlib import Path
import pytest

from app import AudioFileAppHandler
from ai_layer.audio_ingestion.sample_generator import generate_synthetic_acoustic_wav


@pytest.fixture(scope="module")
def test_server():
    server = HTTPServer(("127.0.0.1", 0), AudioFileAppHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{port}"
    yield base_url
    server.shutdown()
    server.server_close()


def test_api_status_endpoint(test_server):
    req = urllib.request.Request(f"{test_server}/api/status")
    with urllib.request.urlopen(req, timeout=10) as resp:
        assert resp.status == 200
        data = json.loads(resp.read().decode("utf-8"))
        assert "mode" in data
        assert "sessions_count" in data


def test_api_upload_base64_audio(test_server, tmp_path):
    # Generate small synthetic test wave
    sample_wav = tmp_path / "test_upload.wav"
    generate_synthetic_acoustic_wav(sample_wav)
    raw_bytes = sample_wav.read_bytes()
    b64_str = f"data:audio/wav;base64,{base64.b64encode(raw_bytes).decode('ascii')}"

    payload = {
        "audio_base64": b64_str,
        "filename": "meeting_test_upload.wav",
        "title": "Uploaded Voice Meeting Test",
        "mode": "mock",
        "sync": True,
    }

    req = urllib.request.Request(
        f"{test_server}/api/upload",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        assert resp.status == 200
        res = json.loads(resp.read().decode("utf-8"))
        assert res["status"] == "success"
        assert "session_id" in res
        assert res["title"] == "Uploaded Voice Meeting Test"
        assert res["turns_count"] > 0
        assert res["facts_count"] > 0


def test_api_upload_async(test_server, tmp_path):
    sample_wav = tmp_path / "test_upload_async.wav"
    generate_synthetic_acoustic_wav(sample_wav)
    raw_bytes = sample_wav.read_bytes()
    b64_str = f"data:audio/wav;base64,{base64.b64encode(raw_bytes).decode('ascii')}"

    payload = {
        "audio_base64": b64_str,
        "filename": "async_meeting.wav",
        "title": "Async Processing Test",
        "mode": "mock",
        "sync": False,
    }

    req = urllib.request.Request(
        f"{test_server}/api/upload",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        assert resp.status == 200
        res = json.loads(resp.read().decode("utf-8"))
        assert res["status"] == "processing"
        assert "session_id" in res
        assert res["title"] == "Async Processing Test"


def test_api_upload_missing_audio(test_server):
    payload = {
        "title": "Missing Audio",
        "mode": "mock",
    }

    req = urllib.request.Request(
        f"{test_server}/api/upload",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with pytest.raises(urllib.error.HTTPError) as exc_info:
        urllib.request.urlopen(req, timeout=10)

    assert exc_info.value.code == 400


def test_api_fetch_audio_url(test_server, tmp_path):
    # Create local file and serve it via test_server static file or file:// URL
    test_wav = tmp_path / "remote_meeting.wav"
    generate_synthetic_acoustic_wav(test_wav)
    file_url = test_wav.as_uri()

    payload = {
        "url": file_url,
        "title": "Fetched Remote Meeting",
        "mode": "mock",
        "sync": True,
    }

    req = urllib.request.Request(
        f"{test_server}/api/fetch-audio",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        assert resp.status == 200
        res = json.loads(resp.read().decode("utf-8"))
        assert res["status"] == "success"
        assert "session_id" in res
        assert res["title"] == "Fetched Remote Meeting"
        assert res["turns_count"] > 0
