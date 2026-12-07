"""
Speech in and out.

  transcribe() - Whisper, hosted on Groq (audio is sent to Groq)
  speak()      - gTTS (the reply text is sent to Google)

Use only made-up or consented recordings.
"""
import os

from utils import Agent, FAST_MODEL, _groq_client, _with_retry

LANGUAGES = {"en": "English", "hi": "Hindi"}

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


def translate(text, language, model=None, agent_factory=Agent):
    """Translates English text for the patient. English is returned unchanged.
    Medicine names and numbers are kept as they are, since a mistranslated
    dose or drug is worse than an English word."""
    if language == "en":
        return text
    instruction = "You translate medical messages for patients, adding and removing nothing."
    agent = agent_factory(instruction=instruction, role="translator", model_info=model or FAST_MODEL)
    reply = agent.chat(
        f"{instruction}\n\nTranslate into simple everyday {LANGUAGES[language]}. Keep medicine "
        "names, numbers and the phone number 112 exactly as written. Keep the line breaks. "
        f"Reply with only the translation.\n\n{text}",
        temperature=0.0, max_tokens=3000).strip()
    if not reply:
        raise ValueError("Translation came back empty")
    return reply
