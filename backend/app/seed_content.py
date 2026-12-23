"""Starter health articles. Content follows the cited public-health sources, but every article
still needs sign-off by a real, qualified medical reviewer before any public launch."""

WHO = "World Health Organization"

ARTICLES: list[dict] = [
    {
        "slug": "type-2-diabetes", "language": "en", "category": "diabetes",
        "title": "Type 2 diabetes: symptoms, causes and prevention",
        "summary": "Type 2 diabetes happens when the body cannot use insulin properly, so blood sugar stays high. "
                   "It is common in India, often has no early symptoms, and can be prevented or delayed.",
        "content": {
            "symptoms": [
                "Feeling very thirsty and passing urine often, especially at night.",
                "Tiredness, blurred vision and unexplained weight loss.",
                "Cuts and wounds that heal slowly, and frequent skin, gum or urine infections.",
                "Many people have no symptoms for years, which is why screening matters.",
            ],
            "causes": [
                "The body's cells stop responding well to insulin (insulin resistance), and over time the pancreas "
                "cannot make enough insulin to keep blood sugar normal.",
            ],
            "risk_factors": [
                "Age over 30, and a parent or sibling with diabetes.",
                "Excess weight, especially around the waist, and low physical activity.",
                "Diabetes during a past pregnancy (gestational diabetes) or polycystic ovary syndrome (PCOS).",
                "High blood pressure or high cholesterol.",
            ],
            "diagnosis": [
                "Blood tests: fasting plasma glucose of 126 mg/dL or more, HbA1c of 6.5% or more, or a 2-hour "
                "glucose tolerance test of 200 mg/dL or more. A doctor usually confirms with a repeat test.",
                "Government health centres offer free screening for adults over 30 under the national NCD programme.",
            ],
            "treatment": [
                "Healthy eating, regular activity and weight loss form the base of treatment.",
                "Doctors often start with metformin and add other medicines or insulin if needed. "
                "Do not start, stop or change medicines without your doctor.",
                "Regular checks of HbA1c, blood pressure, cholesterol, kidneys, eyes and feet prevent complications.",
            ],
            "prevention": [
                "Aim for at least 150 minutes of moderate activity, such as brisk walking, every week.",
                "Choose whole grains, vegetables and pulses; limit sugary drinks, sweets and refined flour.",
                "Keep a healthy weight, avoid tobacco and get your blood sugar checked regularly if you are at risk.",
            ],
            "warning_signs": [
                "Get emergency care (call 112 or 108) for confusion, drowsiness, deep fast breathing, repeated "
                "vomiting or a fruity smell on the breath.",
                "Low sugar (sweating, shaking, confusion): take sugar or glucose at once, and seek help if it does "
                "not improve within 15 minutes.",
                "See a doctor quickly for a foot wound that is red, swollen or not healing.",
            ],
        },
        "sources": [
            {"title": "Diabetes fact sheet", "publisher": WHO,
             "url": "https://www.who.int/news-room/fact-sheets/detail/diabetes"},
        ],
    },
    {
        "slug": "type-2-diabetes", "language": "hi", "category": "diabetes",
        "title": "टाइप 2 मधुमेह: लक्षण, कारण और बचाव",
        "summary": "टाइप 2 मधुमेह में शरीर इंसुलिन का ठीक से उपयोग नहीं कर पाता, जिससे रक्त में शुगर बढ़ी रहती है। "
                   "भारत में यह आम है, शुरुआत में अक्सर कोई लक्षण नहीं होते, और इसे रोका या टाला जा सकता है।",
        "content": {
            "symptoms": [
                "बहुत प्यास लगना और बार-बार पेशाब आना, खासकर रात में।",
                "थकान, धुंधला दिखना और बिना कारण वज़न घटना।",
                "घाव का देर से भरना, और त्वचा, मसूड़ों या पेशाब में बार-बार संक्रमण।",
                "कई लोगों में वर्षों तक कोई लक्षण नहीं होते, इसलिए जाँच ज़रूरी है।",
            ],
            "causes": [
                "शरीर की कोशिकाएँ इंसुलिन पर ठीक से प्रतिक्रिया नहीं करतीं (इंसुलिन प्रतिरोध), और समय के साथ अग्न्याशय "
                "पर्याप्त इंसुलिन नहीं बना पाता।",
            ],
            "risk_factors": [
                "30 वर्ष से अधिक आयु, और माता-पिता या भाई-बहन को मधुमेह होना।",
                "अधिक वज़न, खासकर पेट के आसपास, और कम शारीरिक गतिविधि।",
                "पिछली गर्भावस्था में मधुमेह (जेस्टेशनल डायबिटीज़) या पीसीओएस।",
                "उच्च रक्तचाप या उच्च कोलेस्ट्रॉल।",
            ],
            "diagnosis": [
                "रक्त जाँच: खाली पेट ग्लूकोज़ 126 mg/dL या अधिक, HbA1c 6.5% या अधिक, या 2 घंटे का ग्लूकोज़ टॉलरेंस "
                "टेस्ट 200 mg/dL या अधिक। डॉक्टर आमतौर पर दोबारा जाँच से पुष्टि करते हैं।",
                "सरकारी स्वास्थ्य केंद्रों पर 30 वर्ष से अधिक आयु के वयस्कों की मुफ़्त जाँच होती है।",
            ],
            "treatment": [
                "संतुलित भोजन, नियमित व्यायाम और वज़न कम करना इलाज का आधार है।",
                "डॉक्टर अक्सर मेटफॉर्मिन से शुरू करते हैं और ज़रूरत पड़ने पर अन्य दवाएँ या इंसुलिन जोड़ते हैं। "
                "डॉक्टर से पूछे बिना दवा शुरू, बंद या बदलें नहीं।",
                "HbA1c, रक्तचाप, कोलेस्ट्रॉल, गुर्दे, आँखों और पैरों की नियमित जाँच से जटिलताएँ रोकी जा सकती हैं।",
            ],
            "prevention": [
                "हर सप्ताह कम से कम 150 मिनट मध्यम व्यायाम करें, जैसे तेज़ चलना।",
                "साबुत अनाज, सब्ज़ियाँ और दालें चुनें; मीठे पेय, मिठाई और मैदा कम करें।",
                "स्वस्थ वज़न रखें, तंबाकू से दूर रहें, और जोखिम हो तो नियमित रूप से शुगर की जाँच कराएँ।",
            ],
            "warning_signs": [
                "भ्रम, अत्यधिक नींद, गहरी और तेज़ साँस, बार-बार उल्टी या साँस में फल जैसी गंध हो तो तुरंत आपातकालीन "
                "सहायता लें (112 या 108 पर कॉल करें)।",
                "शुगर कम होने पर (पसीना, काँपना, भ्रम) तुरंत चीनी या ग्लूकोज़ लें, और 15 मिनट में सुधार न हो तो मदद लें।",
                "पैर का घाव लाल, सूजा हुआ हो या भर न रहा हो तो जल्दी डॉक्टर को दिखाएँ।",
            ],
        },
        "sources": [
            {"title": "Diabetes fact sheet", "publisher": WHO,
             "url": "https://www.who.int/news-room/fact-sheets/detail/diabetes"},
        ],
    },
    {
        "slug": "high-blood-pressure", "language": "en", "category": "hypertension",
        "title": "High blood pressure (hypertension)",
        "summary": "High blood pressure rarely causes symptoms but raises the risk of stroke, heart attack and "
                   "kidney disease. A simple check is the only way to know.",
        "content": {
            "symptoms": [
                "Usually none, which is why it is called a silent condition.",
                "Very high readings can cause severe headache, chest pain, breathlessness, nosebleeds or blurred vision.",
            ],
            "causes": [
                "Most adults have primary hypertension, which develops over years from a mix of genes, age and lifestyle.",
                "Some have secondary hypertension caused by kidney disease, hormone disorders or certain medicines.",
            ],
            "risk_factors": [
                "Eating too much salt, and low intake of fruit and vegetables.",
                "Excess weight, physical inactivity, alcohol and tobacco use.",
                "Older age, family history, diabetes and kidney disease.",
            ],
            "diagnosis": [
                "Blood pressure of 140/90 mmHg or higher, measured on two different days, is generally diagnosed as hypertension.",
                "Home or 24-hour readings can confirm the diagnosis and rule out 'white-coat' high readings at the clinic.",
            ],
            "treatment": [
                "Lifestyle changes help everyone: less salt, more activity, weight loss and less alcohol.",
                "Many people also need daily medicines. Take them even when you feel well, and do not stop them "
                "without talking to your doctor.",
            ],
            "prevention": [
                "Keep salt under 5 g a day (about one teaspoon), including salt in pickles, papad and packaged food.",
                "Be active most days, keep a healthy weight, and avoid tobacco.",
                "Adults over 30 should have their blood pressure checked at least once a year.",
            ],
            "warning_signs": [
                "Call 112 or 108 for sudden weakness or numbness on one side, drooping face, slurred speech, "
                "chest pain, severe breathlessness or confusion. These can be signs of stroke or heart attack.",
            ],
        },
        "sources": [
            {"title": "Hypertension fact sheet", "publisher": WHO,
             "url": "https://www.who.int/news-room/fact-sheets/detail/hypertension"},
        ],
    },
    {
        "slug": "dengue", "language": "en", "category": "infectious",
        "title": "Dengue fever: symptoms, warning signs and care",
        "summary": "Dengue is a viral infection spread by Aedes mosquitoes, which bite during the day. Most people "
                   "recover with rest and fluids, but some develop severe dengue, which needs hospital care.",
        "content": {
            "symptoms": [
                "Sudden high fever with severe headache and pain behind the eyes.",
                "Muscle and joint pain, nausea, vomiting and a skin rash.",
                "Symptoms usually start 4 to 10 days after the mosquito bite.",
            ],
            "causes": ["Dengue virus, passed on by the bite of an infected Aedes mosquito."],
            "risk_factors": [
                "Living in or visiting areas with stagnant water where Aedes mosquitoes breed, especially in and after the monsoon.",
                "A second dengue infection carries a higher risk of severe dengue.",
            ],
            "diagnosis": [
                "NS1 antigen test in the first days of fever; IgM antibody test after about five days.",
                "Doctors monitor platelet count and haematocrit to look for severe disease.",
            ],
            "treatment": [
                "There is no specific antiviral medicine. Rest and drink plenty of fluids such as water, ORS, "
                "coconut water and soups.",
                "Paracetamol can be used for fever and pain. Avoid aspirin, ibuprofen and other painkillers of this "
                "type (NSAIDs), as they raise the risk of bleeding.",
            ],
            "prevention": [
                "Empty, cover or clean anything that holds water (coolers, pots, tyres, flower vases) every week.",
                "Use mosquito nets, window screens and repellents, and wear full-sleeved clothes in the daytime.",
            ],
            "warning_signs": [
                "Go to hospital at once if you notice severe stomach pain, repeated vomiting, bleeding from the gums "
                "or nose, blood in vomit or stool, fast breathing, extreme tiredness or restlessness, or cold, clammy skin.",
                "These signs often appear around the time the fever comes down (day 3 to 7), so keep watching after the fever settles.",
            ],
        },
        "sources": [
            {"title": "Dengue and severe dengue fact sheet", "publisher": WHO,
             "url": "https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue"},
            {"title": "National Center for Vector Borne Diseases Control", "publisher": "Ministry of Health and Family Welfare, Government of India",
             "url": "https://ncvbdc.mohfw.gov.in/"},
        ],
    },
    {
        "slug": "dengue", "language": "hi", "category": "infectious",
        "title": "डेंगू बुखार: लक्षण, चेतावनी संकेत और देखभाल",
        "summary": "डेंगू एक वायरल संक्रमण है जो एडीज़ मच्छर के काटने से फैलता है; ये मच्छर दिन में काटते हैं। अधिकतर लोग "
                   "आराम और तरल पदार्थों से ठीक हो जाते हैं, लेकिन कुछ को गंभीर डेंगू होता है जिसमें अस्पताल में इलाज ज़रूरी है।",
        "content": {
            "symptoms": [
                "अचानक तेज़ बुखार, तेज़ सिरदर्द और आँखों के पीछे दर्द।",
                "मांसपेशियों और जोड़ों में दर्द, जी मिचलाना, उल्टी और त्वचा पर दाने।",
                "लक्षण आमतौर पर मच्छर काटने के 4 से 10 दिन बाद शुरू होते हैं।",
            ],
            "causes": ["डेंगू वायरस, जो संक्रमित एडीज़ मच्छर के काटने से फैलता है।"],
            "risk_factors": [
                "ऐसी जगह रहना या जाना जहाँ रुके हुए पानी में एडीज़ मच्छर पनपते हैं, खासकर मानसून के दौरान और बाद में।",
                "दूसरी बार डेंगू होने पर गंभीर डेंगू का खतरा अधिक होता है।",
            ],
            "diagnosis": [
                "बुखार के शुरुआती दिनों में NS1 एंटीजन जाँच; लगभग पाँच दिन बाद IgM एंटीबॉडी जाँच।",
                "गंभीर बीमारी पहचानने के लिए डॉक्टर प्लेटलेट काउंट और हीमैटोक्रिट की निगरानी करते हैं।",
            ],
            "treatment": [
                "इसकी कोई विशेष एंटीवायरल दवा नहीं है। आराम करें और भरपूर तरल लें, जैसे पानी, ओआरएस, नारियल पानी और सूप।",
                "बुखार और दर्द के लिए पैरासिटामोल ली जा सकती है। एस्पिरिन, आइबुप्रोफेन और इस तरह की अन्य दर्द निवारक "
                "दवाएँ (NSAIDs) न लें, क्योंकि इनसे रक्तस्राव का खतरा बढ़ता है।",
            ],
            "prevention": [
                "हर सप्ताह पानी जमा करने वाली चीज़ें (कूलर, बर्तन, टायर, गमले) खाली करें, ढकें या साफ़ करें।",
                "मच्छरदानी, जाली और मच्छर भगाने वाली क्रीम का उपयोग करें, और दिन में पूरी बाँह के कपड़े पहनें।",
            ],
            "warning_signs": [
                "पेट में तेज़ दर्द, बार-बार उल्टी, मसूड़ों या नाक से खून, उल्टी या मल में खून, तेज़ साँस, अत्यधिक थकान या "
                "बेचैनी, या ठंडी और चिपचिपी त्वचा हो तो तुरंत अस्पताल जाएँ।",
                "ये संकेत अक्सर बुखार उतरने के समय (तीसरे से सातवें दिन) दिखते हैं, इसलिए बुखार उतरने के बाद भी ध्यान रखें।",
            ],
        },
        "sources": [
            {"title": "Dengue and severe dengue fact sheet", "publisher": WHO,
             "url": "https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue"},
        ],
    },
    {
        "slug": "heart-attack-warning-signs", "language": "en", "category": "heart",
        "title": "Heart attack: know the warning signs",
        "summary": "A heart attack happens when blood flow to part of the heart is blocked. Fast treatment saves "
                   "heart muscle and lives, so knowing the signs matters.",
        "content": {
            "symptoms": [
                "Pain, pressure, heaviness or tightness in the centre of the chest lasting more than a few minutes, "
                "or that goes away and comes back.",
                "Pain spreading to one or both arms, the jaw, neck, back or upper stomach.",
                "Breathlessness, cold sweat, nausea or light-headedness.",
                "Women, older people and people with diabetes may have milder or unusual symptoms, such as only "
                "breathlessness, tiredness or discomfort in the upper stomach.",
            ],
            "causes": [
                "Most heart attacks happen when a fatty plaque inside a coronary artery breaks open and a blood clot "
                "blocks the artery.",
            ],
            "risk_factors": [
                "Smoking or chewing tobacco, diabetes, high blood pressure and high cholesterol.",
                "Excess weight, physical inactivity, an unhealthy diet and stress.",
                "A family history of early heart disease. South Asians tend to develop heart disease at a younger age.",
            ],
            "diagnosis": [
                "An ECG and a troponin blood test in the emergency department.",
                "Echocardiography and coronary angiography show the damage and the blocked artery.",
            ],
            "treatment": [
                "This is an emergency: call 112 or 108. Do not drive yourself to hospital.",
                "Hospitals open the blocked artery with angioplasty (a stent) or clot-dissolving medicine. "
                "The sooner this happens, the more heart muscle is saved.",
                "Emergency staff may advise chewing an aspirin if you are not allergic to it and have not been told to avoid it.",
            ],
            "prevention": [
                "Stop all tobacco use; ask about free quitline support (1800-112-356).",
                "Keep blood pressure, blood sugar and cholesterol under control, and take prescribed medicines regularly.",
                "Stay active, eat more vegetables, fruit and whole grains, and limit fried and salty food.",
            ],
            "warning_signs": [
                "Chest pain or pressure lasting more than five minutes, especially with sweating, breathlessness or "
                "nausea: call 112 or 108 immediately.",
                "Sudden collapse or fainting with chest discomfort.",
            ],
        },
        "sources": [
            {"title": "Cardiovascular diseases (CVDs) fact sheet", "publisher": WHO,
             "url": "https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases-(cvds)"},
        ],
    },
]

# Left in review on purpose, so the review queue in the admin portal has something in it.
DRAFT_ARTICLE = {
    "slug": "asthma-basics", "language": "en", "category": "respiratory",
    "title": "Asthma basics (draft)",
    "summary": "Asthma is a long-term condition that narrows the airways and causes wheezing and breathlessness.",
    "content": {
        "symptoms": ["Wheezing, cough (often at night), chest tightness and shortness of breath."],
        "causes": ["Inflamed, sensitive airways that react to triggers such as dust, smoke, pollen or cold air."],
        "treatment": ["Inhaled medicines prescribed by a doctor; reliever and preventer inhalers have different roles."],
    },
    "sources": [],
}
