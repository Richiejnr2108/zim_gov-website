"""
Knowledge base for the passport renewal assistant.

Every answer lives here so non-developers can update wording, fees and
requirements without touching the chatbot logic. FEES and PROCESSING_TIMES
are placeholders: replace them with the current official figures from the
Registrar General before going live.
"""

from decimal import Decimal

# Amounts actually charged at checkout (US$). FEES below is derived from these
# so the chatbot, Requirements page and payment page can never disagree.
FEE_AMOUNTS = {
    "ordinary": Decimal("120.00"),
    "express": Decimal("220.00"),
    "emergency": Decimal("318.00"),
}

FEES = {key: f"US${amount:,.0f}" for key, amount in FEE_AMOUNTS.items()}

PROCESSING_TIMES = {
    "ordinary": "about 6 weeks",
    "express": "about 2 weeks",
    "emergency": "about 3 working days",
}

QUICK_REPLIES_MAIN = [
    "How do I renew?",
    "Documents needed",
    "Fees",
    "Processing time",
    "Track my application",
    "Photo rules",
]

# Each intent: keywords (any match scores), answer (HTML-safe text, \n = new line),
# and optional quick replies to show after the answer.
INTENTS = {
    "greeting": {
        "keywords": ["hi", "hello", "hey", "mhoro", "sawubona", "good morning", "good afternoon", "good evening"],
        "answer": (
            "Hello! I'm the Zim.gov passport assistant. I can walk you through "
            "renewing an expired passport, explain the documents and fees, or "
            "check the status of an application you've already submitted.\n"
            "What would you like to do?"
        ),
        "quick_replies": QUICK_REPLIES_MAIN,
    },
    "steps": {
        "keywords": [
            "how do i renew", "renew", "reapply", "re-apply", "re apply", "steps", "process",
            "how to apply", "apply", "expired", "start", "procedure",
        ],
        "answer": (
            "Renewing an expired passport takes 5 steps:\n"
            "1. Check your passport has expired (this service is only for expired passports).\n"
            "2. Get your documents ready: expired passport, national ID and a recent photo — scanned or photographed clearly.\n"
            "3. Fill in the online form on the Apply page and upload the scans.\n"
            "4. Save your reference number (it starts with ZP-). You'll need it to track your application.\n"
            "5. Collect your new passport from your chosen office when your status says 'Ready for collection'. "
            "There's no biometrics visit: your fingerprints are already on file from your first passport, "
            "so officers just check your new photo against your record."
        ),
        "quick_replies": ["Documents needed", "Fees", "Start my application"],
    },
    "documents": {
        "keywords": ["document", "documents", "requirements", "require", "need", "bring", "papers", "what do i need"],
        "answer": (
            "You'll need:\n"
            "• Your expired Zimbabwean passport (scan of the bio-data page)\n"
            "• Your national ID (metal or plastic) — a clear scan or photo\n"
            "• A recent passport-size colour photo (see 'Photo rules')\n"
            "• A working email address and phone number\n"
            "Bring the originals of your expired passport and national ID when you collect your new passport."
        ),
        "quick_replies": ["Photo rules", "Lost passport", "Start my application"],
    },
    "fees": {
        "keywords": ["fee", "fees", "cost", "price", "pay", "payment", "how much", "money", "charge"],
        "answer": (
            "Renewal fees:\n"
            f"• Ordinary: {FEES['ordinary']}\n"
            f"• Express: {FEES['express']}\n"
            f"• Emergency: {FEES['emergency']}\n"
            "You can pay securely online from 'My applications' after you submit, "
            "or at the passport office when you collect your passport. "
            "Always confirm the current fee with the office, as fees can change."
        ),
        "quick_replies": ["Processing time", "Start my application"],
    },
    "time": {
        "keywords": ["how long", "processing", "time", "days", "weeks", "when will", "duration", "wait"],
        "answer": (
            "Typical processing times once your photo and documents are verified:\n"
            f"• Ordinary: {PROCESSING_TIMES['ordinary']}\n"
            f"• Express: {PROCESSING_TIMES['express']}\n"
            f"• Emergency: {PROCESSING_TIMES['emergency']}\n"
            "You can watch progress any time on the Track page."
        ),
        "quick_replies": ["Fees", "Track my application"],
    },
    "photo": {
        "keywords": ["photo", "picture", "image", "selfie", "background"],
        "answer": (
            "Photo rules:\n"
            "• Taken within the last 6 months, in colour\n"
            "• Plain white or light background\n"
            "• Face the camera, neutral expression, eyes open, mouth closed\n"
            "• No hats, sunglasses or filters (religious head coverings are allowed if the face is fully visible)\n"
            "• JPG or PNG, under 5 MB\n"
            "Any photo studio can take it, or use a phone. It's checked against your existing passport record, so no live photo is taken at the office."
        ),
        "quick_replies": ["Documents needed", "Start my application"],
    },
    "lost": {
        "keywords": ["lost", "stolen", "missing", "damaged", "can't find", "cannot find"],
        "answer": (
            "This online service is for passports that have expired and are still in your hands. "
            "If your passport was lost or stolen, report it to the police first and get a police report, "
            "then visit a passport office in person to apply for a replacement."
        ),
        "quick_replies": ["Passport offices", "How do I renew?"],
    },
    "offices": {
        "keywords": ["office", "offices", "where", "location", "branch", "harare", "bulawayo", "mutare", "gweru", "masvingo", "collect"],
        "answer": (
            "You choose a passport office on the application form — that's where you'll collect your new passport. "
            "The full list of offices is on the Requirements page."
        ),
        "quick_replies": ["Start my application", "Processing time"],
    },
    "biometrics": {
        "keywords": ["biometric", "biometrics", "fingerprint", "fingerprints", "live photo", "appointment",
                     "need biometrics", "go for biometrics", "biometrics visit", "biometric centre", "biometric center"],
        "answer": (
            "No biometrics visit is needed to renew an expired passport. Your fingerprints and photo were "
            "captured when you got your first passport, so they're already on file.\n"
            "Just upload a recent passport photo (from any photo studio or your phone). Officers check it against "
            "your existing record. The only office visit is to collect your new passport."
        ),
        "quick_replies": ["Photo rules", "How do I renew?", "Start my application"],
    },
    "diaspora": {
        "keywords": ["diaspora", "abroad", "outside zimbabwe", "embassy", "consulate", "uk", "south africa", "overseas"],
        "answer": (
            "If you live outside Zimbabwe, contact your nearest Zimbabwean embassy or consulate — "
            "they handle renewals for the diaspora and will tell you how collection works in your country."
        ),
        "quick_replies": ["Documents needed", "Fees"],
    },
    "minor": {
        "keywords": ["child", "children", "minor", "kid", "son", "daughter", "baby", "under 16", "under 18"],
        "answer": (
            "Children's passports need a parent or guardian to apply. Bring the child's birth certificate, "
            "the expired passport, and both parents' national IDs. A parent or guardian collects the new passport with the child."
        ),
        "quick_replies": ["Documents needed", "Fees"],
    },
    "valid": {
        "keywords": ["not expired", "still valid", "expiring soon", "about to expire", "expires next"],
        "answer": (
            "This online service only accepts passports that have already expired. If yours is still valid "
            "but expiring soon, visit a passport office to ask about early renewal."
        ),
        "quick_replies": ["Passport offices", "How do I renew?"],
    },
    "thanks": {
        "keywords": ["thanks", "thank you", "ndatenda", "ngiyabonga", "great", "cheers"],
        "answer": "You're welcome! Anything else I can help you with?",
        "quick_replies": QUICK_REPLIES_MAIN,
    },
    "human": {
        "keywords": ["human", "agent", "person", "call", "phone number", "contact", "speak to", "talk to"],
        "answer": (
            "For anything I can't answer, please visit or call your nearest passport office during working hours "
            "(Monday–Friday, 8:00–16:30). Have your reference number ready if you've already applied."
        ),
        "quick_replies": ["Passport offices"],
    },
}

FALLBACK = (
    "Sorry, I didn't quite get that. I can help with renewing an expired passport, "
    "required documents, fees, processing times, photo rules, or tracking an application. "
    "Try one of the options below."
)
