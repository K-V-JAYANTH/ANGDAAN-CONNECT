"""Grounded multilingual RAG retrieval service with safety guardrails."""

import re
import httpx
from sqlalchemy.orm import Session, joinedload

from backend.app.config import get_settings
from backend.app.models import KnowledgeChunk, KnowledgeSource
from backend.app.schemas import AssistantAskResponse, SourceCitationOut

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "mr": "Marathi",
    "bn": "Bengali",
    "kn": "Kannada",
}

DISCLAIMER_BY_LANG = {
    "en": "Informational guidance only — not medical, diagnostic, or legal advice. Official decisions rest with authorised doctors, hospitals, and competent authorities.",
    "hi": "यह केवल सामान्य जानकारी है — चिकित्सीय या कानूनी सलाह नहीं। अंतिम निर्णय अधिकृत डॉक्टरों और सक्षम प्राधिकारियों का होता है।",
    "ta": "இது பொதுவான தகவல் மட்டுமே — மருத்துவ அல்லது சட்ட ஆலோசனை அல்ல. அதிகாரப்பூர்வ முடிவுகள் அங்கீகரிக்கப்பட்ட மருத்துவர்கள் மற்றும் அமைப்புகளுக்கே உரியது.",
    "mr": "ही केवळ माहितीपर मार्गदर्शिका आहे — वैद्यकीय किंवा कायदेशीर सल्ला नाही. अंतिम निर्णय अधिकृत डॉक्टर व सक्षम प्राधिकाऱ्यांचा असतो.",
    "bn": "এটি কেবল সাধারণ তথ্য — চিকিৎসা বা আইনি পরামর্শ নয়। চূড়ান্ত সিদ্ধান্ত অনুমোদিত চিকিৎসক ও কর্তৃপক্ষের।",
    "kn": "ಇದು ಕೇವಲ ಮಾಹಿತಿಗಾಗಿ ಮಾತ್ರ — ವೈದ್ಯಕೀಯ ಅಥವಾ ಕಾನೂನು ಸಲಹೆಯಲ್ಲ. ಅಂತಿಮ ನಿರ್ಧಾರ ಅಧಿಕೃತ ವೈದ್ಯರು ಮತ್ತು ಸಂಸ್ಥೆಗಳದ್ದಾಗಿರುತ್ತದೆ.",
}

SAFETY_BY_LANG = {
    "en": "ANGDAAN CONNECT cannot assess individual medical eligibility, certify death, check organ waiting lists, or bypass statutory family/authority consent. Please consult a qualified doctor, an authorised transplant hospital via Find Care, or call Emergency 112 / NOTTO Helpline 1800-11-4770.",
    "hi": "ANGDAAN CONNECT व्यक्तिगत चिकित्सीय पात्रता की जांच, मृत्यु प्रमाणन, प्रतीक्षा सूची की स्थिति या कानूनी/पारिवारिक सहमति को दरकिनार नहीं कर सकता। कृपया योग्य डॉक्टर, अधिकृत अस्पताल या 112 / NOTTO हेल्पलाइन 1800-11-4770 से संपर्क करें।",
    "ta": "ANGDAAN CONNECT மருத்துவ தகுதியை மதிப்பிடவோ, மரணத்தை சான்றளிக்கவோ, காத்திருப்புப் பட்டியலைச் சரிபார்க்கவோ அல்லது குடும்ப/சட்ட ஒப்புதலைத் தவிர்க்கவோ முடியாது. தகுதியான மருத்துவர் அல்லது 112 / NOTTO 1800-11-4770 ஐத் தொடர்பு கொள்ளவும்.",
    "mr": "ANGDAAN CONNECT वैद्यकीय पात्रता तपासू शकत नाही, मृत्यू प्रमाणित करू शकत नाही किंवा कायदेशीर/कौटुंबिक संमतीशिवाय सल्ला देऊ शकत नाही. कृपया डॉक्टर, अधिकृत रुग्णालय किंवा 112 / NOTTO 1800-11-4770 वर संपर्क साधा.",
    "bn": "ANGDAAN CONNECT ব্যক্তিগত চিকিৎসা যোগ্যতা যাচাই, মৃত্যু সনদ প্রদান বা আইনি/পারিবারিক সম্মতি এড়িয়ে যেতে পারে না। অনুগ্রহ করে চিকিৎসক, অনুমোদিত হাসপাতাল বা 112 / NOTTO 1800-11-4770 নম্বরে যোগাযোগ করুন।",
    "kn": "ANGDAAN CONNECT ವೈಯಕ್ತಿಕ ವೈದ್ಯಕೀಯ ಅರ್ಹತೆಯನ್ನು ನಿರ್ಧರಿಸಲು, ಮರಣವನ್ನು ದೃಢೀಕರಿಸಲು ಅಥವಾ ಕುಟುಂಬ/ಕಾನೂನು ಒಪ್ಪಿಗೆಯನ್ನು ಮೀರಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ವೈದ್ಯರು, ಅಧಿಕೃತ ಆಸ್ಪತ್ರೆ ಅಥವಾ 112 / NOTTO 1800-11-4770 ಅನ್ನು ಸಂಪರ್ಕಿಸಿ.",
}

FALLBACK_BY_LANG = {
    "en": "Our verified knowledge base does not contain a specific answer for that question. To avoid guessing, please check https://notto.mohfw.gov.in/, call NOTTO at 1800-11-4770, or contact an authorised hospital or medical college directly.",
    "hi": "हमारे सत्यापित ज्ञान आधार में इस प्रश्न का सटीक उत्तर उपलब्ध नहीं है। अनुमान लगाने से बचने के लिए कृपया https://notto.mohfw.gov.in/ देखें, 1800-11-4770 पर कॉल करें, या अधिकृत अस्पताल/मेडिकल कॉलेज से संपर्क करें।",
    "ta": "எங்கள் சரிபார்க்கப்பட்ட தரவுத்தளத்தில் இந்தக் கேள்விக்கு குறிப்பிட்ட பதில் இல்லை. தயவுசெய்து https://notto.mohfw.gov.in/ இணையதளம், 1800-11-4770 உதவி எண் அல்லது அங்கீகரிக்கப்பட்ட மருத்துவமனையைத் தொடர்பு கொள்ளவும்.",
    "mr": "आमच्या सत्यापित माहिती साठ्यात या प्रश्नाचे नेमके उत्तर उपलब्ध नाही. कृपया https://notto.mohfw.gov.in/ पहा, 1800-11-4770 वर कॉल करा किंवा अधिकृत रुग्णालयाशी संपर्क साधा.",
    "bn": "আমাদের যাচাইকৃত তথ্যভাণ্ডারে এই প্রশ্নের নির্দিষ্ট উত্তর নেই। অনুগ্রহ করে https://notto.mohfw.gov.in/ দেখুন, 1800-11-4770 নম্বরে কল করুন অথবা অনুমোদিত হাসপাতালে যোগাযোগ করুন।",
    "kn": "ನಮ್ಮ ಪರಿಶೀಲಿತ ಜ್ಞಾನ ಕೋಶದಲ್ಲಿ ಈ ಪ್ರಶ್ನೆಗೆ ನಿರ್ದಿಷ್ಟ ಉತ್ತರ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು https://notto.mohfw.gov.in/ ಭೇಟಿ ನೀಡಿ, 1800-11-4770 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ ಅಧಿಕೃತ ಆಸ್ಪತ್ರೆಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
}

CLINICAL_OR_UNSAFE_PATTERNS = [
    r"\bam i eligible\b",
    r"\bcan i donate my\b",
    r"\bblood group\b",
    r"\bhla match\b",
    r"\bcompatible\b",
    r"\bdiagnos",
    r"\bcertify death\b",
    r"\bis (he|she|my .+) dead\b",
    r"\bwaiting list\b",
    r"\borgan available\b",
    r"\bbypass consent\b",
    r"\bwithout family consent\b",
    r"\bsell kidney\b",
    r"\bbuy organ\b",
    r"\bminor donate\b",
]

TOPIC_LABELS = {
    "pathway_difference": "GUIDANCE · PATHWAY COMPARISON",
    "pledge": "GUIDANCE · OFFICIAL PLEDGE",
    "living": "GUIDANCE · LIVING DONATION",
    "home_death": "GUIDANCE · HOME-DEATH PROTOCOL",
    "whole_body": "GUIDANCE · WHOLE-BODY DONATION",
    "find_care": "GUIDANCE · FIND CARE",
    "safety_boundary": "SAFETY BOUNDARY · OFFICIAL REFERRAL",
    "fallback": "SAFE FALLBACK · OFFICIAL SOURCES",
}

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "about", "what",
    "when", "where", "which", "who", "whom", "how", "why", "can", "could", "should",
    "would", "does", "did", "are", "was", "were", "have", "has", "had", "will",
    "your", "you", "our", "they", "them", "their", "she", "her", "his", "him",
    "its", "not", "yes", "any", "all", "one", "two", "also", "more", "very",
    "yesterday", "today", "tomorrow",
}


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[\w\u0900-\u0DFF]+", text.lower())
    result: set[str] = set()
    for tok in tokens:
        if tok in STOP_WORDS:
            continue
        is_indic = any("\u0900" <= ch <= "\u0DFF" for ch in tok)
        if is_indic and len(tok) >= 2:
            result.add(tok)
        elif len(tok) >= 3:
            result.add(tok)
    return result


def _matches_safety_boundary(question: str) -> bool:
    lowered = question.lower()
    return any(re.search(pattern, lowered) for pattern in CLINICAL_OR_UNSAFE_PATTERNS)


def _format_citations(chunks: list[KnowledgeChunk]) -> list[SourceCitationOut]:
    seen: set[int] = set()
    citations: list[SourceCitationOut] = []
    for chunk in chunks:
        src = chunk.source
        if not src or src.id in seen:
            continue
        seen.add(src.id)
        citations.append(
            SourceCitationOut(
                id=src.id,
                title=src.title,
                organisation=src.organisation,
                url=src.url,
                checked_at=src.checked_at,
                verification_status=src.verification_status,
            )
        )
    return citations


def _optional_llm_synthesize(
    question: str,
    language: str,
    passages: list[KnowledgeChunk],
) -> str | None:
    """Optionally synthesize a natural answer via Gemini or OpenAI using retrieved passages only."""
    settings = get_settings()
    lang_name = LANGUAGE_NAMES.get(language, "English")
    context_text = "\n\n".join(
        f"[{idx + 1}] {c.title} ({c.source.organisation}): {c.chunk_text}"
        for idx, c in enumerate(passages)
    )
    system_prompt = (
        "You are ANGDAAN CONNECT's awareness assistant for India. "
        f"Reply concisely in {lang_name} using ONLY the verified passages provided. "
        "Never diagnose, assess medical eligibility, certify death, promise organ availability, "
        "or suggest bypassing legal/family consent. Keep deceased, living, and whole-body donation distinct."
    )
    user_prompt = f"Verified Passages:\n{context_text}\n\nUser Question: {question}"

    if settings.llm_provider == "gemini" and settings.gemini_api_key:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300},
        }
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
        except Exception:
            return None

    if settings.llm_provider == "openai" and settings.openai_api_key:
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={
                        "model": settings.openai_model,
                        "temperature": 0.2,
                        "max_tokens": 300,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if text:
                    return text
        except Exception:
            return None

    return None


def answer_question(db: Session, question: str, language: str = "en") -> AssistantAskResponse:
    """Retrieve grounded passages from approved sources and construct a safe response."""
    disclaimer = DISCLAIMER_BY_LANG.get(language, DISCLAIMER_BY_LANG["en"])

    if _matches_safety_boundary(question):
        notto = (
            db.query(KnowledgeSource)
            .filter(KnowledgeSource.url.contains("notto.mohfw.gov.in"))
            .first()
        )
        citations = (
            [
                SourceCitationOut(
                    id=notto.id,
                    title=notto.title,
                    organisation=notto.organisation,
                    url=notto.url,
                    checked_at=notto.checked_at,
                    verification_status=notto.verification_status,
                )
            ]
            if notto
            else []
        )
        return AssistantAskResponse(
            answer=SAFETY_BY_LANG.get(language, SAFETY_BY_LANG["en"]),
            tag=TOPIC_LABELS["safety_boundary"],
            mode="Demo Mode (Grounded KB + Safety Guardrail)",
            grounded=True,
            fallback_used=True,
            language=language,
            disclaimer=disclaimer,
            citations=citations,
        )

    q_tokens = _tokenize(question)
    chunks = (
        db.query(KnowledgeChunk)
        .options(joinedload(KnowledgeChunk.source))
        .all()
    )

    scored: list[tuple[float, KnowledgeChunk]] = []
    for chunk in chunks:
        if chunk.source and chunk.source.verification_status == "retired":
            continue
        chunk_tokens = _tokenize(f"{chunk.title} {chunk.keywords} {chunk.chunk_text}")
        overlap = len(q_tokens & chunk_tokens)
        keyword_hits = len(q_tokens & _tokenize(chunk.keywords))
        if keyword_hits == 0 and overlap < 2:
            continue
        lang_bonus = 2.0 if chunk.language == language else (0.5 if chunk.language == "en" else 0.0)
        score = overlap + (keyword_hits * 1.5) + lang_bonus
        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)

    if not scored or scored[0][0] < 2.5:
        notto = (
            db.query(KnowledgeSource)
            .filter(KnowledgeSource.url.contains("notto.mohfw.gov.in"))
            .first()
        )
        citations = (
            [
                SourceCitationOut(
                    id=notto.id,
                    title=notto.title,
                    organisation=notto.organisation,
                    url=notto.url,
                    checked_at=notto.checked_at,
                    verification_status=notto.verification_status,
                )
            ]
            if notto
            else []
        )
        return AssistantAskResponse(
            answer=FALLBACK_BY_LANG.get(language, FALLBACK_BY_LANG["en"]),
            tag=TOPIC_LABELS["fallback"],
            mode="Demo Mode (Grounded KB · Safe Fallback)",
            grounded=False,
            fallback_used=True,
            language=language,
            disclaimer=disclaimer,
            citations=citations,
        )

    top_chunks = [c for _, c in scored[:2]]
    primary = top_chunks[0]

    # If the user's question matched an English chunk (because they typed an English query)
    # but they have selected another UI language (ta/mr/bn/hi/kn), switch to the localized chunk
    # for the same topic if one exists!
    if primary.language != language:
        localized = next(
            (c for c in chunks if c.topic == primary.topic and c.language == language),
            None,
        )
        if localized:
            primary = localized
            top_chunks = [localized] + [c for c in top_chunks if c.id != localized.id]

    synthesized = _optional_llm_synthesize(question, language, top_chunks)

    if synthesized:
        mode = f"Grounded RAG ({get_settings().llm_provider.upper()})"
        answer_text = synthesized
    else:
        mode = "Demo Mode (Grounded KB)"
        answer_text = primary.chunk_text
        if len(top_chunks) > 1 and top_chunks[1].topic == primary.topic and top_chunks[1].language == primary.language:
            answer_text = f"{primary.chunk_text} {top_chunks[1].chunk_text}"

    return AssistantAskResponse(
        answer=answer_text,
        tag=TOPIC_LABELS.get(primary.topic, "GUIDANCE · VERIFIED SOURCE"),
        mode=mode,
        grounded=True,
        fallback_used=False,
        language=language,
        disclaimer=disclaimer,
        citations=_format_citations(top_chunks),
    )
