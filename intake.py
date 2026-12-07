"""
Patient intake: audio or text -> transcript -> record -> patient confirmation.

  python intake.py recording.m4a
  python intake.py --text "I am 62, I take metformin and my chest feels heavy"

The confirmed record is saved as JSON. Connecting it to recommend.py is the
integration step.

Research prototype, not medical advice.
"""
import argparse
import json
import sys

from extraction import extract, summarize, to_patient_state
from speech import speak, transcribe


# Hindi answers are accepted in Devanagari and in Latin script.
YES = {"yes", "y", "haan", "han", "ha", "हाँ", "हां", "हा"}
QUIT = {"quit", "q", "band", "बंद"}


def confirm(text, ask=input, show=print, extractor=extract):
    """Reads the record back until the patient accepts it. A correction is
    added to what they said and everything is extracted again. Returns
    (data, full_text), or (None, full_text) if they give up."""
    while True:
        data = extractor(text)
        show("\nThis is what I understood:\n" + summarize(data))
        reply = ask("\nIs this right? (yes / type a correction / quit): ").strip()
        if reply.lower() in YES:
            return data, text
        if reply.lower() in QUIT:
            return None, text
        if reply:
            text += f"\nCorrection from the patient, which overrides the above: {reply}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", nargs="?", help="recording of the patient")
    parser.add_argument("--text", help="typed input instead of audio")
    parser.add_argument("--out", default="patient.json")
    parser.add_argument("--read-back", metavar="MP3", help="also save the summary as speech")
    args = parser.parse_args()
    if bool(args.audio) == bool(args.text):
        parser.error("give either an audio file or --text")

    text = args.text or transcribe(args.audio)
    print(f"\nHeard: {text}")

    def show(message):
        print(message)
        if args.read_back:
            print(f"(spoken version: {speak(message, args.read_back)})")

    data, _ = confirm(text, show=show)
    if data is None:
        print("Nothing saved.")
        return
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(to_patient_state(data).to_dict(), f, indent=2)
    print(f"Saved to {args.out}")


if __name__ == "__main__":
    main()
