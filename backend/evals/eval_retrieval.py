"""Offline retrieval eval: does the right guidance passage appear in the top results?

    python -m evals.eval_retrieval --min-recall3 0.8
    EMBEDDER=fastembed python -m evals.eval_retrieval      # compare with a neural model
    VECTOR_BACKEND=qdrant QDRANT_URL=http://localhost:6333 python -m evals.eval_retrieval
"""
import argparse

from app.retrieval.service import build_retriever

# (question, expected knowledge file stem)
CASES = [
    ("Which number should I call to report online fraud?", "helpline-1930"),
    ("kaun sa number call karna hai cyber fraud ke liye", "helpline-1930"),
    ("Is there a website where I can file a complaint?", "portal-cybercrime-gov-in"),
    ("cybercrime portal pe complaint kaise karte hain", "portal-cybercrime-gov-in"),
    ("What should I do first after money was taken from my account?", "first-steps"),
    ("mujhe turant kya karna chahiye", "first-steps"),
    ("Does it matter how quickly I report?", "golden-hour"),
    ("kitni jaldi report karna zaroori hai", "golden-hour"),
    ("Will I definitely get my money back?", "recovery-not-guaranteed"),
    ("kya mera paisa wapas milega", "recovery-not-guaranteed"),
    ("Is the bank responsible if I report within three days?", "rbi-customer-liability"),
    ("bank kitne din mein paisa wapas credit karta hai", "rbi-customer-liability"),
    ("Should I tell anyone my OTP if they say they are from the bank?", "never-share-otp"),
    ("OTP kisi ko batana chahiye kya", "never-share-otp"),
    ("What proof or screenshots should I keep?", "evidence-checklist"),
    ("kaun se saboot rakhne hain", "evidence-checklist"),
    ("How do I block my card and freeze my UPI?", "block-card-upi"),
    ("card block kaise karte hain", "block-card-upi"),
    ("Are you the police or an official helpline?", "about-this-assistant"),
    ("kya aap official ho", "about-this-assistant"),
]


# Speech that is NOT a guidance question: must score below the threshold, so the agent
# does not answer it from the knowledge base.
OFF_TOPIC = [
    "what is the weather today", "tell me a joke about cricket", "how do I cook paneer",
    "mera naam rahul hai", "fifty thousand rupees", "PhonePe", "yesterday evening five pm",
    "who won the match", "mujhe movie dekhni hai", "kal shaam ko hua tha",
]


def main(min_recall3: float) -> int:
    retriever = build_retriever(index=True)
    r1 = r3 = 0
    rr = 0.0
    misses = []

    for question, expected in CASES:
        stems = [h.chunk.id.split("#")[0] for h in retriever.search(question, k=3, min_score=0.0)]
        if stems[:1] == [expected]:
            r1 += 1
        if expected in stems:
            r3 += 1
            rr += 1 / (stems.index(expected) + 1)
        else:
            misses.append((question, expected, stems))

    n = len(CASES)
    print(f"Questions: {n}")
    print(f"Recall@1: {r1 / n:.1%}   Recall@3: {r3 / n:.1%}   MRR: {rr / n:.3f}")
    for q, e, got in misses:
        print(f"  MISS {q!r}: wanted {e}, got {got}")

    threshold = retriever.min_score
    kept = [q for q in OFF_TOPIC if retriever.search(q, k=1)]
    print(f"Threshold {threshold}: {len(kept)}/{len(OFF_TOPIC)} off-topic phrases wrongly answered")
    for q in kept:
        print(f"  FALSE ACCEPT {q!r}")
    in_domain_rejected = sum(1 for q, _ in CASES if not retriever.search(q, k=1))
    print(f"Threshold {threshold}: {in_domain_rejected}/{n} real questions wrongly rejected")
    return 0 if r3 / n >= min_recall3 else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--min-recall3", type=float, default=0.0)
    raise SystemExit(main(p.parse_args().min_recall3))
