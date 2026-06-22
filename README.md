# System Design Interview Study App

A personal Streamlit app to study for system design interviews. It quizzes you on a
fixed curriculum, hides the answer until you ask for it, gives hints, and uses an AI
(via Groq) to grade your typed answers and explain how to improve — in plain language
a junior dev can follow.

## Features

- **19 questions** covering the full curriculum:
  - **Phase 1 — fundamentals:** Scalability, Storage, Communication, Reliability (12 questions)
  - **Phase 3 — classic systems:** URL shortener, rate limiter, news feed, video streaming,
    chat, ride-sharing, file storage (7 questions)
- **Phase 2 framework** reference panel (the 6-step interview structure) in the sidebar.
- **Hint** button (static hint) and **Show answer** button (static model answer — always the same).
- **Answer box + AI scoring**: type your answer, get a 0–100 score, a plain-language
  explanation of why, and concrete improvement tips.
- **Topic selection**: choose which topics to be tested on.
- **Two study modes**: Active Recall (go through questions one by one) and
  Spaced Repetition (review questions when they're due; progress is saved between sessions).
- **Add your own questions** from inside the app (or by editing `data/questions.json`).

## Setup

1. **Install dependencies** (Python 3.10+):
   ```
   pip install -r requirements.txt
   ```

2. **Add your free Groq key.** Get one at https://console.groq.com/keys, then open
   `.streamlit/secrets.toml` and set it:
   ```toml
   GROQ_API_KEY = "gsk_your_key_here"
   ```
   (Alternatively, set a `GROQ_API_KEY` environment variable.) The app runs without a
   key, but the AI grading button is disabled until one is set.

3. **Run it:**
   ```
   streamlit run app.py
   ```
   It opens in your browser at http://localhost:8501.

## How to study

- Pick a **mode** and **topics** in the sidebar.
- Read the question, type your answer, then use **Hint**, **Submit for AI score**, and
  **Show answer** as needed.
- **Active Recall:** click **Next question** to move through your selected set.
- **Spaced Repetition:** after each question, mark **Forgot** or **Got it**. The app
  schedules the next review (1 → 2 → 4 → 7 → 15 → 30 days) and only shows questions that
  are due. Close and reopen the app any time — your progress is saved.

## Adding more material

Two ways, both keep the seed bank intact:

1. **In the app:** sidebar → **➕ Add a question** → fill in title / topic / question /
   hint / model answer → **Add question**. It's saved to `data/user_questions.json`.
2. **By file:** append entries to `data/questions.json` (or `user_questions.json`). Each
   entry looks like:
   ```json
   {
     "id": "consistent-hashing",
     "phase": 1,
     "topic": "Scalability",
     "title": "Consistent Hashing",
     "question": "What is consistent hashing and why is it useful?",
     "hint": "How do you add/remove servers without reshuffling all the keys?",
     "answer": "A strong answer covers: ..."
   }
   ```

## Files

| File | Purpose |
|------|---------|
| `app.py` | Streamlit UI and study flow |
| `grader.py` | Groq client + answer grading |
| `srs.py` | Spaced-repetition scheduling (Leitner intervals) |
| `storage.py` | Load/save questions and progress |
| `data/questions.json` | Seed question bank (kept pristine) |
| `data/user_questions.json` | Questions you add in the app |
| `data/progress.json` | Your review schedule + history (created on first use) |

## Notes

- This uses **Groq** (OpenAI-compatible API), not Claude. Default model:
  `llama-3.3-70b-versatile`, switchable to `llama-3.1-8b-instant` in the sidebar.
- A future add-on is a dedicated **Phase 4 mock-interview mode** (timed, talk-it-out);
  Active Recall already covers most of that practice.
