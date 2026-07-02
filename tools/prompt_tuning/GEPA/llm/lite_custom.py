import logging
import litellm

from typing import Union
from litellm import CustomLLM, ModelResponse, CustomStreamWrapper

from config import LOG_LEVEL
from llm.request_llm import RequestLLM

logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


class LiteCustomLLM(CustomLLM):
    """
    litellm 自定义LLM 适配器
    """

    def __init__(
        self,
        llm_client: RequestLLM = RequestLLM()
    ) -> None:
        super().__init__()
        self.llm_client = llm_client

    def completion(
        self,
        messages: list,
        *args,
        **kwargs
    ) -> Union[ModelResponse, "CustomStreamWrapper"]:
        return litellm.completion(
            model="gpt-3.5-turbo",      # mock model name
            messages=messages,
            mock_response=self.llm_client.get_response(messages),
        )


class LiteLLM:
    """
    dspy通用 litellm (封装RequestLLM)
    """

    def __init__(
        self,
        temperature: float = 0.5,
    ) -> None:
        self.llm = LiteCustomLLM(llm_client=RequestLLM(temperature=temperature))
        litellm.custom_provider_map = [
            {"provider": "custom-llm", "custom_handler": self.llm}
        ]

    def get_response(self, messages):
        logger.debug(messages)
        response = litellm.completion(
            model="custom-llm/custom-model",
            messages=messages,
        )
        logger.debug(response.choices[0])
        return response.choices[0].message.content
