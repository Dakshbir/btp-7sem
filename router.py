"""
Adaptive multi-specialist router.

1. Triage: score how relevant each specialist is to the case.
2. Start with the General Physician plus the most relevant specialist.
3. While the weighted consensus is weak, add the next most relevant
   specialist, up to max_specialists.
4. If it is still weak, run one reconsideration round in which each consulted
   specialist sees the others' opinions.
5. Return the consensus, flagged for human review if it is still weak.

Handles questions with a fixed set of answers (option letters, or
yes/no/maybe). Open-ended recommendations are a later step of the project.
"""
import re

from consensus import parse_opinion, weighted_consensus
from specialists import GENERALIST, SPECIALISTS
from utils import (
    Agent, FAST_MODEL, _is_gemini, build_explanation, get_rag_evidence_and_citations,
    needs_search_terms,
)

GENERALIST_RELEVANCE = 0.6
# A specialist at or above this relevance counts as "indicated" for the case.
RELEVANT = 0.5


def keyword_triage(question):
    """Free, deterministic relevance scores from symptom/term matching.
    One matching term gives 0.5, each further term adds 0.2."""
    # Option text is left out: distractors name unrelated specialties.
    stem = re.split(r"\bOptions:", question)[0].lower()
    scores = {GENERALIST: GENERALIST_RELEVANCE}
    for key, spec in SPECIALISTS.items():
        if key == GENERALIST:
            continue
        hits = 0
        for keyword in spec["keywords"]:
            ending = r"\w*" if keyword.endswith("*") else r"\b"
            if re.search(r"\b" + re.escape(keyword.rstrip("*")) + ending, stem):
                hits += 1
        scores[key] = min(1.0, 0.3 + 0.2 * hits) if hits else 0.0
    return scores


def llm_triage(question, agent_factory=Agent):
    """Asks the fast model for a 0-10 relevance score per specialist. Any
    specialist it does not score falls back to the keyword score."""
    keys = [k for k in SPECIALISTS if k != GENERALIST]
    instruction = "You are a triage clinician who decides which specialists a case needs."
    agent = agent_factory(instruction=instruction, role="triage", model_info=FAST_MODEL)
    listing = "\n".join(f"- {k}: {SPECIALISTS[k]['description']}" for k in keys)
    reply = agent.chat(
        f"{instruction}\n\nCase:\n{question}\n\nSpecialists:\n{listing}\n\n"
        "Score how relevant each specialist is to this case from 0 (not needed) to 10 "
        "(essential). Reply with exactly one line per specialist, as 'name: score'.",
        # Reasoning models think before replying; with 12 specialists to score,
        # the default cap can leave an empty reply and silent keyword fallback.
        temperature=0.0, max_tokens=3000,
    ).replace("*", "")

    scores = keyword_triage(question)
    for key in keys:
        match = re.search(rf"\b{key}\b\s*[:\-]\s*(\d+(?:\.\d+)?)", reply, re.IGNORECASE)
        if match:
            scores[key] = min(float(match.group(1)) / 10, 1.0)
    return scores


def _is_settled(result, n_consulted, support_threshold, confidence_threshold):
    # At least two opinions must agree before stopping: one model's opinion of
    # its own certainty is not a second opinion.
    return (
        result["n"] >= min(2, n_consulted)
        and result["support"] is not None
        and result["support"] >= support_threshold
        and result["confidence"] >= confidence_threshold
    )


def _opinion_prompt(question, valid_answers, evidence_text, peers=""):
    allowed = ", ".join(valid_answers)
    parts = [evidence_text] if evidence_text else []
    if peers:
        parts.append(
            f"Other specialists' opinions:\n{peers}\n"
            "Reconsider your answer. Change it only if their reasoning is better than yours."
        )
    parts.append(f"Question: {question}")
    parts.append(
        "Answer from the point of view of your specialty. Reply in exactly this format:\n"
        f"Answer: <one of {allowed}; put a letter in parentheses, like (A)>\n"
        "Confidence: <0-100, how likely your answer is correct>\n"
        "Reason: <2-3 sentences>"
    )
    return "\n\n".join(parts)


def route(question, model, valid_answers, *, img_path=None, use_rag=False, triage="llm",
          max_specialists=4, support_threshold=0.75, confidence_threshold=0.6,
          agent_factory=Agent, prompt_builder=None, max_tokens=None):
    """Runs triage, adaptive consultation and consensus.

    Returns a dict with: result (see consensus.weighted_consensus), opinions,
    trace (one entry per routing decision), relevance, citations, llm_calls,
    settled."""
    llm_calls = 0
    if triage == "llm":
        relevance = llm_triage(question, agent_factory)
        llm_calls += 1
    else:
        relevance = keyword_triage(question)

    evidence_text, citations = get_rag_evidence_and_citations(question, use_rag)
    if use_rag and needs_search_terms(question.split("Options:")[0]):
        llm_calls += 1  # the search-term call made during retrieval

    others = sorted((k for k in SPECIALISTS if k != GENERALIST), key=lambda k: -relevance[k])
    queue = [GENERALIST] + others
    queue = queue[:max(1, max_specialists)]

    def consult(key, peers=""):
        nonlocal llm_calls
        spec = SPECIALISTS[key]
        instruction = f"You are {spec['description']}."
        agent = agent_factory(instruction=instruction, role=spec["name"], model_info=model)
        prompt = (prompt_builder or _opinion_prompt)(question, valid_answers, evidence_text, peers)
        # Agent does not pass system instructions to Gemini models.
        if _is_gemini(model):
            prompt = f"{instruction}\n\n{prompt}"
        text = agent.chat(prompt, img_path=img_path, max_tokens=max_tokens)
        llm_calls += 1
        answer, self_confidence = parse_opinion(text, valid_answers)
        return {"key": key, "specialist": spec["name"], "answer": answer,
                "self_confidence": self_confidence, "relevance": relevance[key], "text": text}

    opinions = []
    trace = []

    def evaluate(action, who):
        result = weighted_consensus(opinions)
        trace.append({"action": action, "specialists": who,
                      "winner": result["winner"], "support": result["support"],
                      "confidence": result["confidence"]})
        return result

    def settled(result):
        return _is_settled(result, len(opinions), support_threshold, confidence_threshold)

    first = queue[:2]
    opinions.extend(consult(k) for k in first)
    result = evaluate("start", first)

    for key in queue[2:]:
        if settled(result):
            break
        opinions.append(consult(key))
        result = evaluate("escalate", [key])

    if not settled(result) and len(opinions) > 1:
        # Everyone reconsiders against the same snapshot, so order is irrelevant.
        snapshot = list(opinions)
        revised = []
        for own in snapshot:
            peers = "\n\n".join(f"[{o['specialist']}]\n{o['text']}" for o in snapshot if o is not own)
            new = consult(own["key"], peers)
            revised.append(new if new["answer"] is not None else own)
        opinions[:] = revised
        result = evaluate("reconsider", [o["key"] for o in opinions])

    return {"result": result, "opinions": opinions, "trace": trace, "relevance": relevance,
            "citations": citations, "llm_calls": llm_calls, "settled": settled(result)}


def process_router_query(question, model, args, valid_answers, img_path=None, agent_factory=Agent):
    """Same return shape as utils.process_*_query, so main.py can grade it."""
    run = route(
        question, model, valid_answers, img_path=img_path,
        use_rag=getattr(args, "use_rag", False),
        triage=getattr(args, "triage", "llm"),
        max_specialists=getattr(args, "max_specialists", 4),
        support_threshold=getattr(args, "support_threshold", 0.75),
        confidence_threshold=getattr(args, "confidence_threshold", 0.6),
        agent_factory=agent_factory,
    )
    result = run["result"]
    winner = result["winner"]

    if winner is None:
        answer_text = ""
        reasoning = "No specialist gave a usable answer."
    else:
        # Kept to one bare line: main.py's grader reads the LAST letter or
        # yes/no/maybe in this text.
        answer_text = f"Answer: ({winner})" if len(winner) == 1 else f"Answer: {winner}"
        reasoning = "\n\n".join(
            f"[{o['specialist']}] {o['text']}" for o in run["opinions"] if o["answer"] == winner
        )

    explanation = build_explanation(
        answer=winner,
        confidence_info=result,
        reasoning=reasoning,
        evidence=run["citations"],
        attribution=[
            {"role": o["specialist"], "opinion": o["text"], "relevance": o["relevance"],
             "self_confidence": o["self_confidence"],
             "agreed_with_final": None if o["answer"] is None else o["answer"] == winner}
            for o in run["opinions"]
        ],
        complexity="router",
        consensus_reached=run["settled"],
    )
    explanation["dissent"] = result["dissent"]
    explanation["needs_human_review"] = not run["settled"]
    explanation["routing"] = {"relevance": run["relevance"], "trace": run["trace"],
                              "llm_calls": run["llm_calls"]}
    return {"answer": answer_text, "explanation": explanation}
