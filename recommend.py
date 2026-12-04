"""
Open-ended recommendations for a free-text patient complaint (no options).

Uses the same adaptive router as router.py. Specialists vote on how urgently
care is needed, which gives a closed set to measure agreement on; their likely
conditions are free text, so one moderator call groups the ones that mean the
same thing and writes the advice.

  python recommend.py "I get chest pain when I climb stairs"

Research prototype, not medical advice.
"""
import argparse
import re

from consensus import MIN_RELEVANCE, MIN_SELF_CONFIDENCE
from router import route
from utils import Agent, build_explanation

URGENCY = ["self-care", "routine", "urgent", "emergency"]
URGENCY_TEXT = {
    "self-care": "You can look after this at home for now.",
    "routine": "Book a routine appointment with a doctor.",
    "urgent": "See a doctor within a day.",
    "emergency": "Get emergency care now. In India, call 112.",
}
# Reasoning models need room to think before the structured reply.
MAX_TOKENS = 2000
CONDITION_THRESHOLD = 0.6
DISCLAIMER = "This is a research prototype, not medical advice."


def _prompt(complaint, valid_answers, evidence_text, peers=""):
    parts = [evidence_text] if evidence_text else []
    if peers:
        parts.append(f"Other specialists' opinions:\n{peers}\n"
                     "Reconsider yours. Change it only if their reasoning is better.")
    parts.append(f"Patient's complaint: {complaint}")
    parts.append(
        "Assess this from the point of view of your specialty. 'Answer' is how urgently "
        "care is needed: self-care (manage at home), routine (appointment in the coming "
        "weeks), urgent (within a day) or emergency (now). Reply in exactly this format, "
        "one line each:\n"
        f"Answer: <{' | '.join(valid_answers)}>\n"
        "Confidence: <0-100>\n"
        "Condition: <the single most likely condition>\n"
        "Advice: <what the patient should do, in plain language>\n"
        "Reason: <2-3 sentences>"
    )
    return "\n\n".join(parts)


def _field(text, name):
    found = re.findall(rf"^\s*{name}\s*:\s*(.+)$", (text or "").replace("*", ""),
                       re.IGNORECASE | re.MULTILINE)
    return found[-1].strip() if found else None


def _moderate(complaint, opinions, urgency, model, agent_factory):
    """Returns (indices of opinions naming the same leading condition, its name,
    advice text). Empty indices if the reply cannot be parsed."""
    instruction = "You are a moderator who reconciles a medical panel's opinions."
    listing = "\n\n".join(
        f"Opinion {i} ({o['specialist']}):\nCondition: {_field(o['text'], 'condition')}\n"
        f"Advice: {_field(o['text'], 'advice')}" for i, o in enumerate(opinions, 1))
    reply = agent_factory(instruction=instruction, role="moderator", model_info=model).chat(
        f"{instruction}\n\nComplaint: {complaint}\nAgreed urgency: {urgency}\n\n{listing}\n\n"
        "Find the condition most opinions support, treating different wordings of the same "
        "condition as one. Reply in exactly this format, one line each:\n"
        "Condition: <its name>\n"
        "Supporters: <numbers of the opinions naming it, comma separated>\n"
        "Advice: <2-3 plain sentences for the patient, consistent with the urgency; add no "
        "treatment that no opinion mentioned. The patient is in India: if giving an "
        "emergency number, give only 112>",
        temperature=0.0, max_tokens=MAX_TOKENS,
    )
    numbers = re.findall(r"\d+", _field(reply, "supporters") or "")
    supporters = {int(n) - 1 for n in numbers if 0 < int(n) <= len(opinions)}
    advice = _field(reply, "advice")
    if advice:
        # Models default to US/UK numbers even when told otherwise.
        advice = re.sub(r"\b(911|999)\b", "112", advice)
    return supporters, _field(reply, "condition"), advice


def recommend(complaint, model, *, use_rag=True, triage="llm", max_specialists=4,
              agent_factory=Agent):
    """Returns {'spoken': text for the patient, 'explanation': structured dict}."""
    run = route(complaint, model, URGENCY, use_rag=use_rag, triage=triage,
                max_specialists=max_specialists, agent_factory=agent_factory,
                prompt_builder=_prompt, max_tokens=MAX_TOKENS)
    result, opinions = run["result"], run["opinions"]
    voted = result["winner"]
    llm_calls = run["llm_calls"]

    # Safety rule: one specialist calling it an emergency is not outvoted.
    escalated = voted != "emergency" and any(o["answer"] == "emergency" for o in opinions)
    urgency = "emergency" if escalated else voted

    condition = advice = condition_support = None
    if urgency is not None:
        supporters, condition, advice = _moderate(complaint, opinions, urgency, model, agent_factory)
        llm_calls += 1
        weights = [max(o["relevance"], MIN_RELEVANCE) * max(o["self_confidence"], MIN_SELF_CONFIDENCE)
                   for o in opinions]
        if supporters:
            condition_support = sum(weights[i] for i in supporters) / sum(weights)

    reasons = []
    if not run["settled"]:
        reasons.append("specialists did not agree confidently on urgency")
    if escalated:
        reasons.append("urgency raised to emergency on a minority opinion")
    if condition_support is None or condition_support < CONDITION_THRESHOLD:
        reasons.append("no clear agreement on the likely condition")

    if urgency is None:
        spoken = f"I could not assess this. Please speak to a doctor. {DISCLAIMER}"
    else:
        parts = [URGENCY_TEXT[urgency]]
        if condition:
            parts.append(f"The most likely cause suggested is {condition.rstrip('.')}.")
        if advice:
            parts.append(advice)
        if reasons:
            parts.append("The assessment is uncertain, so please have a doctor check it.")
        spoken = " ".join(parts + [DISCLAIMER])

    explanation = build_explanation(
        answer=urgency,
        confidence_info=result,
        reasoning=spoken,
        evidence=run["citations"],
        attribution=[
            {"role": o["specialist"], "urgency": o["answer"],
             "condition": _field(o["text"], "condition"), "opinion": o["text"],
             "agreed_with_final": None if o["answer"] is None else o["answer"] == urgency}
            for o in opinions
        ],
        complexity="router",
        consensus_reached=run["settled"],
    )
    # The vote's confidence describes the voted level, not an overridden one.
    if escalated:
        explanation["confidence"] = None
    explanation.update(
        condition=condition, condition_support=condition_support,
        dissent=result["dissent"], needs_human_review=bool(reasons), review_reasons=reasons,
        routing={"relevance": run["relevance"], "trace": run["trace"], "llm_calls": llm_calls},
    )
    return {"spoken": spoken, "explanation": explanation}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("complaint")
    parser.add_argument("--model", default="openai/gpt-oss-120b")
    parser.add_argument("--no-rag", action="store_true")
    args = parser.parse_args()

    out = recommend(args.complaint, args.model, use_rag=not args.no_rag)
    e = out["explanation"]
    print(f"\n{out['spoken']}\n")
    print(f"urgency={e['answer']} confidence={e['confidence']} condition={e['condition']!r} "
          f"condition_support={e['condition_support']}")
    print(f"review={e['review_reasons']} llm_calls={e['routing']['llm_calls']}")
    for a in e["specialist_attribution"]:
        print(f"  {a['role']}: {a['urgency']} / {a['condition']}")
    for c in e["evidence"]:
        print(f"  source: {c['title'][:80]} {c['url']}")


if __name__ == "__main__":
    main()
