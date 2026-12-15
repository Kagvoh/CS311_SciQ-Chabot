const LINE_OPT_RE =
  /^\s*(?:[-*•]\s*)?(?:(?:đáp\s*án|phương\s*án|option|choice)\s+)?(?:\(([A-Da-d])\)|([A-Da-d])\s*[.):\-])\s*(.*)$/i;

const INLINE_MC_RE =
  /^([\s\S]+?)\s+(?:\(A\)|A[.):\-])\s*([\s\S]+?)\s+(?:\(B\)|B[.):\-])\s*([\s\S]+?)\s+(?:\(C\)|C[.):\-])\s*([\s\S]+?)\s+(?:\(D\)|D[.):\-])\s*([\s\S]+)$/i;

const NUMBERED_OR_BULLET_LINE_RE = /^(?:[1-4][.):\-]|[-*•])\s+(.+)$/;

const LETTERS = ["A", "B", "C", "D"];

function cleanOptionText(text) {
  return (text || "").replace(/[;,\s]+$/, "").trim();
}

export function parseUnifiedInput(rawText, { forceQa = false } = {}) {
  const trimmed = (rawText || "").trim();
  if (!trimmed) {
    return {
      mode: "qa",
      question: "",
      options: null,
      partialMc: false,
      detectedCount: 0,
    };
  }

  if (forceQa) {
    return {
      mode: "qa",
      question: trimmed,
      options: null,
      partialMc: false,
      detectedCount: 0,
    };
  }

  // 1) Multi-line A/B/C/D detection
  const lines = trimmed.split(/\r?\n/);
  const questionLines = [];
  const found = {};
  let expectedIdx = 0;
  let startedOptions = false;
  let sequenceBroken = false;

  for (const line of lines) {
    const m = line.match(LINE_OPT_RE);
    if (m) {
      const letter = (m[1] || m[2] || "").toUpperCase();
      const body = (m[3] || "").trim();

      if (!startedOptions) {
        if (letter === "A" && questionLines.some((l) => l.trim().length > 0)) {
          startedOptions = true;
          found.A = body;
          expectedIdx = 1;
        } else {
          questionLines.push(line);
        }
      } else if (expectedIdx < 4 && letter === LETTERS[expectedIdx]) {
        found[letter] = body;
        expectedIdx += 1;
      } else {
        sequenceBroken = true;
        break;
      }
    } else if (!startedOptions) {
      questionLines.push(line);
    } else if (line.trim()) {
      // Continuation line for the most recently matched option
      const prevLetter = LETTERS[expectedIdx - 1];
      if (prevLetter) {
        found[prevLetter] = found[prevLetter]
          ? `${found[prevLetter]} ${line.trim()}`
          : line.trim();
      }
    }
  }

  if (!sequenceBroken && startedOptions) {
    const question = questionLines.join("\n").trim();
    const matchedCount = expectedIdx;
    const opts = LETTERS.map((l) => cleanOptionText(found[l] || ""));
    const nonEmptyCount = opts.filter(Boolean).length;

    if (question && matchedCount === 4 && nonEmptyCount === 4) {
      return {
        mode: "mc",
        question,
        options: opts,
        partialMc: false,
        detectedCount: 4,
      };
    }

    if (question && matchedCount >= 2) {
      return {
        mode: "qa",
        question: trimmed,
        options: null,
        partialMc: true,
        detectedCount: nonEmptyCount,
      };
    }
  }

  // 2) Inline A/B/C/D detection
  const inlineMatch = trimmed.match(INLINE_MC_RE);
  if (inlineMatch) {
    const question = inlineMatch[1].trim();
    const opts = [
      cleanOptionText(inlineMatch[2]),
      cleanOptionText(inlineMatch[3]),
      cleanOptionText(inlineMatch[4]),
      cleanOptionText(inlineMatch[5]),
    ];
    if (question && opts.every(Boolean)) {
      return {
        mode: "mc",
        question,
        options: opts,
        partialMc: false,
        detectedCount: 4,
      };
    }
  }

  // 3) Multi-line 1-4 or bulleted 4-choice detection
  const nonEmptyLines = lines.map((l) => l.trim()).filter(Boolean);
  if (nonEmptyLines.length === 5) {
    const question = nonEmptyLines[0];
    const candidateOpts = nonEmptyLines.slice(1).map((line) => {
      const m = line.match(NUMBERED_OR_BULLET_LINE_RE);
      return m ? cleanOptionText(m[1]) : "";
    });
    if (question && candidateOpts.every(Boolean)) {
      return {
        mode: "mc",
        question,
        options: candidateOpts,
        partialMc: false,
        detectedCount: 4,
      };
    }
  }

  // 4) Default: free-form QA
  return {
    mode: "qa",
    question: trimmed,
    options: null,
    partialMc: false,
    detectedCount: 0,
  };
}

export function formatSampleToText(sample) {
  if (
    sample?.mode === "mc" &&
    Array.isArray(sample.options) &&
    sample.options.length === 4 &&
    sample.options.every((o) => typeof o === "string" && o.trim().length > 0)
  ) {
    return [
      sample.question,
      `A. ${sample.options[0]}`,
      `B. ${sample.options[1]}`,
      `C. ${sample.options[2]}`,
      `D. ${sample.options[3]}`,
    ].join("\n");
  }
  return sample?.question || "";
}
