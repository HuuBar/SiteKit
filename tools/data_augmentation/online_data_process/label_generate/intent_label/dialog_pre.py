import json
import pandas as pd


def parse_dialog_data(input_path: str, output_path: str):
    with open(input_path, "r", encoding="utf_8") as file:
        dataset = json.load(file)
        print(len(dataset))
        for data in dataset:
            query = data["query_en"]
            data["intent_label"] = {
                "task_decomposition": [{
                    "task_num": 1,
                    "intent": "API",
                    "sub_task": query
                }],
                "language": "en"
            }
            too_name = data["react_label"][0]["content"]["tool_name"]
            data["categories"] = [too_name]
    df = pd.DataFrame(dataset)
    df.to_json(output_path, orient='records', indent=4, force_ascii=False)


if __name__ == "__main__":
    input_path = ""
    output_path = ""
    parse_dialog_data(input_path, output_path)
