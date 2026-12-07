"""
Demo app for the full system: speak or type -> confirm -> specialists ->
explained advice, read aloud.

  streamlit run app.py

Research prototype, not medical advice. Use made-up cases only: audio goes to
Groq and reply text to Google.
"""
import json
import os
import tempfile
from datetime import date

import streamlit as st

from digital_twin import PatientState, render_state_as_context
from extraction import extract, merge_states, summarize, to_patient_state
from recommend import recommend
from speech import speak, transcribe, translate

st.set_page_config(page_title="Clinical decision support (research prototype)", layout="wide")
st.title("Speech-enabled clinical decision support")
st.caption("Research prototype, not medical advice. Use made-up cases only.")

ss = st.session_state
for key, default in (("text", ""), ("data", None), ("result", None), ("state", None)):
    ss.setdefault(key, default)

with st.sidebar:
    page = st.radio("Page", ["Consultation", "Evaluation results"])
    st.divider()
    language = st.radio("Language", ["en", "hi"], format_func={"en": "English", "hi": "Hindi"}.get)
    model = st.text_input("Specialist model", "openai/gpt-oss-120b")
    use_rag = st.checkbox("Look up medical literature", value=True)
    saved = st.file_uploader("Earlier patient record (optional)", type="json")
    if st.button("Start over"):
        for key in ("text", "data", "result", "state"):
            ss[key] = "" if key == "text" else None
        st.rerun()


if page == "Evaluation results":
    from evaluation_view import render
    render(st)
    st.stop()


def for_patient(message):
    if language == "en":
        return message
    try:
        return translate(message, language)
    except Exception as e:
        return f"(Translation failed: {e})\n\n{message}"


# 1. What the patient says
st.header("1. Describe the problem")
col_audio, col_text = st.columns(2)
with col_audio:
    recording = st.audio_input("Speak")
    upload = st.file_uploader("or upload a recording", type=["wav", "mp3", "m4a", "ogg", "webm", "flac"])
    audio = recording or upload
    if audio is not None and st.button("Transcribe"):
        suffix = os.path.splitext(getattr(audio, "name", "") or "rec.wav")[1] or ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(audio.getvalue())
        try:
            with st.spinner("Transcribing..."):
                ss.text = transcribe(f.name, language=language)
        except Exception as e:
            st.error(f"Could not transcribe: {e}")
        finally:
            os.unlink(f.name)
with col_text:
    ss.text = st.text_area("or type it (you can also fix the transcript here)", ss.text, height=150)

if ss.text and st.button("Extract details"):
    with st.spinner("Reading the details..."):
        try:
            ss.data, ss.result = extract(ss.text), None
        except ValueError as e:
            st.error(f"Could not extract details, please rephrase: {e}")
        except Exception as e:
            st.error(f"Could not extract details. {e}")

# 2. Confirmation
if ss.data:
    st.header("2. Is this right?")
    st.text(for_patient(summarize(ss.data)))
    correction = st.text_input("If anything is wrong or missing, say so here")
    left, right = st.columns(2)
    if left.button("Apply correction") and correction:
        ss.text += f"\nCorrection from the patient, which overrides the above: {correction}"
        with st.spinner("Updating..."):
            ss.data = extract(ss.text)
        st.rerun()
    if right.button("Yes, this is right - get advice", type="primary"):
        state = to_patient_state(ss.data, t=f"visit {date.today().isoformat()}")
        if saved is not None:
            state = merge_states(PatientState.from_dict(json.load(saved)), state)
        complaints = ", ".join(s["complaint"] for s in ss.data["symptoms"]) or ss.text
        context = render_state_as_context(state, current_complaint=complaints)
        try:
            with st.spinner("Consulting specialists (a few minutes on Groq's free tier)..."):
                result = recommend(context, model, use_rag=use_rag)
        except Exception as err:
            st.error(f"The consultation could not finish. {err}")
        else:
            result["context"] = context
            result["spoken_patient"] = for_patient(result["spoken"])
            ss.result, ss.state = result, state

# 3. Advice and explanation
if ss.result:
    e = ss.result["explanation"]
    st.header("3. Advice")
    urgency = e["answer"] or "unknown"
    box = {"emergency": st.error, "urgent": st.warning}.get(urgency, st.info)
    box(f"**Urgency: {urgency}**\n\n{ss.result['spoken_patient']}")
    try:
        path = speak(ss.result["spoken_patient"], os.path.join(tempfile.gettempdir(), "reply.mp3"),
                     language)
        st.audio(path)
    except Exception as err:
        st.caption(f"(No audio: {err})")

    if e["needs_human_review"]:
        st.warning("Needs a doctor's review: " + "; ".join(e["review_reasons"]))

    st.header("4. Why")
    c1, c2, c3 = st.columns(3)
    c1.metric("Urgency agreement", "-" if e["confidence"] is None else f"{e['confidence']:.0%}")
    c2.metric("Condition agreement",
              "-" if e["condition_support"] is None else f"{e['condition_support']:.0%}")
    c3.metric("LLM calls", e["routing"]["llm_calls"])
    st.caption("Agreement is between the AI specialists, not a probability of being right; "
               "it has not been calibrated against real outcomes.")
    st.write(f"**Most likely condition:** {e['condition'] or 'not agreed'}")

    st.subheader("Specialists consulted")
    relevance = e["routing"]["relevance"]
    for a in e["specialist_attribution"]:
        with st.expander(f"{a['role']}: {a['urgency']} / {a['condition']}"):
            st.write(a["opinion"])
    st.subheader("How the panel was chosen")
    st.json({"relevance": relevance, "steps": e["routing"]["trace"]}, expanded=False)
    if e["dissent"]:
        st.write("**Dissenting opinions:**", e["dissent"])
    if e["evidence"]:
        st.subheader("Sources")
        for c in e["evidence"]:
            st.markdown(f"- [{c['title']}]({c['url']})")
    with st.expander("What the specialists were given"):
        st.text(ss.result["context"])

    st.download_button("Save patient record", json.dumps(ss.state.to_dict(), indent=2,
                       ensure_ascii=False), file_name="patient.json")
