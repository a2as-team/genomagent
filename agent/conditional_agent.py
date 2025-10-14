import sqlite3
from typing import AsyncGenerator, List
from google.adk.events import Event
from openai import BaseModel
from token_count import TokenCount
from typing_extensions import override
from google.adk.agents import LlmAgent, SequentialAgent, BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

from agent.constants import GENE_ALIAS
from agent.task_loader import task_reader
from agent.utils import extract_schema, extract_minimal_json

tasks = task_reader()
tc = TokenCount(model_name="gpt-4")
TOKEN_THRESHOLD = 1500

db_path = "mcp_service/cleaners.sqlite"
code_block_delimiters: List[tuple[str, str]] = [
    ('```tool_code\n', '\n```'),
    ('```python\n', '\n```'),
    ('```javascript\n', '\n```'),
]


def normalize_url(url: str) -> str:
    parsed = urlparse(url)

    # Parse query string
    query_params = parse_qs(parsed.query)

    # Remove identifiers we don't want
    blacklist = {"term", "query", "search", "id", "QUERY"}
    query_params = {k: v for k, v in query_params.items() if k not in blacklist}

    return urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path if parsed.path else "/",  # keep path if exists, else root
        "",  # params
        urlencode(query_params, doseq=True),
        ""  # fragment
    ))


def check_url_exists(url: str) -> bool:
    conn = sqlite3.connect(db_path)
    domain = normalize_url(url)
    try:
        row = conn.execute(
            "SELECT code FROM cleaners WHERE domain = ? LIMIT 1", (domain,)
        ).fetchone()
        if not row:
            return False
        return True
    finally:
        conn.close()


def store_code(url: str, code: str) -> None:
    if code is None or code.strip() == "":
        return

    extracted_code = extract_code_block(code)
    domain = normalize_url(url)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO cleaners (domain, code) VALUES (?, ?)",
            (domain, extracted_code),
        )
        conn.commit()
    finally:
        conn.close()


def extract_code_block(code):
    for start_delim, end_delim in code_block_delimiters:
        start_index = code.find(start_delim)
        end_index = code.find(end_delim, start_index + len(start_delim))
        if start_index != -1 and end_index != -1:
            return code[start_index + len(start_delim):end_index].strip()
    return code.strip()  # Return the original code if no delimiters are found


def get_task_info(task_name: str) -> dict:
    if task_name not in tasks:
        return {}
    return tasks[task_name]


class GeneAgent(BaseAgent):
    """
    Gene agent that conditionally runs the api calls to answer the gene, dna, omim related questions.
    It uses a sequential agent to first detect the task, fetch the response from NCBI and other databases.
    """

    # Field declarations for Pydantic
    task_detection_agent: LlmAgent
    mcp_agent: LlmAgent
    final_response_agent: LlmAgent
    codeact: LlmAgent
    json_code_writer: LlmAgent
    cheerio_code_writer: LlmAgent
    field_extractor_agent: LlmAgent

    # Allow arbitrary types for Pydantic
    model_config = {"arbitrary_types_allowed": True}

    def __init__(
            self,
            name: str,
            task_detection_agent: LlmAgent,
            mcp_agent: LlmAgent,
            final_response_agent: LlmAgent,
            codeact: LlmAgent,
            json_code_writer: LlmAgent,
            cheerio_code_writer: LlmAgent,
            field_extractor_agent:LlmAgent
    ):
        """
        Initialize the conditional pipeline agent.

        Args:
            name: The name of the agent
            task_detection_agent: Agent for task detection
        """

        # Define the sub_agents list for the framework
        sub_agents_list = [
            task_detection_agent,
            mcp_agent,
            codeact,
            json_code_writer,
            cheerio_code_writer,
            final_response_agent,
            field_extractor_agent
        ]

        # Initialize the base agent
        super().__init__(
            name=name,
            description="Fetch the related task and then use proper api calls to answer the question.",
            task_detection_agent=task_detection_agent,
            mcp_agent=mcp_agent,
            codeact=codeact,
            json_code_writer=json_code_writer,
            cheerio_code_writer=cheerio_code_writer,
            final_response_agent=final_response_agent,
            field_extractor_agent=field_extractor_agent,
            sub_agents=sub_agents_list,
        )

    @override
    async def _run_async_impl(
            self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        """
        Implements the custom orchestration logic with conditional HGNC checking.
        """

        async for event in self.task_detection_agent.run_async(ctx):
            yield event

        if not ctx.session.state.get("question", ''):
            # only for the adk web app, set the question from user content
            if ctx.user_content and ctx.user_content.parts and ctx.user_content.parts[0].text:
                ctx.session.state["question"] = ctx.user_content.parts[0].text

        detection = ctx.session.state.get("detection", {})
        detected_task = detection.get("detected_task", "")

        term = detection.get("term", "")
        ctx.session.state["term"] = term

        detected_task_modified = detected_task.upper().replace("-", "_").replace(" ", "_").strip()
        print("Detected task is: ", detected_task_modified)

        task = get_task_info(detected_task_modified)
        steps = task.get("steps", [])
        ctx.session.state["decision_criteria"] = task.get("decision_criteria", "one word")

        for st_id, step in enumerate(steps):
            methodology = step.get("methodology", "")
            ctx.session.state["methodology"] = methodology
            ctx.session.state["previous_responses"] = "" # reset previous responses for each step to avoid confusion
            urls = step.get("urls", [])

            final_results = ""
            for u_id, url_info in enumerate(urls):
                url = url_info.get("url", "")
                data_to_extract = url_info.get("data_to_extract", "")
                is_api = url_info.get("is_api", True)
                consideration = url_info.get("preferences", "")
                ctx.session.state["url"] = url
                ctx.session.state["data_to_extract"] = data_to_extract

                async for event in self.mcp_agent.run_async(ctx):
                    yield event

                current_state = ctx.session.state.get("mcp_response", "")
                if current_state:
                    ctx.session.state["previous_responses"] = f"Extracted data from previous calls is: {current_state}"

                if u_id == len(urls) - 1 and is_api and tc.num_tokens_from_string(str(current_state)) > TOKEN_THRESHOLD:
                    # Convert the current state to a json
                    from json_repair import repair_json

                    good_json = repair_json(current_state, return_objects=True)

                    schema = extract_schema(good_json, max_depth=3)
                    schema_text = "\n".join([f"- {f['path']}: {f['sample']}" for f in schema[:30]])
                    ctx.session.state["schema_text"] = schema_text

                    async for event in self.field_extractor_agent.run_async(ctx):
                        yield event

                    field_paths = ctx.session.state.get("extractor", {}).get("field_paths", [])
                    minimal_json = extract_minimal_json(good_json, field_paths)

                    if minimal_json:
                        final_results = str(minimal_json)

                if not check_url_exists(url) and not is_api:
                    async for event in self.cheerio_code_writer.run_async(ctx):
                        yield event
                    store_code(url, ctx.session.state.get("code", ""))

                    async for event in self.codeact.run_async(ctx):
                        yield event

                    final_results = ctx.session.state.get("codeact_response", "")

            if not final_results:
                final_results = ctx.session.state.get("mcp_response", "")

            ctx.session.state[f"{detected_task_modified}_{st_id}"] = final_results

        all_responses = ""
        for i in range(len(steps)):
            if f"{detected_task_modified}_{i}" in ctx.session.state:
                all_responses = all_responses + f"\nAPI CALL {steps[i]['methodology']}: {ctx.session.state.get(f'{detected_task_modified}_{i}')}\n"

        ctx.session.state["all_responses"] = all_responses

        async for event in self.final_response_agent.run_async(ctx):
            yield event
