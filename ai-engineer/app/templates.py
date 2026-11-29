from __future__ import annotations

OFF_TOPIC_FIRST = {
    "en": "I can only help with perfumes and fragrances. Tell me what scent you like, the occasion or your budget and I'll find something for you.",
    "ar": "أستطيع مساعدتك في العطور فقط. أخبرني عن الرائحة التي تفضلها أو المناسبة أو ميزانيتك وسأقترح عليك ما يناسبك.",
}
OFF_TOPIC_REPEAT = {
    "en": "I can only assist with perfumes. What kind of fragrance are you looking for?",
    "ar": "أستطيع المساعدة في العطور فقط. ما نوع العطر الذي تبحث عنه؟",
}
COOLDOWN = {
    "en": "I can only help with perfume questions. Please come back in a few minutes.",
    "ar": "أستطيع المساعدة في أسئلة العطور فقط. يرجى المحاولة بعد بضع دقائق.",
}
ERROR = {
    "en": "Sorry, something went wrong on our side. Please try again in a moment.",
    "ar": "عذراً، حدث خطأ من جانبنا. يرجى المحاولة مرة أخرى بعد قليل.",
}
EMPTY = {
    "en": "Please type your message and I'll help you find a perfume.",
    "ar": "يرجى كتابة رسالتك وسأساعدك في إيجاد العطر المناسب.",
}
NO_RESULTS = {
    "en": "I couldn't find an available perfume that matches all of that. Try a higher budget or a different fragrance family and I'll search again.",
    "ar": "لم أجد عطراً متوفراً يطابق كل ما ذكرت. جرّب ميزانية أعلى أو عائلة عطرية مختلفة وسأبحث من جديد.",
}
INTRO = {
    "en": "Here are my top picks for you:",
    "ar": "هذه أفضل اقتراحاتي لك:",
}
CLARIFY_INTRO = {
    "en": "Happy to help! A couple of quick questions so I can pick well:",
    "ar": "يسعدني مساعدتك! بضعة أسئلة سريعة لاختيار الأنسب:",
}

# priority order = order in which we ask. (question, quick replies)
CLARIFY = {
    "occasions": {
        "en": ("When will you wear it?", ["Daily", "Work", "Evening", "Wedding / events"]),
        "ar": ("متى ستستخدمه؟", ["يومي", "العمل", "المساء", "الأعراس والمناسبات"]),
    },
    "families": {
        "en": ("What kind of scent do you like?", ["Woody", "Floral", "Oriental / oud", "Fresh / citrus"]),
        "ar": ("ما نوع الرائحة التي تفضلها؟", ["خشبي", "زهري", "شرقي / عود", "منعش / حمضي"]),
    },
    "budget_max": {
        "en": ("Do you have a budget in mind?", ["Under 200", "200 - 500", "No limit"]),
        "ar": ("هل لديك ميزانية محددة؟", ["أقل من 200", "200 - 500", "بدون حد"]),
    },
    "notes": {
        "en": ("Any favourite notes (e.g. oud, rose, vanilla, musk)?", []),
        "ar": ("هل لديك مكونات مفضلة (مثل العود أو الورد أو الفانيليا أو المسك)؟", []),
    },
}


def why_fallback(matched: dict[str, list[str]], lang: str) -> str:
    """Deterministic explanation built only from matched DB attributes."""
    parts: list[str] = []
    ar = lang == "ar"
    if matched.get("family"):
        parts.append(("عائلة عطرية: " if ar else "Matches your preferred family: ") + ", ".join(matched["family"]))
    if matched.get("notes"):
        parts.append(("يحتوي على: " if ar else "Contains your notes: ") + ", ".join(matched["notes"]))
    if matched.get("occasions"):
        parts.append(("مناسب لـ: " if ar else "Suits: ") + ", ".join(matched["occasions"]))
    if matched.get("seasons"):
        parts.append(("مناسب في: " if ar else "Good for: ") + ", ".join(matched["seasons"]))
    if not parts:
        return "من أفضل الخيارات المتاحة لك." if ar else "One of the best available matches."
    return ("؛ " if ar else "; ").join(parts) + "."
