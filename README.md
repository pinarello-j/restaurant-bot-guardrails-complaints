# Restaurant Bot: Guardrails & Complaints

입력/출력 가드레일과 컴플레인 전담 에이전트를 포함한 레스토랑 챗봇 예제입니다.

## 구현 요약

- Root-Sub Agent 패턴
  - `RootAgent`: 입력/출력 가드레일 적용 + 라우팅 담당
  - `RestaurantAgent`: 일반 레스토랑 문의 담당
  - `ComplaintsAgent`: 불만 처리 담당(공감, 해결책 제시, 에스컬레이션)
- Input Guardrails
  - 레스토랑과 무관한 주제 차단
  - 비속어/공격적 언어 차단
- Output Guardrails
  - 내부 정보(`api key`, `token`, `password` 등) 노출 방지
  - 응답 톤 정돈(전문적/정중한 형태 유지)

## 실행

```bash
uv sync
uv run python main.py
```

## Streamlit 실행

```bash
uv sync
uv run streamlit run streamlit_app.py
```

- Streamlit Cloud 배포 시 App file 경로를 `streamlit_app.py`로 지정하세요.
- 로컬 비밀키는 `.streamlit/secrets.toml`에 저장하고 Git에는 커밋하지 마세요.

## 테스트 및 검수

```bash
uv run pytest
uv run ruff check .
uv run black --check .
uv run mypy .
```
