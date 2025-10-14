from dataclasses import Field
from typing import List

from google.genai import types
from typing_extensions import override
from google.adk.models import LlmRequest
from google.adk.agents import InvocationContext
from google.adk.code_executors import BaseCodeExecutor
from google.adk.code_executors.code_execution_utils import CodeExecutionResult, CodeExecutionInput


class PythonCodeExecutor(BaseCodeExecutor):
    """
    A code executor that uses the Model's built-in code executor.
    """

    @override
    def execute_code(
            self,
            invocation_context: InvocationContext,
            code_execution_input: CodeExecutionInput,
    ) -> CodeExecutionResult:
        code = code_execution_input.code

        try:
            # Capture output
            from io import StringIO
            import sys

            old_stdout = sys.stdout
            sys.stdout = captured_output = StringIO()

            # Create a safe execution environment
            safe_globals = {
                '__builtins__': {
                    # Basic types
                    'print': print,
                    'len': len,
                    'str': str,
                    'int': int,
                    'float': float,
                    'bool': bool,
                    'list': list,
                    'dict': dict,
                    'tuple': tuple,
                    'set': set,
                    'frozenset': frozenset,
                    'bytes': bytes,
                    'bytearray': bytearray,

                    # Iteration and sequence functions
                    'range': range,
                    'enumerate': enumerate,
                    'zip': zip,
                    'reversed': reversed,
                    'sorted': sorted,
                    'next': next,
                    'iter': iter,
                    'any': any,
                    'all': all,
                    'filter': filter,
                    'map': map,

                    # Math functions
                    'sum': sum,
                    'max': max,
                    'min': min,
                    'abs': abs,
                    'round': round,
                    'pow': pow,
                    'divmod': divmod,

                    # String/object functions
                    'ord': ord,
                    'chr': chr,
                    'repr': repr,
                    'ascii': ascii,
                    'bin': bin,
                    'hex': hex,
                    'oct': oct,
                    'format': format,
                    'getattr': getattr,
                    'setattr': setattr,
                    'hasattr': hasattr,
                    'isinstance': isinstance,
                    'issubclass': issubclass,
                    'type': type,
                    'id': id,
                    'hash': hash,

                    # Exception handling
                    'Exception': Exception,
                    'ValueError': ValueError,
                    'TypeError': TypeError,
                    'IndexError': IndexError,
                    'KeyError': KeyError,
                    'StopIteration': StopIteration,

                    # Constants
                    'True': True,
                    'False': False,
                    'None': None,

                    '__import__': __import__,  # Add this to allow imports
                }
            }

            # Allow common math operations
            import math
            import statistics
            import re
            import json
            safe_globals['math'] = math
            safe_globals['statistics'] = statistics
            safe_globals['re'] = re
            safe_globals['json'] = json

            # Execute the code
            exec(code, safe_globals)

            # Restore stdout and get output
            sys.stdout = old_stdout
            output = captured_output.getvalue()

            return CodeExecutionResult(
                stdout=output.strip() or "Code executed successfully (no output)",
            )

        except Exception as e:
            return CodeExecutionResult(
                stderr=f"Execution failed: {str(e)}",
            )

    def process_llm_request(self, llm_request: LlmRequest) -> None:
        """Pre-process the LLM request for Gemini 2.0+ models to use the code execution tool."""
        llm_request.config = llm_request.config
        llm_request.config.tools = llm_request.config.tools or []
        llm_request.config.tools.append(
            types.Tool(code_execution=types.ToolCodeExecution())
        )
        return


class JavaScriptCodeExecutor(BaseCodeExecutor):
    """
    A code executor that executes JavaScript code using Node.js.
    """

    @override
    def execute_code(
            self,
            invocation_context: InvocationContext,
            code_execution_input: CodeExecutionInput,
    ) -> CodeExecutionResult:
        code = code_execution_input.code

        try:
            import subprocess
            import tempfile
            import os

            # Create a temporary file for the JavaScript code
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                temp_file = f.name
                f.write(code)

            try:
                # Execute the JavaScript code using Node.js
                result = subprocess.run(
                    ['node', temp_file],
                    capture_output=True,
                    text=True,
                    timeout=5,  # 5 second timeout
                )

                # Clean up the temporary file
                os.unlink(temp_file)

                if result.returncode == 0:
                    output = result.stdout.strip()
                    return CodeExecutionResult(
                        stdout=output or "Code executed successfully (no output)",
                    )
                else:
                    return CodeExecutionResult(
                        stderr=f"Execution failed: {result.stderr.strip()}",
                    )

            except subprocess.TimeoutExpired:
                os.unlink(temp_file)
                return CodeExecutionResult(
                    stderr="Execution failed: Code execution timed out (5 seconds)",
                )
            except FileNotFoundError:
                os.unlink(temp_file)
                return CodeExecutionResult(
                    stderr="Execution failed: Node.js is not installed or not in PATH",
                )

        except Exception as e:
            return CodeExecutionResult(
                stderr=f"Execution failed: {str(e)}",
            )

    def process_llm_request(self, llm_request: LlmRequest) -> None:
        """Pre-process the LLM request for Gemini 2.0+ models to use the code execution tool."""
        llm_request.config = llm_request.config
        llm_request.config.tools = llm_request.config.tools or []
        llm_request.config.tools.append(
            types.Tool(code_execution=types.ToolCodeExecution())
        )
        return
