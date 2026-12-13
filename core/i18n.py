"""Bilingual (en/hi) text used by deterministic parts of the pipeline."""
from __future__ import annotations

TYPE_LABEL = {
    "flood": {"en": "Flood", "hi": "बाढ़"},
    "fire": {"en": "Fire", "hi": "आग"},
    "accident": {"en": "Accident", "hi": "दुर्घटना"},
    "medical": {"en": "Medical emergency", "hi": "चिकित्सा आपातकाल"},
    "missing_person": {"en": "Missing person", "hi": "लापता व्यक्ति"},
    "food_shortage": {"en": "Food / water shortage", "hi": "खाने/पानी की कमी"},
    "earthquake": {"en": "Earthquake", "hi": "भूकंप"},
    "other": {"en": "Other emergency", "hi": "अन्य आपातकाल"},
    "unclear": {"en": "Unclear", "hi": "अस्पष्ट"},
}
HAZARD_LABEL = {
    "rising_water": {"en": "water rising", "hi": "पानी बढ़ रहा है"},
    "trapped": {"en": "people trapped", "hi": "लोग फंसे हैं"},
    "fire": {"en": "fire", "hi": "आग"},
    "bleeding": {"en": "bleeding", "hi": "खून बह रहा है"},
    "unconscious": {"en": "unconscious person", "hi": "बेहोश व्यक्ति"},
    "not_breathing": {"en": "person not breathing", "hi": "सांस नहीं ले रहे"},
    "collapse": {"en": "collapse or debris", "hi": "इमारत गिरी/मलबा"},
    "no_food_water": {"en": "no food or water", "hi": "खाना/पानी नहीं"},
    "missing_child": {"en": "child missing", "hi": "बच्चा लापता"},
    "medical_emergency": {"en": "serious medical symptoms", "hi": "गंभीर चिकित्सा लक्षण"},
}
VULN_LABEL = {
    "children": {"en": "children", "hi": "बच्चे"},
    "elderly": {"en": "elderly people", "hi": "बुज़ुर्ग"},
    "pregnant": {"en": "a pregnant person", "hi": "गर्भवती महिला"},
    "disabled": {"en": "people with disabilities", "hi": "दिव्यांग"},
    "injured": {"en": "injured people", "hi": "घायल लोग"},
}
URGENCY_LABEL = {
    "low": {"en": "Low", "hi": "कम"},
    "medium": {"en": "Medium", "hi": "मध्यम"},
    "high": {"en": "High", "hi": "उच्च"},
    "critical": {"en": "Critical", "hi": "अत्यंत गंभीर"},
}
SOURCE_LABEL = {
    "observed_in_image": {"en": "Observed in image", "hi": "तस्वीर में दिखा"},
    "stated_by_user": {"en": "Stated by user", "hi": "उपयोगकर्ता ने बताया"},
    "ai_inference": {"en": "AI inference", "hi": "AI का अनुमान"},
}

RULES = {
    "R1": {"en": "Vulnerable people (children, elderly, pregnant, disabled) plus an immediate physical hazard",
           "hi": "कमज़ोर लोग (बच्चे, बुज़ुर्ग, गर्भवती, दिव्यांग) और तुरंत शारीरिक खतरा"},
    "R2": {"en": "Person not breathing or unconscious", "hi": "व्यक्ति सांस नहीं ले रहा या बेहोश है"},
    "R3": {"en": "People are trapped", "hi": "लोग फंसे हैं"},
    "R4": {"en": "Water is rising", "hi": "पानी बढ़ रहा है"},
    "R5": {"en": "Fire reported", "hi": "आग की सूचना"},
    "R6": {"en": "Serious bleeding or medical symptoms", "hi": "गंभीर रक्तस्राव या चिकित्सा लक्षण"},
    "R7": {"en": "Building collapse or debris", "hi": "इमारत गिरने या मलबे की सूचना"},
    "R8": {"en": "Ten or more people affected", "hi": "दस या अधिक लोग प्रभावित"},
    "R9": {"en": "A child is missing", "hi": "बच्चा लापता है"},
    "R10": {"en": "No food or water for vulnerable people", "hi": "कमज़ोर लोगों के पास खाना/पानी नहीं"},
    "R11": {"en": "Fire or earthquake collapse with people trapped", "hi": "आग या भूकंप के साथ लोग फंसे हैं"},
    "R12": {"en": "Injured people reported", "hi": "घायल लोगों की सूचना"},
    "U1": {"en": "Low confidence or unclear report: do not rely on this triage", "hi": "कम भरोसा या अस्पष्ट रिपोर्ट: इस आकलन पर भरोसा न करें"},
}

BANNER = {"en": "Life-threatening? Call 112 now.", "hi": "जान का खतरा? अभी 112 पर कॉल करें।"}
UNCERTAIN = {"en": "Uncertain. Call 112.", "hi": "स्थिति अस्पष्ट है। 112 पर कॉल करें।"}

FOLLOW_UPS = {
    "location": {"en": "Where are you? Give the area, nearest landmark or road.",
                 "hi": "आप कहां हैं? इलाका, नज़दीकी लैंडमार्क या सड़क बताएं।"},
    "people": {"en": "How many people need help, and are any of them children, elderly or injured?",
               "hi": "कितने लोगों को मदद चाहिए, और क्या उनमें बच्चे, बुज़ुर्ग या घायल हैं?"},
}

# ---- Plan templates (used when Gemini is unavailable and as the safety baseline) ----
PLAN = {
    "flood": {
        "do_now": {"en": ["Move to the highest safe place (upper floor or roof) and stay there.",
                          "Switch off the electricity at the mains only if you can reach it safely and dry."],
                   "hi": ["सबसे ऊंची सुरक्षित जगह (ऊपरी मंज़िल या छत) पर जाएं और वहीं रहें।",
                          "बिजली का मेन स्विच तभी बंद करें जब वह सुरक्षित और सूखी जगह पर हो।"]},
        "dont_do": {"en": ["Do not walk, swim or drive through flood water."],
                    "hi": ["बाढ़ के पानी में पैदल, तैरकर या गाड़ी से न जाएं।"]},
    },
    "fire": {
        "do_now": {"en": ["Get everyone out and stay out. Stay low under smoke.",
                          "Close doors behind you to slow the fire."],
                   "hi": ["सभी को बाहर निकालें और बाहर ही रहें। धुएं में झुककर चलें।",
                          "आग धीमी करने के लिए पीछे के दरवाज़े बंद करते जाएं।"]},
        "dont_do": {"en": ["Do not use lifts.", "Do not go back inside for belongings."],
                    "hi": ["लिफ्ट का इस्तेमाल न करें।", "सामान के लिए वापस अंदर न जाएं।"]},
    },
    "accident": {
        "do_now": {"en": ["Move yourself away from traffic and switch on hazard lights.",
                          "If someone is bleeding, press firmly on the wound with a clean cloth."],
                   "hi": ["यातायात से दूर सुरक्षित जगह पर जाएं और हैज़र्ड लाइट चालू करें।",
                          "अगर खून बह रहा हो तो साफ कपड़े से घाव को मज़बूती से दबाएं।"]},
        "dont_do": {"en": ["Do not move an injured person unless there is immediate danger such as fire or traffic."],
                    "hi": ["घायल को तब तक न हिलाएं जब तक तुरंत खतरा (आग, ट्रैफिक) न हो।"]},
    },
    "medical": {
        "do_now": {"en": ["Keep the person still and comfortable and loosen tight clothing.",
                          "If they are not breathing, tell the 112 operator. They can guide you through CPR."],
                   "hi": ["व्यक्ति को स्थिर और आरामदायक रखें और तंग कपड़े ढीले करें।",
                          "अगर वे सांस नहीं ले रहे हों तो 112 के ऑपरेटर को बताएं। वे CPR में मार्गदर्शन कर सकते हैं।"]},
        "dont_do": {"en": ["Do not give food, drink or medicine to an unconscious person."],
                    "hi": ["बेहोश व्यक्ति को खाना, पानी या दवा न दें।"]},
    },
    "missing_person": {
        "do_now": {"en": ["Note where, when and in what clothes the person was last seen. Keep a recent photo ready.",
                          "Tell nearby security staff and call 112 immediately."],
                   "hi": ["आख़िरी बार कहां, कब और किन कपड़ों में देखा गया, यह नोट करें। हाल की फोटो तैयार रखें।",
                          "आसपास के सुरक्षा कर्मियों को बताएं और तुरंत 112 पर कॉल करें।"]},
        "dont_do": {"en": ["Do not wait before reporting a missing child."],
                    "hi": ["लापता बच्चे की रिपोर्ट करने के लिए इंतज़ार न करें।"]},
    },
    "food_shortage": {
        "do_now": {"en": ["Give safe drinking water and food to children, elderly and pregnant people first.",
                          "Contact the local administration, ward office or nearest relief camp for food packets."],
                   "hi": ["बच्चों, बुज़ुर्गों और गर्भवती महिलाओं को पहले सुरक्षित पीने का पानी और खाना दें।",
                          "खाने के पैकेट के लिए स्थानीय प्रशासन, वार्ड कार्यालय या नज़दीकी राहत शिविर से संपर्क करें।"]},
        "dont_do": {"en": ["Do not drink untreated flood or standing water."],
                    "hi": ["बाढ़ का या रुका हुआ बिना साफ किया पानी न पिएं।"]},
    },
    "earthquake": {
        "do_now": {"en": ["Drop, cover and hold on until the shaking stops.",
                          "After shaking stops, move to open ground away from damaged buildings."],
                   "hi": ["झटके रुकने तक झुकें, सिर ढकें और किसी मज़बूत चीज़ को पकड़े रहें।",
                          "झटके रुकने के बाद खुली जगह पर जाएं और क्षतिग्रस्त इमारतों से दूर रहें।"]},
        "dont_do": {"en": ["Do not use lifts or re-enter damaged buildings."],
                    "hi": ["लिफ्ट का इस्तेमाल न करें और क्षतिग्रस्त इमारत में वापस न जाएं।"]},
    },
    "other": {
        "do_now": {"en": ["Move to a safe place away from the hazard.", "Call 112 if anyone is in danger."],
                   "hi": ["खतरे से दूर सुरक्षित जगह पर जाएं।", "किसी की जान खतरे में हो तो 112 पर कॉल करें।"]},
        "dont_do": {"en": ["Do not put yourself at risk to help others. Wait for responders."],
                    "hi": ["खुद को खतरे में डालकर मदद न करें। बचाव दल का इंतज़ार करें।"]},
    },
}
PLAN["unclear"] = PLAN["other"]

DO_NEXT = {
    "en": ["Keep your phone charged and stay reachable.",
           "Share your live location with someone you trust.",
           "Follow official instructions from local authorities."],
    "hi": ["अपना फोन चार्ज रखें और संपर्क में रहें।",
           "अपनी लाइव लोकेशन किसी भरोसेमंद व्यक्ति के साथ साझा करें।",
           "स्थानीय अधिकारियों के आधिकारिक निर्देशों का पालन करें।"],
}

# ---- Dispatcher script ----
SCRIPT = {
    "en": {
        "loc": "I am at {loc}.",
        "loc_unknown": "I am not sure of my exact location, but I can describe what is around me.",
        "what": "Situation: {what}.",
        "who": "{n} in danger{extra}.",
        "who_unknown": "Some people are in danger{extra}.",
        "including": ", including {items}",
        "n_people": "{n} people are",
    },
    "hi": {
        "loc": "मैं {loc} में हूं।",
        "loc_unknown": "मुझे अपनी सही जगह नहीं पता, लेकिन मैं आसपास का हाल बता सकता/सकती हूं।",
        "what": "स्थिति: {what}।",
        "who": "{n} खतरे में हैं{extra}।",
        "who_unknown": "कुछ लोग खतरे में हैं{extra}।",
        "including": ", जिनमें {items} शामिल हैं",
        "n_people": "{n} लोग",
    },
}

SHARE = {
    "en": "EMERGENCY via RescueBridge AI: {type}, urgency {urgency}. Location: {loc}. {hazards}Please verify and call 112.",
    "hi": "आपातकाल (RescueBridge AI): {type}, गंभीरता {urgency}। स्थान: {loc}। {hazards}कृपया पुष्टि करें और 112 पर कॉल करें।",
}
UNKNOWN_LOC = {"en": "not provided", "hi": "नहीं दिया गया"}
