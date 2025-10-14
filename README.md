# 🧬 GenomAgent

> **From Single to Multi-Agent Reasoning: Advancing GeneGPT for Genomics QA**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)


A state-of-the-art multi-agent framework for genomic question answering that achieves **12% performance improvement** over GeneGPT while reducing computational costs by **79%**.

<div align="center">

| Metric | GenomAgent | GeneGPT (Best) | Improvement |
|--------|------------|----------------|-------------|
| **Average Score** | **0.93** | 0.83 | **+12.0%** |
| **Total Cost** | **$2.11** | $10.06 | **-79.0%** |

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Architecture](#-genomagent-architecture)
- [Key Results](#-key-results)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Evaluation](#-evaluation)
- [Reproducibility](#-reproducibility-study)

---

## 🎯 Overview

**GenomAgent** is a hierarchical multi-agent framework that orchestrates specialized autonomous agents to efficiently process genomics queries across heterogeneous databases (NCBI, HGNC, UCSC).

### Key Features

- 🤖 **Multi-Agent Architecture**: 4 core agents + 3 specialized utility agents
- 🔄 **Multi-Source Retrieval**: Parallel queries across NCBI, HGNC, and UCSC databases
- ⚡ **Efficient Processing**: Dual-pathway response handling (JSON/HTML) with intelligent caching
- 💰 **Cost-Effective**: 79% reduction in computational costs vs. GeneGPT
- 📊 **State-of-the-Art**: 12% average performance improvement on GeneTuring benchmark

### Problem Statement

Large language models (LLMs)* show promise for genomic question answering but face critical limitations:

In our analysis of GeneGPT, we identify three primary error categories:
- **E1 - Incomplete Data Coverage**: Correct answers don't exist in single databases
- **E2 - Parsing Failures**: LLMs don't generate API calls in expected formats
- **E3 - Context Loss**: Large API responses cause LLMs to lose focus on original queries

GenomAgent addresses all three error categories through coordinated multi-agent orchestration.

---

## 🏗 GenomAgent Architecture

### System Overview

![GenomAgent Architecture](assets/GenomAgent.png)

The architecture consists of a hierarchical multi-agent system with four core agents and three supporting agents working in coordination:

### Agent Hierarchy

#### Core Agents (4)

1. **Task Detection Agent**: Query routing and intent classification
2. **MCP Agent**: Multi-source coordination protocol orchestrator
3. **Response Handler Agent**: Dual-pathway response processor
4. **Final Decision Agent**: Consensus-based answer synthesis

#### Supporting Agents (3)

5. **Feature Extractor Agent**: JSON schema summarization
6. **Code Writer Agent**: Dynamic extraction script generation
7. **Code Executor Agent**: Script execution with caching

---

## 📊 Key Results

### GeneTuring Benchmark Performance

#### Table 1: Task Category Performance

| Category | Tasks | GenomAgent | GeneGPT Best | Improvement | Cost Saving |
|----------|-------|------------|--------------|-------------|-------------|
| **Nomenclature** | 2 | **0.98** | 0.92 | **+6.5%** | **73.6%** |
| **Genomic Location** | 3 | **0.98** | 0.88 | **+11.4%** | **62.7%** |
| **Functional Analysis** | 2 | **0.89** | 0.84 | **+4.8%** | **85.0%** |
| **Sequence Alignment** | 2 | **0.85** | 0.66 | **+28.8%** | **68.4%** |
| **Overall** | 9 | **0.93** | 0.83 | **+12.0%** | **79.0%** |

### Performance-Cost Tradeoff Analysis

```
              Performance Score vs. Total Cost
1.0 ┤                                    
    │  ● GenomAgent (0.93, $2.11)
0.9 ┤                          
    │              ○ GeneGPT Slim (0.83, $10.06)
0.8 ┤               ○ GeneGPT Full (0.80, $11.14)        
    │                    ○ GeneGPT Turbo (0.78, $16.76)
0.7 ┤                          
    │                                    
0.6 ┤                        
    │                                    
0.5 ┤                                    
    └────────────────────────────────────
     $0    $5    $10   $15   $20
              Total Cost ($)

● = GenomAgent (High Value Region)
○ = GeneGPT variants
```
![Performance Comparison](assets/performance_cost.png)


---

## 🔬 Reproducibility Study

### Table 3: GeneGPT Reproduction Results

#### Turbo Configuration (GPT-4o-mini)

| Task | GeneGPT Original | Reproduced | Relative Diff |
|------|-----------------|-----------|--------------|
| Gene Alias | 0.64 | 0.68 | **+6.25%** |
| Name Conv. | 1.00 | 0.98 | -2.00% |
| SNP Assoc. | 0.96 | 0.90 | -6.25% |
| Gene Loc. | 0.54 | 0.54 | 0.00% |
| SNP Loc. | 0.98 | 0.92 | -6.12% |
| Disease Assoc. | 0.63 | 0.56 | -11.11% |
| Protein Genes | 0.96 | 0.80 | -16.67% |
| DNA→Human | 0.42 | 0.07 | -83.33% |
| DNA→Species | 0.88 | 0.62 | -29.55% |

#### Lang Configuration (LangGraph)

| Task | GeneGPT Original | Reproduced | Relative Diff |
|------|-----------------|-----------|--------------|
| Gene Alias | 0.76 | 0.76 | 0.00% |
| Name Conv. | 0.02 | 0.92 | **+4500%** |
| SNP Assoc. | 0.90 | 1.00 | **+11.11%** |
| Gene Loc. | 0.54 | 0.72 | **+33.33%** |
| SNP Loc. | 0.74 | 1.00 | **+35.14%** |
| Disease Assoc. | 0.39 | 0.76 | **+94.87%** |
| Protein Genes | 0.90 | 1.00 | **+11.11%** |
| DNA→Human | 0.06 | 0.31 | **+416.67%** |
| DNA→Species | 0.54 | 0.54 | 0.00% |

### Error Analysis

| Error Type | Description | GeneGPT Impact | GenomAgent Solution |
|-----------|-------------|----------------|---------------------|
| **E1** | Incomplete data coverage | High | Multi-source retrieval |
| **E2** | Stop-token parsing failures | Very High | Structured agent interaction |
| **E3** | Context loss from large responses | Medium | Targeted information extraction |

---

## 💻 Installation

### Prerequisites

- Python 3.9 or higher
- Azure Open API key (for GPT-4o-mini)

### Setup Instructions

```bash
# Clone the repository
git clone https://anonymous.4open.science/r/genomagent-15C3
cd genomagent

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies for Python and Node.js
pip install -r requirements.txt
npm install --save 

# Build the MCP module
npm run build

# Configure environment variables
cp .env.example .env
# Edit .env with your API keys
```

Download the GeneTuring dataset from [here](https://github.com/ncbi/GeneGPT/blob/main/data/geneturing.json) and place it in the `data/geneturing.json` directory.


### Environment Configuration

Create a `.env` file with the following:

```bash
# OpenAI Configuration
MCP_PATH=dist/index.js
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_API_BASE=https://<PROJECT>.openai.azure.com/openai/deployments/<DEPLOYMENT_NAME>
OPENAI_API_VERSION=2025-01-01-preview
OPENAI_MODEL_NAME=gpt-4o-mini

# LangFuse Configuration 
# For documentation and setup refer to https://langfuse.com/integrations/frameworks/google-adk
LANG_FUSE_SECRET_KEY=sk-lf-your-secret-key-here
LANG_FUSE_PUBLIC_KEY=pk-lf-your-public-key-here
LANG_FUSE_HOST=http://localhost:3000
```


## 🚀 Quick Start

### Basic Usage

```shell
adk web --port 8080
```

Open the web interface at `http://localhost:8080` to interact with GenomAgent.
Ask genomics questions and get answers in real-time.

```markdown
question = "What is the chromosomal location of the BRCA1 gene?"
chr:17
```

## 📈 Evaluation

### Running GeneTuring Benchmark

```bash
# Run benchmark tasks
python main.py --task gene_alias --output results/
```

### Available Tasks

#### Nomenclature Tasks
- `gene_alias`: Gene symbol to name conversion
- `name_conversion`: Standardize gene nomenclature

#### Genomic Location Tasks
- `snp_association`: SNPs associated with genes
- `gene_location`: Chromosomal positions
- `snp_location`: SNP genomic coordinates

#### Functional Analysis Tasks
- `disease_association`: Gene-disease relationships
- `protein_genes`: Genes encoding proteins

#### Sequence Alignment Tasks
- `dna_to_human`: Align to human genome
- `dna_to_species`: Cross-species alignment

### Custom Evaluation

```python
python evaluate.py --results_dir results/genomagent_results
```


---

## 📊 Project Structure

```
genomagent/
├── README.md                         # Project documentation
├── requirements.txt                  # Python dependencies
├── .env.example                      # Environment configuration template
├── .gitignore                        # Git ignore rules
│
├── agent/                            # Multi-agent system implementation
│   ├── __init__.py
│   ├── agent.py                      # Root agent and LLM configurations
│   ├── conditional_agent.py          # GeneAgent orchestration logic
│   ├── code_executor.py              # Python/JavaScript code execution
│   ├── task_loader.py                # YAML task configuration loader
│   ├── data_schema.py                # Pydantic schemas (DetectionOutput, FieldPaths)
│   ├── constants.py                  # Task name constants
│   └── utils.py                      # Helper functions (schema extraction, JSON processing)
│
├── reproducibility/                  # GeneGPT baseline implementations
│   ├── README.md                     # Reproducibility study documentation
│   ├── turbo.py                      # GPT-4o-mini stop-token implementation
│   └── lang.py                       # LangGraph ReAct implementation
│
├── tasks.yaml                        # Task configurations (9 GeneTuring tasks)
├── prompt.py                         # Agent prompts and instructions
├── main.py                           # Main execution script
├── evaluate.py                       # Evaluation metrics and scoring
├── metrics_cost.py                   # LangFuse cost analysis
├── plot.py                           # Performance visualization (Plotly)
│
├── data/                             # Dataset directory
│   └── geneturing.json               # GeneTuring benchmark (50 Q&A pairs × 9 tasks)
│
├── results/                          # Evaluation results
│   └── genomagent_results/           # GenomAgent output files
│       ├── gene_alias.json
│       ├── gene_location.json
│       └── ...
│
└── figures/                          # Paper figures and assets
    ├── GenomAgent.png                # Architecture diagram
    └── performance_cost.png          # Performance-cost plot
```
---

## 🙏 Acknowledgments

- **[GeneGPT](https://github.com/ncbi/GeneGPT) Team** for the original paper and baseline implementation
- **GeneTuring Benchmark** for the evaluation framework
- **Google Agent Development Kit ([ADK](https://google.github.io/adk-docs/))** for the multi-agent infrastructure
- **NCBI, HGNC, UCSC** for providing comprehensive genomics databases
- **[LangFuse](https://langfuse.com/)** for measurement tools


---

<div align="center">

**Made with ❤️ for the Genomics Research Community**

⭐ **Star us on GitHub** if GenomAgent helps your research!

</div>