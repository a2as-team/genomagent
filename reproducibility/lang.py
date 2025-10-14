__author__ = 'GenomAgent'

"""
GeneGPT (LangChain 0.3.27 version)
Teach LLMs to use NCBI API — ReAct-based reasoning (modern LangChain)
"""

import json
import os
import re
import sys
import time
import requests

from langchain_openai import AzureChatOpenAI
from langchain.tools import Tool
from langchain.agents import create_react_agent, AgentExecutor
from langchain import hub

# === Azure OpenAI Configuration ===
endpoint = ""
deployment_name = ""
api_key = ""
api_version = "2025-01-01-preview"

llm = AzureChatOpenAI(
    azure_endpoint=endpoint,
    deployment_name=deployment_name,
    openai_api_version=api_version,
    openai_api_key=api_key,
    temperature=0.0,
    max_tokens=1024,
    stop=["->", "\n\nQuestion"]
)


# === Tool Definition ===
def call_api(url: str) -> str:
    """Call a URL (GET) and return its response content (up to 20k chars)."""
    time.sleep(1)
    url = url.replace(' ', '+')
    if url.startswith('https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi?CMD=Get&FORMAT_TYPE=Text&RID='):
        time.sleep(30)
        url = url.replace('"', '').replace('%22','')
    try:
        response = requests.get(url)
        response.raise_for_status()
        content = response.content.decode('utf-8')
        return content
    except Exception as e:
        return f"ERROR: {str(e)}"


# === Prompt Construction ===
def get_prompt_header(mask):
    url_1 = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=gene&retmax=5&retmode=json&sort=relevance&term=LMP10'
    call_1 = call_api(url_1)

    url_2 = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=gene&retmax=5&retmode=json&id=19171,5699,8138'
    call_2 = call_api(url_2)

    url_3 = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=snp&retmax=10&retmode=json&id=1217074595'
    call_3 = call_api(url_3)

    url_4 = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=omim&retmax=20&retmode=json&sort=relevance&term=Meesmann+corneal+dystrophy'
    call_4 = call_api(url_4)

    url_5 = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=omim&retmax=20&retmode=json&id=618767,601687,300778,148043,122100'
    call_5 = call_api(url_5)

    url_6 = 'https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi?CMD=Put&PROGRAM=blastn&MEGABLAST=on&DATABASE=nt&FORMAT_TYPE=XML&QUERY=ATTCTGCCTTTAGTAATTTGATGACAGAGACTTCTTGGGAACCACAGCCAGGGAGCCACCCTTTACTCCACCAACAGGTGGCTTATATCCAATCTGAGAAAGAAAGAAAAAAAAAAAAGTATTTCTCT&HITLIST_SIZE=5'
    call_6 = call_api(url_6)

    try:
        rid = re.search('RID = (.*)\n', call_6).group(1)
    except Exception:
        rid = "ERROR_EXTRACTING_RID"

    url_7 = f'https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi?CMD=Get&FORMAT_TYPE=Text&RID={rid}'
    time.sleep(30)
    call_7 = call_api(url_7)

    prompt = 'Hello. Your task is to use NCBI Web APIs to answer genomic questions.\n'

    if mask[0]:
        # Doc 0 is about Eutils
        prompt += 'You can call Eutils by: "[https://eutils.ncbi.nlm.nih.gov/entrez/eutils/{esearch|efetch|esummary}.fcgi?db={gene|snp|omim}&retmax={}&{term|id}={term|id}]".\n'
        prompt += 'esearch: input is a search term and output is database id(s).\n'
        prompt += 'efectch/esummary: input is database id(s) and output is full records or summaries that contain name, chromosome location, and other information.\n'
        prompt += 'Normally, you need to first call esearch to get the database id(s) of the search term, and then call efectch/esummary to get the information with the database id(s).\n'
        prompt += 'Database: gene is for genes, snp is for SNPs, and omim is for genetic diseases.\n\n'

    if mask[1]:
        # Doc 1 is about BLAST
        prompt += 'For DNA sequences, you can use BLAST by: "[https://blast.ncbi.nlm.nih.gov/blast/Blast.cgi?CMD={Put|Get}&PROGRAM=blastn&MEGABLAST=on&DATABASE=nt&FORMAT_TYPE={XML|Text}&QUERY={sequence}&HITLIST_SIZE={max_hit_size}]".\n'
        prompt += 'BLAST maps a specific DNA {sequence} to its chromosome location among different specices.\n'
        prompt += 'You need to first PUT the BLAST request and then GET the results using the RID returned by PUT.\n\n'

    if any(mask[2:]):
        prompt += 'Here are some examples:\n\n'

    if mask[2]:
        # Example 1 is from gene alias task
        prompt += f'Question: What is the official gene symbol of LMP10?\n'
        prompt += f'[{url_1}]->[{call_1}]\n'
        prompt += f'[{url_2}]->[{call_2}]\n'
        prompt += f'Answer: PSMB10\n\n'

    if mask[3]:
        # Example 2 is from SNP gene task
        prompt += f'Question: Which gene is SNP rs1217074595 associated with?\n'
        prompt += f'[{url_3}]->[{call_3}]\n'
        prompt += f'Answer: LINC01270\n\n'

    if mask[4]:
        # Example 3 is from gene disease association
        prompt += f'Question: What are genes related to Meesmann corneal dystrophy?\n'
        prompt += f'[{url_4}]->[{call_4}]\n'
        prompt += f'[{url_5}]->[{call_5}]\n'
        prompt += f'Answer: KRT12, KRT3\n\n'

    if mask[5]:
        # Example 4 is for BLAST
        prompt += f'Question: Align the DNA sequence to the human genome:ATTCTGCCTTTAGTAATTTGATGACAGAGACTTCTTGGGAACCACAGCCAGGGAGCCACCCTTTACTCCACCAACAGGTGGCTTATATCCAATCTGAGAAAGAAAGAAAAAAAAAAAAGTATTTCTCT\n'
        prompt += f'[{url_6}]->[{rid}]\n'
        prompt += f'[{url_7}]->[{call_7}]\n'
        prompt += f'Answer: chr15:91950805-91950932\n\n'

    return prompt


# === Tool Setup ===
api_call_tool = Tool(
    name="call_api",
    func=call_api,
    description="Call a URL (GET) and return its response content (up to 20k chars)."
)


# === Main Execution ===
if __name__ == '__main__':
    cut_length = 36000

    if len(sys.argv) < 2:
        print("Usage: python exact_lang.py <mask_bits>")
        sys.exit(1)

    str_mask = sys.argv[1]
    mask = [bool(int(x)) for x in str_mask]
    gene_prompt = get_prompt_header(mask)

    print('Prompt ready, length:', len(gene_prompt))

    os.makedirs(str_mask, exist_ok=True)

    with open('data/geneturing.json', 'r') as f:
        qas = json.load(f)

    print("Starting to process tasks...")

    # Load LangChain Hub ReAct structure prompt
    react_prompt = hub.pull("hwchase17/react")

    for task, info in qas.items():
        print(f"Processing task: {task}")
        output_path = os.path.join(str_mask, f"{task}.json")

        if os.path.exists(output_path):
            preds = json.load(open(output_path))
            if len(preds) == 1:
                continue
            output = preds
        else:
            output = []

        done = {entry[0] for entry in output}

        for question, answer in info.items():
            if question in done:
                continue

            print("\n--- New Instance ---")
            print(question)

            q_prompt = gene_prompt + f"Question: {question}\n"
            num_calls = 0
            logs = []

            while True:
                if len(q_prompt) > cut_length:
                    q_prompt = q_prompt[-cut_length:]

                try:
                    time.sleep(10)

                    # Create modern ReAct agent
                    agent = create_react_agent(llm=llm, tools=[api_call_tool], prompt=react_prompt)
                    agent_executor = AgentExecutor(agent=agent, tools=[api_call_tool], verbose=True, max_iterations=20)

                    result = agent_executor.invoke({"input": q_prompt})
                    text = result["output"]

                except Exception as e:
                    print(f"Error: {e}")
                    output.append([question, answer, "error", logs])
                    break

                print(text)
                num_calls += 1
                logs.append([q_prompt, text])

                matches = re.findall(r'\[(https?://[^\[\]]+)\]', text)
                if matches:
                    url = matches[0]
                    if 'blast' in url and 'Get' in url:
                        time.sleep(30)
                    try:
                        call = call_api(url)
                        if 'blast' in url and 'Put' in url:
                            try:
                                rid = re.search('RID = (.*)\n', call.decode('utf-8')).group(1)
                                call = rid
                            except (AttributeError, UnicodeDecodeError) as e:
                                call = rid


                        q_prompt = f"{q_prompt}{text}->[{call}]\n"
                    except Exception as e:
                        q_prompt = f"{q_prompt}{text}->[ERROR: {str(e)}]\n"
                else:
                    output.append([question, answer, text, logs])
                    break

                if num_calls >= 10:
                    output.append([question, answer, "numError", logs])
                    break

            with open(output_path, 'w') as f:
                json.dump(output, f, indent=4)
