from __future__ import annotations

import streamlit as st

from main import RootAgent

st.set_page_config(
    page_title="Restaurant Bot: Guardrails & Complaints",
    page_icon="🍽️",
    layout="centered",
)

st.title("Restaurant Bot: Guardrails & Complaints")
st.caption("Triage/Handoff + Input/Output Guardrails + Session Memory 데모")

if "bot" not in st.session_state:
    st.session_state.bot = RootAgent()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "agent": "RootAgent",
            "handoff": "RootAgent",
            "content": (
                "안녕하세요. 레스토랑 문의를 도와드릴게요. "
                "메뉴, 예약, 주문, 불편 접수 중 필요한 내용을 말씀해 주세요."
            ),
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            st.caption(
                f"응답 에이전트: `{message['agent']}` | Handoff: `{message['handoff']}`"
            )
        st.markdown(message["content"])

with st.sidebar:
    st.subheader("세션 메모리")
    memory = st.session_state.bot.memory
    st.write(
        {
            "last_intent": memory.last_intent,
            "visit_date": memory.visit_date,
            "visit_time": memory.visit_time,
            "party_size": memory.party_size,
        }
    )

if prompt := st.chat_input("메시지를 입력하세요"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    traced = st.session_state.bot.handle_with_trace(prompt)
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": traced.content,
            "agent": traced.active_agent,
            "handoff": " -> ".join(traced.handoff_path),
        }
    )

    with st.chat_message("assistant"):
        st.caption(
            f"응답 에이전트: `{traced.active_agent}` | "
            f"Handoff: `{' -> '.join(traced.handoff_path)}`"
        )
        st.markdown(traced.content)
