"""Agent 运行时状态。

只保存数据，不包含模型调用或循环逻辑。
"""

from pydantic import BaseModel, Field

from app.llm.schemas import LLMMessage


class AgentState(BaseModel):
    """一次会话的运行时状态。"""

    messages: list[LLMMessage] = Field(default_factory=list)
    steps: int = 0  # 当前这一轮用户请求已经调用了几次模型

    def add_message(self, message: LLMMessage) -> None:
        self.messages.append(message)

    def reset_steps(self) -> None:
        self.steps = 0
