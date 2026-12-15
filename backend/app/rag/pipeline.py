"""Pipeline hoàn chỉnh: Hybrid RAG + Reranker + Gemini + NLI Self-Reflection."""

import time
from typing import Any, Dict, List, Optional, Tuple

from app.config import Settings
from app.rag.knowledge_base import load_kb
from app.rag.llm import GeminiLLM
from app.rag.models import load_embeddings, load_nli, load_reranker, resolve_devices
from app.rag.nli import NO_ANSWER, NLIVerifier, answer_label
from app.rag.prompts import (
    MC_HUMAN,
    MC_SYSTEM,
    QA_HUMAN,
    QA_SYSTEM,
    REFINE_HUMAN,
    REFINE_SYSTEM,
    REFUSAL_TEMPLATE,
    TRANSLATE_HUMAN,
    TRANSLATE_SYSTEM,
)
from app.rag.retriever import HybridRetriever, doc_key
from app.rag.utils import detect_lang, format_context, format_options, parse_output
from app.rag.vectorstore import get_qdrant_client, get_vectorstore


def _add_tokens(acc: Dict[str, int], delta: Dict[str, int]) -> None:
    acc["input_tokens"] += int(delta.get("input_tokens", 0))
    acc["output_tokens"] += int(delta.get("output_tokens", 0))


class RAGChatbot:
    """Đóng gói toàn bộ tài nguyên và luồng suy luận của chatbot SciQ."""

    def __init__(self, settings: Settings):
        self.settings = settings
        dev_a, dev_b = resolve_devices(settings)
        self.llm = GeminiLLM(settings)
        self.embeddings = load_embeddings(settings, dev_a)
        self.qclient = get_qdrant_client(settings)
        self.vectorstore = get_vectorstore(self.qclient, settings, self.embeddings)
        self.docs = load_kb(settings, self.qclient)
        self.reranker = load_reranker(settings, dev_a)
        self.retriever = HybridRetriever(
            self.vectorstore, self.docs, self.reranker, settings
        )
        nli_tok, nli_model, _, idx_ent, idx_con = load_nli(settings, dev_b)
        self.verifier = NLIVerifier(
            nli_tok, nli_model, dev_b, idx_ent, idx_con, settings
        )

    def _translate(self, text: str, lang_name: str) -> Tuple[str, Dict[str, int]]:
        return self.llm.call(
            TRANSLATE_SYSTEM,
            TRANSLATE_HUMAN,
            {"lang_name": lang_name, "text": text},
        )

    def run_pipeline(
        self,
        question: str,
        options: Optional[List[str]] = None,
        max_loops: Optional[int] = None,
    ) -> Dict[str, Any]:
        loops = max_loops or self.settings.MAX_LOOPS
        mode = "mc" if options else "qa"
        opt_text = format_options(options) if options else "(none)"
        query = question
        pool = {}
        attempts: List[Dict[str, Any]] = []
        total_tokens = {"input_tokens": 0, "output_tokens": 0}

        for it in range(1, loops + 1):
            rec: Dict[str, Any] = {
                "iteration": it,
                "query": query,
                "t_refine": 0.0,
                "tok_refine": {"input_tokens": 0, "output_tokens": 0},
            }

            # 1) Retrieve + Rerank
            t0 = time.perf_counter()
            extra = (it - 1) * self.settings.EXPAND_K_PER_ITER
            for doc, _ in self.retriever.hybrid_retrieve(
                query,
                self.settings.K_DENSE + extra,
                self.settings.K_BM25 + extra,
            ):
                pool[doc_key(doc)] = doc
            top = self.retriever.rerank(
                question, list(pool.values()), self.settings.TOP_K_CONTEXT
            )
            evidence = [d for d, _ in top]
            rec["t_retrieve"] = time.perf_counter() - t0
            rec["evidence"] = evidence
            rec["rerank_scores"] = [s for _, s in top]

            best_rerank = max(rec["rerank_scores"], default=0.0)
            if not evidence or best_rerank < self.settings.MIN_RERANK_SCORE:
                rec["t_generate"] = 0.0
                rec["tok_generate"] = {"input_tokens": 0, "output_tokens": 0}
                rec["raw"] = ""
                rec["parsed"] = {"answer": None, "explanation": "", "unknown": True}
                rec["t_nli"] = 0.0
                ver = dict(NO_ANSWER)
                rec["verification"] = ver
                rec["label"] = answer_label(ver)
            else:
                # 2) Generate
                t0 = time.perf_counter()
                ctx_str = format_context([d.page_content for d in evidence])
                if mode == "mc":
                    raw, tok = self.llm.call(
                        MC_SYSTEM,
                        MC_HUMAN,
                        {"context": ctx_str, "question": question, "options": opt_text},
                    )
                else:
                    raw, tok = self.llm.call(
                        QA_SYSTEM,
                        QA_HUMAN,
                        {"context": ctx_str, "question": question},
                    )
                rec["t_generate"] = time.perf_counter() - t0
                rec["tok_generate"] = tok
                _add_tokens(total_tokens, tok)
                parsed = parse_output(raw, mode)
                rec["raw"] = raw
                rec["parsed"] = parsed

                # 3) NLI verification
                t0 = time.perf_counter()
                if not parsed["unknown"] and parsed["explanation"]:
                    ver = self.verifier.verify_text(parsed["explanation"], evidence)
                else:
                    ver = dict(NO_ANSWER)
                rec["t_nli"] = time.perf_counter() - t0
                rec["verification"] = ver
                rec["label"] = answer_label(ver)

            # 4) Query rewrite nếu chưa đạt entailment và còn vòng
            if not ver["supported"] and it < loops:
                t0 = time.perf_counter()
                bad = [
                    c["claim"] for c in ver["claims"] if c["label"] != "supported"
                ] or ["(no answer could be found in the context)"]
                new_q, tok_r = self.llm.call(
                    REFINE_SYSTEM,
                    REFINE_HUMAN,
                    {
                        "question": question,
                        "options": opt_text,
                        "prev_query": query,
                        "claims": "\n".join(f"- {b}" for b in bad),
                    },
                )
                query = new_q.strip("\"' \n") or question
                rec["t_refine"] = time.perf_counter() - t0
                rec["tok_refine"] = tok_r
                _add_tokens(total_tokens, tok_r)

            attempts.append(rec)
            if ver["supported"]:
                break

        verified = attempts[-1]["verification"]["supported"]
        return {
            "mode": mode,
            "attempts": attempts,
            "verified": verified,
            "refused": not verified,
            "n_loops": len(attempts),
            "tokens": total_tokens,
        }

    def chat(
        self,
        question: str,
        options: Optional[List[str]] = None,
        lang: str = "auto",
    ) -> Dict[str, Any]:
        if options is not None and len(options) != 4:
            raise ValueError("Câu hỏi trắc nghiệm cần đúng 4 đáp án.")

        t_start = time.perf_counter()
        resolved_lang = detect_lang(question) if lang == "auto" else lang
        tokens = {"input_tokens": 0, "output_tokens": 0}

        q_en = question
        opts_en = options
        if resolved_lang == "vi":
            q_en, tok_q = self._translate(question, "English")
            _add_tokens(tokens, tok_q)
            if options:
                opts_en = []
                for opt in options:
                    o_en, tok_o = self._translate(opt, "English")
                    opts_en.append(o_en)
                    _add_tokens(tokens, tok_o)

        out = self.run_pipeline(q_en, opts_en)
        _add_tokens(tokens, out["tokens"])

        trace = [
            {
                "iteration": a["iteration"],
                "query": a["query"],
                "label": a["label"],
                "answer": (
                    a["parsed"]["answer"]
                    if (a["verification"]["supported"] and not a["parsed"]["unknown"])
                    else None
                ),
            }
            for a in out["attempts"]
        ]

        if out["refused"]:
            return {
                "mode": out["mode"],
                "question": question,
                "lang": resolved_lang,
                "answer": None,
                "explanation": "",
                "refused": True,
                "message": REFUSAL_TEMPLATE.get(resolved_lang, REFUSAL_TEMPLATE["en"]),
                "verified": False,
                "n_loops": out["n_loops"],
                "support": [],
                "trace": trace,
                "latency_s": round(time.perf_counter() - t_start, 3),
                "tokens": tokens,
            }

        att = out["attempts"][-1]
        parsed = att["parsed"]
        answer = parsed["answer"]
        explanation = parsed["explanation"]

        if out["mode"] == "mc" and options is not None and answer in "ABCD":
            answer = f"{answer}. {options['ABCD'.index(answer)]}"
        elif resolved_lang == "vi" and answer:
            answer, tok_a = self._translate(answer, "Vietnamese")
            _add_tokens(tokens, tok_a)

        if resolved_lang == "vi" and explanation:
            explanation, tok_e = self._translate(explanation, "Vietnamese")
            _add_tokens(tokens, tok_e)

        support = [
            {
                "support_id": str(doc.metadata.get("support_id", "")),
                "text": doc.page_content,
                "score": round(float(score), 4),
            }
            for doc, score in zip(att["evidence"], att["rerank_scores"])
        ]

        return {
            "mode": out["mode"],
            "question": question,
            "lang": resolved_lang,
            "answer": answer,
            "explanation": explanation,
            "refused": False,
            "message": None,
            "verified": True,
            "n_loops": out["n_loops"],
            "support": support,
            "trace": trace,
            "latency_s": round(time.perf_counter() - t_start, 3),
            "tokens": tokens,
        }
