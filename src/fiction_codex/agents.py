from typing import Protocol

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    agent_name: str
    task: str
    chapter: int | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class AgentResult(BaseModel):
    text: str
    score: int = 90
    metadata: dict[str, object] = Field(default_factory=dict)


class AgentBackend(Protocol):
    def complete(self, request: AgentRequest) -> AgentResult:
        ...


class DeterministicAgentBackend:
    def complete(self, request: AgentRequest) -> AgentResult:
        book_title = str(request.metadata.get("book_title", "未命名小说"))
        chapter_value = request.metadata.get("chapter_number", request.chapter)
        chapter_number = int(chapter_value or 0)
        chapter_label = f"第{chapter_number:03d}章"
        title = str(request.metadata.get("chapter_title", chapter_label))
        target_chars = int(request.metadata.get("target_chars") or 1500)
        max_chars = int(request.metadata.get("chapter_max_chars") or 2500)
        desired_chars = min(target_chars, max_chars)
        text_seed = "\n".join(
            [
                "晨雾压在城墙上，铜铃在风里轻轻作响。",
                "主角沿着青石路前行，把昨夜留下的疑问一一记在心中。",
                "这一章里，旧线索被重新照亮，新的抉择也悄然逼近。",
                "他没有急着给出答案，只在沉默中看清众人的立场。",
                "等到暮色落下，远处灯火连成一线，故事也向下一处波澜推去。",
            ]
        )
        text = "\n".join([f"{book_title} {chapter_label}", "", title, "", text_seed])
        while len(text) < desired_chars:
            text = f"{text}\n{text_seed}"
        text = text[:desired_chars].rstrip()
        return AgentResult(
            text=f"{text}\n",
            metadata={
                "chapter_number": chapter_number,
                "book_title": book_title,
            },
        )
