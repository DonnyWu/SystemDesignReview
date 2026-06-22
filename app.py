"""System Design Interview Study App (Streamlit + Groq).

Run with:  streamlit run app.py
"""

import os
import re
import random

import streamlit as st

import storage
import srs
import grader

st.set_page_config(page_title="System Design Study", page_icon="🧠", layout="centered")

TOPIC_ORDER = ["Scalability", "Storage", "Communication", "Reliability", "Classic Systems"]

FRAMEWORK_MD = """Use this structure on **every** design question:

1. **Clarify requirements** — ask about scale, users, features. Never skip this.
2. **Estimate scale** — how many users? reads vs writes? storage? QPS?
3. **Define the API** — what endpoints/interfaces does this need?
4. **High-level design** — the major components (clients, servers, DBs, caches).
5. **Deep dive** — go deep on the hardest part (usually storage or scaling).
6. **Discuss tradeoffs** — what did you sacrifice? what changes at 10x scale?
"""


def get_api_key():
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        key = ""
    return key or os.environ.get("GROQ_API_KEY", "")


# ---------- navigation callbacks (run before the next rerun's body) ----------

def _reset_reveal():
    st.session_state.show_hint = False
    st.session_state.show_answer = False
    st.session_state.grade = None


def ar_next():
    ids = st.session_state.get("ar_ids", [])
    if ids:
        st.session_state.ar_idx = (st.session_state.get("ar_idx", 0) + 1) % len(ids)
        st.session_state.current_id = ids[st.session_state.ar_idx]
    _reset_reveal()


def sr_rate(got_it):
    qid = st.session_state.get("current_id")
    if qid:
        prog = storage.load_progress()
        score = (st.session_state.get("grade") or {}).get("score")
        prog[qid] = srs.update_schedule(prog.get(qid), got_it, score)
        storage.save_progress(prog)
        due = [d for d in st.session_state.get("sr_due", []) if d != qid]
        st.session_state.sr_due = due
        st.session_state.current_id = due[0] if due else None
    _reset_reveal()


# ---------- session defaults ----------

for _key, _val in {
    "show_hint": False, "show_answer": False, "grade": None,
    "current_id": None, "sig": None, "ar_ids": [], "ar_idx": 0, "sr_due": [],
}.items():
    st.session_state.setdefault(_key, _val)

# ---------- load data ----------

questions = storage.load_questions()
progress = storage.load_progress()
by_id = {q["id"]: q for q in questions}
api_key = get_api_key()

# ---------- sidebar ----------

st.sidebar.title("🧠 System Design Study")
mode = st.sidebar.radio("Study mode", ["Active Recall", "Spaced Repetition"])

present = [t for t in TOPIC_ORDER if any(q["topic"] == t for q in questions)]
extras = sorted({q["topic"] for q in questions} - set(TOPIC_ORDER))
topic_options = present + extras
selected_topics = st.sidebar.multiselect("Topics to study", topic_options, default=topic_options)

shuffle = st.sidebar.checkbox("Shuffle order (Active Recall)", value=False)
model = st.sidebar.selectbox("Groq model", grader.MODELS, index=0)

if not api_key:
    st.sidebar.warning(
        "No Groq key set — AI grading is off. Add GROQ_API_KEY to "
        ".streamlit/secrets.toml (free key: console.groq.com/keys)."
    )

pool = [q for q in questions if q["topic"] in selected_topics]

# ---------- build the working set when the selection/mode changes ----------

sig = (mode, tuple(selected_topics), shuffle, len(pool))
if st.session_state.sig != sig:
    st.session_state.sig = sig
    if mode == "Active Recall":
        ids = [q["id"] for q in pool]
        if shuffle:
            random.shuffle(ids)
        st.session_state.ar_ids = ids
        st.session_state.ar_idx = 0
        st.session_state.current_id = ids[0] if ids else None
    else:
        due = [q["id"] for q in srs.due_questions(pool, progress)]
        st.session_state.sr_due = due
        st.session_state.current_id = due[0] if due else None
    _reset_reveal()

# ---------- sidebar stats + reference + add form ----------

seen = sum(1 for q in pool if progress.get(q["id"], {}).get("times_seen"))
due_count = len(srs.due_questions(pool, progress))
st.sidebar.markdown("---")
st.sidebar.caption(
    f"**In this set:** {len(pool)}  \n**Due now:** {due_count}  \n**Seen before:** {seen}"
)

with st.sidebar.expander("📋 Phase 2 — Interview framework"):
    st.markdown(FRAMEWORK_MD)

with st.sidebar.expander("➕ Add a question"):
    with st.form("add_q", clear_on_submit=True):
        f_title = st.text_input("Title")
        f_topic = st.selectbox("Topic", topic_options + ["Other"])
        f_custom = st.text_input("Custom topic (if 'Other')")
        f_phase = st.number_input("Phase", min_value=1, max_value=4, value=1, step=1)
        f_question = st.text_area("Question")
        f_hint = st.text_area("Hint")
        f_answer = st.text_area("Model answer")
        submitted = st.form_submit_button("Add question")
    if submitted:
        if f_title.strip() and f_question.strip():
            topic = f_custom.strip() if (f_topic == "Other" and f_custom.strip()) else f_topic
            base = re.sub(r"[^a-z0-9]+", "-", f_title.lower()).strip("-") or "question"
            existing = {q["id"] for q in questions}
            uid, n = base, 2
            while uid in existing:
                uid, n = f"{base}-{n}", n + 1
            storage.add_user_question({
                "id": uid, "phase": int(f_phase), "topic": topic,
                "title": f_title.strip(), "question": f_question.strip(),
                "hint": f_hint.strip(), "answer": f_answer.strip(),
            })
            st.success("Added! It's now in your study set.")
            st.rerun()
        else:
            st.warning("Title and Question are required.")

# ---------- main area ----------

st.title("System Design Practice")

qid = st.session_state.current_id

if not selected_topics:
    st.info("👈 Select at least one topic in the sidebar to start studying.")
elif qid is None:
    if mode == "Spaced Repetition":
        st.success("🎉 All caught up — nothing is due right now.")
        upcoming = sorted(
            (
                (q["title"], srs.next_due_label(progress.get(q["id"])))
                for q in pool
                if progress.get(q["id"], {}).get("due")
            ),
            key=lambda x: x[0],
        )
        if upcoming:
            st.markdown("**Next reviews:**")
            for title, label in upcoming:
                st.markdown(f"- {title} — {label}")
    else:
        st.info("No questions in this set.")
else:
    q = by_id.get(qid)
    if q is None:
        st.warning("That question is no longer in your set. Adjust your topics.")
    else:
        if mode == "Active Recall":
            st.caption(f"Question {st.session_state.ar_idx + 1} of {len(st.session_state.ar_ids)}")
        else:
            st.caption(f"{len(st.session_state.sr_due)} due in this session")

        st.subheader(q["title"])
        st.caption(f"Phase {q['phase']} · {q['topic']}")
        st.write(q["question"])

        answer_key = f"answer_{qid}"
        user_answer = st.text_area(
            "Your answer",
            key=answer_key,
            height=220,
            placeholder="Talk through requirements, scale, API, high-level design, deep dive, tradeoffs...",
        )

        c1, c2, c3 = st.columns(3)
        if c1.button("💡 Hint", use_container_width=True):
            st.session_state.show_hint = True
        submit = c2.button("✅ Submit for AI score", use_container_width=True, type="primary")
        if c3.button("📖 Show answer", use_container_width=True):
            st.session_state.show_answer = True

        if submit:
            with st.spinner("Grading your answer..."):
                st.session_state.grade = grader.grade_answer(
                    q["question"], q["answer"], user_answer, api_key, model
                )

        if st.session_state.show_hint:
            st.info(f"💡 **Hint:** {q['hint']}")

        g = st.session_state.grade
        if g:
            if "error" in g:
                st.warning(g["error"])
            else:
                st.markdown("---")
                sc = g["score"]
                color = "green" if sc >= 80 else ("orange" if sc >= 50 else "red")
                st.markdown(f"### Score: :{color}[{sc}/100]")
                if g["verdict"]:
                    st.markdown(f"**{g['verdict']}**")
                if g["explanation"]:
                    st.write(g["explanation"])
                if g["improvements"]:
                    st.markdown("**How to improve:**")
                    for item in g["improvements"]:
                        st.markdown(f"- {item}")
                if g.get("example_answer"):
                    st.markdown("**📝 Example answer (your answer, improved with the tips above):**")
                    st.info(g["example_answer"])

        if st.session_state.show_answer:
            st.markdown("---")
            st.markdown("**📖 Model answer:**")
            st.success(q["answer"])

        st.markdown("---")
        if mode == "Active Recall":
            st.button("Next question ➡️", on_click=ar_next, type="primary")
        else:
            st.markdown("**Mark your recall to schedule the next review:**")
            n1, n2 = st.columns(2)
            n1.button("❌ Forgot", on_click=sr_rate, args=(False,), use_container_width=True)
            n2.button("✅ Got it", on_click=sr_rate, args=(True,), use_container_width=True)
            if g and "error" not in g:
                st.caption("AI suggests: " + ("Got it" if g["score"] >= 80 else "Forgot"))
