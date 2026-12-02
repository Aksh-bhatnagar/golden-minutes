"""Offline eval of the turn router (answer vs process question). No network needed.

    python -m evals.eval_routing --min-accuracy 0.9
"""
import argparse

from app.agent.router import classify_turn

# (transcript, field being asked, language, expected route)
CASES = [
    # process questions -> guidance
    ("Will I get my money back?", "amount_inr", "en", "guidance"),
    ("What should I do now, should I call the police?", "bank_or_payment_app", "en", "guidance"),
    ("How long does a refund take from the bank?", "incident_date", "en", "guidance"),
    ("Can you block my card or should I call the bank?", "incident_time", "en", "guidance"),
    ("Is this the official 1930 helpline?", "transaction_reference", "en", "guidance"),
    ("Do I need to file an FIR for this?", "contacted_bank", "en", "guidance"),
    ("kya mera paisa wapas milega?", "amount_inr", "hinglish", "guidance"),
    ("mujhe kya karna chahiye ab, police ko batana hai kya", "incident_date", "hinglish", "guidance"),
    ("complaint kaise karte hain cybercrime portal pe", "incident_time", "hinglish", "guidance"),
    ("क्या मेरे पैसे वापस मिलेंगे", "amount_inr", "hi", "guidance"),
    ("मैं शिकायत कहाँ करूँ और कैसे", "bank_or_payment_app", "hi", "guidance"),
    ("kitne din mein refund milta hai bank se", "incident_date", "hinglish", "guidance"),
    # answers to the form question -> collect
    ("Fifty thousand rupees", "amount_inr", "en", "collect"),
    ("yes I did tell the bank about it", "contacted_bank", "en", "collect"),
    ("PhonePe", "bank_or_payment_app", "en", "collect"),
    ("yesterday around five in the evening", "incident_date", "en", "collect"),
    ("I already called the bank and they blocked my card", "contacted_bank", "en", "collect"),
    ("My name is Rahul Sharma", "caller_name", "en", "collect"),
    ("haan maine bank ko call kiya tha", "contacted_bank", "hinglish", "collect"),
    ("paanch hazaar rupaye", "amount_inr", "hinglish", "collect"),
    ("kal shaam ko hua tha", "incident_date", "hinglish", "collect"),
    ("नहीं पता", "transaction_reference", "hi", "collect"),
    ("फोन पे से गए", "bank_or_payment_app", "hi", "collect"),
    ("skip", "transaction_reference", "en", "collect"),
    # opening narrative is always data, even when it mentions the police or a refund
    ("Someone called, said they were police, and took my money. Can I get a refund?",
     "fraud_type", "en", "collect"),
    ("mere bank se paise chale gaye, kya wapas aayenge", "fraud_type", "hinglish", "collect"),
    # topic word without a question, or a question without a topic
    ("I reported it to the police yesterday", "incident_date", "en", "collect"),
    ("what time is it now in my phone", "incident_time", "en", "collect"),
    # Added after failure analysis: the first version of the router missed or wrongly
    # fired on these. Kept so the same mistakes cannot return.
    ("Can the bank reverse the transaction?", "amount_inr", "en", "guidance"),
    ("how many days will the bank take to return it", "incident_time", "en", "guidance"),
    ("is my money safe now", "incident_date", "en", "guidance"),
    ("I told the bank and they said it will be refunded in a week", "contacted_bank", "en", "collect"),
    ("the police told me to call 1930", "contacted_bank", "en", "collect"),
]


def main(min_accuracy: float) -> int:
    wrong = []
    for text, field, lang, expected in CASES:
        got = classify_turn(text, field, lang)
        if got != expected:
            wrong.append((text, field, expected, got))

    accuracy = 1 - len(wrong) / len(CASES)
    print(f"Routing accuracy: {accuracy:.1%} ({len(CASES) - len(wrong)}/{len(CASES)})")
    for text, field, expected, got in wrong:
        print(f"  MISS [{field}] {text!r}: wanted {expected}, got {got}")
    return 0 if accuracy >= min_accuracy else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--min-accuracy", type=float, default=0.0)
    raise SystemExit(main(p.parse_args().min_accuracy))
