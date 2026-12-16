"""Unit test cho các hàm tiện ích RAG và cấu hình."""

from app.config import Settings
from app.rag.utils import (
    bm25_tokenize,
    detect_lang,
    format_context,
    format_options,
    is_insufficient_evidence_text,
    parse_output,
    rrf_fuse,
    split_claims,
    strip_meta_attribution,
)


def test_parse_output_qa():
    raw = "ANSWER: Photosynthesis\nEXPLANATION: Plants convert light energy into chemical energy."
    res = parse_output(raw, "qa")
    assert res["answer"] == "Photosynthesis"
    assert "light energy" in res["explanation"]
    assert res["unknown"] is False


def test_parse_output_qa_unknown():
    raw = "ANSWER: UNKNOWN\nEXPLANATION: -"
    res = parse_output(raw, "qa")
    assert res["unknown"] is True


def test_parse_output_mc():
    raw = "CHOICE: (b)\nEXPLANATION: Option B matches the textbook definition."
    res = parse_output(raw, "mc")
    assert res["answer"] == "B"
    assert res["unknown"] is False
    assert "Option B" in res["explanation"]


def test_split_claims():
    text = "Ok. Water boils at 100 degrees Celsius at standard pressure. Ice melts at 0 degrees Celsius."
    claims = split_claims(text)
    assert len(claims) == 2
    assert claims[0].startswith("Water boils")
    assert claims[1].startswith("Ice melts")


def test_rrf_fuse_ordering_and_accumulation():
    list1 = [("A", "doc A"), ("B", "doc B"), ("C", "doc C")]
    list2 = [("B", "doc B"), ("D", "doc D"), ("A", "doc A")]
    fused = rrf_fuse([list1, list2], key_fn=lambda x: x[0], rrf_k=60)
    keys = [item[0] for item, _ in fused]
    # B có rank 2 và 1; A có rank 1 và 3 -> B có điểm cao hơn A
    assert keys[0] == "B"
    assert keys[1] == "A"
    assert set(keys) == {"A", "B", "C", "D"}


def test_detect_lang():
    assert detect_lang("Thức ăn dự trữ trong hạt được gọi là gì?") == "vi"
    assert detect_lang("What is the stored food in a seed called?") == "en"


def test_bm25_tokenize_and_formatters():
    toks = bm25_tokenize("The quick brown-fox jumps over 2 dogs!")
    assert "the" not in toks
    assert "brown-fox" in toks
    assert "2" in toks
    assert "[1] Alpha" in format_context(["Alpha", "Beta"])
    assert "D. Four" in format_options(["One", "Two", "Three", "Four"])


def test_postgres_url_conversion():
    s = Settings(DATABASE_URL="postgres://user:pass@host:5432/dbname")
    assert s.database_url_sqlalchemy == "postgresql://user:pass@host:5432/dbname"


def test_parse_output_mc_refuses_missing_context_explanation():
    raw = (
        "CHOICE: B\n"
        "EXPLANATION: The context does not mention any programming language created by "
        "Guido van Rossum, so Python is chosen as the most plausible option based on "
        "outside knowledge while the context is missing the fact about who created Python."
    )
    res = parse_output(raw, "mc")
    assert res["unknown"] is True
    assert res["answer"] is None
    assert res["explanation"] == ""
    assert is_insufficient_evidence_text(raw) is True


def test_parse_output_mc_allows_scientific_negation():
    raw = "CHOICE: A\nEXPLANATION: Prokaryotic cells do not contain a membrane-bound nucleus."
    res = parse_output(raw, "mc")
    assert res["unknown"] is False
    assert res["answer"] == "A"
    assert "Prokaryotic cells" in res["explanation"]


def test_strip_meta_attribution():
    assert (
        strip_meta_attribution(
            "Nitrogen gas makes up 78 percent of Earth's atmosphere according to the provided text."
        )
        == "Nitrogen gas makes up 78 percent of Earth's atmosphere."
    )
    assert (
        strip_meta_attribution(
            "Nitrogen gas makes up 78 percent of Earth’s atmosphere, as stated in the text."
        )
        == "Nitrogen gas makes up 78 percent of Earth’s atmosphere."
    )
    assert (
        strip_meta_attribution(
            "According to the context, water boils at 100 degrees Celsius."
        )
        == "water boils at 100 degrees Celsius."
    )
