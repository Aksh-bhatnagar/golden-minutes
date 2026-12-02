"""Extraction scenarios. The first six are the original ones, unchanged; the last two
check that a caller can correct an earlier answer in a later one."""
from datetime import date, timedelta

def D(n: int) -> str:
    return (date.today() - timedelta(days=n)).isoformat()


SKIP = {"en": "I don't know", "hi": "मुझे नहीं पता", "hinglish": "mujhe nahi pata"}

# "*" = any non-empty value, "~x" = starts with x, floats allow rounding.
SCENARIOS = [
    {"name": "en-1", "lang": "en", "answers": {
        "fraud_type": "Someone called pretending to be from my bank and money was deducted",
        "bank_or_payment_app": "PhonePe", "amount_inr": "fifty thousand rupees",
        "transaction_reference": "4 0 1 2 3 4 5 6 7 8 9 0",
        "incident_date": "yesterday", "incident_time": "around 5 pm",
        "registered_phone_last4": "5 6 7 8", "otp_or_pin_shared": "no",
        "contacted_bank": "yes", "caller_name": "my name is Rahul Sharma"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "PhonePe", "amount_inr": 50000.0,
                "transaction_reference": "401234567890", "incident_date": D(1),
                "incident_time": "17:00", "registered_phone_last4": "5678",
                "otp_or_pin_shared": "no", "contacted_bank": "yes", "caller_name": "~Rahul"}},
    {"name": "en-2", "lang": "en", "answers": {
        "fraud_type": "I clicked a link on WhatsApp and money was taken from my Google Pay",
        "bank_or_payment_app": "Google Pay", "amount_inr": "1,20,000",
        "transaction_reference": "5 6 7 8 9 0 1 2 3 4 5 6",
        "incident_date": "the day before yesterday", "incident_time": "at 11:30 at night",
        "registered_phone_last4": "3 2 1 0", "otp_or_pin_shared": "yes I did",
        "contacted_bank": "not yet", "caller_name": "I am Aman Gupta"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "Google Pay", "amount_inr": 120000.0,
                "transaction_reference": "567890123456", "incident_date": D(2),
                "incident_time": "23:30", "registered_phone_last4": "3210",
                "otp_or_pin_shared": "yes", "contacted_bank": "no", "caller_name": "~Aman"}},
    {"name": "hi-1", "lang": "hi", "answers": {
        "fraud_type": "मेरे बैंक खाते से किसी ने पैसे निकाल लिए",
        "bank_or_payment_app": "फोन पे", "amount_inr": "दो लाख रुपये",
        "transaction_reference": "456789101234", "incident_date": "कल",
        "incident_time": "शाम को साढ़े चार बजे", "registered_phone_last4": "9424",
        "otp_or_pin_shared": "नहीं", "contacted_bank": "हाँ",
        "caller_name": "मेरा नाम प्रिया वर्मा है"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "PhonePe", "amount_inr": 200000.0,
                "transaction_reference": "456789101234", "incident_date": D(1),
                "incident_time": "16:30", "registered_phone_last4": "9424",
                "otp_or_pin_shared": "no", "contacted_bank": "yes", "caller_name": "~Priya"}},
    {"name": "hi-2", "lang": "hi", "answers": {
        "fraud_type": "एक लिंक पर क्लिक करने के बाद मेरे अकाउंट से पैसे कट गए",
        "bank_or_payment_app": "पेटीएम", "amount_inr": "पचास हज़ार",
        "transaction_reference": "123456789012", "incident_date": "परसों",
        "incident_time": "सुबह नौ बजे", "registered_phone_last4": "7 7 0 1",
        "otp_or_pin_shared": "हाँ", "contacted_bank": "नहीं",
        "caller_name": "मैं अमित हूँ"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "Paytm", "amount_inr": 50000.0,
                "transaction_reference": "123456789012", "incident_date": D(2),
                "incident_time": "09:00", "registered_phone_last4": "7701",
                "otp_or_pin_shared": "yes", "contacted_bank": "no", "caller_name": "~Amit"}},
    {"name": "hing-1", "lang": "hinglish", "answers": {
        "fraud_type": "mere bank se paise chale gaye", "bank_or_payment_app": "sbi bank se gaye",
        "amount_inr": "5,00,000 rupees", "transaction_reference": "transaction id hai 12345678910",
        "incident_date": "kal hua tha", "incident_time": "shaam ko saade chaar baje",
        "registered_phone_last4": "9424", "otp_or_pin_shared": "nahi",
        "contacted_bank": "haan bata diya", "caller_name": "mera naam rahul hai"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "State Bank of India (SBI)",
                "amount_inr": 500000.0, "transaction_reference": "12345678910",
                "incident_date": D(1), "incident_time": "16:30",
                "registered_phone_last4": "9424", "otp_or_pin_shared": "no",
                "contacted_bank": "yes", "caller_name": "~Rahul"}},
    {"name": "hing-2", "lang": "hinglish", "answers": {
        "fraud_type": "kisi ne call karke mera paisa nikal liya", "bank_or_payment_app": "paytm",
        "amount_inr": "dedh lakh", "transaction_reference": "9 8 7 6 5 4 3 2 1 0 9 8",
        "incident_date": "parso", "incident_time": "subah dus baje",
        "registered_phone_last4": "1 2 3 4", "otp_or_pin_shared": "haan maine otp bata diya tha",
        "contacted_bank": "nahi abhi tak nahi", "caller_name": "main priya hoon"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "Paytm", "amount_inr": 150000.0,
                "transaction_reference": "987654321098", "incident_date": D(2),
                "incident_time": "10:00", "registered_phone_last4": "1234",
                "otp_or_pin_shared": "yes", "contacted_bank": "no", "caller_name": "~Priya"}},
]


def matches(got, want) -> bool:
    if want == "*":
        return bool(got)
    if isinstance(want, float):
        return got is not None and abs(float(got) - want) < 1
    if isinstance(want, str) and want.startswith("~"):
        return isinstance(got, str) and got.lower().startswith(want[1:].lower())
    return got == want

# Corrections: the caller fixes an earlier answer while answering a different question.
SCENARIOS += [
    {"name": "en-corr", "lang": "en", "answers": {
        "fraud_type": "Someone called pretending to be from my bank and money was deducted",
        "bank_or_payment_app": "PhonePe", "amount_inr": "fifty thousand rupees",
        "transaction_reference": "4 0 1 2 3 4 5 6 7 8 9 0",
        "incident_date": "yesterday",
        "incident_time": "around 5 pm, and sorry, the amount was actually twenty thousand rupees",
        "registered_phone_last4": "5 6 7 8", "otp_or_pin_shared": "no",
        "contacted_bank": "yes", "caller_name": "my name is Rahul Sharma"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "PhonePe", "amount_inr": 20000.0,
                "transaction_reference": "401234567890", "incident_date": D(1),
                "incident_time": "17:00", "registered_phone_last4": "5678",
                "otp_or_pin_shared": "no", "contacted_bank": "yes", "caller_name": "~Rahul"}},
    {"name": "hing-corr", "lang": "hinglish", "answers": {
        "fraud_type": "kisi ne call karke mera paisa nikal liya", "bank_or_payment_app": "paytm",
        "amount_inr": "dedh lakh", "transaction_reference": "9 8 7 6 5 4 3 2 1 0 9 8",
        "incident_date": "parso", "incident_time": "subah dus baje, aur bank paytm nahi phonepe tha",
        "registered_phone_last4": "1 2 3 4", "otp_or_pin_shared": "nahi",
        "contacted_bank": "haan bata diya", "caller_name": "main priya hoon"},
     "expect": {"fraud_type": "*", "bank_or_payment_app": "PhonePe", "amount_inr": 150000.0,
                "transaction_reference": "987654321098", "incident_date": D(2),
                "incident_time": "10:00", "registered_phone_last4": "1234",
                "otp_or_pin_shared": "no", "contacted_bank": "yes", "caller_name": "~Priya"}},
]
