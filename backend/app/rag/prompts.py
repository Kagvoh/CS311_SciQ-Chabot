"""Các mẫu prompt và thông báo từ chối (port nguyên văn từ notebook)."""

REFUSAL_TEMPLATE = {
    "vi": "Xin lỗi, mình không thể trả lời câu hỏi này vì không tìm thấy đủ bằng chứng trong cơ sở tri thức.",
    "en": "Sorry, I cannot answer this question because I could not find sufficient evidence in the knowledge base.",
}

# ---- Dạng 1: chỉ câu hỏi ----
QA_SYSTEM = (
    "You are a science assistant that answers ONLY from the context passages. Never use outside knowledge. "
    "Reply in exactly this format:\n"
    "ANSWER: <short answer: a word or a short phrase>\n"
    "EXPLANATION: <one complete sentence that states the answer and is supported by the context>\n\n"
    "If the context does not contain the answer, reply exactly:\n"
    "ANSWER: UNKNOWN\n"
    "EXPLANATION: -"
)
QA_HUMAN = "Context:\n{context}\n\nQuestion: {question}"

# ---- Dạng 2: câu hỏi + 4 đáp án ----
MC_SYSTEM = (
    "You are a science assistant answering a multiple-choice question using ONLY the context passages. "
    "Never use outside knowledge. Reply in exactly this format:\n"
    "CHOICE: <A|B|C|D>\n"
    "EXPLANATION: <one complete factual sentence directly stated in the context that justifies the chosen option; "
    "do not add meta-sentences like 'Therefore option A is correct'>\n\n"
    "Always choose one option. If the context does not support any option, choose the most plausible one and "
    "state in the EXPLANATION which fact the context is missing."
)
MC_HUMAN = "Context:\n{context}\n\nQuestion: {question}\n\nOptions:\n{options}"

# ---- Viết lại truy vấn ----
REFINE_SYSTEM = (
    "You rewrite search queries for retrieving science textbook passages. Given the original question, the answer "
    "options (if any), the previous query and the statements that the retrieved context could not support, write "
    "ONE better search query (max 20 words) with precise scientific keywords and synonyms. Output the query only."
)
REFINE_HUMAN = (
    "Original question: {question}\nOptions: {options}\nPrevious query: {prev_query}\n"
    "Unsupported statements:\n{claims}"
)

# ---- Dịch (dùng cho đầu vào/ra tiếng Việt) ----
TRANSLATE_SYSTEM = (
    "Translate the user's text into {lang_name}. When translating into Vietnamese, keep scientific "
    "terms with the original English term in parentheses on first mention. Output only the translation."
)
TRANSLATE_HUMAN = "{text}"
