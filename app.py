import streamlit as st
from openai import OpenAI
import json, os, uuid

# True  = save chats to chats.json (use on your own computer)
# False = chats stay private per visitor (use when deployed)
PERSIST = False

st.set_page_config(page_title="AI Chatbot", page_icon="🤖", layout="centered")
st.title("🤖 Simple AI Chatbot")

client = OpenAI(
    api_key=st.secrets["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
)

# Uses faq.txt if it exists (for the university chatbot)
SYSTEM_PROMPT = "You are a helpful assistant."
if os.path.exists("faq.txt"):
    with open("faq.txt", encoding="utf-8") as f:
        SYSTEM_PROMPT = (
            "You are the virtual assistant for Niger Delta University. "
            "Answer using ONLY the information below. If the answer is not "
            "there, say you don't know and suggest contacting the relevant "
            "university office. Keep answers short and friendly.\n\n" + f.read()
        )

CHATS_FILE = "chats.json"


def load_chats():
    if not PERSIST:
        return {}
    if os.path.exists(CHATS_FILE):
        with open(CHATS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_chats():
    if not PERSIST:
        return
    with open(CHATS_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.chats, f, ensure_ascii=False, indent=2)


def new_chat():
    chat_id = str(uuid.uuid4())
    st.session_state.chats[chat_id] = {"title": "New chat", "messages": []}
    st.session_state.current = chat_id


if "chats" not in st.session_state:
    st.session_state.chats = load_chats()
if "current" not in st.session_state:
    st.session_state.current = None

# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    model = st.selectbox("Model", [
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
    ])
    temperature = st.slider("Creativity", 0.0, 1.5, 0.7, 0.1)

    st.divider()
    if st.button("➕ New chat", use_container_width=True):
        st.session_state.current = None
        st.rerun()

    st.subheader("History")
    for cid, chat in reversed(list(st.session_state.chats.items())):
        col1, col2 = st.columns([5, 1])
        is_open = cid == st.session_state.current
        if col1.button(
            chat["title"],
            key=f"open_{cid}",
            use_container_width=True,
            type="primary" if is_open else "secondary",
        ):
            st.session_state.current = cid
            st.rerun()
        if col2.button("🗑️", key=f"del_{cid}"):
            del st.session_state.chats[cid]
            if st.session_state.current == cid:
                st.session_state.current = None
            save_chats()
            st.rerun()

# ---------- Show current chat ----------
current = st.session_state.current
messages = st.session_state.chats[current]["messages"] if current else []

with st.chat_message("assistant"):
    st.markdown("Hello! How can I help you today?")

for m in messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# ---------- New message ----------
if prompt := st.chat_input("Type your message..."):
    if st.session_state.current is None:
        new_chat()
    chat = st.session_state.chats[st.session_state.current]

    if not chat["messages"]:
        chat["title"] = prompt[:30] + ("…" if len(prompt) > 30 else "")

    chat["messages"].append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    success = False
    with st.chat_message("assistant"):
        try:
            stream = client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}]
                + chat["messages"],
                stream=True,
            )
            response = st.write_stream(stream)
            chat["messages"].append({"role": "assistant", "content": response})
            success = True
        except Exception as e:
            st.error(f"Error: {e}")

    save_chats()
    if success:
        st.rerun()  # refreshes the History list