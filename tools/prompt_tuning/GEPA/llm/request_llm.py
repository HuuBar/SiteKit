import os
import httpx
import logging
import threading

from openai import OpenAI

from config import LOG_LEVEL, ONEAPI_URL, ONEAPI_MODEL, API_KEY

logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


class RequestLLM:
    """
    restful调用LLM
    """

    def __init__(
        self,
        model_name: str = ONEAPI_MODEL,
        temperature: float = 0.7,
        url: str = ONEAPI_URL,
        api_key: str = API_KEY,
        timeout: int = 300,
    ) -> None:
        os.environ["NO_PROXY"] = url
        self.lock = threading.Lock()
        self.input_token = 0
        self.output_token = 0
        self.model_name = model_name
        self.temperature = temperature
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://" + url + "/v1",
            http_client=httpx.Client(verify=False, timeout=timeout)
        )

    def get_response(self, messages):
        logger.debug(messages)
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature,
                stream=False,
            )
            with self.lock:
                self.input_token += response.usage.prompt_tokens
                self.output_token += response.usage.completion_tokens
            finish_reason = response.choices[0].finish_reason
            if finish_reason == "tool_calls":
                return response.choices[0].message.tool_calls
            elif finish_reason == "length":
                return "模型Token数超上限"
            else:
                logger.debug(response.choices[0])
                return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM request error: {str(e)}")
            return None

    def reset_token_usage(self):
        self.input_token = 0
        self.output_token = 0
