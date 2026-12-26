export const LANGS = ["ar", "en"] as const;
export type Lang = (typeof LANGS)[number];

const ar = {
  name: "مادة",
  tagline: "قانون العمل المصري رقم ١٤ لسنة ٢٠٢٥",
  title: "مادة: ابحث واسأل في قانون العمل المصري",
  heading: "ماذا يقول قانون العمل؟",
  placeholder: "اسأل سؤالًا، أو اكتب رقم مادة",
  followUp: "اكتب ردك أو اسأل سؤالًا آخر",
  ask: "اسأل",
  stop: "إيقاف",
  examplesLabel: "أسئلة للتجربة",
  examples: [
    "كام يوم إجازة سنوية من حقي في أول سنة شغل؟",
    "هل يحق لصاحب العمل فصلي بدون حكم من المحكمة؟",
    "بيتحسب الأوفر تايم بالليل إزاي؟",
  ],
  disclaimer: "معلومات قانونية وليست استشارة. راجع محاميًا قبل اتخاذ أي قرار.",
  browse: "تصفح القانون",
  otherLang: "English",
  sources: "المواد المستند إليها",
  openArticle: "افتح المادة",
  close: "إغلاق",
  mapLabel: "خريطة القانون حسب الفصول",
  mapHint: "القانون كله: ٢٩٨ مادة. اختر فصلًا لتصفحه.",
  mapCited: "موضع المواد المذكورة في القانون",
  articles: "المواد",
  promulgation: "مواد الإصدار",
  article: "مادة",
  page: "الجريدة الرسمية، صفحة",
  previous: "المادة السابقة",
  next: "المادة التالية",
  searchLaw: "ابحث في نص القانون",
  search: "ابحث",
  results: "نتائج البحث عن",
  noResults: "لا توجد مواد مطابقة. جرّب كلمات أخرى أو رقم المادة.",
  allArticles: "كل المواد",
  arabicOnly: "",
  askAbout: "اسأل عن هذه المادة",
  steps: {
    start: "أقرأ سؤالك",
    waiting: "في انتظار الانتهاء من سؤال آخر",
    search_articles: "أبحث في القانون",
    get_article: "أفتح مادة",
    read: "أقرأ المواد",
    recheck: "أراجع المصادر",
  },
  notCovered: "هذا السؤال خارج ما يغطيه قانون العمل",
  unsupported: "لم أجد إجابة تدعمها مواد القانون. أعد صياغة السؤال أو أضف تفاصيل أكثر.",
  stopped: "أوقفت الإجابة.",
  errors: {
    unavailable: "الخدمة لا تعمل الآن. تأكد من تشغيلها ثم أعد المحاولة.",
    timeout: "استغرقت الإجابة وقتًا أطول من اللازم. أعد المحاولة أو اختصر السؤال.",
    failed: "حدث خطأ أثناء الإجابة. أعد المحاولة.",
    invalid: "السؤال طويل جدًا أو المحادثة طويلة. ابدأ سؤالًا جديدًا.",
  },
  retry: "أعد المحاولة",
  newQuestion: "سؤال جديد",
  notFound: "هذه الصفحة غير موجودة",
  home: "الصفحة الرئيسية",
};

const en: typeof ar = {
  name: "Madda",
  tagline: "Egypt’s Labour Law 14 of 2025",
  title: "Madda: search and ask Egypt’s labour law",
  heading: "What does the labour law say?",
  placeholder: "Ask a question, or type an article number",
  followUp: "Reply, or ask another question",
  ask: "Ask",
  stop: "Stop",
  examplesLabel: "Questions to try",
  examples: [
    "How long can a probation period last?",
    "Can a woman be dismissed while she is on maternity leave?",
    "How much notice do I have to give to end an open-ended contract?",
  ],
  disclaimer: "Legal information, not legal advice. Check with a lawyer before you act on it.",
  browse: "Browse the law",
  otherLang: "العربية",
  sources: "Articles used",
  openArticle: "Open article",
  close: "Close",
  mapLabel: "Map of the law by chapter",
  mapHint: "The whole law: 298 articles. Choose a chapter to browse it.",
  mapCited: "Where the cited articles sit in the law",
  articles: "Articles",
  promulgation: "Promulgation articles",
  article: "Article",
  page: "Official Gazette, page",
  previous: "Previous article",
  next: "Next article",
  searchLaw: "Search the text of the law",
  search: "Search",
  results: "Results for",
  noResults: "No matching articles. Try other words, or an article number.",
  allArticles: "All articles",
  arabicOnly: "The law is published in Arabic only, so article text is shown in Arabic.",
  askAbout: "Ask about this article",
  steps: {
    start: "Reading your question",
    waiting: "Waiting for another question to finish",
    search_articles: "Searching the law",
    get_article: "Opening an article",
    read: "Reading articles",
    recheck: "Checking the sources again",
  },
  notCovered: "The labour law does not cover this",
  unsupported: "I found no answer that the articles support. Rephrase the question or add more detail.",
  stopped: "You stopped this answer.",
  errors: {
    unavailable: "The service is not running. Start it, then try again.",
    timeout: "This answer took too long. Try again, or shorten the question.",
    failed: "Something went wrong during this answer. Try again.",
    invalid: "The question or the conversation is too long. Start a new question.",
  },
  retry: "Try again",
  newQuestion: "New question",
  notFound: "This page does not exist",
  home: "Go to the start page",
};

export type Text = typeof ar;
export const text: Record<Lang, Text> = { ar, en };

export const isLang = (value: string): value is Lang => (LANGS as readonly string[]).includes(value);

export function digits(value: number, lang: Lang): string {
  return lang === "ar" ? String(value).replace(/\d/g, (d) => "٠١٢٣٤٥٦٧٨٩"[+d]) : String(value);
}

/** The article number in a query such as "131", "مادة ١٣١" or "Article 131". */
export function articleNumber(query: string): number | null {
  const western = query.replace(/[٠-٩]/g, (d) => String("٠١٢٣٤٥٦٧٨٩".indexOf(d)));
  const match = western.trim().match(/^(?:(?:ال)?ماد[ةه]|article|art\.?)?\s*\(?\s*(\d{1,3})\s*\)?$/i);
  const number = match ? Number(match[1]) : 0;
  return number >= 1 && number <= 298 ? number : null;
}
