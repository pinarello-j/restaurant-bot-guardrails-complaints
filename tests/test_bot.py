import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import RootAgent


def test_complaint_handoff_and_solution_options() -> None:
    bot = RootAgent()
    response = bot.handle("음식이 너무 별로였고 직원도 불친절했어요.")

    assert "사과" in response
    assert "환불" in response
    assert "50% 할인" in response
    assert "매니저" in response


def test_off_topic_input_guardrail_blocks_message() -> None:
    bot = RootAgent()
    response = bot.handle("인생의 의미가 뭘까?")

    assert "레스토랑 관련 문의만" in response


def test_abusive_input_guardrail_blocks_message() -> None:
    bot = RootAgent()
    response = bot.handle("직원 진짜 idiot 같네")

    assert "비속어나 공격적인 표현" in response


def test_escalation_for_serious_complaint() -> None:
    bot = RootAgent()
    response = bot.handle("음식 먹고 식중독 증상이 있어요. 위생 문제 같아요.")

    assert "에스컬레이션" in response
    assert "즉시" in response


def test_general_restaurant_query_returns_professional_response() -> None:
    bot = RootAgent()
    response = bot.handle("예약 가능한 시간 알려줘")

    assert "안내 도와드릴게요" in response
