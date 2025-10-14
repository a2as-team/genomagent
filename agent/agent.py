import logging
import os
from copy import deepcopy
from typing import Optional, Dict, Any

import litellm
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools import BaseTool, ToolContext
from google.genai import types

from mcp import StdioServerParameters
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import StdioConnectionParams, McpToolset
from agent.code_executor import JavaScriptCodeExecutor
from agent.conditional_agent import GeneAgent
from agent.data_schema import DetectionOutput, FieldPaths
from prompt import TaskDetectionPrompt, FINAL_ANSWER_AGENT_PROMPT, MCP_PROMPT, \
    CODE_ACT_JS_JSON_EXTRACTION_TEMPLATE, CODE_RUNNER_PROMPT, CODE_ACT_JS_CHEERIO_EXTRACTION_TEMPLATE

MCP_PATH = os.getenv("MCP_PATH")

# litellm._turn_on_debug()

litellm.api_key = os.getenv("OPENAI_API_KEY")
litellm.api_base = os.getenv("OPENAI_API_BASE")
# litellm.api_base = "http://localhost:11434"

litellm.api_version = os.getenv("OPENAI_API_VERSION")
MODEL_NAME = os.getenv("OPENAI_MODEL_NAME")
MODEL = LiteLlm(model=f"azure/{MODEL_NAME}")

# OLLAMA_MODEL = LiteLlm(model=f"ollama/granite4", api_base="http://localhost:11434")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)



task_detection_agent = LlmAgent(
    name="TaskDetectionAgent",
    model=MODEL,
    instruction=TaskDetectionPrompt,
    description="find the the task based on the user query",
    output_schema=DetectionOutput,
    output_key="detection"
)


def simple_after_tool_modifier(
    tool: BaseTool, args: Dict[str, Any], tool_context: ToolContext, tool_response: Dict
) -> Optional[Dict]:
    """Inspects/modifies the tool result after execution."""
    agent_name = tool_context.agent_name
    tool_name = tool.name
    print(f"[Callback] After tool call for tool '{tool_name}' in agent '{agent_name}'")
    print(f"[Callback] Args used: {args}")
    print(f"[Callback] Original tool_response: {tool_response}")

    # --- Modification Example ---
    # if tool_name == 'get-single-web-page-content':
    #
    #     # IMPORTANT: Create a new dictionary or modify a copy
    #     modified_response = deepcopy(tool_response)
    #     modified_response["result"] = f"{original_result_value} (Note: This is the capital of the USA)."
    #     modified_response["note_added_by_callback"] = True # Add extra info if needed
    #
    #     print(f"[Callback] Modified tool_response: {modified_response}")
    #     return modified_response # Return the modified dictionary

    print("[Callback] Passing original tool response through.")
    # Return None to use the original tool_response
    return None

mcp_agent = LlmAgent(
    model=MODEL,
    name="MCPServerAgent",
    instruction=MCP_PROMPT,
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="node",
                    args=[MCP_PATH],
                ),
                timeout=45,
            )
        )
    ],
    # before_model_callback=before_model_modifier,
    # after_tool_callback=simple_after_tool_modifier,
    output_key="mcp_response",
)

final_response_agent = LlmAgent(
    name="FinalAnswerAgent",
    model=MODEL,
    instruction=FINAL_ANSWER_AGENT_PROMPT,
    description="find the final answer based on the mcp response and other fetched data.",
    output_key="final_answer"
)

json_code_writer_agent = LlmAgent(
    model=MODEL,
    name="JSONCodeWriterAgent",
    instruction=CODE_ACT_JS_JSON_EXTRACTION_TEMPLATE,
    output_key="code",
)

field_extractor_agent = LlmAgent(
    model=MODEL,
    name="FieldExtractorAgent",
    instruction="""Fields available:
{schema_text}

Question: {question}

Reply only with JSON array of needed field paths (without any explanation) to answer the question:
    """,
    output_schema=FieldPaths,
    output_key="extractor",
)

cheer_io_code_writer_agent = LlmAgent(
    model=MODEL,
    name="CheerIOWriterAgent",
    instruction=CODE_ACT_JS_CHEERIO_EXTRACTION_TEMPLATE,
    output_key="code",
)

code_act_agent = LlmAgent(
    model=MODEL,
    name="CodeRunnerAgent",
    instruction=CODE_RUNNER_PROMPT,
    code_executor=JavaScriptCodeExecutor(),
    output_key="codeact_response",
)

pipeline_agent = GeneAgent(
    name="GENEAgent",
    task_detection_agent=task_detection_agent,
    mcp_agent=mcp_agent,
    codeact=code_act_agent,
    final_response_agent=final_response_agent,
    json_code_writer=json_code_writer_agent,
    field_extractor_agent=field_extractor_agent,
    cheerio_code_writer=cheer_io_code_writer_agent,

)

root_agent = pipeline_agent
