"""Seed realistic hackathon demo data, source register, and knowledge chunks."""

import json
from pathlib import Path
from sqlalchemy.orm import Session

from backend.app.models import (
    Institution,
    InstitutionProcedure,
    KnowledgeChunk,
    KnowledgeSource,
    User,
)
from backend.app.security import hash_password

VERIFIED_HOSPITALS_PATH = Path(__file__).resolve().parents[2] / "data" / "verified_official_hospitals.json"


def seed_database(db: Session) -> None:
    """Populate initial sources, knowledge passages, institutions, and demo accounts idempotently."""
    if db.query(KnowledgeSource).count() == 0:
        sources = [
            KnowledgeSource(
                title="National Organ & Tissue Transplant Organisation (NOTTO)",
                organisation="Ministry of Health & Family Welfare, Govt. of India",
                url="https://notto.mohfw.gov.in/",
                topic="Deceased & living organ/tissue donation framework, THOA 1994",
                published_or_updated_at="2025-01-01",
                checked_at="2026-12-03",
                verification_status="verified",
                notes="Primary official portal; 24x7 national helpline 1800-11-4770.",
            ),
            KnowledgeSource(
                title="NOTTO National Organ & Tissue Pledge Portal (Form 7 / ABHA)",
                organisation="NOTTO / Ayushman Bharat Digital Mission",
                url="https://notto.abdm.gov.in/",
                topic="Official deceased organ and tissue pledge registration",
                published_or_updated_at="2025-01-01",
                checked_at="2026-12-03",
                verification_status="verified",
                notes="External official pledge portal. Website links out only.",
            ),
            KnowledgeSource(
                title="NOTTO Approved Transplant Hospitals List",
                organisation="NOTTO, MoHFW",
                url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                topic="Procedure-specific hospital authorisation reference",
                published_or_updated_at="2025-01-01",
                checked_at="2026-12-03",
                verification_status="verified",
                notes="Official reference for verifying transplant hospitals.",
            ),
            KnowledgeSource(
                title="Karnataka Anatomy Act, 1957 (India Code)",
                organisation="Government of India / India Code",
                url="https://www.indiacode.nic.in/bitstream/123456789/7084/1/23_of_1957_%28e%29.pdf",
                topic="Statutory framework for whole-body donation in Karnataka",
                published_or_updated_at="1957-01-01",
                checked_at="2026-12-03",
                verification_status="verified",
                notes="Check current state amendments and institution forms before deployment.",
            ),
            KnowledgeSource(
                title="St. John's Medical College Voluntary Body Donation Programme",
                organisation="St. John's Medical College, Bengaluru",
                url="https://www.stjohns.in/medicalcollege/services/voluntary-body-donation-program",
                topic="Whole-body donation programme lead (Bengaluru)",
                published_or_updated_at=None,
                checked_at="2026-12-03",
                verification_status="needs_review",
                notes="Research lead from PRD; verify current acceptance rules directly with Anatomy Dept.",
            ),
            KnowledgeSource(
                title="KIMS Bengaluru Whole-Body Donation Information",
                organisation="Kempegowda Institute of Medical Sciences, Bengaluru",
                url="https://www.kimsbangalore.edu.in/specialservices4/",
                topic="Whole-body donation programme lead (Bengaluru)",
                published_or_updated_at=None,
                checked_at="2026-12-03",
                verification_status="needs_review",
                notes="Research lead from PRD; verify current documentation directly with institution.",
            ),
            KnowledgeSource(
                title="JSS Medical College Body Donation Form Lead",
                organisation="JSS Medical College, Mysuru",
                url="https://jssuni.edu.in/jssaher/medical-college/pdf/dept-anatomy-bodydonation-form-english.pdf",
                topic="Whole-body donation programme lead (Mysuru)",
                published_or_updated_at=None,
                checked_at="2026-12-03",
                verification_status="needs_review",
                notes="Research lead from PRD; verify current acceptance rules directly with Anatomy Dept.",
            ),
        ]
        db.add_all(sources)
        db.flush()

        s_notto, s_pledge, s_hospitals, s_anatomy, s_stjohns, _s_kims, _s_jss = sources

        chunks = [
            # Pathway distinctions (EN + localized)
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="pathway_difference",
                title="Organ/Tissue Donation vs Whole-Body Donation",
                language="en",
                chunk_text=(
                    "Deceased organ and tissue donation saves or improves lives through transplantation under THOA 1994 and is coordinated via NOTTO/SOTTO and authorised hospitals. "
                    "Living organ donation allows an adult to donate a kidney or part of a liver under strict medical evaluation and statutory approval. "
                    "Whole-body donation (Dehdaan) is completely separate: the entire body is donated to a Medical College Anatomy Department for medical education and permitted research, subject to Anatomy Act rules and institutional acceptance."
                ),
                keywords="difference organ tissue whole body dehdaan pathway compare living deceased",
            ),
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="pathway_difference",
                title="अंगदान और देहदान में अंतर",
                language="hi",
                chunk_text=(
                    "मरणोपरांत अंग एवं ऊतक दान (THOA 1994 व NOTTO के अंतर्गत) प्रत्यारोपण द्वारा मरीजों का जीवन बचाने के लिए होता है। "
                    "देहदान (Whole-body donation) एक अलग प्रक्रिया है, जिसमें पूरा शरीर चिकित्सा शिक्षा और अनुसंधान के लिए मेडिकल कॉलेज के एनाटॉमी विभाग को सौंपा जाता है।"
                ),
                keywords="अंतर अंगदान देहदान difference organ whole body",
            ),
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="pathway_difference",
                title="ಅಂಗದಾನ ಮತ್ತು ದೇಹದಾನದ ನಡುವಿನ ವ್ಯತ್ಯಾಸ",
                language="kn",
                chunk_text=(
                    "ಮರಣೋತ್ತರ ಅಂಗ ಮತ್ತು ಅಂಗಾಂಶ ದಾನವು THOA 1994 ಹಾಗೂ NOTTO/SOTTO ಅಡಿಯಲ್ಲಿ ಕಸಿ (transplant) ಚಿಕಿತ್ಸೆಗೆ ಬಳಕೆಯಾಗುತ್ತದೆ. "
                    "ಸಂಪೂರ್ಣ ದೇಹದಾನ (Whole-body donation) ಸಂಪೂರ್ಣವಾಗಿ ಭಿನ್ನವಾಗಿದ್ದು, ವೈದ್ಯಕೀಯ ಶಿಕ್ಷಣ ಮತ್ತು ಸಂಶೋಧನೆಗಾಗಿ ಮೆಡಿಕಲ್ ಕಾಲೇಜುಗಳ ಅನ್ಯಾಟಮಿ ವಿಭಾಗಕ್ಕೆ ನೀಡಲಾಗುತ್ತದೆ."
                ),
                keywords="ವ್ಯತ್ಯಾಸ ಅಂಗದಾನ ದೇಹದಾನ difference organ whole body",
            ),
            # Official Pledge
            KnowledgeChunk(
                source_id=s_pledge.id,
                topic="pledge",
                title="Official NOTTO Form 7 Pledge & Family Consent",
                language="en",
                chunk_text=(
                    "Indian citizens aged 18+ can record their deceased organ and tissue donation wishes online at the official NOTTO portal (https://notto.abdm.gov.in/) using Form 7. "
                    "Important: A pledge is an expression of intent, not a guarantee of donation. After death, prescribed family/next-of-kin consent, medical suitability assessment, and authorised hospital procedures still apply."
                ),
                keywords="pledge form 7 notto abha aadhaar register donor card family consent deceased",
            ),
            KnowledgeChunk(
                source_id=s_pledge.id,
                topic="pledge",
                title="आधिकारिक NOTTO फॉर्म 7 संकल्प",
                language="hi",
                chunk_text=(
                    "18 वर्ष से अधिक आयु के नागरिक आधिकारिक NOTTO पोर्टल (https://notto.abdm.gov.in/) पर फॉर्म 7 के माध्यम से अंगदान का संकल्प दर्ज कर सकते हैं। "
                    "यह संकल्प आपकी इच्छा दर्शाता है; मृत्यु के बाद परिवार की सहमति और चिकित्सीय प्रक्रिया अनिवार्य रहती है।"
                ),
                keywords="संकल्प फॉर्म 7 notto pledge",
            ),
            KnowledgeChunk(
                source_id=s_pledge.id,
                topic="pledge",
                title="ಅಧಿಕೃತ NOTTO ಫಾರ್ಮ್ 7 ಪ್ರತಿಜ್ಞೆ",
                language="kn",
                chunk_text=(
                    "18 ವರ್ಷ ಮೇಲ್ಪಟ್ಟ ಭಾರತೀಯ ನಾಗರಿಕರು ಅಧಿಕೃತ NOTTO ಪೋರ್ಟಲ್ (https://notto.abdm.gov.in/) ನಲ್ಲಿ ಫಾರ್ಮ್ 7 ಮೂಲಕ ಅಂಗದಾನ ಪ್ರತಿಜ್ಞೆ ದಾಖಲಿಸಬಹುದು. "
                    "ಪ್ರತಿಜ್ಞೆಯು ಇಚ್ಛೆಯ ಅಭಿವ್ಯಕ್ತಿಯಾಗಿದ್ದು, ಮರಣದ ನಂತರ ಕುಟುಂಬದ ಒಪ್ಪಿಗೆ ಮತ್ತು ವೈದ್ಯಕೀಯ ನಿಯಮಗಳು ಅನ್ವಯವಾಗುತ್ತವೆ."
                ),
                keywords="ಪ್ರತಿಜ್ಞೆ ಫಾರ್ಮ್ 7 notto pledge",
            ),
            # Living donation
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="living",
                title="Living Organ Donation Legal & Medical Safeguards",
                language="en",
                chunk_text=(
                    "Living organ donation in India is strictly regulated under THOA 1994. It requires independent medical evaluation, voluntary informed consent, and statutory approval. "
                    "Near-relative cases (parents, siblings, spouse, children, grandparents, grandchildren) follow hospital Competent Authority review, while non-near-relative cases require Authorization Committee approval. Commercial dealings in organs are strictly prohibited, and minors are not permitted as living donors."
                ),
                keywords="living kidney liver donor rules thoa near relative authorization committee legal",
            ),
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="living",
                title="जीवित अंगदान के नियम",
                language="hi",
                chunk_text=(
                    "भारत में जीवित अंगदान THOA 1994 के तहत विनियमित है। इसके लिए चिकित्सीय मूल्यांकन, स्वैच्छिक सहमति और सक्षम प्राधिकारी या ऑथराइजेशन कमेटी की कानूनी मंजूरी आवश्यक है। अंगों का व्यावसायिक लेन-देन दंडनीय अपराध है।"
                ),
                keywords="जीवित अंगदान नियम living donor",
            ),
            # Home-death guidance
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="home_death",
                title="Home Death Guidance: Emergency First & Tissue Windows",
                language="en",
                chunk_text=(
                    "If there is any uncertainty about whether a person is alive, call emergency medical services (112) immediately. ANGDAAN CONNECT cannot certify death or dispatch retrieval teams. "
                    "Solid organs generally require hospital ICU brain-stem death certification, so a home death does not automatically permit solid-organ donation. However, eye/cornea donation (typically within 6 hours) and skin or whole-body procedures may be discussed with a certifying physician (Form 4/4A) and an authorised Eye Bank (1919) or Anatomy Department."
                ),
                keywords="home death eye cornea window 6 hours skin 1919 112 emergency certificate",
            ),
            KnowledgeChunk(
                source_id=s_notto.id,
                topic="home_death",
                title="घर पर मृत्यु होने पर मार्गदर्शन",
                language="hi",
                chunk_text=(
                    "यदि व्यक्ति के जीवित होने पर कोई संदेह हो, तो तुरंत 112 आपातकालीन सेवा पर कॉल करें। यह वेबसाइट मृत्यु प्रमाणित नहीं करती। "
                    "घर पर मृत्यु के बाद नेत्र/कॉर्निया दान (लगभग 6 घंटे के भीतर) के लिए पंजीकृत डॉक्टर से मृत्यु प्रमाणपत्र और नेत्र बैंक (1919) से संपर्क करें।"
                ),
                keywords="मृत्यु घर नेत्र दान 1919 home death eye",
            ),
            # Whole-body donation
            KnowledgeChunk(
                source_id=s_anatomy.id,
                topic="whole_body",
                title="Whole-Body Donation & Institutional Acceptance",
                language="en",
                chunk_text=(
                    "Whole-body donation supports anatomy teaching and permitted medical research under state Anatomy Acts (such as the Karnataka Anatomy Act, 1957) and institutional policies. "
                    "Submitting an enquiry on ANGDAAN CONNECT is non-binding and is NOT a legal declaration. Each medical college issues its own declaration/will form and cannot guarantee acceptance—for instance in medico-legal/post-mortem cases, active infectious conditions, or capacity constraints."
                ),
                keywords="whole body medical college noc anatomy act dehdaan acceptance non-binding enquiry",
            ),
            KnowledgeChunk(
                source_id=s_stjohns.id,
                topic="whole_body",
                title="Medical College Anatomy Department Procedure Lead",
                language="en",
                chunk_text=(
                    "Medical college programmes (such as St. John's Medical College Bengaluru, KIMS Bengaluru, or JSS Medical College Mysuru) publish their own Anatomy Department forms and family handover instructions. Always verify current acceptance criteria directly with the institution's Anatomy Department."
                ),
                keywords="st johns kims jss bengaluru mysuru anatomy department form",
            ),
            # Find Care
            KnowledgeChunk(
                source_id=s_hospitals.id,
                topic="find_care",
                title="Finding Procedure-Specific Authorised Transplant Hospitals",
                language="en",
                chunk_text=(
                    "A general hospital registration does not authorise every transplant procedure. Under THOA 1994, hospitals are authorised per specific organ/tissue (kidney, liver, heart, lung, cornea) by NOTTO or the State Organ and Tissue Transplant Organisation (SOTTO). Use Find Care or NOTTO's approved hospitals list to check procedure-specific authorisation."
                ),
                keywords="hospital find care authorised kidney liver heart lung transplant notto sotto",
            ),
        ]
        db.add_all(chunks)

    # Ensure all 6 languages have localized chunks for every core topic (idempotent upgrade)
    s_notto = db.query(KnowledgeSource).filter(KnowledgeSource.url == "https://notto.mohfw.gov.in/").first()
    s_pledge = db.query(KnowledgeSource).filter(KnowledgeSource.url == "https://notto.abdm.gov.in/").first()
    s_hospitals = db.query(KnowledgeSource).filter(KnowledgeSource.url == "https://notto.mohfw.gov.in/approvedhospitalslist.htm").first()
    s_anatomy = db.query(KnowledgeSource).filter(KnowledgeSource.url.contains("indiacode.nic.in")).first()
    if s_notto and s_pledge and s_hospitals and s_anatomy:
        localized_pack = [
            ("pathway_difference", s_notto.id, "ta", "உறுப்பு தானம் vs முழு உடல் தானம்",
             "மரணத்திற்குப் பின் உறுப்பு மற்றும் திசு தானம் THOA 1994 மற்றும் NOTTO/SOTTO மூலம் உயிர்காக்கும் மாற்று அறுவை சிகிச்சைக்கு உதவுகிறது. முழு உடல் தானம் மருத்துவக் கல்லூரி உடற்கூறியல் துறைகளில் மருத்துவக் கல்வி மற்றும் ஆராய்ச்சிக்காக வழங்கப்படுகிறது.",
             "வேறுபாடு உறுப்பு முழு உடல் தானம் difference organ whole body"),
            ("pathway_difference", s_notto.id, "mr", "अवयवदान आणि देहदान यातील फरक",
             "मरणोत्तर अवयव आणि ऊती दान हे THOA 1994 व NOTTO/SOTTO अंतर्गत रुग्णांवर प्रत्यारोपणासाठी केले जाते. संपूर्ण देहदान ही स्वतंत्र प्रक्रिया असून वैद्यकीय शिक्षण आणि संशोधनासाठी मेडिकल कॉलेजच्या शरीरशास्त्र विभागाकडे केले जाते.",
             "फरक अवयवदान देहदान difference organ whole body"),
            ("pathway_difference", s_notto.id, "bn", "অঙ্গদান ও দেহদানের মধ্যে পার্থক্য",
             "মরণোত্তর অঙ্গ ও টিস্যু দান THOA 1994 এবং NOTTO/SOTTO-এর মাধ্যমে জীবনরক্ষাকারী প্রতিস্থাপনের জন্য হয়। সম্পূর্ণ দেহদান আলাদা প্রক্রিয়া, যা চিকিৎসা শিক্ষা ও গবেষণার জন্য মেডিকেল কলেজের অ্যানাটমি বিভাগে করা হয়।",
             "পার্থক্য অঙ্গদান দেহদান difference organ whole body"),
            ("pledge", s_pledge.id, "ta", "அதிகாரப்பூர்வ NOTTO படிவம் 7 உறுதிமொழி",
             "18 வயதுக்கு மேற்பட்ட இந்திய குடிமக்கள் https://notto.abdm.gov.in/ இணையதளத்தில் படிவம் 7 மூலம் உறுப்பு தான உறுதிமொழி பதிவு செய்யலாம். உறுதிமொழி உங்கள் விருப்பத்தைத் தெரிவிக்கிறது; மரணத்திற்குப் பிறகு குடும்ப ஒப்புதலும் மருத்துவ மதிப்பீடும் அவசியம்.",
             "உறுதிமொழி படிவம் 7 notto pledge"),
            ("pledge", s_pledge.id, "mr", "अधिकृत NOTTO फॉर्म 7 प्रतिज्ञा",
             "18 वर्षांवरील भारतीय नागरिक https://notto.abdm.gov.in/ पोर्टलवर फॉर्म 7 द्वारे अवयवदानाची इच्छा नोंदवू शकतात. ही प्रतिज्ञा केवळ इच्छेची नोंद आहे; मृत्यूनंतर कुटुंबाची संमती व वैद्यकीय तपासणी आवश्यक असते.",
             "प्रतिज्ञा फॉर्म 7 notto pledge"),
            ("pledge", s_pledge.id, "bn", "সরকারি NOTTO ফর্ম ৭ অঙ্গীকার",
             "১৮ বছর বা তার বেশি বয়সী ভারতীয় নাগরিকরা https://notto.abdm.gov.in/ পোর্টালে ফর্ম ৭-এর মাধ্যমে অঙ্গদানের অঙ্গীকার করতে পারেন। এটি ইচ্ছার প্রকাশ; মৃত্যুর পর পরিবারের সম্মতি ও চিকিৎসकीय মূল্যায়ন প্রযোজ্য।",
             "অঙ্গীকার ফর্ম ৭ notto pledge"),
            ("living", s_notto.id, "ta", "உயிர் வாழும் நபர் உறுப்பு தான விதிகள்",
             "இந்தியாவில் உயிர் வாழும் நபர் உறுப்பு தானம் THOA 1994 சட்டத்தின் கீழ் ஒழுங்குபடுத்தப்படுகிறது. இதற்கு மருத்துவ பரிசோதனை, தன்னார்வ ஒப்புதல் மற்றும் மருத்துவமனை/அங்கீகாரக் குழு அனுமதி கட்டாயம். வணிக ரீதியான உறுப்பு விற்பனை தடை செய்யப்பட்டுள்ளது.",
             "உயிர் உறுப்பு தான விதி living kidney donor"),
            ("living", s_notto.id, "mr", "जिवंत अवयवदानाचे कायदेशीर नियम",
             "भारतात जिवंत अवयवदान THOA 1994 अंतर्गत नियंत्रित केले जाते. यासाठी वैद्यकीय तपासणी, स्वेच्छेने संमती आणि रुग्णालय/ऑथरायझेशन कमिटीची मंजुरी आवश्यक असते. अवयवांचा आर्थिक व्यवहार बेकायदेशीर आहे.",
             "जिवंत अवयवदान नियम living kidney donor"),
            ("living", s_notto.id, "bn", "জীবিত অঙ্গদানের আইনি নিয়ম",
             "ভারতে জীবিত অবস্থায় অঙ্গদান THOA 1994 দ্বারা নিয়ন্ত্রিত। এর জন্য পূর্ণ চিকিৎসা মূল্যায়ন, স্বেচ্ছা সম্মতি এবং হাসপাতাল/অথরাইজেশন কমিটির অনুমোদন প্রয়োজন। অঙ্গের বাণিজ্যিক লেনদেন সম্পূর্ণ নিষিদ্ধ।",
             "জীবিত অঙ্গদান নিয়ম living kidney donor"),
            ("living", s_notto.id, "kn", "ಜೀವಂತ ಅಂಗದಾನದ ಕಾನೂನು ನಿಯಮಗಳು",
             "ಭಾರತದಲ್ಲಿ ಜೀವಂತ ಅಂಗದಾನವು THOA 1994 ಅಡಿಯಲ್ಲಿ ನಿಯಂತ್ರಿಸಲ್ಪಡುತ್ತದೆ. ಇದಕ್ಕೆ ವೈದ್ಯಕೀಯ ಪರೀಕ್ಷೆ, ಸ್ವಯಂಪ್ರೇರಿತ ಒಪ್ಪಿಗೆ ಮತ್ತು ಆಸ್ಪತ್ರೆ/ಅಧಿಕೃತ ಸಮಿತಿಯ ಅನುಮತಿ ಕಡ್ಡಾಯ. ಅಂಗಗಳ ವಾಣಿಜ್ಯ ವಹಿವಾಟು ಕಾನೂನುಬಾಹಿರವಾಗಿದೆ.",
             "ಜೀವಂತ ಅಂಗದಾನ ನಿಯಮ living kidney donor"),
            ("home_death", s_notto.id, "ta", "வீட்டில் மரணம் ஏற்பட்டால் வழிகாட்டுதல்",
             "நபர் உயிருடன் உள்ளாரா என்பதில் சந்தேகம் இருந்தால் உடனடியாக 112 ஐ அழைக்கவும். இந்த தளம் மரணத்தை சான்றளிக்காது. 6 மணி நேரத்திற்குள் கண்/திசு தானம் செய்ய மருத்துவரின் மரணச் சான்றிதழ் (Form 4/4A) மற்றும் கண் வங்கி 1919 ஐத் தொடர்பு கொள்ளவும்.",
             "வீடு மரணம் கண் தானம் 1919 112 home death eye"),
            ("home_death", s_notto.id, "mr", "घरी मृत्यू झाल्यास मार्गदर्शन",
             "व्यक्ती जिवंत आहे की नाही याबाबत शंका असल्यास ताबडतोब 112 वर कॉल करा. ही वेबसाइट मृत्यू प्रमाणित करत नाही. ६ तासांच्या आत नेत्र/ऊती दानासाठी डॉक्टरांचे मृत्यू प्रमाणपत्र (Form 4/4A) आणि नेत्रपेढी 1919 शी संपर्क साधा.",
             "घर मृत्यू नेत्रदान 1919 112 home death eye"),
            ("home_death", s_notto.id, "bn", "বাড়িতে মৃত্যু হলে নির্দেশিকা",
             "ব্যক্তি জীবিত আছেন কিনা তা নিয়ে সন্দেহ থাকলে অবিলম্বে 112-এ কল করুন। এই ওয়েবসাইট মৃত্যু সনদ দেয় না। ৬ ঘণ্টার মধ্যে চক্ষু/টিস্যু দানের জন্য নিবন্ধিত চিকিৎসকের সনদ (Form 4/4A) ও চক্ষু ব্যাংক 1919-এ যোগাযোগ করুন।",
             "বাড়ি মৃত্যু চক্ষুদান 1919 112 home death eye"),
            ("home_death", s_notto.id, "kn", "ಮನೆಯಲ್ಲಿ ಮರಣ ಸಂಭವಿಸಿದಾಗ ಮಾರ್ಗದರ್ಶನ",
             "ವ್ಯಕ್ತಿ ಜೀವಂತವಾಗಿದ್ದಾರೆಯೇ ಎಂಬ ಅನುಮಾನವಿದ್ದರೆ ತಕ್ಷಣ 112 ಗೆ ಕರೆ ಮಾಡಿ. ಈ ವೆಬ್‌ಸೈಟ್ ಮರಣವನ್ನು ದೃಢೀಕರಿಸುವುದಿಲ್ಲ. 6 ಗಂಟೆಯೊಳಗೆ ಕಣ್ಣು/ಅಂಗಾಂಶ ದಾನಕ್ಕಾಗಿ ವೈದ್ಯರ ಮರಣ ಪ್ರಮಾಣಪತ್ರ (Form 4/4A) ಪಡೆದು ನೇತ್ರ ಬ್ಯಾಂಕ್ 1919 ಅನ್ನು ಸಂಪರ್ಕಿಸಿ.",
             "ಮನೆ ಮರಣ ಕಣ್ಣು ದಾನ 1919 112 home death eye"),
            ("whole_body", s_anatomy.id, "hi", "संपूर्ण देहदान और मेडिकल कॉलेज प्रक्रिया",
             "देहदान चिकित्सा शिक्षा और अनुसंधान के लिए मेडिकल कॉलेज के एनाटॉमी विभाग में किया जाता है। इस वेबसाइट पर भेजी गई पूछताछ कानूनी संकल्प नहीं है; प्रत्येक कॉलेज अपने नियमों और परिस्थितियों के अनुसार ही देह स्वीकार करता है।",
             "देहदान मेडिकल कॉलेज एनाटॉमी whole body"),
            ("whole_body", s_anatomy.id, "ta", "முழு உடல் தானம் மற்றும் மருத்துவக் கல்லூரி விதிகள்",
             "முழு உடல் தானம் மருத்துவக் கல்விக்காக மருத்துவக் கல்லூரி உடற்கூறியல் துறையால் கையாளப்படுகிறது. இங்கு அனுப்பப்படும் விசாரணை சட்டப்பூர்வ உறுதிமொழி அல்ல; கல்லூரியின் விதிகளின்படியே ஏற்பு அமையும்.",
             "முழு உடல் தானம் மருத்துவக் கல்லூரி whole body"),
            ("whole_body", s_anatomy.id, "mr", "संपूर्ण देहदान आणि मेडिकल कॉलेज प्रक्रिया",
             "संपूर्ण देहदान वैद्यकीय शिक्षणासाठी मेडिकल कॉलेजच्या शरीरशास्त्र विभागाकडे केले जाते. या पोर्टलवरील चौकशी कायदेशीर नोंदणी नाही; देह स्वीकृती संबंधित संस्थेच्या नियमांवर अवलंबून असते.",
             "संपूर्ण देहदान मेडिकल कॉलेज whole body"),
            ("whole_body", s_anatomy.id, "bn", "সম্পূর্ণ দেহদান ও মেডিকেল কলেজ প্রক্রিয়া",
             "সম্পূর্ণ দেহদান চিকিৎসা শিক্ষার জন্য মেডিকেল কলেজের অ্যানাটমি বিভাগে করা হয়। এখানে পাঠানো অনুসন্ধান কোনো আইনি অঙ্গীকার নয়; গ্রহণযোগ্যতা প্রতিষ্ঠানের নিয়মের ওপর নির্ভর করে।",
             "সম্পূর্ণ দেহদান মেডিকেল কলেজ whole body"),
            ("whole_body", s_anatomy.id, "kn", "ಸಂಪೂರ್ಣ ದೇಹದಾನ ಮತ್ತು ಮೆಡಿಕಲ್ ಕಾಲೇಜು ಪ್ರಕ್ರಿಯೆ",
             "ಸಂಪೂರ್ಣ ದೇಹದಾನವು ವೈದ್ಯಕೀಯ ಶಿಕ್ಷಣಕ್ಕಾಗಿ ಮೆಡಿಕಲ್ ಕಾಲೇಜಿನ ಅನ್ಯಾಟಮಿ ವಿಭಾಗದ ಮೂಲಕ ನಡೆಯುತ್ತದೆ. ಈ ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿನ ವಿಚಾರಣೆ ಕಾನೂನುಬದ್ಧ ನೋಂದಣಿಯಲ್ಲ; ಸ್ವೀಕಾರವು ಸಂಸ್ಥೆಯ ನಿಯಮಗಳಿಗೆ ಒಳಪಟ್ಟಿರುತ್ತದೆ.",
             "ಸಂಪೂರ್ಣ ದೇಹದಾನ ಮೆಡಿಕಲ್ ಕಾಲೇಜು whole body"),
        ]
        existing_pairs = {(c.topic, c.language) for c in db.query(KnowledgeChunk).all()}
        for topic, sid, lang, title, text, kw in localized_pack:
            if (topic, lang) not in existing_pairs:
                db.add(
                    KnowledgeChunk(
                        source_id=sid,
                        topic=topic,
                        title=title,
                        language=lang,
                        chunk_text=text,
                        keywords=kw,
                    )
                )

    if db.query(Institution).count() == 0:
        inst_aiims = Institution(
            slug="aiims-orbo-new-delhi",
            name="AIIMS — ORBO Centre",
            institution_type="transplant",
            authority_badge="NOTTO / ORBO",
            address="Ansari Nagar East, New Delhi",
            city="New Delhi",
            district="New Delhi",
            state="Delhi",
            pin_code="110029",
            official_phone="011-2659-3444",
            official_website="https://www.aiims.edu/",
            programme_or_procedure_details="Multi-organ transplant coordination, National Eye Bank, and 24/7 retrieval & whole-body anatomy desk (Prototype Reference Entry).",
            verification_source_title="NOTTO Approved Hospitals List (Reference)",
            verification_source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
            verification_status="demo",
            last_verified_at="2026-12-03",
        )
        inst_victoria = Institution(
            slug="victoria-bmcri-bengaluru",
            name="Victoria Hospital & BMCRI",
            institution_type="transplant",
            authority_badge="JEEVASARTHAKATHE",
            address="Fort, K.R. Market Road, Bengaluru",
            city="Bengaluru",
            district="Bengaluru Urban",
            state="Karnataka",
            pin_code="560002",
            official_phone="080-2670-1150",
            official_website="https://bmcri.karnataka.gov.in/",
            programme_or_procedure_details="State-authorised kidney & liver transplant unit, Victoria Skin Bank, and BMCRI Anatomy Dept. for Dehdaan (Prototype Reference Entry).",
            verification_source_title="NOTTO / SOTTO Karnataka Reference",
            verification_source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
            verification_status="demo",
            last_verified_at="2026-12-03",
        )
        inst_kem = Institution(
            slug="kem-seth-gsmc-mumbai",
            name="KEM & Seth GSMC",
            institution_type="college",
            authority_badge="ZTCC MUMBAI",
            address="Acharya Donde Marg, Parel, Mumbai",
            city="Mumbai",
            district="Mumbai City",
            state="Maharashtra",
            pin_code="400012",
            official_phone="022-2410-7000",
            official_website="https://www.kem.edu/",
            programme_or_procedure_details="Authorised public transplant hospital and Anatomy Department accepting registered whole-body donation enquiries (Prototype Reference Entry).",
            verification_source_title="NOTTO / ZTCC Reference",
            verification_source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
            verification_status="demo",
            last_verified_at="2026-12-03",
        )
        inst_sankara = Institution(
            slug="sankara-eye-bank-chennai",
            name="Sankara Eye Bank",
            institution_type="eye",
            authority_badge="TRANSTAN",
            address="41 College Road, Nungambakkam, Chennai",
            city="Chennai",
            district="Chennai",
            state="Tamil Nadu",
            pin_code="600006",
            official_phone="044-2827-1616",
            official_website="https://www.sankaranethralaya.org/",
            programme_or_procedure_details="24/7 home-visit corneal retrieval team serving Chennai and surrounding districts within the 6-hour window (Prototype Reference Entry).",
            verification_source_title="NOTTO / TRANSTAN Reference",
            verification_source_url="https://notto.mohfw.gov.in/",
            verification_status="demo",
            last_verified_at="2026-12-03",
        )
        inst_narayana = Institution(
            slug="narayana-eye-bank-bengaluru",
            name="Narayana Eye Bank",
            institution_type="eye",
            authority_badge="EBAI ACCREDITED",
            address="121/C Chord Road, Rajajinagar, Bengaluru",
            city="Bengaluru",
            district="Bengaluru Urban",
            state="Karnataka",
            pin_code="560010",
            official_phone="080-6612-1300",
            official_website="https://www.narayananethralaya.org/",
            programme_or_procedure_details="Dr. Rajkumar Eye Bank with 24/7 mobile corneal collection and grief-support counsellors for families (Prototype Reference Entry).",
            verification_source_title="NOTTO / EBAI Reference",
            verification_source_url="https://notto.mohfw.gov.in/",
            verification_status="demo",
            last_verified_at="2026-12-03",
        )
        inst_mamc = Institution(
            slug="mamc-anatomy-cell-delhi",
            name="MAMC Anatomy Cell",
            institution_type="college",
            authority_badge="ANATOMY ACT",
            address="Bahadur Shah Zafar Marg, New Delhi",
            city="New Delhi",
            district="Central Delhi",
            state="Delhi",
            pin_code="110002",
            official_phone="011-2323-9271",
            official_website="https://www.mamc.ac.in/",
            programme_or_procedure_details="Dedicated Body Donation Cell (Dehdaan) providing advance will information and dignified institutional handover guidance (Prototype Reference Entry).",
            verification_source_title="Delhi Anatomy Act / MAMC Reference",
            verification_source_url="https://notto.mohfw.gov.in/",
            verification_status="demo",
            last_verified_at="2026-12-03",
        )
        inst_stjohns = Institution(
            slug="st-johns-medical-college-bengaluru",
            name="St. John's Medical College (Anatomy Dept.)",
            institution_type="college",
            authority_badge="KARNATAKA ANATOMY ACT",
            address="Sarjapur Road, Koramangala, Bengaluru",
            city="Bengaluru",
            district="Bengaluru Urban",
            state="Karnataka",
            pin_code="560034",
            official_phone="080-4946-6000",
            official_website="https://www.stjohns.in/medicalcollege/services/voluntary-body-donation-program",
            programme_or_procedure_details="Voluntary body donation programme page listed in PRD research leads. Verify current acceptance criteria directly with the Anatomy Department.",
            verification_source_title="St. John's Voluntary Body Donation Page",
            verification_source_url="https://www.stjohns.in/medicalcollege/services/voluntary-body-donation-program",
            verification_status="needs_review",
            last_verified_at="2026-12-03",
        )
        inst_kims = Institution(
            slug="kims-bengaluru-anatomy",
            name="KIMS Bengaluru (Anatomy Dept.)",
            institution_type="college",
            authority_badge="KARNATAKA ANATOMY ACT",
            address="Banashankari 2nd Stage, Bengaluru",
            city="Bengaluru",
            district="Bengaluru Urban",
            state="Karnataka",
            pin_code="560070",
            official_phone="080-2671-5790",
            official_website="https://www.kimsbangalore.edu.in/specialservices4/",
            programme_or_procedure_details="Whole-body donation information lead from PRD. Acceptance is subject to institutional rules and statutory documentation.",
            verification_source_title="KIMS Special Services Page",
            verification_source_url="https://www.kimsbangalore.edu.in/specialservices4/",
            verification_status="needs_review",
            last_verified_at="2026-12-03",
        )

        institutions = [
            inst_aiims,
            inst_victoria,
            inst_kem,
            inst_sankara,
            inst_narayana,
            inst_mamc,
            inst_stjohns,
            inst_kims,
        ]
        db.add_all(institutions)
        db.flush()

        procedures = [
            InstitutionProcedure(
                institution_id=inst_aiims.id,
                procedure_code="kidney",
                procedure_name="Kidney Transplant",
                authorisation_reference="DEMO-REF-ORBO-KIDNEY",
                source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_aiims.id,
                procedure_code="liver",
                procedure_name="Liver Transplant",
                authorisation_reference="DEMO-REF-ORBO-LIVER",
                source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_aiims.id,
                procedure_code="heart",
                procedure_name="Heart Transplant",
                authorisation_reference="DEMO-REF-ORBO-HEART",
                source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_victoria.id,
                procedure_code="kidney",
                procedure_name="Kidney Transplant",
                authorisation_reference="DEMO-REF-KA-KIDNEY",
                source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_victoria.id,
                procedure_code="liver",
                procedure_name="Liver Transplant",
                authorisation_reference="DEMO-REF-KA-LIVER",
                source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_victoria.id,
                procedure_code="whole_body",
                procedure_name="Whole-Body Anatomy Programme",
                authorisation_reference="DEMO-REF-BMCRI-ANAT",
                source_url="https://www.indiacode.nic.in/bitstream/123456789/7084/1/23_of_1957_%28e%29.pdf",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_kem.id,
                procedure_code="kidney",
                procedure_name="Kidney Transplant",
                authorisation_reference="DEMO-REF-ZTCC-KIDNEY",
                source_url="https://notto.mohfw.gov.in/approvedhospitalslist.htm",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_kem.id,
                procedure_code="whole_body",
                procedure_name="Whole-Body Anatomy Programme",
                authorisation_reference="DEMO-REF-GSMC-ANAT",
                source_url="https://notto.mohfw.gov.in/",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_sankara.id,
                procedure_code="cornea",
                procedure_name="Corneal / Eye Bank Retrieval",
                authorisation_reference="DEMO-REF-TRANSTAN-EYE",
                source_url="https://notto.mohfw.gov.in/",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_narayana.id,
                procedure_code="cornea",
                procedure_name="Corneal / Eye Bank Retrieval",
                authorisation_reference="DEMO-REF-EBAI-EYE",
                source_url="https://notto.mohfw.gov.in/",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_mamc.id,
                procedure_code="whole_body",
                procedure_name="Whole-Body Anatomy Programme",
                authorisation_reference="DEMO-REF-MAMC-ANAT",
                source_url="https://notto.mohfw.gov.in/",
                verification_status="demo",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_stjohns.id,
                procedure_code="whole_body",
                procedure_name="Whole-Body Anatomy Programme",
                authorisation_reference="LEAD-STJOHNS-ANAT",
                source_url="https://www.stjohns.in/medicalcollege/services/voluntary-body-donation-program",
                verification_status="needs_review",
                last_verified_at="2026-12-03",
            ),
            InstitutionProcedure(
                institution_id=inst_kims.id,
                procedure_code="whole_body",
                procedure_name="Whole-Body Anatomy Programme",
                authorisation_reference="LEAD-KIMS-ANAT",
                source_url="https://www.kimsbangalore.edu.in/specialservices4/",
                verification_status="needs_review",
                last_verified_at="2026-12-03",
            ),
        ]
        db.add_all(procedures)

    if db.query(User).count() == 0:
        victoria = db.query(Institution).filter_by(slug="victoria-bmcri-bengaluru").first()
        mamc = db.query(Institution).filter_by(slug="mamc-anatomy-cell-delhi").first()
        kem = db.query(Institution).filter_by(slug="kem-seth-gsmc-mumbai").first()
        stjohns = db.query(Institution).filter_by(slug="st-johns-medical-college-bengaluru").first()

        demo_users = [
            User(
                username="staff_bmcri",
                display_name="BMCRI Anatomy Desk (Demo)",
                email="bmcri-demo@example.invalid",
                password_hash=hash_password("DemoStaff!2026"),
                role="institution_staff",
                institution_id=victoria.id if victoria else None,
            ),
            User(
                username="staff_mamc",
                display_name="MAMC Dehdaan Cell (Demo)",
                email="mamc-demo@example.invalid",
                password_hash=hash_password("DemoStaff!2026"),
                role="institution_staff",
                institution_id=mamc.id if mamc else None,
            ),
            User(
                username="staff_kem",
                display_name="KEM & Seth GSMC Desk (Demo)",
                email="kem-demo@example.invalid",
                password_hash=hash_password("DemoStaff!2026"),
                role="institution_staff",
                institution_id=kem.id if kem else None,
            ),
            User(
                username="staff_stjohns",
                display_name="St. John's Anatomy Desk (Demo)",
                email="stjohns-demo@example.invalid",
                password_hash=hash_password("DemoStaff!2026"),
                role="institution_staff",
                institution_id=stjohns.id if stjohns else None,
            ),
            User(
                username="admin_demo",
                display_name="Platform Governance Admin (Demo)",
                email="admin-demo@example.invalid",
                password_hash=hash_password("DemoAdmin!2026"),
                role="admin",
                institution_id=None,
            ),
        ]
        db.add_all(demo_users)

    # Idempotently load verified official hospitals from official State SOTTO / ZTCC portals
    if VERIFIED_HOSPITALS_PATH.exists():
        verified_items = json.loads(VERIFIED_HOSPITALS_PATH.read_text(encoding="utf-8"))
        existing_slugs = {row[0] for row in db.query(Institution.slug).all()}
        for item in verified_items:
            if item["slug"] in existing_slugs:
                continue
            inst = Institution(
                slug=item["slug"],
                name=item["name"],
                institution_type=item["institution_type"],
                authority_badge=item["authority_badge"],
                address=item["address"],
                city=item["city"],
                district=item["district"],
                state=item["state"],
                pin_code=item["pin_code"],
                official_phone=item["official_phone"],
                official_website=item["official_website"],
                programme_or_procedure_details=item["programme_or_procedure_details"],
                verification_source_title=item["verification_source_title"],
                verification_source_url=item["verification_source_url"],
                verification_status="verified",
                last_verified_at=item["last_verified_at"],
            )
            db.add(inst)
            db.flush()
            for proc in item.get("procedures", []):
                db.add(
                    InstitutionProcedure(
                        institution_id=inst.id,
                        procedure_code=proc["procedure_code"],
                        procedure_name=proc["procedure_name"],
                        authorisation_reference=proc["authorisation_reference"],
                        source_url=proc["source_url"],
                        verification_status="verified",
                        last_verified_at=proc["last_verified_at"],
                    )
                )

        # Ensure official SOTTO/ZTCC registry URLs exist in KnowledgeSource
        existing_urls = {row[0] for row in db.query(KnowledgeSource.url).all()}
        sotto_sources = [
            ("ZTCC Mumbai Official Member Hospitals", "Zonal Transplant Co-ordination Centre, Mumbai", "https://ztccmumbai.org/member_hospitals.php", "Authorised transplant hospitals in Mumbai, Navi Mumbai & Thane"),
            ("ZTCC Pune Official Transplant Centers", "Zonal Transplant Co-ordination Centre, Pune", "https://ztccpune.org/transplant-centers/", "Authorised transplant hospitals across Pune, Kolhapur, Nashik, Solapur & Western Maharashtra"),
            ("Jeevandan Telangana Registered Hospitals", "Jeevandan (SOTTO Telangana)", "https://jeevandan.gov.in/hospitals.aspx", "Registered organ transplant hospitals in Telangana"),
            ("KNOS Kerala Approved Transplant Hospitals", "Kerala State Organ and Tissue Transplant Organisation (K-SOTTO / KNOS)", "https://www.knos.org.in/KnosStaticPages/approved-hospitalsfortransplant.aspx", "Approved organ and cornea transplant hospitals across Kerala"),
            ("SOTTO Rajasthan Approved Hospitals", "SOTTO Rajasthan", "https://sotto.rajasthan.gov.in/Home/approvedHospital", "Approved transplant and retrieval centres across Rajasthan"),
        ]
        for title, org, url, topic in sotto_sources:
            if url not in existing_urls:
                db.add(
                    KnowledgeSource(
                        title=title,
                        organisation=org,
                        url=url,
                        topic=topic,
                        published_or_updated_at=None,
                        checked_at="2026-12-03",
                        verification_status="verified",
                        notes="Publicly ingested into Find Care verified hospital directory.",
                    )
                )

    db.commit()
