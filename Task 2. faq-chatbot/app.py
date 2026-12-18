from pathlib import Path

import pandas as pd
import streamlit as st
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# -----------------------------
# Page configuration
# -----------------------------
st.set_page_config(
    page_title="College FAQ Chatbot",
    page_icon="💬",
    layout="centered"
)

st.title("💬 College FAQ Chatbot")
st.caption(
    "Ask questions about admissions, courses, fees, facilities and student services."
)


# -----------------------------
# Load FAQ dataset
# -----------------------------
@st.cache_data
def load_faq_data():
    csv_path = Path(__file__).parent / "faq_data.csv"

    if not csv_path.exists():
        raise FileNotFoundError(
            "faq_data.csv was not found. Keep it in the same folder as app.py."
        )

    data = pd.read_csv(csv_path)

    if not {"question", "answer"}.issubset(data.columns):
        raise ValueError(
            "The CSV must contain columns named 'question' and 'answer'."
        )

    data = data.dropna(subset=["question", "answer"]).copy()
    data["question"] = data["question"].astype(str).str.strip()
    data["answer"] = data["answer"].astype(str).str.strip()
    data = data[
        (data["question"] != "") & (data["answer"] != "")
    ].reset_index(drop=True)

    if data.empty:
        raise ValueError("The FAQ dataset is empty.")

    return data


# -----------------------------
# Load pretrained semantic model
# -----------------------------
@st.cache_resource
def load_semantic_model():
    # Downloads the pretrained model on first run, then reuses the local cache.
    return SentenceTransformer("all-MiniLM-L6-v2")


# -----------------------------
# Convert FAQ questions into embeddings
# -----------------------------
@st.cache_resource
def create_faq_embeddings(_model, questions):
    return _model.encode(
        list(questions),
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    )


try:
    faq_data = load_faq_data()
    model = load_semantic_model()

    faq_questions = tuple(faq_data["question"].tolist())
    faq_answers = faq_data["answer"].tolist()

    faq_embeddings = create_faq_embeddings(model, faq_questions)

except Exception as error:
    st.error(f"Could not initialize the chatbot: {error}")
    st.info(
        "The first run needs an internet connection to download the pretrained "
        "Sentence Transformer model. Check your connection and try again."
    )
    st.stop()


# -----------------------------
# Find the most semantically similar FAQ
# -----------------------------
def get_response(user_question):
    user_question = user_question.strip()

    if not user_question:
        return {
            "answer": "Please enter a question.",
            "matched_question": None,
            "score": 0.0,
            "found": False,
        }

    query_embedding = model.encode(
        [user_question],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    # Normalized embeddings allow cosine similarity to compare sentence meaning.
    scores = cosine_similarity(
        query_embedding,
        faq_embeddings
    ).flatten()

    best_index = int(scores.argmax())
    best_score = float(scores[best_index])

    # Starting threshold; evaluate with your own test questions and tune if needed.
    similarity_threshold = 0.40

    if best_score < similarity_threshold:
        return {
            "answer": (
                "Sorry, I couldn't find a sufficiently relevant answer in my "
                "FAQ database. Try rephrasing your question or contact the "
                "college office."
            ),
            "matched_question": faq_questions[best_index],
            "score": best_score,
            "found": False,
        }

    return {
        "answer": faq_answers[best_index],
        "matched_question": faq_questions[best_index],
        "score": best_score,
        "found": True,
    }


# -----------------------------
# Chat interface
# -----------------------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! I'm the College FAQ Chatbot. "
                "What would you like to know?"
            ),
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

        if message.get("details"):
            with st.expander("How I matched your question"):
                st.write(
                    f"Closest stored question: "
                    f"{message['details']['matched_question']}"
                )
                st.write(
                    f"Cosine similarity: {message['details']['score']:.3f}"
                )


user_input = st.chat_input("Type your question here...")

if user_input:
    st.session_state.messages.append(
        {"role": "user", "content": user_input}
    )

    with st.chat_message("user"):
        st.write(user_input)

    result = get_response(user_input)

    assistant_message = {
        "role": "assistant",
        "content": result["answer"],
        "details": {
            "matched_question": (
                result["matched_question"] or "No FAQ matched"
            ),
            "score": result["score"],
        },
    }

    st.session_state.messages.append(assistant_message)

    with st.chat_message("assistant"):
        st.write(result["answer"])

        with st.expander("How I matched your question"):
            st.write(
                f"Closest stored question: "
                f"{assistant_message['details']['matched_question']}"
            )
            st.write(f"Cosine similarity: {result['score']:.3f}")


# -----------------------------
# Sidebar
# -----------------------------
with st.sidebar:
    st.header("About this chatbot")
    st.write(
        "This is a semantic, retrieval-based FAQ chatbot. "
        "It uses a pretrained Sentence Transformer to create sentence "
        "embeddings and cosine similarity to find the closest FAQ."
    )
    st.metric("Question variations", len(faq_data))
    st.caption("The pretrained model is not trained on your FAQ dataset.")

    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hello! I'm the College FAQ Chatbot. "
                    "What would you like to know?"
                ),
            }
        ]
        st.rerun()
