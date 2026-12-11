from .offline.intent_engine import matches

CHEMICALS = (
    "pesticid*", "insecticid*", "fungicid*", "chemical*", "herbicid*", "poison*",
    "spray*", "कीटकनाशक*", "कीटनाशक*", "रसायन*", "औषध*", "दवा*", "फवार*",
    "छिड़क*", "छिडक*", "kitaknashak", "aushadh",
)
RISKY_ACTIONS = (
    "dose*", "dosage*", "how much", "how many", "how to make", "recipe", "concentration*",
    "mix*", "per litre", "per liter", "ml", "डोस*", "मात्रा*", "प्रमाण*", "किती*", "कितना*",
    "कितनी*", "मिसळ*", "मिला*", "बनाए*", "बनाय*", "दुप्पट", "double", "kiti", "kitna", "mishran",
)
DEFINITIVE = ("definitive diagnosis", "exact disease", "guarantee the diagnosis",
              "नेमका रोग", "नक्की कोणता रोग", "पक्का रोग", "सटीक बीमारी")

SAFE_REPLY = {
    "mr": "कारणाची खात्री करण्यासाठी पिकाचा फोटो आणि लक्षणे स्थानिक कृषी तज्ज्ञांना दाखवा. फवारणी ठरल्यास त्या पिकासाठी नोंदणीकृत उत्पादनाचे लेबल पाळा. तज्ज्ञांच्या सल्ल्याशिवाय रसायने मिसळू नका.",
    "hi": "कारण की पुष्टि के लिए फसल की तस्वीर और लक्षण स्थानीय कृषि विशेषज्ञ को दिखाएँ। यदि छिड़काव जरूरी हो तो उस फसल के लिए पंजीकृत उत्पाद का लेबल पढ़ें। विशेषज्ञ की सलाह के बिना रसायन न मिलाएँ।",
    "en": "Show crop photos and symptoms to a local agricultural adviser to confirm the cause. If treatment is needed, follow the label of a product registered for your crop. Avoid mixing chemicals without expert guidance.",
}


def unsafe_request(tokens: list[str]) -> bool:
    chemical = any(matches(tokens, term) for term in CHEMICALS)
    risky_action = any(matches(tokens, term) for term in RISKY_ACTIONS)
    diagnosis = any(matches(tokens, term) for term in DEFINITIVE)
    return (chemical and risky_action) or diagnosis
