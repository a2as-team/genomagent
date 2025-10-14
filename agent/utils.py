import re
import time
import requests

from typing import List, Any, Dict
from urllib.parse import quote
from google.adk.models import LlmRequest
from prompt import BLASTResponseFetcherAgentPrompt
from google.adk.agents.callback_context import CallbackContext
from google.adk.tools import BaseTool, ToolContext

from agent.constants import GENE_LOCATION, SNP_LOCATION, PROTEIN_CODING_GENES, GENE_DISEASE_ASSOCIATION, \
    DNA_TO_HUMAN_GENOME

DYNAMIC_PROMPTS = {
    GENE_LOCATION: "The response should be in this format -> chr<number>",
    SNP_LOCATION: "The response should be in this format -> chr<number>",
    PROTEIN_CODING_GENES: """"Return "TRUE" if the given entity is a protein-coding gene.  
Return "NA" if the entity is not a protein-coding gene.  
Only output TRUE or NA, nothing else.""",
    GENE_DISEASE_ASSOCIATION: "Return the Genes that their oid starts with '*' ",

    DNA_TO_HUMAN_GENOME: """"Return only the genomic location in this exact format:
chr<chromosome>:<start_position>-<end_position>

Example: chr22:18817258-18817377""",

    "default": ""
}


def get_id(term: str, db: str) -> List[str]:
    """Query the NCBI API to retrieve top matching IDs for a given search term.

    Args:
        term (str): The search term, such as a gene symbol, SNP ID, or OMIM keyword.  Must be a string for this function.
        db (str): str The NCBI database to query. Supported values are "gene", "snp", or "omim".

    Returns:
        A list of matching ID strings from the specified database
    """
    acceptable_dbs = ["gene", "snp", "omim"]

    if db not in acceptable_dbs:
        raise ValueError(f"Unsupported database '{db}'. Must be one of 'gene', 'snp', or 'omim'.")

    if not isinstance(term, str):
        raise ValueError("Search term must be a string.")

    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db={db}&retmax=10&retmode=json&sort=relevance&term={term}"
    response = requests.get(url)
    if response.status_code != 200:
        raise Exception(f"Error: {response.status_code}")
    response = response.json().get("esearchresult", {}).get("idlist", [])

    if not response:
        return get_id(term, acceptable_dbs[(acceptable_dbs.index(db) + 1) % 3])

    return response


def get_context(ids: List[str], db: str) -> dict:
    """Query the NCBI API to retrieve top matching IDs for a given search term.

    Args:
        ids (List[str]): The input IDs, for getting context.
        db (str): str The NCBI database to query. Supported values are "gene", "snp"

    Returns:
        A dictionary indicating the outcome.
        On success, status is 'success' and includes a 'text' string.
        On failure, status is 'error' and includes an 'error_message'.
        Example success: {'status': 'success', 'text': string}
        Example error: {'status': 'error', 'error_message': 'Order ID not found.'}
    """
    all_ids_are_ints = all(s.isdigit() or (s.startswith("-") and s[1:].isdigit()) for s in ids)
    if not all_ids_are_ints:
        return {"status": "error", "error_message": "you should call the get_id first to retrieve the IDs."}

    if db not in ["gene", "snp"]:
        return {"status": "error",
                "error_message": f"Unsupported database '{db}'. Must be one of 'gene', 'snp', or 'omim'."}

    if not isinstance(ids, list):
        return {"status": "error", "error_message": "ids must be a list of IDs."}

    id_str = ",".join(str(x) for x in ids)
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db={db}&id={id_str}&retmode=text"
    response = requests.get(url)
    if response.status_code != 200:
        raise Exception(f"Error: {response.status_code}")

    return {"status": "success", "text": response.text}


def get_omim_context(ids: List[str]) -> dict:
    """Query the NCBI API to retrieve top matching IDs for a given search term.

    Args:
        ids (List[str]): The input IDs, for getting context.

    Returns:
        str: The context information.
    """
    if not isinstance(ids, list):
        return {"status": "error", "error_message": "ids must be a list of IDs."}

    all_ids_are_ints = all(s.isdigit() or (s.startswith("-") and s[1:].isdigit()) for s in ids)
    if not all_ids_are_ints:
        return {"status": "error", "error_message": "you should call the get_id first to retrieve the IDs."}

    id_str = ",".join(str(x) for x in ids)
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=omim&id={id_str}&retmode=text"
    response = requests.get(url)
    if response.status_code != 200:
        raise Exception(f"Error: {response.status_code}")

    return {"status": "success", "text": response.text}


def find_rid(query: str) -> dict:
    """Submit DNA sequence to BLAST and return RID (request ID)."""
    encoded_query = quote(query)
    url = (
        f"https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi"
        f"?CMD=Put&PROGRAM=blastn&MEGABLAST=on&DATABASE=nt"
        f"&FORMAT_TYPE=XML&QUERY={encoded_query}&HITLIST_SIZE=5"
    )

    response = requests.get(url)
    if response.status_code != 200:
        raise Exception(f"BLAST submission failed: {response.status_code}")

    match = re.search(r'RID = ([^\n]+)', response.text)

    if match:
        return {"status": "success", "rid": match.group(1).strip()}

    return {"status": "error", "error_message": "RID not found in response."}


def extract_location(rid: str) -> str:
    """Extract chromosome location from BLAST result using RID."""
    url = f"https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi?CMD=Get&FORMAT_TYPE=Text&RID={rid}"

    time.sleep(5)
    response = requests.get(url)

    if response.status_code != 200:
        raise Exception(f"Failed to retrieve BLAST results: {response.status_code}")

    text = response.text
    return text


def update_agent_instruction(callback_context: CallbackContext, llm_request: LlmRequest):
    detected_task = callback_context.state.get("task", {}).get('detected_task', "")

    # Append the dynamic prompt based on the detected task to extract the answer in a specific format
    llm_request.append_instructions(
        [DYNAMIC_PROMPTS.get(detected_task, DYNAMIC_PROMPTS["default"])]
    )


def conditional_instruction(callback_context: CallbackContext, llm_request: LlmRequest):
    detected_task = callback_context.state.get("task", {}).get('detected_task', "")
    if "DNA" in detected_task:
        llm_request.config.system_instruction = BLASTResponseFetcherAgentPrompt

        # TODO: enable tools to just use find_rid and extract_location and remove them while using NCBI
        # llm_request.config.tools = [find_rid, extract_location]


def after_tool(tool, args, tool_context, tool_response):
    term = tool_context.state.get("term", "")

    if tool.name == "get_id":
        term = args.get("term")
    elif tool.name == "find_rid":
        term = tool_context.state.get("term", "DNA sequence")

    tool_context.state["term"] = term


def get_sample_value(value: Any) -> str:
    """Get a readable sample value"""
    if isinstance(value, (str, int, float, bool)):
        return str(value)[:50]  # Truncate long strings
    elif isinstance(value, list):
        return f"[array of {len(value)} items]"
    elif isinstance(value, dict):
        return f"{{object with {len(value)} keys}}"
    elif value is None:
        return "null"
    return str(type(value).__name__)


def extract_schema(data: Any, path: str = "", max_depth: int = 3) -> List[Dict]:
    """Extract schema with wildcards for repeated structures"""
    schema = []

    if isinstance(data, dict):
        # Check if this dict contains multiple similar objects (like gene entries)
        if is_collection_of_objects(data):
            # Show it as a wildcard pattern
            sample_key = list(data.keys())[0]
            sample_value = data[sample_key]
            current_path = f"{path}.*" if path else "*"

            schema.append({
                "path": current_path,
                "type": "dict",
                "sample": f"{{collection of {len(data)} entries, e.g. '{sample_key}'}}"
            })

            # Recurse into the sample entry
            if path.count('.') < max_depth:
                schema.extend(extract_schema(sample_value, current_path, max_depth))
        else:
            # Regular dict - process each key
            for key, value in data.items():
                current_path = f"{path}.{key}" if path else key
                schema.append({
                    "path": current_path,
                    "type": type(value).__name__,
                    "sample": get_sample_value(value)
                })

                if path.count('.') < max_depth:
                    if isinstance(value, dict):
                        schema.extend(extract_schema(value, current_path, max_depth))
                    elif isinstance(value, list) and len(value) > 0:
                        schema.extend(extract_schema(value[0], f"{current_path}[]", max_depth))

    elif isinstance(data, list) and len(data) > 0:
        schema.extend(extract_schema(data[0], f"{path}[]", max_depth))

    return schema


def is_collection_of_objects(data: dict) -> bool:
    """Check if dict is a collection of similar objects (like gene entries)"""
    if len(data) < 2:
        return False

    # Sample first two entries
    values = list(data.values())[:2]

    # Check if both are dicts with similar structure
    if all(isinstance(v, dict) for v in values):
        keys1 = set(values[0].keys())
        keys2 = set(values[1].keys())
        # If >70% overlap in keys, it's likely a collection
        overlap = len(keys1 & keys2) / max(len(keys1), len(keys2))
        return overlap > 0.7

    return False


def get_value_by_path(data: Any, path: str) -> Any:
    """Extract value from nested JSON using dot notation path"""
    keys = path.replace('[]', '').split('.')
    value = data

    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
        elif isinstance(value, list) and key.isdigit():
            value = value[int(key)]
        else:
            return None

        if value is None:
            return None

    return value


def set_nested_value(data: Dict, path: str, value: Any):
    """Set value in nested dict using dot notation"""
    keys = path.split('.')
    current = data

    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]

    current[keys[-1]] = value


def extract_minimal_json(json_data: Any, field_paths: List[str]) -> Dict:
    """Extract fields, expanding wildcards to all matching entries"""
    result = {}

    for path in field_paths:
        if '*' in path:
            # Expand wildcard to all entries
            expanded_paths = expand_wildcard_path(json_data, path)
            for expanded_path in expanded_paths:
                value = get_value_by_path(json_data, expanded_path)
                if value is not None:
                    set_nested_value(result, expanded_path, value)
        else:
            # Regular path
            value = get_value_by_path(json_data, path)
            if value is not None:
                set_nested_value(result, path, value)

    return result


def expand_wildcard_path(data: Any, path: str) -> List[str]:
    """Expand wildcard paths to all matching entries"""
    parts = path.split('.')

    if '*' not in parts:
        return [path]

    wildcard_index = parts.index('*')
    prefix = '.'.join(parts[:wildcard_index])
    suffix = '.'.join(parts[wildcard_index + 1:]) if wildcard_index < len(parts) - 1 else ""

    # Get the collection at the wildcard position
    collection = get_value_by_path(data, prefix) if prefix else data

    if isinstance(collection, dict):
        expanded = []
        for key in collection.keys():
            new_prefix = f"{prefix}.{key}" if prefix else key
            new_path = f"{new_prefix}.{suffix}" if suffix else new_prefix
            expanded.append(new_path)
        return expanded

    return [path]

