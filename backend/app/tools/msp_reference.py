"""
Verified Government of India Minimum Support Prices (MSP) and Agmarknet commodity name aliases.

Sources (Press Information Bureau - CCEA approvals):
- Kharif Marketing Season 2026-27 (approved May 13, 2026, pib.gov.in):
  Paddy Common ₹2,441/qtl (Grade A ₹2,461), Jowar Hybrid ₹4,023 (Maldandi ₹4,073),
  Bajra ₹2,900, Maize ₹2,410, Tur/Arhar ₹8,450, Moong ₹8,780, Groundnut ₹7,517,
  Soybean (Yellow) ₹5,708, Cotton Medium Staple ₹8,267 (Long Staple ₹8,667).
- Rabi Marketing Season 2027-28 (approved September 30, 2026, pib.gov.in):
  Wheat ₹2,610/qtl, Barley ₹2,286, Gram/Chana ₹5,958, Lentil/Masur ₹7,390,
  Rapeseed & Mustard ₹6,613, Safflower ₹7,215.
"""

from typing import Any

# Canonical crop key -> (Agmarknet filter candidates in priority order, user/multilingual aliases)
CROP_REGISTRY: dict[str, dict[str, Any]] = {
    "wheat": {
        "label": "Wheat",
        "agmarknet": ("Wheat",),
        "aliases": ("wheat", "gahu", "gehu", "gehoon", "गहू", "गव्हा", "गेहूं", "गेहूँ"),
        "msp": {"inr": 2610, "season": "Rabi 2027-28", "approved": "2026-09-30", "source": "PIB / CCEA"},
    },
    "chickpea": {
        "label": "Gram (Chana)",
        "agmarknet": ("Bengal Gram(Gram)(Whole)", "Bengal Gram (Gram Whole)", "Gram", "Kabuli Chana(Chickpeas-White)"),
        "aliases": ("chickpea", "chickpeas", "gram", "bengal gram", "chana", "harbhara", "हरभरा", "हरभऱ्या", "चना", "चने"),
        "msp": {"inr": 5958, "season": "Rabi 2027-28", "approved": "2026-09-30", "source": "PIB / CCEA"},
    },
    "mustard": {
        "label": "Rapeseed & Mustard",
        "agmarknet": ("Mustard", "Rapeseed"),
        "aliases": ("mustard", "rapeseed", "sarson", "mohari", "मोहरी", "सरसों", "राई"),
        "msp": {"inr": 6613, "season": "Rabi 2027-28", "approved": "2026-09-30", "source": "PIB / CCEA"},
    },
    "lentil": {
        "label": "Lentil (Masur)",
        "agmarknet": ("Lentil (Masur)(Whole)", "Masur Dal"),
        "aliases": ("lentil", "masur", "masoor", "मसूर"),
        "msp": {"inr": 7390, "season": "Rabi 2027-28", "approved": "2026-09-30", "source": "PIB / CCEA"},
    },
    "barley": {
        "label": "Barley",
        "agmarknet": ("Barley (Jau)", "Barley"),
        "aliases": ("barley", "jau", "जव", "जौ"),
        "msp": {"inr": 2286, "season": "Rabi 2027-28", "approved": "2026-09-30", "source": "PIB / CCEA"},
    },
    "safflower": {
        "label": "Safflower",
        "agmarknet": ("Safflower",),
        "aliases": ("safflower", "kardai", "kusum", "करडई", "कुसुम"),
        "msp": {"inr": 7215, "season": "Rabi 2027-28", "approved": "2026-09-30", "source": "PIB / CCEA"},
    },
    "rice": {
        "label": "Paddy (Common)",
        "agmarknet": ("Paddy(Dhan)(Common)", "Paddy(Dhan)", "Rice"),
        "aliases": ("rice", "paddy", "dhan", "bhat", "chawal", "भात", "भाता", "धान", "चावल"),
        "msp": {"inr": 2441, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "soybean": {
        "label": "Soybean (Yellow)",
        "agmarknet": ("Soyabean", "Soybean"),
        "aliases": ("soybean", "soyabean", "soya", "सोयाबीन"),
        "msp": {"inr": 5708, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "cotton": {
        "label": "Cotton (Medium Staple)",
        "agmarknet": ("Cotton",),
        "aliases": ("cotton", "kapus", "kapas", "कापूस", "कापसा", "कपास"),
        "msp": {"inr": 8267, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "maize": {
        "label": "Maize",
        "agmarknet": ("Maize",),
        "aliases": ("maize", "corn", "maka", "makka", "मका", "मक्या", "मक्का"),
        "msp": {"inr": 2410, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "tur": {
        "label": "Tur (Arhar)",
        "agmarknet": ("Arhar (Tur/Red Gram)(Whole)", "Arhar Dal(Tur Dal)"),
        "aliases": ("tur", "arhar", "pigeon pea", "toor", "तूर", "तुरी", "अरहर"),
        "msp": {"inr": 8450, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "moong": {
        "label": "Moong (Green Gram)",
        "agmarknet": ("Green Gram (Moong)(Whole)", "Moong"),
        "aliases": ("moong", "mung", "green gram", "मूग", "मुग", "मूंग"),
        "msp": {"inr": 8780, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "groundnut": {
        "label": "Groundnut",
        "agmarknet": ("Groundnut",),
        "aliases": ("groundnut", "peanut", "bhuimug", "mungfali", "भुईमूग", "मूंगफली"),
        "msp": {"inr": 7517, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "bajra": {
        "label": "Bajra (Pearl Millet)",
        "agmarknet": ("Bajra(Pearl Millet/Cumbu)", "Bajra"),
        "aliases": ("bajra", "bajri", "pearl millet", "millet", "बाजरी", "बाजरा"),
        "msp": {"inr": 2900, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    "jowar": {
        "label": "Jowar (Hybrid)",
        "agmarknet": ("Jowar(Sorghum)", "Jowar"),
        "aliases": ("jowar", "jwari", "sorghum", "ज्वारी", "ज्वार"),
        "msp": {"inr": 4023, "season": "Kharif 2026-27", "approved": "2026-05-13", "source": "PIB / CCEA"},
    },
    # Non-MSP horticulture / cash crops (still mapped accurately for Agmarknet commodity filter)
    "onion": {
        "label": "Onion",
        "agmarknet": ("Onion",),
        "aliases": ("onion", "kanda", "pyaz", "pyaaz", "कांदा", "कांद्या", "प्याज"),
        "msp": None,
    },
    "tomato": {
        "label": "Tomato",
        "agmarknet": ("Tomato",),
        "aliases": ("tomato", "tamatar", "टोमॅटो", "टमाटर"),
        "msp": None,
    },
    "potato": {
        "label": "Potato",
        "agmarknet": ("Potato",),
        "aliases": ("potato", "batata", "aloo", "बटाटा", "बटाट्या", "आलू"),
        "msp": None,
    },
    "sugarcane": {
        "label": "Sugarcane",
        "agmarknet": ("Sugarcane",),
        "aliases": ("sugarcane", "oos", "ganna", "ऊस", "उसा", "गन्ना"),
        "msp": None,
    },
    "grapes": {
        "label": "Grapes",
        "agmarknet": ("Grapes",),
        "aliases": ("grapes", "grape", "drakshe", "angoor", "द्राक्ष", "द्राक्षे", "अंगूर"),
        "msp": None,
    },
}


def resolve_crop_key(text: str | None) -> str | None:
    raw = (text or "").strip().lower()
    if not raw:
        return None
    if raw in CROP_REGISTRY:
        return raw
    for key, meta in CROP_REGISTRY.items():
        for ag in meta["agmarknet"]:
            if ag.lower() == raw:
                return key
        for alias in meta["aliases"]:
            if alias in raw:
                return key
    return None


def agmarknet_commodity_candidates(crop_input: str) -> list[str]:
    key = resolve_crop_key(crop_input)
    if key:
        return list(CROP_REGISTRY[key]["agmarknet"])
    cleaned = (crop_input or "").strip()
    return [cleaned.title()] if cleaned else []


def lookup_msp(crop_input: str) -> dict[str, Any] | None:
    key = resolve_crop_key(crop_input)
    if not key:
        return None
    msp = CROP_REGISTRY[key].get("msp")
    if not msp:
        return None
    return {
        "crop_key": key,
        "crop_label": CROP_REGISTRY[key]["label"],
        "msp_inr": msp["inr"],
        "season": msp["season"],
        "approved_date": msp["approved"],
        "source": msp["source"],
    }


def _to_float(val: Any) -> float | None:
    try:
        num = float(str(val).replace(",", "").strip())
        return num if num > 0 else None
    except (TypeError, ValueError):
        return None


def build_mandi_insight(
    crop_input: str,
    records: list[dict[str, Any]] | None = None,
    *,
    state: str | None = None,
    as_of_date: str | None = None,
    is_stale: bool = False,
) -> dict[str, Any] | None:
    msp_info = lookup_msp(crop_input)
    clean_records = []
    for r in (records or [])[:4]:
        if not isinstance(r, dict):
            continue
        modal = _to_float(r.get("modal"))
        if modal is None:
            continue
        clean_records.append({
            "market": str(r.get("market") or "").strip(),
            "district": str(r.get("district") or "").strip(),
            "commodity": str(r.get("commodity") or crop_input).strip(),
            "date": str(r.get("date") or as_of_date or "").strip(),
            "min_inr": _to_float(r.get("min")),
            "max_inr": _to_float(r.get("max")),
            "modal_inr": round(modal),
        })

    if not clean_records and not msp_info:
        return None

    key = resolve_crop_key(crop_input)
    crop_label = (
        CROP_REGISTRY[key]["label"]
        if key
        else (clean_records[0]["commodity"] if clean_records else crop_input.strip().title())
    )

    latest_modal = clean_records[0]["modal_inr"] if clean_records else None
    latest_market = clean_records[0]["market"] if clean_records else None
    msp_inr = msp_info["msp_inr"] if msp_info else None

    diff_inr = None
    diff_pct = None
    msp_status = None
    if latest_modal is not None and msp_inr:
        diff_inr = round(latest_modal - msp_inr)
        diff_pct = round((diff_inr / msp_inr) * 100, 1)
        if diff_inr >= 25:
            msp_status = "above_msp"
        elif diff_inr <= -25:
            msp_status = "below_msp"
        else:
            msp_status = "at_msp"

    return {
        "crop": crop_label,
        "state": state or None,
        "as_of_date": (clean_records[0]["date"] if clean_records else as_of_date) or None,
        "is_stale": is_stale,
        "latest_modal_inr": latest_modal,
        "latest_market": latest_market,
        "msp_inr": msp_inr,
        "msp_season": msp_info["season"] if msp_info else None,
        "diff_inr": diff_inr,
        "diff_pct": diff_pct,
        "msp_status": msp_status,
        "records": clean_records[:3],
    }
