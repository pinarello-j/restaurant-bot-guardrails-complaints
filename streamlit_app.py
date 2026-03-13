from __future__ import annotations

import streamlit as st

from main import RootAgent

st.set_page_config(
    page_title="Restaurant Bot: Guardrails & Complaints",
    page_icon="🍽️",
    layout="centered",
)

st.title("Restaurant Bot: Guardrails & Complaints")
st.caption("입력/출력 Guardrails + Complaints Agent 데모")

if "bot" not in st.session_state:
    st.session_state.bot = RootAgent()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "안녕하세요. 레스토랑 문의를 도와드릴게요. "
                "메뉴, 예약, 주문, 불편 접수 중 필요한 내용을 말씀해 주세요."
            ),
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("메시지를 입력하세요"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    response = st.session_state.bot.handle(prompt)
    st.session_state.messages.append({"role": "assistant", "content": response})

    with st.chat_message("assistant"):
        st.markdown(response)
