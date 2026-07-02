import json
import logging
import os
import time

import httpx
from openai import OpenAI


class RequestModelAPI:
    def __init__(self):
        os.environ["NO_PROXY"] = "oneapi.rnd.huawei.com"
        self.http_client = httpx.Client(verify=False, timeout=300)
        self.model_name = "QwQ-32B"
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
            logging.error(e)
            response = None
        return response

    def request_retry(self, prompt):
        response = None
        request_times = 0
        while not response and request_times < 10:
            response = self.request(prompt)
            response = self.verify_format(response)
            request_times += 1
            time.sleep(15)

        if not response:
            logging.info("重试%s失败，跳过...", request_times)

        return response

    def verify_format(self, response):
        final_response = []
        try:
            if ('DeepSeek-R1' in self.model_name) or (self.model_name == "QwQ-32B"):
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
            logging.error(e)
            return None
