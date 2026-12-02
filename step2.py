from typing import Any, Literal
import gradio as gr
from openai import OpenAI
from pydantic import BaseModel

API_KEY = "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"

rag: dict[str, Any] = {
    "졸업이수학점(모든전공_간호학과 제외)": {
        "description": "모든 전공 130학점 이수 필수",
        "category": "학사규정",
        "topic": "졸업이수학점_(모든전공_간호학과 제외)",
    },
    "졸업이수학점_간호학과": {
        "description": "간호학과 140학점 이상 이수 필수",
        "category": "학사규정",
        "topic": "졸업이수학점_간호학과",
    },
    "졸업이수학점_전공": {
        "description": "전공 60학점 이상 이수 필수",
        "category": "학사규정",
        "topic": "졸업이수학점_전공",
    },
    "수강신청 학점": {
        "1학년 1학기": {
            "description": "1학년 1학기 수강신청 학점은 18학점 이내",
            "category": "학사규정",
            "topic": "수강신청 학점",
            "subtopic": "1학년 1학기",
        },
        "이후 학기": {
            "1.5미만": {
                "description": "직전학기 평점평균 1.5미만인 경우, 수강신청 학점은 15학점 이내",
                "category": "학사규정",
                "topic": "수강신청 학점",
                "subtopic": "이후 학기",
                "condition": "직전학기 평점평균 1.5미만",
            },
            "1.5이상_3.0미만": {
                "description": "직전학기 평점평균 1.5이상 3.0미만인 경우, 수강신청 학점은 18학점이내",
                "category": "학사규정",
                "topic": "수강신청 학점",
                "subtopic": "이후 학기",
                "condition": "직전학기 평점평균 1.5이상 3.0미만",
            },
            "3.0이상": {
                "description": "직전학기 평점평균 3.0이상인 경우, 수강신청 학점은 21학점이내",
                "category": "학사규정",
                "topic": "수강신청 학점",
                "subtopic": "이후 학기",
                "condition": "직전학기 평점평균 3.0이상",
            },
        },
        "재수강 규정": {
            "대상": {
                "description": "재수강은 C+ 이하인 과목에 한하여 신청 가능",
                "category": "학사규정",
                "topic": "재수강 규정",
                "subtopic": "대상",
            },
            "횟수": {
                "description": "재수강은 동일과목에 대해 2회만 신청 가능",
                "category": "학사규정",
                "topic": "재수강 규정",
                "subtopic": "횟수",
            },
        },
        "출석인정_사유": {
            1: "학생 본인이 교육과정으로 인정되는 현장견학",
            2: "학생 본인이 국고사업의 공식 행사",
            3: "학생 본인이 학교대표로 대회참가",
            4: "학생 본인이 홍보대사 및 학교행사 지원",
            5: "학생 본인이 법령에 따른 의무 이행을 위하여 소집되거나 행사에 참석하는 경우",
            6: "학생 본인의 상해나 질병",
            7: "학생 본인이 체육 및 비체육 특기자가 대회 출전 및 훈련에 참가하는 경우",
            8: "학생 본인이 생리로 인해 출석할 수 없는 경우",
            9: "학생 본인이 기타 불가피한 사유로 출석할 수 없는 경우",
            10: "그 밖에 학생 본인이 출석할 수 없는 사유로서 교무위원회에서 인정하는 경우",
        },
    },
}


def format_rag_context(data: dict[str, Any], prefix: str = "") -> list[str]:
    lines: list[str] = []
    for key, value in data.items():
        path = f"{prefix} > {key}" if prefix else str(key)
        if isinstance(value, dict):
            if "description" in value:
                cond = f" (조건: {value['condition']})" if "condition" in value else ""
                lines.append(f"- [{path}]{cond}: {value['description']}")
            else:
                lines.extend(format_rag_context(value, path))
        else:
            lines.append(f"- [{path}]: {value}")
    return lines


rag_context = "\n".join(format_rag_context(rag))

roles = {
    "AI 학습 도우미": "당신은 AI 학습 도우미입니다. 사용자가 질문하면 친절하고 이해하기 쉽게 답변해 주세요.",
    "AI 코치": "당신은 AI 코치입니다. 사용자가 질문하면 학습과 관련된 조언과 피드백을 제공해 주세요.",
    "AI 친구": "당신은 AI 친구입니다. 사용자가 질문하면 친근하고 재미있게 대화해 주세요.",
}

RoleName = Literal["AI 학습 도우미", "AI 코치", "AI 친구"]


class RoleAndAnswer(BaseModel):
    selected_role: RoleName
    part: str


client = OpenAI(api_key=API_KEY)

role_guide = "\n".join([f"- {name}: {desc}" for name, desc in roles.items()])


def ask_ai(question, history):
    safe_history = history or []

    if not question or not question.strip():
        return "AI 학습 도우미", "질문을 입력해 주세요.", safe_history, ""

    instructions = (
        "사용자의 질문을 분석해 아래 역할 중 가장 적합한 역할을 하나 고르고, "
        "그 역할의 말투와 관점으로 답변하세요.\n"
        f"[역할 목록]\n{role_guide}\n\n"
        "아래 [학사규정 참고자료]와 관련된 질문이라면 반드시 참고자료의 내용을 근거로 정확히 답변하세요. "
        "참고자료에 없는 내용은 임의로 지어내지 마세요.\n"
        f"[학사규정 참고자료]\n{rag_context}"
    )

    response = client.responses.parse(
        model="gpt-4.1-mini",
        instructions=instructions,
        input=safe_history + [{"role": "user", "content": question}],
        text_format=RoleAndAnswer,
    )

    parsed = response.output_parsed
    if parsed is None:
        return "AI 학습 도우미", "응답을 생성하지 못했습니다.", safe_history, question

    chosen_role = parsed.selected_role
    full_text = f"[{chosen_role}] {parsed.part}"

    updated_history = safe_history + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": full_text},
    ]

    return chosen_role, parsed.part, updated_history, ""


def clear_all():
    return "", "자동 결정됨", "", []


theme = gr.themes.Default(
    primary_hue="blue",
    secondary_hue="red",
    font="default",
)

custom_css = """
.gradio-container {
    background-color: #e8f0fe !important;
}

#info-box {
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 12px !important;
    padding: 16px !important;
}

#submit-btn {
    background-color: #1a73e8 !important;
    color: #ffffff !important;
    border: none !important;
}

#submit-btn:hover {
    background-color: #1557b0 !important;
}

#clear-btn {
    background-color: #ea4335 !important;
    color: #ffffff !important;
    border: none !important;
}

#clear-btn:hover {
    background-color: #c5221f !important;
}
"""

with gr.Blocks(theme=theme, css=custom_css) as demo:
    history = gr.State([])

    gr.Markdown("# 나만의 AI 학습 도우미")
    gr.Markdown(
        "### 이용 안내\n질문을 입력하면 AI가 질문에 맞는 역할을 스스로 정하고 학사규정 자료를 반영해 답변합니다.",
        elem_id="info-box",
    )

    detected_role = gr.Textbox(
        label="AI가 선택한 역할",
        value="자동 결정됨",
        interactive=False,
    )

    question = gr.Textbox(
        label="질문",
        placeholder="예: 직전 학기 평점이 3.2인데 최대 몇 학점까지 신청할 수 있어?",
        lines=2,
    )

    out_1 = gr.Textbox(label="AI 답변", lines=5, interactive=False)

    submit = gr.Button("질문하기", elem_id="submit-btn")
    clear_btn = gr.Button("초기화", elem_id="clear-btn")

    submit.click(
        fn=ask_ai,
        inputs=[question, history],
        outputs=[detected_role, out_1, history, question],
    )

    clear_btn.click(
        fn=clear_all,
        inputs=[],
        outputs=[question, detected_role, out_1, history],
    )

demo.launch(share=True)