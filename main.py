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

    def enforce(self, response: str) -> tuple[str, bool]:
        sanitized = response.strip()
        if INTERNAL_LEAK_PATTERN.search(sanitized):
            return (
                (
                    "요청하신 답변을 안전 정책에 맞춰 처리했어요. "
                    "고객 지원 관련 정보로 다시 안내드리겠습니다."
                ),
                True,
            )

        if not sanitized.endswith(("요.", "니다.", "까요?", "해요.", "드릴게요.")):
            sanitized = f"{sanitized}."

        return sanitized, False


@dataclass(slots=True)
class ConversationMemory:
    """세션 내 대화 맥락을 저장한다."""

    last_intent: str | None = None
    party_size: str | None = None
    visit_time: str | None = None
    visit_date: str | None = None

    def update_from_user(self, user_message: str) -> None:
        people_match = re.search(r"(\d+)\s*명", user_message)
        if people_match:
            self.party_size = people_match.group(1)

        time_match = re.search(r"(\d{1,2}\s*시(?:\s*\d{1,2}\s*분)?)", user_message)
        if time_match:
            self.visit_time = re.sub(r"\s+", " ", time_match.group(1)).strip()

        date_match = re.search(
            r"(\d{1,2}\s*월\s*\d{1,2}\s*일|오늘|내일|모레)", user_message
        )
        if date_match:
            self.visit_date = re.sub(r"\s+", " ", date_match.group(1)).strip()


@dataclass(slots=True)
class RoutedIntent:
    intent: str
    agent_name: str


@dataclass(slots=True)
class BotResponse:
    content: str
    active_agent: str
    handoff_path: tuple[str, ...]


class Agent(Protocol):
    name: str

    def reply(self, user_message: str, memory: ConversationMemory) -> str: ...


@dataclass(slots=True)
class MenuAgent:
    name: str = "MenuAgent"

    menu_keywords: tuple[str, ...] = ("메뉴", "추천", "가격", "시그니처")

    def reply(self, user_message: str, memory: ConversationMemory) -> str:
        _ = memory
        normalized = normalize_text(user_message)

        if any(k in normalized for k in self.menu_keywords):
            return (
                "대표 메뉴는 트러플 크림 파스타, 스테이크, 시그니처 샐러드예요. "
                "원하시는 스타일(한식/양식/가벼운 식사)을 알려주시면 "
                "더 맞춤 추천드릴게요."
            )

        if any(k in normalized for k in ("영업시간", "오픈", "마감", "몇 시")):
            return (
                "영업시간은 매일 오전 11시부터 오후 10시까지예요. "
                "라스트 오더는 오후 9시 30분입니다."
            )

        if any(k in normalized for k in ("위치", "주소", "주차", "어디")):
            return (
                "매장 위치 안내 도와드릴게요. 방문하실 지점명을 알려주시면 "
                "정확한 주소와 주차 가능 여부를 함께 안내해 드릴게요."
            )

        return (
            "메뉴 안내 도와드릴게요. 원하는 음식 스타일이나 알레르기 정보를 "
            "알려주시면 더 정확히 추천드릴 수 있어요."
        )


@dataclass(slots=True)
class OrderAgent:
    name: str = "OrderAgent"

    def reply(self, user_message: str, memory: ConversationMemory) -> str:
        _ = (user_message, memory)
        return (
            "주문/배달 안내 도와드릴게요. 매장 식사, 포장, 배달 중 원하시는 "
            "방식을 알려주시면 결제 방법과 예상 소요 시간을 안내해 드릴게요."
        )


@dataclass(slots=True)
class ReservationAgent:
    name: str = "ReservationAgent"

    def reply(self, user_message: str, memory: ConversationMemory) -> str:
        _ = user_message
        missing_fields: list[str] = []

        if memory.visit_date is None:
            missing_fields.append("방문 날짜")
        if memory.visit_time is None:
            missing_fields.append("방문 시간")
        if memory.party_size is None:
            missing_fields.append("인원")

        if missing_fields:
            missing_text = ", ".join(missing_fields)
            return (
                "예약 도와드릴게요. "
                f"{missing_text} 정보를 알려주시면 바로 접수해 드릴게요."
            )

        return (
            "확인했어요. "
            f"{memory.visit_date} {memory.visit_time}, {memory.party_size}명으로 "
            "예약 요청 접수할게요. 좌석 선호(창가/조용한 자리)도 알려주세요."
        )


@dataclass(slots=True)
class ComplaintsAgent:
    """컴플레인 전담 에이전트: 공감, 해결책 제시, 에스컬레이션."""

    name: str = "ComplaintsAgent"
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

    def reply(self, user_message: str, memory: ConversationMemory) -> str:
        _ = memory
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
class TriageAgent:
    """사용자 요청을 하위 에이전트로 라우팅한다."""

    name: str = "TriageAgent"
    complaints_keywords: tuple[str, ...] = (
        "불만",
        "별로",
        "불친절",
        "화가",
        "컴플레인",
        "환불",
        "문제",
        "최악",
        "실망",
        "식중독",
        "알레르기",
        "폭행",
        "차별",
        "법적",
        "언론",
        "위생",
        "응급",
    )
    reservation_keywords: tuple[str, ...] = ("예약", "자리", "테이블", "방문")
    order_keywords: tuple[str, ...] = ("주문", "배달", "포장", "결제")

    def route(self, user_message: str) -> RoutedIntent:
        normalized = normalize_text(user_message)
        if any(k in normalized for k in self.complaints_keywords):
            return RoutedIntent(intent="complaints", agent_name="ComplaintsAgent")
        if any(k in normalized for k in self.reservation_keywords):
            return RoutedIntent(intent="reservation", agent_name="ReservationAgent")
        if any(k in normalized for k in self.order_keywords):
            return RoutedIntent(intent="order", agent_name="OrderAgent")
        return RoutedIntent(intent="menu", agent_name="MenuAgent")


@dataclass(slots=True)
class RootAgent:
    """Root Agent가 가드레일과 Triage/Handoff를 오케스트레이션한다."""

    input_guardrail: InputGuardrail = field(default_factory=InputGuardrail)
    output_guardrail: OutputGuardrail = field(default_factory=OutputGuardrail)
    triage_agent: TriageAgent = field(default_factory=TriageAgent)
    menu_agent: MenuAgent = field(default_factory=MenuAgent)
    order_agent: OrderAgent = field(default_factory=OrderAgent)
    reservation_agent: ReservationAgent = field(default_factory=ReservationAgent)
    complaints_agent: ComplaintsAgent = field(default_factory=ComplaintsAgent)
    memory: ConversationMemory = field(default_factory=ConversationMemory)

    def _resolve_agent(self, routed: RoutedIntent) -> Agent:
        if routed.intent == "complaints":
            return self.complaints_agent
        if routed.intent == "reservation":
            return self.reservation_agent
        if routed.intent == "order":
            return self.order_agent
        return self.menu_agent

    def handle_with_trace(self, user_message: str) -> BotResponse:
        guard_result = self.input_guardrail.evaluate(user_message)
        if not guard_result.allowed:
            assert guard_result.safe_message is not None
            sanitized, _ = self.output_guardrail.enforce(guard_result.safe_message)
            return BotResponse(
                content=sanitized,
                active_agent="InputGuardrail",
                handoff_path=("RootAgent", "InputGuardrail"),
            )

        # Guardrail을 통과한 입력만 세션 메모리에 반영한다.
        self.memory.update_from_user(user_message)
        routed = self.triage_agent.route(user_message)
        self.memory.last_intent = routed.intent
        selected_agent = self._resolve_agent(routed)

        response = selected_agent.reply(user_message, self.memory)
        sanitized, output_intervened = self.output_guardrail.enforce(response)
        if output_intervened:
            return BotResponse(
                content=sanitized,
                active_agent="OutputGuardrail",
                handoff_path=(
                    "RootAgent",
                    "TriageAgent",
                    selected_agent.name,
                    "OutputGuardrail",
                ),
            )
        return BotResponse(
            content=sanitized,
            active_agent=selected_agent.name,
            handoff_path=("RootAgent", "TriageAgent", selected_agent.name),
        )

    def handle(self, user_message: str) -> str:
        return self.handle_with_trace(user_message).content


def run_demo() -> None:
    bot = RootAgent()
    demo_messages = [
        "음식이 너무 별로였고 직원도 불친절했어.",
        "인생의 의미가 뭘까?",
    ]
    for message in demo_messages:
        traced = bot.handle_with_trace(message)
        print(f"User: {message}")
        print(f"Handoff: {' -> '.join(traced.handoff_path)}")
        print(f"Agent: {traced.active_agent}")
        print(f"Bot:  {traced.content}")
        print("-" * 60)


if __name__ == "__main__":
    run_demo()
