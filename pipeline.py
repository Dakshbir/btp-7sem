"""
End to end: patient speech -> confirmed record -> digital twin -> specialists
-> spoken advice.

  python pipeline.py recording.m4a
  python pipeline.py recording.m4a --language hi
  python pipeline.py --text "I am 62 and my chest feels heavy" --patient patient.json

With --patient, a saved record is loaded first, this visit is added to it, and
the result is saved back, so medicines and conditions from earlier visits are
taken into account.

Research prototype, not medical advice.
"""
import argparse
import json
import os
import sys
from datetime import date

from digital_twin import PatientState, render_state_as_context
from extraction import extract, merge_states, summarize, to_patient_state
from intake import confirm
from recommend import recommend
from speech import speak, transcribe, translate


def run(text, *, language="en", patient=None, ask=input, show=print, model="openai/gpt-oss-120b",
        use_rag=True, visit_date=None, extractor=extract, recommender=recommend, translator=translate):
    """Returns (state, result), or (None, None) if the patient did not confirm.
    result is recommend()'s dict plus 'spoken_patient' in the patient's language."""
    def to_patient(message):
        if language == "en":
            return message
        try:
            return translator(message, language)
        except Exception as e:  # an English reply is better than none
            return f"(Translation failed: {e})\n{message}"

    def show_translated(message):
        show(to_patient(message))

    data, _ = confirm(text, ask=ask, show=show_translated, extractor=extractor)
    if data is None:
        return None, None

    # Each visit is dated, so symptoms from an earlier visit are not read as current.
    state = to_patient_state(data, patient_id=patient.patient_id if patient else "patient-001",
                             t=f"visit {visit_date or date.today().isoformat()}")
    if patient is not None:
        state = merge_states(patient, state)

    complaints = ", ".join(s["complaint"] for s in data["symptoms"]) or text
    context = render_state_as_context(state, current_complaint=complaints)
    result = recommender(context, model, use_rag=use_rag)
    result["spoken_patient"] = to_patient(result["spoken"])
    result["context"] = context
    return state, result


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", nargs="?", help="recording of the patient")
    parser.add_argument("--text", help="typed input instead of audio")
    parser.add_argument("--language", choices=["en", "hi"], default="en")
    parser.add_argument("--patient", help="saved record to load, update and save back")
    parser.add_argument("--model", default="openai/gpt-oss-120b")
    parser.add_argument("--no-rag", action="store_true")
    parser.add_argument("--reply-audio", default="reply.mp3")
    parser.add_argument("--report", default="report.json", help="full explanation as JSON")
    args = parser.parse_args()
    if bool(args.audio) == bool(args.text):
        parser.error("give either an audio file or --text")

    text = args.text or transcribe(args.audio, language=args.language)
    print(f"\nHeard: {text}")

    patient = None
    if args.patient and os.path.exists(args.patient):
        with open(args.patient, encoding="utf-8") as f:
            patient = PatientState.from_dict(json.load(f))
        print(f"Loaded earlier record from {args.patient}")

    state, result = run(text, language=args.language, patient=patient,
                        model=args.model, use_rag=not args.no_rag)
    if state is None:
        print("Nothing saved.")
        return

    out_patient = args.patient or "patient.json"
    with open(out_patient, "w", encoding="utf-8") as f:
        json.dump(state.to_dict(), f, indent=2, ensure_ascii=False)
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump({"transcript": text, "language": args.language, "context": result["context"],
                   "spoken": result["spoken"], "spoken_patient": result["spoken_patient"],
                   "explanation": result["explanation"]}, f, indent=2, ensure_ascii=False,
                  default=str)

    e = result["explanation"]
    print(f"\n{result['spoken_patient']}\n")
    print(f"urgency={e['answer']} confidence={e['confidence']} condition={e['condition']!r}")
    if e["needs_human_review"]:
        print(f"needs review: {', '.join(e['review_reasons'])}")
    print(f"spoken reply: {speak(result['spoken_patient'], args.reply_audio, args.language)}")
    print(f"record: {out_patient}   full explanation: {args.report}")


if __name__ == "__main__":
    main()
