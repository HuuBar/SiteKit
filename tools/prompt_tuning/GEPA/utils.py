import time
import logging
import asyncio

from googletrans import Translator
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    ChatMessage,
    FunctionMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from config import *

logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


def dict_to_message(message: dict) -> BaseMessage:
    """
    convert dict to LangChain message
    return: BaseMessage
    """
    role = message.get("role")
    content = message.get("content")
    if role == "system":
        return SystemMessage(content=content)
    elif role == "user":
        return HumanMessage(content=content)
    elif role == "assistant":
        return AIMessage(content=content)
    elif role == "function":
        return FunctionMessage(content=content, name=message.get("name"))
    elif role == "tool":
        return ToolMessage(content=content, tool_call_id=message.get("tool_call_id"))
    else:
        return BaseMessage(content=content)

def message_to_dict(message: BaseMessage) -> dict:
    """
    convert LangChain message to dict
    return: dict{"role": message.role, "content": message.content}
    """
    msg_dict = {}
    if isinstance(message, ChatMessage):
        msg_dict = {"role": message.role, "content": message.content}
    elif isinstance(message, SystemMessage):
        msg_dict = {"role": "system", "content": message.content}
    elif isinstance(message, HumanMessage):
        msg_dict = {"role": "user", "content": message.content}
    elif isinstance(message, AIMessage):
        msg_dict = {"role": "assistant", "content": message.content}
    elif isinstance(message, FunctionMessage):
        msg_dict = {"role": "function", "content": message.content, "name": message.name}
    elif isinstance(message, ToolMessage):
        msg_dict = {"role": "tool", "content": message.content, "tool_call_id": message.tool_call_id}
    else:
        raise TypeError(f"Unknown type {message}")
    return msg_dict

def message_to_str(message: BaseMessage) -> str:
    msg_dict = message_to_dict(message)
    return f"{msg_dict['role']}: {msg_dict['content']}"

def translate_ar(text: str, max_retries: int = 10):
    """
    translate text from English to Arabica
    """

    async def tran_text(text: str):
        trans = Translator()
        return await trans.translate(text=text, dest="en", src="ar")

    retry = 0
    while True:
        try:
            res = asyncio.run(tran_text(text))
            return res.text
        except Exception:
            retry += 1
            if retry > max_retries:
                return text
            time.sleep(1)
