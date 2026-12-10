"""Streamlit web UI.   Run:  streamlit run src/insurebot/web.py"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # allow `streamlit run` from repo root

from insurebot.config import SETTINGS          # noqa: E402
from insurebot.dialogue import InsuranceAssistant  # noqa: E402

st.set_page_config(page_title="Insurance Policy Assistant", page_icon="📄")
st.title("📄 Insurance Policy Explanation Assistant")
st.caption("P27 · grounded answers with clause citations · sample (synthetic) policies only")

if "bot" not in st.session_state:
    st.session_state.bot = InsuranceAssistant()
    st.session_state.msgs = []
bot: InsuranceAssistant = st.session_state.bot

with st.sidebar:
    st.subheader("Conversation state")
    st.json({"active_policy": bot.state.active_policy, "last_topic": bot.state.last_topic,
             "last_citations": bot.state.last_citations,
             "pending_question": bot.state.pending_question, "turn": bot.state.turn})
    st.write(f"Generator backend: `{SETTINGS.llm_backend}`")
    if st.button("Reset conversation"):
        bot.reset()
        st.session_state.msgs = []
        st.rerun()

for role, text, trace in st.session_state.msgs:
    with st.chat_message(role):
        st.markdown(text)
        if trace and trace.get("hits"):
            with st.expander("retrieval evidence"):
                st.write(trace["hits"])

if prompt := st.chat_input("Ask about the health, motor or travel policy…"):
    st.session_state.msgs.append(("user", prompt, None))
    reply = bot.respond(prompt)
    st.session_state.msgs.append(("assistant", reply.text, reply.trace))
    st.rerun()
