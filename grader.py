"""AI grading of a typed answer via Groq (OpenAI-compatible chat API).

Only the grading of free-text answers uses AI. Hints and model answers are
static, authored text. grade_answer() always returns a dict; on any problem it
returns {"error": "..."} so the UI can show a friendly message instead of crashing.
"""

import json

from groq import Groq

DEFAULT_MODEL = "llama-3.3-70b-versatile"
MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]

SYSTEM_PROMPT = """You are a supportive but honest senior software engineer grading a \
junior developer's answer to a system design interview question.

Compare the candidate's answer to the reference answer (the reference lists what a \
strong answer covers). Reward what they got right; point out what they missed.

Write so that a junior developer with little experience can fully understand you. \
Never assume prior knowledge. If you use a technical term, briefly define it in plain language.

Respond with ONLY a JSON object, no extra text, with exactly these keys:
- "score": integer from 0 to 100
- "verdict": one short sentence summarizing how they did
- "explanation": a clear, encouraging, plain-language explanation of WHY they got this \
score, covering what they did well and what was missing or wrong
- "improvements": an array of short, concrete, actionable strings describing how to \
make the answer stronger
- "example_answer": an improved example answer that directly applies the suggestions in \
"improvements" — show what the candidate's own answer would look like after addressing \
that feedback. Build on what the candidate already wrote where possible, filling in what \
they missed and fixing what was weak, so the example clearly reflects each improvement. \
Keep it clear, plain-language, and well organized."""


def grade_answer(question, reference_answer, user_answer, api_key, model=DEFAULT_MODEL):
    if not api_key:
        return {"error": "No Groq API key found. Add GROQ_API_KEY to "
                         ".streamlit/secrets.toml (get a free key at "
                         "https://console.groq.com/keys)."}
    if not user_answer or not user_answer.strip():
        return {"error": "Type your answer first, then submit it for grading."}

    user_content = (
        f"QUESTION:\n{question}\n\n"
        f"REFERENCE ANSWER (what a strong answer covers):\n{reference_answer}\n\n"
        f"CANDIDATE'S ANSWER:\n{user_answer}"
    )

    try:
        client = Groq(api_key=api_key)
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=1500,
        )
        data = json.loads(resp.choices[0].message.content)
    except Exception as e:  # network error, bad key, malformed JSON, etc.
        return {"error": f"Grading failed: {e}"}

    improvements = data.get("improvements", []) or []
    if isinstance(improvements, str):
        improvements = [improvements]
    try:
        score = int(data.get("score", 0))
    except (ValueError, TypeError):
        score = 0
    return {
        "score": max(0, min(100, score)),
        "verdict": data.get("verdict", ""),
        "explanation": data.get("explanation", ""),
        "improvements": improvements,
        "example_answer": data.get("example_answer", ""),
    }
