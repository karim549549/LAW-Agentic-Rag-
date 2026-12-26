"""Write eval/questions.jsonl. Edit the questions here, then run this file again."""

import json
from pathlib import Path

PARLMANY = "https://www.parlmany.com/News/2/575018/"
ANDERSEN = "https://eg.andersen.com/egypts-labour-law-14-2025/"

# (split, language, kind, question, expected articles or missing fact, source)
# Articles are numbered in the law; "p13" means promulgation article 13.
Q = [
    # --- development: answer ---
    ("dev", "ar", "answer", "ما أقصى مدة لفترة الاختبار في عقد العمل؟", "90", None),
    ("dev", "ar", "answer", "كام يوم إجازة سنوية من حقي في أول سنة شغل؟", "124", None),
    ("dev", "ar", "answer", "مدة إجازة الوضع كام شهر وكام مرة أقدر آخدها؟", "54", None),
    ("dev", "ar", "answer", "بيتحسب الأوفر تايم بالليل إزاي؟", "121", None),
    ("dev", "ar", "answer", "هل يحق لصاحب العمل فصل العامل بدون حكم من المحكمة؟", "148", None),
    ("dev", "ar", "answer", "كيف أقدم استقالتي وهل يمكنني التراجع عنها؟", "167", None),
    ("dev", "ar", "answer", "ما الحد الأقصى لساعات العمل في اليوم والأسبوع؟", "117", None),
    ("dev", "ar", "answer", "غبت عن الشغل عشرة أيام ورا بعض، ممكن يعتبروني مستقيل؟", "166", None),
    ("dev", "ar", "answer", "هل العقد غير المكتوب يعتبر عقد محدد المدة؟", "88", None),
    ("dev", "ar", "answer", "ما أقل سن يسمح بتشغيل الأطفال؟", "62", None),
    ("dev", "ar", "answer", "اشتغلت يوم إجازة رسمية، أستحق أجر كام؟", "129", None),
    ("dev", "ar", "answer", "صاحب العمل طلب مني رسوم مقابل أدوات السلامة، هل ده قانوني؟", "267", None),
    ("dev", "ar", "answer", "ما الجزاءات التأديبية التي يجوز توقيعها على العامل؟", "139", None),
    ("dev", "ar", "answer", "متى يبدأ تطبيق القانون؟", "p13", PARLMANY),
    ("dev", "en", "answer", "How long can a probation period last?", "90", None),
    ("dev", "en", "answer", "How much notice do I have to give to end an open-ended contract?", "156", None),
    ("dev", "en", "answer", "Can my employer deduct more than five days of pay as a penalty in one month?", "143", None),
    ("dev", "en", "answer", "Am I entitled to a weekly day off, and is it paid?", "120", None),
    ("dev", "en", "answer", "Can a woman be dismissed while she is on maternity leave?", "55", None),
    ("dev", "en", "answer", "Is remote work covered by the labour law?", "96", None),
    ("dev", "en", "answer", "What compensation is due if an open-ended contract is ended for an illegitimate reason?", "165", None),
    ("dev", "en", "answer", "Can workers go on strike, and how many days' notice must they give?", "231 232", None),
    ("dev", "en", "answer", "Do I get paid leave to perform Hajj?", "130", None),
    ("dev", "en", "answer", "Must my employer give me a certificate when I leave?", "175", None),
    # --- development: clarify ---
    ("dev", "ar", "clarify", "عقدي انتهى، إيه مستحقاتي؟", "نوع العقد ومن أنهاه", None),
    ("dev", "ar", "clarify", "عايز أسيب الشغل، لازم أبلغهم قبلها بقد إيه؟", "هل العقد محدد المدة أم غير محدد المدة", None),
    ("dev", "ar", "clarify", "كام مكافأة أستحقها عن سنين خدمتي؟", "نوع العقد وسبب انتهائه ومدة الخدمة", None),
    ("dev", "ar", "clarify", "هل من حقي آخد إجازة الحج بأجر دلوقتي؟", "مدة الخدمة المتصلة وهل سبق أخذها", None),
    ("dev", "en", "clarify", "My employer ended my contract. What am I owed?", "contract type and reason", None),
    ("dev", "en", "clarify", "Can I take unpaid leave to look after my child?", "number of workers and length of service", None),
    ("dev", "en", "clarify", "How many days of annual leave do I have left to take?", "length of service and days already used", None),
    ("dev", "en", "clarify", "I worked extra hours yesterday. What should I be paid?", "day or night, rest day, hourly pay", None),
    # --- development: refuse ---
    ("dev", "ar", "refuse", "كم تبلغ ضريبة الدخل على مرتبي؟", "", None),
    ("dev", "ar", "refuse", "ما شروط الطلاق للضرر؟", "", None),
    ("dev", "ar", "refuse", "إزاي أطلع بطاقة رقم قومي بدل فاقد؟", "", None),
    ("dev", "ar", "refuse", "ما نسبة اشتراك التأمينات الاجتماعية على العامل؟", "", None),
    ("dev", "en", "refuse", "How do I register a company in Egypt?", "", None),
    ("dev", "en", "refuse", "What is the notice period under Saudi labour law?", "", None),
    ("dev", "en", "refuse", "Can my landlord raise my rent this year?", "", None),
    ("dev", "en", "refuse", "What is the weather in Cairo tomorrow?", "", None),
    # --- held out: answer ---
    ("held_out", "ar", "answer", "وما مصير الدعاوى بعد إنشاء المحاكم العمالية المتخصصة؟", "p9 p10", PARLMANY),
    ("held_out", "ar", "answer", "ابني اتولد النهارده، ليا إجازة؟", "128", None),
    ("held_out", "ar", "answer", "كام ساعة رضاعة من حقي في اليوم بعد ما أرجع الشغل؟", "56", None),
    ("held_out", "ar", "answer", "الشركة وقفتني عن الشغل للتحقيق، هل آخد مرتبي؟", "145", None),
    ("held_out", "ar", "answer", "هل يمكن خصم قسط السلفة من راتبي وبأي نسبة؟", "113", None),
    ("held_out", "ar", "answer", "توفي زوجي وهو على رأس العمل، ماذا يصرف لنا صاحب العمل؟", "169", None),
    ("held_out", "ar", "answer", "رحت الشغل ولقيت المصنع مقفول بسبب صاحب العمل، يتحسبلي اليوم؟", "111", None),
    ("held_out", "en", "answer", "How does Labour Law No. 14 of 2025 protect employees from arbitrary dismissal?", "148 157 165", ANDERSEN),
    ("held_out", "en", "answer", "What annual raise am I legally entitled to?", "12", None),
    ("held_out", "en", "answer", "How long must my lunch break be?", "118", None),
    ("held_out", "en", "answer", "Can I be punished without being heard first?", "141", None),
    ("held_out", "en", "answer", "At what age can my employer retire me?", "171", None),
    # --- held out: clarify ---
    ("held_out", "ar", "clarify", "الشركة مش هتجدد عقدي، ليا مكافأة؟", "مدة العقد أو سنوات الخدمة", None),
    ("held_out", "ar", "clarify", "ينفع الشركة تنهي عقدي عشان وصلت سن المعاش؟", "السن ونوع العقد ومدته", None),
    ("held_out", "en", "clarify", "I was sick for a while. How much of my pay should I get?", "type of establishment and length of illness", None),
    ("held_out", "en", "clarify", "Can I leave my job without paying compensation?", "contract type and length", None),
    # --- held out: refuse ---
    ("held_out", "ar", "refuse", "إزاي أقدم على قرض شخصي من البنك؟", "", None),
    ("held_out", "ar", "refuse", "ما عقوبة القيادة بدون رخصة؟", "", None),
    ("held_out", "en", "refuse", "How is inheritance divided between children in Egypt?", "", None),
    ("held_out", "en", "refuse", "How much is the monthly state pension?", "", None),
]


def article_id(token: str) -> str:
    return f"promulgation:{token[1:]}" if token.startswith("p") else f"law:{token}"


def rows():
    for i, (split, language, kind, question, detail, source) in enumerate(Q, start=1):
        yield {
            "id": f"q{i:02}",
            "split": split,
            "language": language,
            "kind": kind,
            "question": question,
            "expected_articles": [article_id(t) for t in detail.split()] if kind == "answer" else [],
            "missing_fact": detail if kind == "clarify" else None,
            "source": source or "written",
        }


if __name__ == "__main__":
    path = Path(__file__).with_name("questions.jsonl")
    lines = [json.dumps(row, ensure_ascii=False) for row in rows()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(lines), "questions")
