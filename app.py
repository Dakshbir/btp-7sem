"""
Demo app for the full system: speak or type -> confirm -> specialists ->
explained advice, read aloud.

  streamlit run app.py

Use made-up cases only: audio goes to
Groq and reply text to Google.
"""
import json
import os
import tempfile
from datetime import date

import streamlit as st

import ui_style as ui
from digital_twin import PatientState, render_state_as_context
from extraction import VITALS, extract, merge_states, summarize, to_patient_state
from recommend import recommend
from specialists import SPECIALISTS
from speech import speak, transcribe, translate

st.set_page_config(page_title="CareMind · Clinical decision support", page_icon="🩺",
                   layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


ss = st.session_state
for key, default in (("text", ""), ("data", None), ("result", None), ("state", None)):
    ss.setdefault(key, default)

# Sidebar: navigation first, settings tucked away.
with st.sidebar:
    html(f'<div style="font-size:1.3rem;font-weight:800;color:{ui.NAVY}">🩺 CareMind</div>'
         '<div style="color:#64748B;font-size:.85rem;margin-bottom:.8rem">'
         "Multi-specialist clinical decision support</div>")
    page = st.radio("Go to", ["Consultation", "Evaluation results"], label_visibility="collapsed")
    st.divider()
    language = st.radio("Patient's language", ["en", "hi"], horizontal=True,
                        format_func={"en": "English", "hi": "हिन्दी Hindi"}.get)
    saved = st.file_uploader("Returning patient? Upload their record", type="json")
    with st.expander("⚙️ Settings"):
        model = st.text_input("Specialist model", "openai/gpt-oss-120b",
                              help="Use openai/gpt-oss-20b if the daily limit is reached.")
        use_rag = st.toggle("Look up medical literature", value=True,
                            help="Slower, but adds sources to the explanation.")
    st.divider()
    if st.button("↺ New consultation", use_container_width=True):
        for key in ("text", "data", "result", "state"):
            ss[key] = "" if key == "text" else None
        st.rerun()

if page == "Evaluation results":
    html(ui.hero("Evaluation results",
                 "How the approaches score on benchmark questions with known answers."))
    from evaluation_view import render
    render(st)
    html(ui.FOOTER)
    st.stop()


def for_patient(message):
    if language == "en":
        return message
    try:
        return translate(message, language)
    except Exception as e:
        return f"(Translation failed: {e})\n\n{message}"


html(ui.hero("How can we help today?",
             "Describe the problem by voice or text. A panel of AI specialists reviews it "
             "and explains their advice."))
html(ui.stepper(3 if ss.result else 1 if ss.data else 0))

# Step 1: what the patient says
with st.container(border=True, key="card_describe"):
    html(ui.card_title("1 · Describe the problem",
                       "Say how you feel, since when, your age, conditions and medicines."))
    col_audio, col_text = st.columns([1, 1.3], gap="large")
    with col_audio:
        recording = st.audio_input("🎙️ Record your voice")
        upload = st.file_uploader("or upload a recording",
                                  type=["wav", "mp3", "m4a", "ogg", "webm", "flac"])
        audio = recording or upload
        if st.button("Transcribe recording", disabled=audio is None, use_container_width=True):
            suffix = os.path.splitext(getattr(audio, "name", "") or "rec.wav")[1] or ".wav"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                f.write(audio.getvalue())
            try:
                with st.spinner("Listening..."):
                    ss.text = transcribe(f.name, language=language)
            except Exception as e:
                st.error(f"Could not transcribe: {e}")
            finally:
                os.unlink(f.name)
    with col_text:
        ss.text = st.text_area(
            "✍️ Or type it (you can also fix the transcript here)", ss.text, height=190,
            placeholder="e.g. I am 62, I have diabetes and take metformin. "
                        "Since this morning my chest feels heavy.")
        if st.button("Continue →", type="primary", disabled=not ss.text.strip(),
                     use_container_width=True):
            with st.spinner("Reading the details..."):
                try:
                    ss.data, ss.result = extract(ss.text), None
                    st.rerun()
                except ValueError as e:
                    st.error(f"Could not understand the details, please rephrase: {e}")
                except Exception as e:
                    st.error(f"Could not read the details. {e}")

# Step 2: confirmation
if ss.data:
    with st.container(border=True, key="card_confirm"):
        html(ui.card_title("2 · Is this right?",
                           "Check carefully, especially medicine names. Nothing is used until you confirm."))
        if language == "en":
            html(ui.facts_grid(ss.data, VITALS))
        else:
            st.text(for_patient(summarize(ss.data)))
        st.write("")
        correction = st.text_input("Something wrong or missing?",
                                   placeholder="e.g. I take warfarin, not metformin")
        left, right = st.columns(2)
        if left.button("Update details", disabled=not correction, use_container_width=True):
            ss.text += f"\nCorrection from the patient, which overrides the above: {correction}"
            with st.spinner("Updating..."):
                try:
                    ss.data = extract(ss.text)
                except Exception as e:
                    st.error(f"Could not update: {e}")
            st.rerun()
        if right.button("✓ Yes, consult the specialists", type="primary", use_container_width=True):
            state = to_patient_state(ss.data, t=f"visit {date.today().isoformat()}")
            if saved is not None:
                state = merge_states(PatientState.from_dict(json.load(saved)), state)
            complaints = ", ".join(s["complaint"] for s in ss.data["symptoms"]) or ss.text
            context = render_state_as_context(state, current_complaint=complaints)
            try:
                with st.status("Consulting the specialist panel...", expanded=False) as status:
                    st.write("Choosing specialists, gathering evidence, comparing opinions. "
                             "This can take a few minutes on Groq's free tier.")
                    result = recommend(context, model, use_rag=use_rag)
                    status.update(label="Panel finished", state="complete")
            except Exception as err:
                st.error(f"The consultation could not finish. {err}")
            else:
                result["context"] = context
                result["spoken_patient"] = for_patient(result["spoken"])
                ss.result, ss.state = result, state
                st.rerun()

# Step 3: advice and explanation
if ss.result:
    e = ss.result["explanation"]
    with st.container(border=True, key="card_advice"):
        html(ui.card_title("3 · Advice"))
        html(ui.urgency_banner(e["answer"] or "unknown", ss.result["spoken_patient"]))
        if e["needs_human_review"]:
            html(ui.review_note(e["review_reasons"]))
        try:
            path = speak(ss.result["spoken_patient"],
                         os.path.join(tempfile.gettempdir(), "reply.mp3"), language)
            st.caption("🔊 Listen to the advice")
            st.audio(path)
        except Exception as err:
            st.caption(f"(No audio: {err})")

    with st.container(border=True, key="card_why"):
        html(ui.card_title("4 · Why the panel said this",
                           "Agreement is between AI specialists, not the chance of being right."))
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Likely condition", (e["condition"] or "not agreed")[:28],
                  help=e["condition"] or None)
        c2.metric("Urgency agreement", "-" if e["confidence"] is None else f"{e['confidence']:.0%}")
        c3.metric("Condition agreement",
                  "-" if e["condition_support"] is None else f"{e['condition_support']:.0%}")
        c4.metric("Specialists consulted", len(e["specialist_attribution"]))

        st.write("")
        html('<div class="card-title" style="font-size:1rem">Specialist opinions</div>')
        attribution = e["specialist_attribution"]
        for start in range(0, len(attribution), 3):
            cols = st.columns(3)
            for col, a in zip(cols, attribution[start:start + 3]):
                with col:
                    html(ui.specialist_card(a))
                    with st.expander("Full reasoning"):
                        st.write(a["opinion"])

        tab_route, tab_sources, tab_input = st.tabs(
            ["How the panel was chosen", "Sources", "What the specialists saw"])
        with tab_route:
            names = {k: v["name"] for k, v in SPECIALISTS.items()}
            html(ui.relevance_bars(e["routing"]["relevance"], names))
            st.caption(f"Relevance of each specialist to this case. "
                       f"{e['routing']['llm_calls']} AI calls in total.")
            with st.expander("Step-by-step trace"):
                st.json(e["routing"]["trace"], expanded=False)
        with tab_sources:
            if e["evidence"]:
                html("".join(ui.source_item(c) for c in e["evidence"]))
            else:
                st.caption("No literature lookup for this consultation.")
        with tab_input:
            st.code(ss.result["context"], language=None)

    st.download_button("⬇ Save patient record", json.dumps(ss.state.to_dict(), indent=2,
                       ensure_ascii=False), file_name="patient.json", use_container_width=True)

html(ui.FOOTER)
