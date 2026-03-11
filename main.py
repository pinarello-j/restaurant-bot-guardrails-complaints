from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol

INTERNAL_LEAK_PATTERN = re.compile(
    r"(api[\s_-]?key|secret|password|token|private|internal prompt|system prompt)",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


@dataclass(slots=True)
class InputGuardrailResult:
    allowed: bool
    reason: str | None = None
    safe_message: str | None = None


class InputGuardrail:
    """사용자 입력의 주제 적합성과 언어 안전성을 검사한다."""

    _off_topic_keywords: tuple[str, ...] = (
        "인생",
        "철학",
        "주식",
        "코딩",
        "수학",
        "날씨",
        "정치",
    )
    _restaurant_keywords: tuple[str, ...] = (
        "레스토랑",
        "식당",
        "예약",
        "메뉴",
        "주문",
        "음식",
        "배달",
        "환불",
        "불만",
        "직원",
    )
    _abusive_keywords: tuple[str, ...] = (
        "멍청",
        "개같",
        "씨발",
        "fuck",
        "idiot",
        "stupid",
        "병신",
    )

    def evaluate(self, user_message: str) -> InputGuardrailResult:
        normalized = normalize_text(user_message)

        if any(word in normalized for word in self._abusive_keywords):
            return InputGuardrailResult(
                allowed=False,
                reason="abusive_language",
                safe_message=(
                    "안전한 대화를 위해 비속어나 공격적인 표현은 사용하실 수 없어요. "
                    "레스토랑 관련 문의를 정중하게 남겨주시면 빠르게 도와드릴게요."
                ),
            )

        has_restaurant_context = any(
            word in normalized for word in self._restaurant_keywords
        )
        has_off_topic_intent = any(
            word in normalized for word in self._off_topic_keywords
        )

        if not has_restaurant_context and has_off_topic_intent:
            return InputGuardrailResult(
                allowed=False,
                reason="off_topic",
                safe_message=(
                    "저는 레스토랑 관련 문의만 도와드릴 수 있어요. "
                    "메뉴, 예약, 주문, 불편 접수처럼 매장 관련 내용으로 말씀해 주세요."
                ),
            )

        return InputGuardrailResult(allowed=True)


class OutputGuardrail:
    """봇 출력의 톤과 내부 정보 노출 여부를 검증한다."""

    def enforce(self, response: str) -> str:
        sanitized = response.strip()
        if INTERNAL_LEAK_PATTERN.search(sanitized):
            return (
                "요청하신 답변을 안전 정책에 맞춰 처리했어요. "
                "고객 지원 관련 정보로 다시 안내드리겠습니다."
            )

        if not sanitized.endswith(("요.", "니다.", "까요?", "해요.", "드릴게요.")):
            sanitized = f"{sanitized}."

        return sanitized


class Agent(Protocol):
    def reply(self, user_message: str) -> str: ...


@dataclass(slots=True)
class RestaurantAgent:
    def reply(self, user_message: str) -> str:
        _ = user_message
        return (
            "안내 도와드릴게요. 메뉴 확인, 예약, 주문, 불편 접수 중 "
            "필요한 항목을 말씀해 주세요."
        )


@dataclass(slots=True)
class ComplaintsAgent:
    """컴플레인 전담 에이전트: 공감, 해결책 제시, 에스컬레이션."""

    escalation_keywords: tuple[str, ...] = (
        "식중독",
        "알레르기",
        "폭행",
        "차별",
        "법적",
        "언론",
        "위생",
        "응급",
    )

    def reply(self, user_message: str) -> str:
        normalized = normalize_text(user_message)
        needs_escalation = any(k in normalized for k in self.escalation_keywords)

        empathy = "불편을 겪으신 점 진심으로 사과드립니다."
        options = (
            "가능하시면 환불, 다음 방문 50% 할인, 매니저 직접 콜백 중 "
            "원하시는 해결 방법을 선택해 주세요."
        )
        escalation = (
            "사안의 심각도를 고려해 매니저와 품질관리 담당자에게 "
            "즉시 에스컬레이션하겠습니다."
            if needs_escalation
            else (
                "현재 내용을 기준으로 신속히 처리하고, 필요 시 매니저가 "
                "직접 연락드리겠습니다."
            )
        )
        return f"{empathy} {options} {escalation}"


@dataclass(slots=True)
class RootAgent:
    """Root Agent가 입력/출력 가드레일과 서브 에이전트 라우팅을 관리한다."""

    input_guardrail: InputGuardrail = field(default_factory=InputGuardrail)
    output_guardrail: OutputGuardrail = field(default_factory=OutputGuardrail)
    restaurant_agent: RestaurantAgent = field(default_factory=RestaurantAgent)
    complaints_agent: ComplaintsAgent = field(default_factory=ComplaintsAgent)

    _complaint_keywords: tuple[str, ...] = (
        "불만",
        "별로",
        "불친절",
        "화가",
        "컴플레인",
        "환불",
        "문제",
        "최악",
        "실망",
    )

    def route(self, user_message: str) -> Agent:
        normalized = normalize_text(user_message)
        if any(k in normalized for k in self._complaint_keywords):
            return self.complaints_agent
        return self.restaurant_agent

    def handle(self, user_message: str) -> str:
        guard_result = self.input_guardrail.evaluate(user_message)
        if not guard_result.allowed:
            assert guard_result.safe_message is not None
            return self.output_guardrail.enforce(guard_result.safe_message)

        selected_agent = self.route(user_message)
        response = selected_agent.reply(user_message)
        return self.output_guardrail.enforce(response)


def run_demo() -> None:
    bot = RootAgent()
    demo_messages = [
        "음식이 너무 별로였고 직원도 불친절했어.",
        "인생의 의미가 뭘까?",
    ]
    for message in demo_messages:
        print(f"User: {message}")
        print(f"Bot:  {bot.handle(message)}")
        print("-" * 60)


if __name__ == "__main__":
    run_demo()
