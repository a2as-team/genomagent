import json

from langfuse import Langfuse

langfuse = Langfuse(
    secret_key="",
    public_key="",
    host=""
)

# Verify connection
if langfuse.auth_check():
    print("Langfuse client is authenticated and ready!")
else:
    print("Authentication failed. Please check your credentials and host.")

# Query traces with filters
questions = []
for i in range(1, 10):
    traces = langfuse.api.trace.list(limit=100, page=i)

    try:  # Filter traces that contain the search term
        for trace in traces.data:
            trace_data = trace.dict()  # Convert to string to search
            if not trace_data:
                continue
            question = trace_data.get('input', {}).get('new_message', {}).get('parts', [{'text': None}])[0].get('text')
            if not question:
                continue

            input_tokens = 0
            output_tokens = 0
            observations = trace_data.get('observations', [])
            for observation in observations:
                observation_details = langfuse.api.observations.get(observation)
                usage_details = observation_details.dict().get('usageDetails', {})
                input_tokens += usage_details.get('input', 0)
                output_tokens += usage_details.get('output', 0)

            questions.append({
                "question": question,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens
            })

        print(f"Fetched page {i}, total questions so far: {len(questions)}")
    except Exception as e:
        print(f"Error processing page {i}: {e}")
        continue

# Complete data mapping
data_mapping = {
    '0': 'HUMAN_DNA',
    '1': 'GENE_NAME_CONVERSION',
    '2': 'PROTEIN_CODING',
    '3': 'GENE_DIESE_ASS',
    '4': 'GENE_ALIAS',
    '5': 'SNP_LOCATION',
    '6': 'GENE_LOCATION',
    '7': 'SNP_ASS',
    '8': 'MULTI_DNA'
}

# Initialize entries using data_mapping
entries = {}
for key, name in data_mapping.items():
    entries[name] = {
        'count': 0,
        'total_input_tokens': 0,
        'total_output_tokens': 0,
        'total_tokens': 0
    }

question_modes = [
    'Align the DNA sequence to the human',
    'Convert',
    'Is',
    'What are genes related',
    'What is the official gene symbol of',
    'Which chromosome does SNP',
    'Which chromosome is',
    'Which gene is SNP',
    'Which organism does the DNA sequence'
]

for entry in questions:
    question = entry['question']
    for idx, mode in enumerate(question_modes):
        if question.startswith(mode):
            category_name = data_mapping[str(idx)]
            entries[category_name]['count'] += 1
            entries[category_name]['total_input_tokens'] += entry['input_tokens']
            entries[category_name]['total_output_tokens'] += entry['output_tokens']
            entries[category_name]['total_tokens'] += entry['input_tokens'] + entry['output_tokens']
            break

print(json.dumps(entries, indent=2))