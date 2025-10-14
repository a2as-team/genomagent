import argparse
import os
import uuid
import json
import asyncio
import litellm

from google.adk import Runner
from google.genai import types
from google.adk.artifacts import InMemoryArtifactService
from google.adk.sessions import InMemorySessionService, DatabaseSessionService

from langfuse import Langfuse
from openinference.instrumentation.google_adk import GoogleADKInstrumentor

from agent.agent import root_agent
from agent.constants import GENE_ALIAS

# litellm._turn_on_debug()


langfuse = Langfuse(
    secret_key=os.getenv("LANG_FUSE_SECRET_KEY"),
    public_key=os.getenv("LANG_FUSE_PUBLIC_KEY"),
    host=os.getenv("LANG_FUSE_HOST", "http://localhost:3000")
)

# Verify connection
if langfuse.auth_check():
    print("Langfuse client is authenticated and ready!")
else:
    print("Authentication failed. Please check your credentials and host.")

GoogleADKInstrumentor().instrument()

APP_NAME = "GeneGPT"

db_url = "sqlite:///./my_agent_data.db"
session_service_gpt = DatabaseSessionService(db_url=db_url)

# session_service_gpt = InMemorySessionService()
artifact_service = InMemoryArtifactService()

runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service_gpt,
    artifact_service=artifact_service,
)

blocked_authors = ["TaskDetectionAgent", "ResponseFetcherAgent", "CodeActAgent", "HGNCCheckerAgent"]


async def call_agent_async(query: str, runner, user_id, session_id):
    """Sends a query to the agent and prints the final response."""

    content = types.Content(role='user', parts=[types.Part(text=query)])

    final_response_text = "Agent did not produce a final response."

    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        print(f"[Event] Author: {event.author},\t Answer: {event.content.parts[0].text}")
        if event.author == "ResponseFetcherAgent":
            state_delta = getattr(event.actions, "state_delta", {})
            if state_delta and "term" in state_delta:
                session = await session_service_gpt.get_session(
                    app_name=APP_NAME,
                    user_id=user_id,
                    session_id=session_id
                )
                session.state["term"] = state_delta["term"]

        if event.author == "TaskDetectionAgent":
            state_delta = getattr(event.actions, "state_delta", {})
            if state_delta and "task" in state_delta:
                detected_task = state_delta["task"].get('detected_task', "")

                if GENE_ALIAS in detected_task:
                    blocked_authors.append("FinalAnswerAgent")
            continue

        # Skip intermediate agents - we only want the final response
        # if event.author in blocked_authors:
        #     continue

        if event.author != "FinalAnswerAgent":
            continue

        if event.is_final_response():
            if event.content and event.content.parts:
                final_response_text = event.content.parts[0].text
            elif event.actions and event.actions.escalate:
                final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
            break

    return final_response_text


MAX_RETRIES = 1  # number of times to retry a failed question


async def ask_question(question, gt, idx, output_file):
    random_id = f"{str(uuid.uuid4())}-{idx}"

    # Create session
    try:
        await session_service_gpt.create_session(
            app_name=APP_NAME,
            user_id=random_id,
            session_id=random_id,
            state={"previous_responses": "", "question": question}
        )
    except Exception as e:
        print(f"Failed to create session for question {idx}: {e}")
        return

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = await asyncio.wait_for(
                call_agent_async(
                    query=question,
                    runner=runner,
                    user_id=random_id,
                    session_id=random_id
                ),
                timeout=180  # seconds
            )
            correct = "✅" if response.strip().lower() == gt.strip().lower() else "❌"
            print(f"{correct} Answer: {response}\t GT: {gt} ")

            with open(output_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "question": question,
                    "answer": response,
                    "gt": gt
                }, ensure_ascii=False) + "\n")
            break  # success, exit retry loop

        except Exception as e:
            print(f"Timeout on attempt {attempt} for question {idx}: {question}, Error: {e}")
            if attempt == MAX_RETRIES:
                print(f"Giving up on question {idx}")
                with open(output_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps({
                        "question": question,
                        "answer": "TIMEOUT",
                        "gt": gt
                    }, ensure_ascii=False) + "\n")


async def main(args):
    input_file = "data/geneturing.json"

    if not os.path.exists(input_file):
        print(
            f"geneturing.json file not found at {input_file}. Please download it from the specified source and place it in the 'data' directory.")
        exit(1)

    if not args.output_dir:
        output_file = f"answers_{args.task.lower().replace(' ', '_')}.json"
    else:
        output_file = args.output_dir

    with open(input_file, "r") as f:
        questions = json.load(f)

    questions = questions[args.task].items()

    for idx, (question, gt) in enumerate(questions):
        print(f"Processing question {idx}: {question}")
        await ask_question(question, gt, idx, output_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--task",
        choices=[
            'Gene alias', 'Gene disease association', 'Gene location', 'Multi-species DNA aligment', 'SNP location',
            'Human genome DNA aligment', 'Gene name conversion', 'Protein-coding genes', 'Gene SNP association'
        ],
        type=str, required=True, default="Gene alias", help="task to run"
    )
    parser.add_argument(
        "--output_dir",
        type=str, required=True, default="", help="results output directory"
    )

    args = parser.parse_args()

    try:
        asyncio.get_event_loop().run_until_complete(main(args))
    except Exception as e:
        print(f"An error occurred: {e}")
