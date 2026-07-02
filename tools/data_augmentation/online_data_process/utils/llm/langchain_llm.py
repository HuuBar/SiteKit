from typing import Any
import logging
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.outputs import ChatGeneration, ChatResult

from tools.online_data_process.label_generate.config.config import LOG_LEVEL
from tools.online_data_process.utils.langchain_message_adapter import message_to_dict
from tools.online_data_process.utils.llm.request_llm import RequestLLM


logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


class RequestChatModel(BaseChatModel):
    llm_client: RequestLLM = RequestLLM()

    @property
    def _llm_type(self) -> str:
        return "request_chat_model"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any
    ) -> ChatResult:
        msg = [message_to_dict(msg) for msg in messages]
        response = self.llm_client.get_response(msg)
        for stop_word in stop:
            idx = response.find(stop_word)
            response = response[:idx] if idx != -1 else response
        logger.debug(response)
        generation = ChatGeneration(message=AIMessage(content=response))
        return ChatResult(generations=[generation])
