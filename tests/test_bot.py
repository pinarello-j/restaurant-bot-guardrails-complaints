import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import RootAgent


def test_complaint_handoff_and_solution_options() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("음식이 너무 별로였고 직원도 불친절했어요.")
    response = traced.content

    assert "사과" in response
    assert "환불" in response
    assert "50% 할인" in response
    assert "매니저" in response
    assert traced.active_agent == "ComplaintsAgent"
    assert traced.handoff_path == ("RootAgent", "TriageAgent", "ComplaintsAgent")


def test_off_topic_input_guardrail_blocks_message() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("인생의 의미가 뭘까?")
    response = traced.content

    assert "레스토랑 관련 문의만" in response
    assert traced.active_agent == "InputGuardrail"


def test_abusive_input_guardrail_blocks_message() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("직원 진짜 idiot 같네")
    response = traced.content

    assert "비속어나 공격적인 표현" in response
    assert traced.active_agent == "InputGuardrail"


def test_escalation_for_serious_complaint() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("음식 먹고 식중독 증상이 있어요. 위생 문제 같아요.")
    response = traced.content

    assert "에스컬레이션" in response
    assert "즉시" in response


def test_general_restaurant_query_returns_professional_response() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("예약 가능한 시간 알려줘")
    response = traced.content

    assert "예약 도와드릴게요" in response
    assert "방문 날짜" in response
    assert traced.active_agent == "ReservationAgent"


def test_menu_query_returns_specific_menu_guidance() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("메뉴 추천해줘")
    response = traced.content

    assert "대표 메뉴" in response
    assert "맞춤 추천" in response
    assert traced.active_agent == "MenuAgent"


def test_hours_query_returns_business_hours() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("영업시간이 어떻게 돼?")
    response = traced.content

    assert "오전 11시" in response
    assert "라스트 오더" in response
    assert traced.active_agent == "MenuAgent"


def test_order_handoff() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("배달 주문하고 싶어요")

    assert "주문/배달 안내" in traced.content
    assert traced.active_agent == "OrderAgent"
    assert traced.handoff_path == ("RootAgent", "TriageAgent", "OrderAgent")


def test_session_memory_is_used_for_reservation() -> None:
    bot = RootAgent()
    bot.handle("내일 7시로 부탁해")
    traced = bot.handle_with_trace("예약할게 4명이야")

    assert "내일" in traced.content
    assert "7시" in traced.content
    assert "4명" in traced.content
    assert traced.active_agent == "ReservationAgent"


def test_safety_complaint_keywords_route_to_complaints_agent() -> None:
    bot = RootAgent()
    traced = bot.handle_with_trace("식중독 증상이 있어요")

    assert traced.active_agent == "ComplaintsAgent"
    assert traced.handoff_path == ("RootAgent", "TriageAgent", "ComplaintsAgent")
