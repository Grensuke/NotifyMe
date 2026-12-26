import os

from .image import Extraction


def audio_extension(data):
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data.startswith(b"ID3") or (len(data) > 1 and data[0] == 255 and data[1] & 224 == 224):
        return "mp3"
    raise ValueError("Expected WAV or MP3 audio")


def process_audio(client, data):
    extension = audio_extension(data)
    result = client.audio.transcriptions.create(
        file=(f"voice.{extension}", data), model=os.getenv("AUDIO_MODEL", "whisper-large-v3")
    )
    return Extraction(text=result.text.strip())
