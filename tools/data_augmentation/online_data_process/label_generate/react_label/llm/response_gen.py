from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage
from langchain_core.messages.tool import ToolCall
from langchain_core.prompts import PromptTemplate

from tools.online_data_process.utils.llm.config import *
from .utils import message_to_str
from MBB_agent.tools.data_produce.online_data_produce.generate_react_label.llm.langchain_llm import RequestChatModel
from MBB_agent.tools.data_produce.online_data_produce.generate_react_label.tools import *
from MBB_agent.tools.data_produce.online_data_produce.generate_react_label.prompt import *


logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger(__name__)


class ReactToolCall(ToolCall):
    thought: str
    result: str

class ReactAIMessage(AIMessage):
    react_tool_calls: list[ReactToolCall] = []

class ResponseGenerator:
    def __init__(
        self,
        llm: RequestChatModel,
    ) -> None:
        self.llm = llm

    def run(self, message: HumanMessage, tool_name: list[str], history: list[BaseMessage] = None) -> AIMessage:
        tools = [tool for tool in ALL_TOOLS if tool.name in tool_name]
        agent = create_react_agent(
            llm=self.llm,
            tools=tools,
            prompt=self._get_system_prompt(history)
        )
        agent_executor = AgentExecutor(agent=agent, tools=tools, return_intermediate_steps=True, max_iterations=5, handle_parsing_errors=True)
        input = {"input": message.content}
        response = agent_executor.invoke(input)
        tool_calls = []
        for idx, (action, observation) in enumerate(response["intermediate_steps"]):
            try:
                args = json.loads(action.tool_input)
            except:
                args = {"input": action.tool_input}
            tool_calls.append(ReactToolCall(name=action.tool, args=args, id=f"{idx}", thought=action.log, result=observation))
        return ReactAIMessage(content=response["output"], react_tool_calls = tool_calls)

    def _get_system_prompt(self, history: list[BaseMessage] | None) -> PromptTemplate:
        prompt = REACT_PROMPT
        if history:
            history_str = "\n# History: 以下是你和用户对话的历史记录\n"
            for hist in history:
                history_str += (message_to_str(hist) + "\n")
            prompt += history_str
        template = prompt + REACT_FORMAT
        return PromptTemplate.from_template(template)

if __name__ == '__main__':
    llm = RequestChatModel()
    response_generator = ResponseGenerator(llm)

    message = HumanMessage(content="WiFi名称设置成MyHome可以吗？")
    tool_name = ["set_wifi_name"]
    history = []

    response = response_generator.run(message,tool_name,history)
    # 打印结果
    print("AI的回复内容:", response.content)
    print("\n工具调用结果:")
    print(response.react_tool_calls)
    for tool_call in response.react_tool_calls:
        print(f"工具名称: {tool_call['name']}") # 工具名称: set_wifi_name
        print(f"工具参数: {tool_call['args']}") # 工具参数: {'name': 'MyHome'}
        print(f"工具调用think: {tool_call['thought']}") # 工具调用think: Thought: The user wants to set the WiFi name to "MyHome". I have the required parameter (name) to call the set_wifi_name tool.
        print(f"工具调用结果: {tool_call['result']}") # 工具调用结果: WiFi名称已设为{"name": "MyHome"}
        print("------------------------")
