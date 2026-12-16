"""Bộ kiểm chứng NLI (Natural Language Inference) dựa trên DeBERTa-v3."""

from typing import Any, Dict, List

import numpy as np
import torch
from langchain_core.documents import Document

from app.config import Settings
from app.rag.utils import is_insufficient_evidence_text, split_claims, strip_meta_attribution

NO_ANSWER: Dict[str, Any] = {
    "supported": False,
    "ratio": 0.0,
    "contradicted": 0,
    "score": -2.0,
    "claims": [],
}


def answer_label(ver: Dict[str, Any]) -> str:
    """Nhãn NLI ở mức câu trả lời."""
    if ver["supported"]:
        return "entailment"
    return "contradiction" if ver["contradicted"] > 0 else "neutral"


class NLIVerifier:
    def __init__(
        self,
        tokenizer,
        model,
        device: str,
        idx_ent: int,
        idx_con: int,
        settings: Settings,
    ):
        self.tokenizer = tokenizer
        self.model = model
        self.device = device
        self.idx_ent = idx_ent
        self.idx_con = idx_con
        self.settings = settings
        self.num_labels = len(model.config.id2label)

    @torch.no_grad()
    def nli_probs(
        self,
        premises: List[str],
        hypotheses: List[str],
        batch_size: int = 16,
    ) -> np.ndarray:
        out = []
        for i in range(0, len(premises), batch_size):
            enc = self.tokenizer(
                premises[i : i + batch_size],
                hypotheses[i : i + batch_size],
                padding=True,
                truncation="only_first",
                max_length=512,
                return_tensors="pt",
            ).to(self.device)
            probs = torch.softmax(self.model(**enc).logits.float(), dim=-1).cpu().numpy()
            out.append(probs)
        return np.concatenate(out, axis=0) if out else np.zeros((0, self.num_labels))

    def verify_text(self, text: str, evidence: List[Document]) -> Dict[str, Any]:
        if is_insufficient_evidence_text(text):
            return dict(NO_ANSWER)
        claims = split_claims(text)
        if not claims or not evidence:
            return dict(NO_ANSWER)

        nli_claims = [strip_meta_attribution(c) for c in claims]
        prem = [d.page_content for _ in nli_claims for d in evidence]
        hyp = [c for c in nli_claims for _ in evidence]
        probs = self.nli_probs(prem, hyp).reshape(len(claims), len(evidence), -1)

        details = []
        n_sup = 0
        n_con = 0
        for ci, claim in enumerate(claims):
            ent = probs[ci, :, self.idx_ent]
            con = probs[ci, :, self.idx_con]
            max_ent, max_con = float(ent.max()), float(con.max())
            if max_ent >= self.settings.ENTAIL_THR:
                label = "supported"
                n_sup += 1
            elif max_con >= self.settings.CONTRA_THR:
                label = "contradicted"
                n_con += 1
            else:
                label = "neutral"
            details.append(
                {
                    "claim": claim,
                    "label": label,
                    "p_entail": max_ent,
                    "p_contra": max_con,
                    "best_support_id": evidence[int(ent.argmax())].metadata.get("support_id", ""),
                }
            )

        ratio = n_sup / len(claims)
        return {
            "supported": ratio >= self.settings.SUPPORT_RATIO_THR and n_con == 0,
            "ratio": ratio,
            "contradicted": n_con,
            "score": ratio - n_con / len(claims),
            "claims": details,
        }
