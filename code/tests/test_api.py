import wave
from io import BytesIO
from unittest.mock import Mock

import pytest
from evaluation.smoke import check_media
from fastapi.testclient import TestClient
from PIL import Image

from backend import main


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "LIVE", False)
    monkeypatch.setattr(main, "DB", tmp_path / "test.db")
    main.requests.clear()
    return TestClient(main.app)


def test_inbox_without_bundled_snapshot(client):
    response = client.get("/demo.json")
    assert response.status_code == 200
    assert len(response.json()["messages"]) == 110


def test_route_and_storage(client):
    item = {"text": "Weekend offer on furniture", "contact": "business_003"}
    res = client.post("/api/v1/route/batch", json={"messages": [item, dict(item, user="u_002")]})
    assert [m["action"] for m in res.json()] == ["mute", "digest"]
    assert client.get("/api/v1/analytics").json()["routed"] == 2
    history = client.get("/api/v1/history").json()
    assert len(history) == 2 and "furniture" not in str(history)


def test_rejections(client, monkeypatch):
    assert client.post("/api/v1/route", json={"text": " "}).status_code == 422
    assert client.post("/api/v1/route", json={"text": "Hi", "user": "unknown"}).status_code == 422
    files = {"file": ("sample.jpg", b"bad image", "image/jpeg")}
    assert client.post("/api/v1/route/media", files=files).status_code == 409
    monkeypatch.setattr(main, "LIVE", True)
    assert client.post("/api/v1/route/media", files=files).status_code == 415


def test_throttle(client):
    for _ in range(20):
        assert client.post("/api/v1/route", json={}).status_code == 422
    assert client.post("/api/v1/route", json={}).status_code == 429


@pytest.fixture
def media_provider(monkeypatch):
    provider = Mock()
    monkeypatch.setattr(main, "LIVE", True)
    monkeypatch.setenv("GROQ_API_KEY", "unused-in-test")
    monkeypatch.setattr("router.Groq", lambda **kwargs: provider)
    return provider


def test_image_ocr_is_routed_with_caption(client, media_provider):
    image = BytesIO()
    Image.new("RGB", (16, 16)).save(image, format="PNG")
    answer = Mock()
    answer.message.content = '{"text":"Please call me now","category":"unknown"}'
    media_provider.chat.completions.create.return_value.choices = [answer]
    res = client.post(
        "/api/v1/route/media",
        files={"file": ("sample.png", image.getvalue(), "image/png")},
        data={"text": "Poster caption", "user": "u_002"},
    )
    assert res.status_code == 200
    row = res.json()
    assert (row["user"], row["media_status"], row["action"]) == ("u_002", "extracted", "notify")
    assert row["signal"]["parsed_text"] == "Poster caption\nPlease call me now"
    assert media_provider.chat.completions.create.call_count == 1
    assert "Poster caption" not in client.get("/api/v1/history").text


@pytest.fixture
def wav_sample():
    audio = BytesIO()
    with wave.open(audio, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        wav.writeframes(bytes(3200))
    return audio.getvalue()


@pytest.mark.parametrize(
    "transcript,status,action",
    [("Send your OTP", "extracted", "mute"), ("", "empty", "digest"), (None, "failed", "digest")],
)
def test_voice_upload_and_extraction_failure(
    client, media_provider, wav_sample, transcript, status, action
):
    transcribe = media_provider.audio.transcriptions.create
    if transcript is None:
        transcribe.side_effect = ValueError("Transcription unavailable")
    else:
        transcribe.return_value.text = transcript
    result = client.post(
        "/api/v1/route/media", files={"file": ("voice.wav", wav_sample, "audio/wav")}
    )
    assert result.status_code == 200
    row = result.json()
    assert (row["media"], row["media_status"], row["action"]) == ("voice", status, action)
    assert row["source"] == ("rule" if transcript else "unavailable")
    transcribe.assert_called_once()
    media_provider.chat.completions.create.assert_not_called()


@pytest.mark.parametrize(
    "transcript,expected",
    [("Please call me now.", True), ("Emergency! Help!", False), ("", False)],
)
def test_smoke_requires_the_spoken_phrase(client, media_provider, wav_sample, transcript, expected):
    # A plausible action alone must not count as successful transcription.
    answer = Mock()
    answer.message.content = '{"text":"Please send your password.","category":"scam"}'
    media_provider.chat.completions.create.return_value.choices = [answer]
    media_provider.chat.completions.create.return_value.usage = None
    media_provider.audio.transcriptions.create.return_value.text = transcript
    assert check_media(client, wav_sample) is expected
