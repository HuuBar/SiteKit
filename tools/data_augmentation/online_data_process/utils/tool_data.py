import json
import logging


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
INSTRUCTION_TOOL_DESC_TEMPLATE = "{tool_name}: {tool_description} 输入参数: {tool_params} 必要参数: {required_params}\n"


class ToolData:
    def __init__(
        self,
        llm,
        tool_desc_path: str,
        tevo_prompt_template: str,
        tevo_num: int = 10,
    ):
        self.llm = llm,
        self.tevo_num = tevo_num,
        self.tevo_prompt_template = tevo_prompt_template
        # keywords in tool_map
        self.tool_desc_key = "desc"
        self.tool_param_key = "param"
        self.tool_require_key = "req"
        # build tool_map
        self.tool_map = self._init_tools_map(tool_desc_path)

    def _init_tools_map(self, tool_desc_path: str) -> dict:
        '''
        extract tool info from json file into tools(list of dicts) and tool_map(dict of name-desc pairs)
        return:
            tool_map: dict{tool_name: {"desc":str, "param":dict, "req":list}}
        '''
        with open(tool_desc_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        tool_map = {}
        for tool in data:
            func = tool.get("description", {}).get("function", {})
            tool_map[func["name"]] = {
                self.tool_desc_key: func.get("description", ""),
                self.tool_param_key: func.get("parameters", {}).get("properties", {}),
                self.tool_require_key: func.get("parameters", {}).get("required", [])
            }
        return tool_map

    def get_tool_description(self, tool_name: str, evolve_name="", evolve_desc="") -> str:
        '''
        args:
            tool_name: str
            evolve_name(opt): name of evolved tool
            evolve_desc(opt): desc of evolved tool
        return:
            tool_description: str
        '''
        if tool_name not in self.tool_map:
            return ""
        tool_desc = self.tool_map.get(tool_name, {}).get(self.tool_desc_key, "")
        tool_params = self.tool_map.get(tool_name, {}).get(self.tool_param_key, {})
        required_params = self.tool_map.get(tool_name, {}).get(self.tool_require_key, [])
        return INSTRUCTION_TOOL_DESC_TEMPLATE.format(
            tool_name=evolve_name if evolve_name else tool_name,
            tool_description=evolve_desc if evolve_desc else tool_desc,
            tool_params=str(tool_params),
            required_params=str(required_params)
        )
