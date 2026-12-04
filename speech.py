"""
Speech in and out.

  transcribe() - Whisper, hosted on Groq (audio is sent to Groq)
  speak()      - gTTS (the reply text is sent to Google)

Use only made-up or consented recordings.
"""
import os

from utils import _groq_client, _with_retry

ASR_MODEL = os.environ.get("ASR_MODEL", "whisper-large-v3")


def transcribe(audio_path, language="en", client=None):
    """Returns the transcript of an audio file (wav, mp3, m4a, ogg, webm, flac)."""
    client = client or _groq_client()
    with open(audio_path, "rb") as f:
        audio = (os.path.basename(audio_path), f.read())
    response = _with_retry(lambda: client.audio.transcriptions.create(
        model=ASR_MODEL, file=audio, language=language, temperature=0.0))
    text = response.text.strip()
    if not text:
        raise ValueError(f"No speech recognised in {audio_path}")
    return text


def speak(text, out_path="reply.mp3", language="en"):
    """Writes text as speech to an mp3 file and returns its path."""
    from gtts import gTTS  # imported here so text-only use does not need it

    # tld picks the accent; co.in gives Indian English.
    gTTS(text=text, lang=language, tld="co.in").save(out_path)
    return out_path
