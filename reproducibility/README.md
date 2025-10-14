# 🔬 GeneGPT Reproducibility Study

This directory contains our reproducibility implementation of GeneGPT for genomic question answering, adapted for modern LLM APIs.

## 📋 Overview

The original GeneGPT system relied on deprecated models (`code-davinci-002` and `GPT-3.5-turbo-16k`, discontinued in 2023-2024). This reproducibility study:

1. **Validates** the original GeneGPT methodology
2. **Adapts** the system to work with current LLM APIs (GPT-4o-mini)
3. **Identifies** key limitations that motivated GenomAgent's design
4. **Documents** performance on the GeneTuring benchmark

## 🎯 Key Findings

Our reproduction identified **three critical error categories** in GeneGPT:

| Error Type | Description | Impact | GenomAgent Solution |
|-----------|-------------|---------|---------------------|
| **E1** | Incomplete data coverage - answers don't exist in single NCBI database | High | Multi-source retrieval |
| **E2** | Stop-token parsing failures - LLM doesn't generate API calls in expected format | Very High | Structured agent interaction |
| **E3** | Context loss - large API responses cause LLM to lose focus | Medium | Targeted extraction |


## 🏗 Implemented Configurations

We replicated two GeneGPT variants:

### 1. Turbo Configuration (`turbo.py`)

**Original:** GPT-3.5-turbo-16k  
**Reproduced:** GPT-4o-mini

- Uses stop-token mechanism (`->`, `\n\nQuestion`)
  - We added `]` as a stop token to improve URL extraction
  - We explicitly prompt the model to use `[URL]` format
- Sequential API call execution
- Prompt-based API documentation

### 2. Lang Configuration (`lang.py`)

**Original:** LangChain (unspecified version, but deprecated)  
**Reproduced:** LangGraph (modern replacement)

- ReAct-style reasoning framework
- Tool-based API interaction
- Agent executor with 20 max iterations

## 🔧 Key Implementation Details

### Challenges Addressed

#### 1. URL Format Compliance
**Problem:** GPT-4o-mini doesn't consistently follow `[URL]->` format

**Solution:**
```python
# Explicitly prompted format in turbo.py
prompt += '\nAlways put the urls inside [] and follow the -> pattern\n\n'

# Regex extraction
url_regex = r'\[(https?://[^\[\]]+)\]'
matches = re.findall(url_regex, text)
```

#### 2. Context Window Management
**Problem:** Original truncation discarded critical HTML data

**Solution:**
```python
# Increased context window (GPT-4o-mini supports larger contexts)
cut_length = 36000  # ~16k tokens

# Truncate from start to preserve recent context
if len(q_prompt) > cut_length:
    q_prompt = q_prompt[len(q_prompt) - cut_length:]
```

#### 3. BLAST Timing
**Problem:** NCBI BLAST requires wait time for results

**Solution:**
```python
# Wait for BLAST job completion
if 'blast' in url and 'Get' in url:
    time.sleep(30)
```

#### 4. Output Extraction
**Problem:** Multi-sentence responses vs. single-token answers

**Solution:** Manual extraction required before automatic evaluation (see evaluation section)


## 📊 Reproduction Results

### Performance Comparison (GeneTuring Benchmark)

#### Turbo Configuration

| Task | Original | Reproduced | Relative Diff |
|------|----------|-----------|---------------|
| Gene Alias | 0.64 | 0.68 | **+6.25%** |
| Name Conversion | 1.00 | 0.98 | -2.00% |
| SNP Association | 0.96 | 0.90 | -6.25% |
| Gene Location | 0.54 | 0.54 | 0.00% |
| SNP Location | 0.98 | 0.92 | -6.12% |
| Disease Association | 0.63 | 0.56 | -11.11% |
| Protein Genes | 0.96 | 0.80 | -16.67% |
| DNA→Human | 0.42 | 0.07 | **-83.33%** |
| DNA→Species | 0.88 | 0.62 | -29.55% |

**Analysis:** High variation due to stop-token incompatibility with general-purpose LLMs. System often gets stuck in loops (E2 errors).

#### Lang Configuration

| Task | Original | Reproduced | Relative Diff |
|------|----------|-----------|---------------|
| Gene Alias | 0.76 | 0.76 | 0.00% |
| Name Conversion | 0.02 | 0.92 | **+4500%** |
| SNP Association | 0.90 | 1.00 | **+11.11%** |
| Gene Location | 0.54 | 0.72 | **+33.33%** |
| SNP Location | 0.74 | 1.00 | **+35.14%** |
| Disease Association | 0.39 | 0.76 | **+94.87%** |
| Protein Genes | 0.90 | 1.00 | **+11.11%** |
| DNA→Human | 0.06 | 0.31 | **+416.67%** |
| DNA→Species | 0.54 | 0.54 | 0.00% |

**Analysis:** Consistent improvements with proper ReAct implementation. Dominant errors are E1 (incomplete data) and E3 (context loss).


### Run Turbo Configuration

```bash
# Mask format: [Doc1, Doc2, Ex1, Ex2, Ex3, Ex4]
# Full prompt (all components): 111111
# Slim prompt (2 examples): 110011

python turbo.py 111111
```

**Mask Components:**
- `Bit 0`: Eutils API documentation
- `Bit 1`: BLAST API documentation  
- `Bit 2`: Example 1 (Gene Alias task)
- `Bit 3`: Example 2 (SNP-Gene task)
- `Bit 4`: Example 3 (Gene-Disease task)
- `Bit 5`: Example 4 (BLAST alignment)

**Output:** Results saved to `111111/{task}.json`

### Run Lang Configuration

```bash
# Same mask format as turbo
python lang.py 111111
```

**Output:** Results saved to `111111/{task}.json`

**Error Codes:**
- `"lengthError"`: Context length exceeded
- `"numError"`: Max API calls (10) exceeded
- `"error"`: General execution error

## 🔍 Error Analysis

### Manual Review Methodology

We manually categorized all 450 errors (50 questions × 9 tasks) into:

```python
# Error taxonomy
E1 = "Incomplete data coverage"    # Answer not in NCBI
E2 = "Stop-token parsing failure"  # Wrong API call format  
E3 = "Context loss"                # LLM loses focus on question
```
