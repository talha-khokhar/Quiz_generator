import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq Free Tier • Model: openai/gpt-oss-20b")

# Get API key from environment or user input
api_key = os.getenv("GROQ_API_KEY", "").strip()
if not api_key:
    api_key = st.text_input(
        "Enter your Groq API Key (`gsk_...`)",
        type="password",
        help="Get a free key at console.groq.com/keys",
    ).strip()

with st.sidebar:
    st.header("Quiz Settings")
    topic = st.text_input("Topic", placeholder="e.g., Python Lists, World History, Photosynthesis")
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    model_name = st.selectbox(
        "Groq Model",
        ["openai/gpt-oss-20b", "openai/gpt-oss-120b"],
        index=0,
    )

def generate_quiz(client: Groq, model: str, quiz_topic: str, level: str, count: int) -> list[dict]:
    prompt = f"""Create a {level} multiple-choice quiz on "{quiz_topic}" with {count} questions.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Exact matching option string",
      "explanation": "Brief 1-2 sentence explanation"
    }}
  ]
}}"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a quiz generator. Output strictly valid JSON with no markdown fences or extra text.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content or "{}"
    data = json.loads(raw_content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid quiz structure.")
    return questions

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please provide a valid `GROQ_API_KEY` first.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                groq_client = Groq(api_key=api_key)
                st.session_state["quiz"] = generate_quiz(
                    groq_client, model_name, topic.strip(), difficulty, num_questions
                )
                st.session_state["submitted"] = False
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if "quiz" in st.session_state:
    quiz = st.session_state["quiz"]
    st.divider()
    user_answers = {}

    for idx, q in enumerate(quiz):
        st.subheader(f"Q{idx + 1}. {q['question']}")
        user_answers[idx] = st.radio(
            "Choose an answer:",
            q["options"],
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Quiz"):
        st.session_state["submitted"] = True

    if st.session_state.get("submitted"):
        score = 0
        st.divider()
        st.header("Results")
        for idx, q in enumerate(quiz):
            chosen = st.session_state.get(f"q_{idx}")
            correct = q["answer"]
            is_correct = chosen == correct
            if is_correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct! ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {chosen or 'None'} | Correct: {correct}")
            if q.get("explanation"):
                st.caption(f"Explanation: {q['explanation']}")
        st.metric("Final Score", f"{score} / {len(quiz)}")