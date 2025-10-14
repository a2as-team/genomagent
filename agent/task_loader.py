import os
import yaml


def task_reader(file_path: str = 'tasks.yaml') -> dict:
    if not file_path.endswith('.yaml'):
        raise ValueError("The file must be a .yaml file")

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file {file_path} does not exist")

    with open(file_path, 'r') as file:
        yaml_data = file.read()

    data = yaml.safe_load(yaml_data)
    result = {}
    for task_name, task_content in data["Tasks"].items():
        steps_array = []
        for step in task_content["steps"]:
            methodology = step["methodology"]
            urls = []
            for action in step["actions"]:
                urls.append({
                    "url": action["url"],
                    "data_to_extract": action.get("data_to_extract", ""),
                    "is_api": action.get("is_api", False),
                    "preferences": action.get("preferences", "")
                })
            steps_array.append({
                "methodology": methodology,
                "urls": urls
            })
        result[task_name] = {
            "steps": steps_array,
            "decision_criteria": task_content.get("decision_criteria", "")
        }

    return result

# TASKS = task_reader()
# print(TASKS["GENE_ALIAS"])
