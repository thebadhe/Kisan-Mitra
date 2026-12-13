"""Curated central government farmer schemes (verified against official portals).

All display strings use clean spoken-ready words (no commas inside numbers, no raw % or Rs symbols)
so screen text and spoken audio match word-for-word without mismatch.
"""

VERIFIED_AS_OF = "2026-12-12"

FIELDS = {
    "name": {
        "prefill": "name",
        "label": {"mr": "शेतकऱ्याचे पूर्ण नाव", "hi": "किसान का पूरा नाम", "en": "Farmer full name"},
        "help": {
            "mr": "आधार कार्डवर जसे नाव आहे तसेच लिहा.",
            "hi": "आधार कार्ड पर जैसा नाम है बिल्कुल वैसा ही लिखें।",
            "en": "Write your name exactly as printed on your Aadhaar card.",
        },
    },
    "mobile": {
        "prefill": "mobile",
        "label": {"mr": "मोबाईल क्रमांक", "hi": "मोबाइल नंबर", "en": "Mobile number"},
        "help": {
            "mr": "आधारशी जोडलेला मोबाईल क्रमांक द्या कारण ओटीपी याच क्रमांकावर येईल.",
            "hi": "आधार से जुड़ा मोबाइल नंबर दें क्योंकि ओटीपी इसी नंबर पर आएगा।",
            "en": "Enter your Aadhaar-linked mobile number because the OTP will come to this number.",
        },
    },
    "aadhaar": {
        "prefill": None,
        "sensitive": True,
        "label": {"mr": "आधार क्रमांक", "hi": "आधार नंबर", "en": "Aadhaar number"},
        "help": {
            "mr": "बारा अंकी आधार क्रमांक फक्त अधिकृत पोर्टलवरच भरा. तो इथे किंवा कोणालाही सांगू नका.",
            "hi": "बारह अंकों का आधार नंबर केवल सरकारी पोर्टल पर भरें। इसे यहां या किसी को न बताएं।",
            "en": "Enter your 12-digit Aadhaar number only on the official portal. Never share it here or with anyone.",
        },
    },
    "bank": {
        "prefill": None,
        "sensitive": True,
        "label": {"mr": "बँक खाते आणि आयएफएससी कोड", "hi": "बैंक खाता और आईएफएससी कोड", "en": "Bank account and IFSC code"},
        "help": {
            "mr": "अनुदानाचे पैसे या खात्यात जमा होतात. खाते आधारशी जोडलेले असावे. पासबुकवरून आयएफएससी कोड पहा.",
            "hi": "योजना का पैसा इसी खाते में आता है। खाता आधार से जुड़ा होना चाहिए। पासबुक में आईएफएससी कोड देखें।",
            "en": "Scheme money is paid into this account. It must be linked to Aadhaar. Check your passbook for the IFSC code.",
        },
    },
    "state": {
        "prefill": "state",
        "label": {"mr": "राज्य", "hi": "राज्य", "en": "State"},
        "help": {"mr": "शेतजमीन ज्या राज्यात आहे ते राज्य निवडा.", "hi": "खेत जिस राज्य में है वह राज्य चुनें।", "en": "Choose the state where your farmland is located."},
    },
    "district": {
        "prefill": "district",
        "label": {"mr": "जिल्हा", "hi": "जिला", "en": "District"},
        "help": {"mr": "शेतजमिनीचा जिल्हा निवडा.", "hi": "खेत का जिला चुनें।", "en": "Select the district where your farmland is located."},
    },
    "taluka": {
        "prefill": "taluka",
        "label": {"mr": "तालुका", "hi": "तहसील या ब्लॉक", "en": "Taluka or Block"},
        "help": {"mr": "सातबारा उताऱ्यावर दिलेला तालुका निवडा.", "hi": "खतौनी या खसरा रिकॉर्ड पर लिखी तहसील चुनें।", "en": "Select the taluka or block shown on your land record."},
    },
    "village": {
        "prefill": "village",
        "label": {"mr": "गाव", "hi": "गांव", "en": "Village"},
        "help": {"mr": "शेतजमीन ज्या गावात आहे ते गाव निवडा.", "hi": "जिस गांव में खेत है वह गांव चुनें।", "en": "Select the village where your farmland is located."},
    },
    "survey": {
        "prefill": None,
        "label": {"mr": "सर्व्हे किंवा गट क्रमांक", "hi": "खसरा या सर्वे नंबर", "en": "Survey or Khasra number"},
        "help": {
            "mr": "सातबारा उताऱ्याच्या वरच्या भागात गट किंवा सर्व्हे क्रमांक दिलेला असतो.",
            "hi": "खतौनी या जमाबंदी रिकॉर्ड पर खसरा नंबर लिखा होता है।",
            "en": "Find the survey or khasra number printed on your 7/12 or khatauni land record.",
        },
    },
    "land_acres": {
        "prefill": "land_acres",
        "label": {"mr": "जमीन क्षेत्र एकरमध्ये", "hi": "जमीन का क्षेत्र एकड़ में", "en": "Land area in acres"},
        "help": {
            "mr": "सातबारावर क्षेत्र हेक्टरमध्ये असते. एक हेक्टर म्हणजे दोन पूर्णांक सत्तेचाळीस एकर.",
            "hi": "भूमि रिकॉर्ड में क्षेत्र हेक्टेयर में होता है। एक हेक्टेयर बराबर दो दशमलव चार सात एकड़।",
            "en": "Land records often show hectares. One hectare equals 2.47 acres.",
        },
    },
    "crops": {
        "prefill": "crops",
        "label": {"mr": "पीक तपशील", "hi": "फसल का नाम", "en": "Crop sown"},
        "help": {
            "mr": "या हंगामात शेतात पेरलेले पीक लिहा.",
            "hi": "इस सीजन में बोई गई फसल का नाम लिखें।",
            "en": "Enter the crop sown in your field this season.",
        },
    },
    "irrigation_type": {
        "prefill": "irrigation_type",
        "label": {"mr": "सध्याचा पाण्याचा स्रोत", "hi": "वर्तमान सिंचाई का साधन", "en": "Current water source"},
        "help": {
            "mr": "विहीर, बोअरवेल, कालवा किंवा पावसावर आधारित शेती यापैकी निवडा.",
            "hi": "कुआं, बोरवेल, नहर या वर्षा आधारित सिंचाई में से चुनें।",
            "en": "Choose well, borewell, canal or rainfed farming.",
        },
    },
    "category": {
        "prefill": None,
        "label": {"mr": "शेतकरी श्रेणी", "hi": "किसान श्रेणी", "en": "Farmer category"},
        "help": {
            "mr": "अल्पभूधारक म्हणजे दोन हेक्टरपर्यंत जमीन, अत्यल्प म्हणजे एक हेक्टरपेक्षा कमी जमीन.",
            "hi": "लघु किसान यानी एक से दो हेक्टेयर जमीन, सीमांत किसान यानी एक हेक्टेयर से कम जमीन।",
            "en": "Marginal farmer means under 1 hectare, small farmer means 1 to 2 hectares, or general.",
        },
    },
}

DOCS = {
    "aadhaar": {"mr": "आधार कार्ड", "hi": "आधार कार्ड", "en": "Aadhaar card"},
    "bank": {"mr": "आधारशी जोडलेले बँक पासबुक", "hi": "आधार से जुड़ी बैंक पासबुक", "en": "Aadhaar-linked bank passbook"},
    "land": {"mr": "सातबारा आणि आठ अ उतारा", "hi": "खतौनी या जमाबंदी भूमि रिकॉर्ड", "en": "Land record (7/12 or khatauni)"},
    "mobile": {"mr": "आधारशी जोडलेला मोबाईल", "hi": "आधार से जुड़ा मोबाइल नंबर", "en": "Aadhaar-linked mobile number"},
    "photo": {"mr": "पासपोर्ट आकाराचा फोटो", "hi": "पासपोर्ट साइज फोटो", "en": "Passport-size photo"},
    "sowing": {"mr": "पेरणी स्वयंघोषणा पत्र", "hi": "बुवाई प्रमाण या स्व-घोषणा पत्र", "en": "Sowing self-declaration certificate"},
    "tenancy": {"mr": "भाडेकरार पत्र भाडेकरी शेतकऱ्यांसाठी", "hi": "बटाईदार या किरायेदारी समझौता", "en": "Tenancy agreement for tenant farmers"},
    "quotation": {"mr": "नोंदणीकृत विक्रेत्याचे कोटेशन", "hi": "पंजीकृत विक्रेता का कोटेशन", "en": "Quotation from a registered dealer"},
    "caste": {"mr": "जात प्रमाणपत्र लागू असल्यास", "hi": "जाति प्रमाण पत्र यदि लागू हो", "en": "Caste certificate if applicable"},
    "water": {"mr": "विहीर किंवा बोअरवेल नोंद", "hi": "कुआं या बोरवेल का विवरण", "en": "Well or borewell source proof"},
}

SCHEMES = [
    {
        "id": "pm_kisan",
        "icon": "wallet",
        "url": "https://pmkisan.gov.in/",
        "name": {"mr": "पीएम-किसान सन्मान निधी", "hi": "पीएम-किसान सम्मान निधि", "en": "PM-KISAN Samman Nidhi"},
        "benefit": {
            "mr": "दरवर्षी 6000 रुपये, 2000 रुपयांच्या 3 हप्त्यांत थेट बँक खात्यात जमा होतात.",
            "hi": "हर साल 6000 रुपये, 2000 रुपये की 3 किस्तों में सीधे बैंक खाते में मिलते हैं।",
            "en": "6000 rupees per year paid in 3 instalments of 2000 rupees directly to your bank account.",
        },
        "eligibility": {
            "mr": "स्वतःच्या नावावर शेतजमीन असलेली शेतकरी कुटुंबे पात्र आहेत. आयकर भरणारे आणि सरकारी कर्मचारी वगळले आहेत.",
            "hi": "अपने नाम पर खेती की जमीन वाले किसान परिवार पात्र हैं। आयकरदाता और सरकारी कर्मचारी इसमें शामिल नहीं हैं।",
            "en": "Landholding farmer families with cultivable land in their name. Income-tax payers and government employees are excluded.",
        },
        "apply": {
            "mr": "अधिकृत पीएम किसान पोर्टलवर नवीन शेतकरी नोंदणी करा किंवा जवळच्या सीएससी केंद्रात जाऊन ई-केवायसी पूर्ण करा.",
            "hi": "आधिकारिक पीएम किसान पोर्टल पर नया किसान पंजीकरण करें या नजदीकी सीएससी केंद्र पर जाकर ई-केवाईसी पूरा करें।",
            "en": "Use New Farmer Registration on the official PM-KISAN portal or visit your nearest CSC centre and complete e-KYC.",
        },
        "documents": ["aadhaar", "bank", "land", "mobile"],
        "fields": ["name", "mobile", "aadhaar", "state", "district", "taluka", "village", "survey", "land_acres", "bank", "category"],
    },
    {
        "id": "pmfby",
        "icon": "shield",
        "url": "https://pmfby.gov.in/",
        "name": {"mr": "प्रधानमंत्री पीक विमा योजना", "hi": "प्रधानमंत्री फसल बीमा योजना", "en": "PM Fasal Bima Yojana (Crop Insurance)"},
        "benefit": {
            "mr": "पाऊस, दुष्काळ किंवा किडीमुळे पीक नुकसान झाल्यास विमा संरक्षण. शेतकरी हप्ता खरीप 2 टक्के, रब्बी 1.5 टक्के आणि फळपिके 5 टक्के.",
            "hi": "बारिश, सूखा या कीट से फसल नुकसान पर बीमा सुरक्षा। किसान प्रीमियम खरीफ 2 प्रतिशत, रबी 1.5 प्रतिशत और बागवानी 5 प्रतिशत है।",
            "en": "Crop loss insurance against rain, drought or pests. Farmer premium is only 2 percent for Kharif, 1.5 percent for Rabi and 5 percent for horticulture.",
        },
        "eligibility": {
            "mr": "अधिसूचित क्षेत्रात अधिसूचित पीक घेणारे सर्व शेतकरी, तसेच भाडेकरी आणि बटाईदार शेतकरी पात्र आहेत.",
            "hi": "अधिसूचित क्षेत्र में अधिसूचित फसल उगाने वाले सभी किसान, किरायेदार और बटाईदार किसान भी पात्र हैं।",
            "en": "All farmers growing notified crops in notified areas, including tenant and sharecropper farmers.",
        },
        "apply": {
            "mr": "हंगामाच्या अंतिम तारखेपूर्वी अधिकृत पीक विमा पोर्टल, बँक शाखा किंवा सीएससी केंद्रामार्फत अर्ज करा.",
            "hi": "सीजन की अंतिम तारीख से पहले आधिकारिक फसल बीमा पोर्टल, बैंक शाखा या सीएससी केंद्र से आवेदन करें।",
            "en": "Apply before your state's seasonal cut-off date on the official PMFBY portal, at your bank branch or at a CSC centre.",
        },
        "documents": ["aadhaar", "bank", "land", "sowing", "tenancy"],
        "fields": ["name", "mobile", "aadhaar", "state", "district", "village", "survey", "land_acres", "crops", "bank"],
    },
    {
        "id": "pmksy_drip",
        "icon": "droplets",
        "url": "https://pmksy.gov.in/",
        "name": {"mr": "ठिबक व तुषार सिंचन अनुदान योजना", "hi": "ड्रिप व स्प्रिंकलर सिंचाई सब्सिडी योजना", "en": "Drip and Sprinkler Subsidy (PMKSY)"},
        "benefit": {
            "mr": "ठिबक आणि तुषार सिंचन संचावर अल्प व अत्यल्प शेतकऱ्यांना 55 टक्के आणि इतर शेतकऱ्यांना 45 टक्के अनुदान मिळते.",
            "hi": "ड्रिप और स्प्रिंकलर सेट पर लघु व सीमांत किसानों को 55 प्रतिशत और अन्य किसानों को 45 प्रतिशत सब्सिडी मिलती है।",
            "en": "55 percent subsidy for small and marginal farmers and 45 percent subsidy for other farmers on drip and sprinkler sets.",
        },
        "eligibility": {
            "mr": "स्वतःची शेतजमीन आणि सिंचनासाठी पाण्याचा स्रोत असलेले सर्व शेतकरी पात्र आहेत.",
            "hi": "अपनी खेती की जमीन और सिंचाई के लिए पानी का स्रोत रखने वाले सभी किसान पात्र हैं।",
            "en": "All farmers who have cultivable land and a water source for irrigation.",
        },
        "apply": {
            "mr": "राज्याच्या कृषी अनुदान पोर्टलवर जसे महाराष्ट्रात महाडीबीटी पोर्टलवर ऑनलाइन अर्ज करा आणि पूर्वमंजुरीनंतरच संच बसवा.",
            "hi": "अपने राज्य के कृषि सब्सिडी पोर्टल पर ऑनलाइन आवेदन करें और मंजूरी मिलने के बाद ही सिंचाई सेट लगवाएं।",
            "en": "Apply online on your state agriculture subsidy portal such as MahaDBT in Maharashtra, and install the system only after prior approval.",
        },
        "documents": ["aadhaar", "bank", "land", "quotation", "caste"],
        "fields": ["name", "mobile", "aadhaar", "state", "district", "taluka", "village", "survey", "land_acres", "irrigation_type", "category", "bank"],
    },
    {
        "id": "pm_kusum",
        "icon": "sun",
        "url": "https://pmkusum.mnre.gov.in/",
        "name": {"mr": "पीएम-कुसुम सौर पंप योजना", "hi": "पीएम-कुसुम सोलर पंप योजना", "en": "PM-KUSUM Solar Pump Scheme"},
        "benefit": {
            "mr": "7.5 हॉर्सपॉवर पर्यंतच्या सौर कृषी पंपावर केंद्र व राज्य मिळून सुमारे 60 टक्के अनुदान मिळते.",
            "hi": "7.5 हॉर्सपावर तक के सोलर कृषि पंप पर केंद्र और राज्य मिलाकर लगभग 60 प्रतिशत सब्सिडी मिलती है।",
            "en": "Around 60 percent combined central and state subsidy on standalone solar irrigation pumps up to 7.5 horsepower.",
        },
        "eligibility": {
            "mr": "विहीर किंवा बोअरवेल असलेले, डिझेल पंप वापरणारे किंवा वीज जोडणी नसलेले शेतकरी पात्र आहेत.",
            "hi": "कुआं या बोरवेल वाले, डीजल पंप चलाने वाले या बिना बिजली कनेक्शन वाले किसान पात्र हैं।",
            "en": "Farmers with a well or borewell, especially those running diesel pumps or without a grid electricity connection.",
        },
        "apply": {
            "mr": "राज्याच्या अधिकृत ऊर्जा संस्थेच्या जसे महाऊर्जा पोर्टलवर अर्ज करा. बनावट वेबसाइटपासून सावध राहा.",
            "hi": "राज्य की आधिकारिक अक्षय ऊर्जा एजेंसी के सरकारी पोर्टल पर आवेदन करें। नकली वेबसाइटों से सावधान रहें।",
            "en": "Apply only through your state renewable energy nodal portal such as MEDA in Maharashtra and avoid unofficial websites.",
        },
        "documents": ["aadhaar", "bank", "land", "water", "photo"],
        "fields": ["name", "mobile", "aadhaar", "state", "district", "village", "survey", "land_acres", "irrigation_type", "bank"],
    },
    {
        "id": "kcc",
        "icon": "card",
        "url": "https://pmkisan.gov.in/",
        "name": {"mr": "किसान क्रेडिट कार्ड योजना", "hi": "किसान क्रेडिट कार्ड योजना", "en": "Kisan Credit Card (KCC)"},
        "benefit": {
            "mr": "पेरणी व शेती खर्चासाठी कमी व्याजाने पीक कर्ज मिळते; वेळेवर परतफेड केल्यास प्रभावी व्याजदर सुमारे 4 टक्के राहतो.",
            "hi": "बुवाई और खेती खर्च के लिए कम ब्याज पर फसल ऋण मिलता है; समय पर भुगतान करने पर ब्याज दर लगभग 4 प्रतिशत रहती है।",
            "en": "Low-interest short-term crop credit; with timely repayment, interest subvention brings the effective rate down to 4 percent.",
        },
        "eligibility": {
            "mr": "जमीन मालक, भाडेकरी शेतकरी, बटाईदार तसेच पशुपालक आणि मच्छीमार पात्र आहेत.",
            "hi": "जमीन मालिक, किरायेदार किसान, बटाईदार और पशुपालक व मछुआरे पात्र हैं।",
            "en": "Landowner, tenant and sharecropper farmers, as well as animal husbandry and fisheries farmers.",
        },
        "apply": {
            "mr": "आपल्या जवळच्या बँक शाखेत किंवा सीएससी केंद्रात किसान क्रेडिट कार्ड अर्ज सादर करा.",
            "hi": "अपनी नजदीकी बैंक शाखा या सीएससी केंद्र में किसान क्रेडिट कार्ड फॉर्म जमा करें।",
            "en": "Submit the KCC application form at your nearest bank branch or download it from the official PM-KISAN portal.",
        },
        "documents": ["aadhaar", "land", "photo", "bank"],
        "fields": ["name", "mobile", "aadhaar", "state", "district", "village", "survey", "land_acres", "crops", "bank"],
    },
    {
        "id": "soil_health",
        "icon": "flask",
        "url": "https://soilhealth.dac.gov.in/",
        "name": {"mr": "मृदा आरोग्य पत्रिका योजना", "hi": "मृदा स्वास्थ्य कार्ड योजना", "en": "Soil Health Card Scheme"},
        "benefit": {
            "mr": "मोफत माती परीक्षण करून जमिनीला नेमक्या कोणत्या खताची किती गरज आहे याची पत्रिका मिळते आणि खत खर्च वाचतो.",
            "hi": "मुफ्त मिट्टी जांच करके खेत के लिए सही खाद और पोषक तत्वों की सिफारिश मिलती है जिससे खाद का खर्च बचता है।",
            "en": "Free soil nutrient testing with crop-wise fertilizer recommendations so you avoid excess fertilizer cost.",
        },
        "eligibility": {"mr": "सर्व शेतकरी या योजनेसाठी पात्र आहेत.", "hi": "सभी किसान इस योजना के लिए पात्र हैं।", "en": "All farmers are eligible for this scheme."},
        "apply": {
            "mr": "तालुका कृषी अधिकारी कार्यालय, कृषी विज्ञान केंद्र किंवा जवळच्या माती परीक्षण प्रयोगशाळेत माती नमुना द्या.",
            "hi": "ब्लॉक कृषि अधिकारी कार्यालय, कृषि विज्ञान केंद्र या नजदीकी मिट्टी जांच प्रयोगशाला में मिट्टी का नमूना दें।",
            "en": "Submit a soil sample through your taluka agriculture officer, Krishi Vigyan Kendra or nearest soil testing laboratory.",
        },
        "documents": ["aadhaar", "land", "mobile"],
        "fields": ["name", "mobile", "state", "district", "village", "survey", "crops"],
    },
]

REASONS = {
    "all_landholders": {"mr": "जमीनधारक शेतकऱ्यांसाठी", "hi": "जमीन वाले किसानों के लिए", "en": "For landholding farmers"},
    "has_crops": {"mr": "तुमच्या पिकांसाठी उपयुक्त", "hi": "आपकी फसलों के लिए उपयोगी", "en": "Useful for your crops"},
    "no_drip": {"mr": "ठिबक नसलेल्या शेतासाठी पाणी बचत", "hi": "बिना ड्रिप खेत के लिए पानी बचत", "en": "You do not have drip yet"},
    "pump": {"mr": "विहीर व पावसाळी शेतीसाठी सौर पंप", "hi": "कुआं व वर्षा आधारित खेत के लिए सोलर पंप", "en": "Fits well or rainfed farms"},
    "credit": {"mr": "पेरणीसाठी 4 टक्के दराने कर्ज", "hi": "बुवाई के लिए 4 प्रतिशत दर पर ऋण", "en": "4 percent crop credit for sowing"},
    "all": {"mr": "सर्व शेतकऱ्यांसाठी", "hi": "सभी किसानों के लिए", "en": "For all farmers"},
}

SCHEME_ALIASES = {
    "pm_kisan": (
        "pm-kisan", "pm kisan", "pmkisan", "samman nidhi", "kisan samman", "6000",
        "पीएम किसान", "पीएम-किसान", "किसान सन्मान", "किसान सम्मान", "सन्मान निधी", "सम्मान निधि", "हप्ता", "किस्त",
    ),
    "pmfby": (
        "pmfby", "fasal bima", "crop insurance", "pik vima", "peek vima", "insurance",
        "पीक विमा", "पिक विमा", "फसल बीमा", "विमा योजना", "बीमा योजना",
    ),
    "pmksy_drip": (
        "pmksy", "drip", "sprinkler", "micro irrigation", "per drop", "mahadbt drip",
        "ठिबक", "तुषार", "ड्रिप", "स्प्रिंकलर", "सूक्ष्म सिंचन", "सिंचन अनुदान", "सिंचाई सब्सिडी",
    ),
    "pm_kusum": (
        "kusum", "pm-kusum", "pm kusum", "solar pump", "solar",
        "कुसुम", "पीएम कुसुम", "सौर पंप", "सोलर पंप", "सौर कृषी",
    ),
    "kcc": (
        "kcc", "kisan credit", "credit card", "crop loan",
        "किसान क्रेडिट", "क्रेडिट कार्ड", "केसीसी", "पीक कर्ज",
    ),
    "soil_health": (
        "soil health", "soil test", "soil card",
        "माती परीक्षण", "मृदा आरोग्य", "मृदा स्वास्थ्य", "मिट्टी जांच", "सॉइल हेल्थ",
    ),
}

GENERAL_SCHEME_WORDS = (
    "scheme", "schemes", "yojana", "subsidy", "subsidies", "anudan",
    "योजना", "अनुदान", "सब्सिडी", "सबसिडी", "शासकीय योजना", "सरकारी योजना",
)

OPEN_FORM_WORDS = (
    "open", "fill", "form", "apply", "registration", "register", "guide", "step by step",
    "उघडा", "उघड", "भरा", "भरायचा", "भरण्यासाठी", "फॉर्म", "अर्ज", "नोंदणी", "टप्प्याटप्प्याने",
    "खोलो", "खोलें", "खोलिए", "भरना", "भरने", "आवेदन", "कदम-दर-कदम",
)


def _loc(d: dict, lang: str) -> str:
    return d.get(lang) or d.get("en") or ""


def _score(scheme_id: str, profile: dict) -> tuple[int, str]:
    irrigation = (profile.get("irrigation_type") or "").lower()
    has_crops = bool((profile.get("crops") or "").strip())
    if scheme_id == "pm_kisan":
        return 90, "all_landholders"
    if scheme_id == "pmfby":
        return (85 if has_crops else 70), ("has_crops" if has_crops else "all_landholders")
    if scheme_id == "pmksy_drip":
        if "drip" in irrigation or "sprinkler" in irrigation:
            return 30, "all"
        return 80, "no_drip"
    if scheme_id == "pm_kusum":
        if any(k in irrigation for k in ("well", "bore", "rain")) or not irrigation:
            return 65, "pump"
        return 35, "all"
    if scheme_id == "kcc":
        return 60, "credit"
    return 40, "all"


def build_prefill(user, profile: dict) -> dict:
    user = dict(user) if user else {}
    is_guest = bool(user.get("is_guest"))
    mobile = str(user.get("mobile") or "")
    values = {
        "name": "" if is_guest else (user.get("name") or ""),
        "mobile": "" if (is_guest or mobile.startswith("guest-")) else mobile,
        **{k: profile.get(k) for k in ("state", "district", "taluka", "village", "crops", "irrigation_type")},
        "land_acres": profile.get("land_acres"),
    }
    return {k: ("" if v is None else str(v)) for k, v in values.items()}


def serialize_scheme(s: dict, lang: str, profile: dict, prefill: dict) -> dict:
    lg = lang if lang in ("mr", "hi", "en") else "en"
    score, reason = _score(s["id"], profile)
    fields = []
    for key in s["fields"]:
        f = FIELDS[key]
        fields.append({
            "key": key,
            "label": _loc(f["label"], lg),
            "help": _loc(f["help"], lg),
            "sensitive": bool(f.get("sensitive")),
            "value": prefill.get(f["prefill"], "") if f["prefill"] else "",
        })
    return {
        "id": s["id"],
        "icon": s["icon"],
        "url": s["url"],
        "name": _loc(s["name"], lg),
        "name_en": s["name"]["en"],
        "benefit": _loc(s["benefit"], lg),
        "eligibility": _loc(s["eligibility"], lg),
        "apply": _loc(s["apply"], lg),
        "documents": [_loc(DOCS[d], lg) for d in s["documents"]],
        "fields": fields,
        "score": score,
        "reason": _loc(REASONS[reason], lg),
        "verified_as_of": VERIFIED_AS_OF,
    }


def localized_schemes(lang: str, profile: dict, prefill: dict) -> list[dict]:
    out = [serialize_scheme(s, lang, profile, prefill) for s in SCHEMES]
    out.sort(key=lambda x: -x["score"])
    return out


def find_scheme(query: str) -> dict | None:
    q = (query or "").strip().lower()
    if not q:
        return None
    for s in SCHEMES:
        if q == s["id"]:
            return s
    for sid, words in SCHEME_ALIASES.items():
        if sid in q or any(w in q for w in words):
            return next(s for s in SCHEMES if s["id"] == sid)
    return None


def is_general_scheme_query(query: str) -> bool:
    q = (query or "").strip().lower()
    if not q:
        return False
    if q in {"all", "all_schemes", "government schemes", "schemes", "list"}:
        return True
    return any(w in q for w in GENERAL_SCHEME_WORDS)


def wants_open_form(query: str) -> bool:
    q = (query or "").strip().lower()
    return any(w in q for w in OPEN_FORM_WORDS)


def scheme_tool_payload(query: str, profile: dict | None = None) -> dict | None:
    """Exact verified facts for the advisor LLM so spoken answers never mismatch the UI card."""
    prof = profile or {}
    s = find_scheme(query)
    if s:
        return {
            "id": s["id"],
            "scheme": s["name"]["en"],
            "official_url": s["url"],
            "benefit": s["benefit"]["en"],
            "eligibility": s["eligibility"]["en"],
            "how_to_apply": s["apply"]["en"],
            "documents": [DOCS[d]["en"] for d in s["documents"]],
            "form_fields": [
                {"field": FIELDS[k]["label"]["en"], "how_to_fill": FIELDS[k]["help"]["en"]} for k in s["fields"]
            ],
            "safety_note": "Never share Aadhaar, bank details or OTP in chat; enter them only on the official portal.",
            "verified_as_of": VERIFIED_AS_OF,
        }
    if is_general_scheme_query(query):
        ranked = sorted(SCHEMES, key=lambda item: -_score(item["id"], prof)[0])
        return {
            "id": "all",
            "official_url": "https://www.myscheme.gov.in/",
            "schemes": [
                {
                    "id": item["id"],
                    "scheme": item["name"]["en"],
                    "benefit": item["benefit"]["en"],
                    "eligibility": item["eligibility"]["en"],
                    "official_url": item["url"],
                    "why_matched": REASONS[_score(item["id"], prof)[1]]["en"],
                }
                for item in ranked
            ],
            "verified_as_of": VERIFIED_AS_OF,
        }
    return None


def resolve_scheme_card(
    question: str,
    used_scheme_id: str | None,
    lang: str,
    user,
    profile: dict | None,
) -> dict | None:
    prof = profile or {}
    s = find_scheme(used_scheme_id or "") or find_scheme(question)
    if not s:
        return None
    card = serialize_scheme(s, lang, prof, build_prefill(user, prof))
    card["auto_open_form"] = wants_open_form(question)
    return card


def offline_scheme_summary(query: str, lang: str, profile: dict | None = None) -> dict | None:
    """Localized fallback structure when cloud LLMs are unavailable — matches UI card word-for-word."""
    lg = lang if lang in ("mr", "hi", "en") else "en"
    prof = profile or {}
    s = find_scheme(query)
    if not s:
        if not is_general_scheme_query(query):
            return None
        ranked = localized_schemes(lg, prof, {})[:4]
        steps = [f"{item['name']}: {item['benefit']}" for item in ranked]
        if lg == "mr":
            hl = "तुमच्या शेती प्रोफाइलनुसार प्रमुख सरकारी योजना"
            exp = "या केंद्र सरकारच्या अधिकृत योजना असून अधिक माहितीसाठी किंवा अर्ज मदतीसाठी कोणत्याही योजनेवर क्लिक करा."
            note = "आधार क्रमांक, बँक तपशील आणि ओटीपी फक्त अधिकृत सरकारी पोर्टलवरच भरा."
        elif lg == "hi":
            hl = "आपकी कृषि प्रोफाइल के अनुसार प्रमुख सरकारी योजनाएं"
            exp = "ये केंद्र सरकार की सत्यापित योजनाएं हैं। फॉर्म गाइड और दस्तावेज सूची के लिए किसी भी योजना पर क्लिक करें।"
            note = "आधार नंबर, बैंक विवरण और ओटीपी केवल आधिकारिक सरकारी पोर्टल पर ही भरें।"
        else:
            hl = "Top verified government schemes matched to your farm profile"
            exp = "These central schemes match your farm profile. Tap any scheme card to open the document checklist and pre-filled form guide."
            note = "Enter Aadhaar, bank details and OTP only on the official government portal."
        return {
            "headline": hl[:180],
            "explanation": exp[:460],
            "steps": [st[:195] for st in steps],
            "context_note": note[:155],
            "title": "MyScheme Official Government Portal",
            "url": "https://www.myscheme.gov.in/",
            "date": VERIFIED_AS_OF,
        }

    is_form = wants_open_form(query)
    name = _loc(s["name"], lg)
    benefit = _loc(s["benefit"], lg)
    elig = _loc(s["eligibility"], lg)
    apply_where = _loc(s["apply"], lg)
    docs_str = ", ".join(_loc(DOCS[d], lg) for d in s["documents"])

    if is_form:
        field_steps = [
            f"{_loc(FIELDS[k]['label'], lg)}: {_loc(FIELDS[k]['help'], lg)}"
            for k in s["fields"][:4]
        ]
        if lg == "mr":
            hl = f"{name}: अर्ज भरण्यासाठी महत्त्वाचे टप्पे"
            exp = f"कागदपत्रे तयार ठेवा: {docs_str}. {apply_where}"
            note = "आधार क्रमांक, बँक तपशील आणि ओटीपी फक्त अधिकृत सरकारी पोर्टलवरच भरा."
        elif lg == "hi":
            hl = f"{name}: फॉर्म भरने के मुख्य चरण"
            exp = f"ये दस्तावेज तैयार रखें: {docs_str}। {apply_where}"
            note = "आधार नंबर, बैंक विवरण और ओटीपी केवल आधिकारिक सरकारी पोर्टल पर ही भरें।"
        else:
            hl = f"{name}: Step-by-step form filling guide"
            exp = f"Keep these documents ready: {docs_str}. {apply_where}"
            note = "Enter Aadhaar, bank details and OTP only on the official government portal."
        steps = field_steps
    else:
        if lg == "mr":
            hl = f"{name}: {benefit}"[:180]
            exp = f"पात्रता: {elig}"
            steps = [
                f"लागणारी कागदपत्रे: {docs_str}.",
                f"अर्ज करण्याची पद्धत: {apply_where}",
                "आधार, बँक खाते आणि मोबाईल क्रमांक एकमेकांशी जोडलेले असल्याची खात्री करा.",
            ]
            note = "कोणालाही ओटीपी किंवा आधार क्रमांक चॅटमध्ये सांगू नका."
        elif lg == "hi":
            hl = f"{name}: {benefit}"[:180]
            exp = f"पात्रता: {elig}"
            steps = [
                f"जरूरी दस्तावेज: {docs_str}।",
                f"आवेदन प्रक्रिया: {apply_where}",
                "सुनिश्चित करें कि आपका आधार, बैंक खाता और मोबाइल नंबर आपस में लिंक हैं।",
            ]
            note = "चैट में या किसी अनजान व्यक्ति को ओटीपी और आधार नंबर न बताएं।"
        else:
            hl = f"{name}: {benefit}"[:180]
            exp = f"Eligibility: {elig}"
            steps = [
                f"Documents required: {docs_str}.",
                f"How to apply: {apply_where}",
                "Make sure your Aadhaar, bank account and mobile number are linked before applying.",
            ]
            note = "Never share your OTP or Aadhaar number in chat."

    return {
        "headline": hl[:180],
        "explanation": exp[:460],
        "steps": [st[:195] for st in steps[:4]],
        "context_note": note[:155],
        "title": f"{s['name']['en']} - Official Portal",
        "url": s["url"],
        "date": VERIFIED_AS_OF,
    }
