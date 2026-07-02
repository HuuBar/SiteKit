import json
import logging

from langchain_core.prompts import ChatPromptTemplate

from config import LOG_LEVEL
from utils import message_to_dict
from llm.request_llm import RequestLLM
from prompt.intent_prompt import SUBTASK_JUDGE

logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


class SubTaskJudge:
    """
    LLM对比评估意图识别中subtask质量
    """

    def __init__(
        self,
        llm: RequestLLM,
        judge_prompt: str = SUBTASK_JUDGE,
    ) -> None:
        self.llm = llm
        self.judge_prompt = judge_prompt

    def run(self, gold: str, pred: str) -> dict:
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", self.judge_prompt),
            ("human", "Evaluate it now."),
        ])
        prompt_value = prompt_template.invoke({
            "gold_subtask": gold,
            "pred_subtask": pred,
        })
        try:
            messages = [message_to_dict(msg) for msg in prompt_value.to_messages()]
            response = json.loads(self.llm.get_response(messages))
            logger.debug(response)
            return {"accepted": response.get("accepted", True), "reason": response.get("reason", "")}
        except Exception as e:
            logger.error(f"SubTaskJudge Exception: {str(e)}")
            return {"accepted": True, "reason": ""}
