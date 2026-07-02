import json
import os
import time

import httpx
from openai import OpenAI


class RequestModelAPI:
    def __init__(self):
        os.environ["NO_PROXY"] = "oneapi.rnd.huawei.com"
        self.http_client = httpx.Client(verify=False, timeout=300)
        self.model_name = "Qwen3-Coder-480B-A35B-Instruct"
        self.api_key = ""
        self.url = "https://oneapi.rnd.huawei.com/v1"
        self.client = OpenAI(api_key=self.api_key, base_url=self.url, http_client=self.http_client)

    def request(self, prompt):
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{
                    "role": "user",
                    "content": prompt
                }],
                stream=False
            )
            return response.choices[0].message.content
        except Exception as e:
            print(e)
            response = None
        return response

    def request_retry(self, prompt):
        response = None
        request_times = 0
        while not response and request_times < 10:
            raw_response = self.request(prompt)
            if raw_response is None:
                print(f"⚠️ 请求超时 (第 {request_times+1} 次)")
            else:
                response = self.verify_format(raw_response)
            request_times += 1
            time.sleep(15)

        if not response:
            print(f"重试{request_times}失败，跳过...")

        return response


    def verify_format(self, response):
        final_response = []
        try:
            if 'DeepSeek-R1' in self.model_name:
                response = response.split('</think>')[1]

            json_response = json.loads(response.replace('```json', '').replace('```', ''), strict=False)

            # 验证输出格式是否为dict
            if isinstance(json_response, dict):
                return json_response

            # 验证输出格式是否为list
            if not isinstance(json_response, list):
                return None

            # 验证list中的元素是否为dict，不为dict则丢弃
            for item in json_response:
                if isinstance(item, dict):
                    final_response.append(item)

            return final_response
        except Exception as e:
            print(e)
            return None
