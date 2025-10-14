import argparse
import os
import json

# GeneGPT reference accuracies
GENEGPT_RESULTS = {
    "Gene alias": {"full": 0.80, "slim": 0.84, "turbo": 0.64, "lang": 0.76},
    "Gene name conversion": {"full": 1.00, "slim": 1.00, "turbo": 1.00, "lang": 0.92},
    "Gene SNP association": {"full": 1.00, "slim": 1.00, "turbo": 0.96, "lang": 0.90},
    "Gene location": {"full": 0.62, "slim": 0.66, "turbo": 0.54, "lang": 0.54},
    "SNP location": {"full": 1.00, "slim": 0.98, "turbo": 0.98, "lang": 0.74},
    "Gene disease association": {"full": 0.76, "slim": 0.66, "turbo": 0.63, "lang": 0.39},
    "Protein-coding genes": {"full": 0.76, "slim": 1.00, "turbo": 0.96, "lang": 0.90},
    "DNA to human genome": {"full": 0.44, "slim": 0.44, "turbo": 0.42, "lang": 0.60},
    "DNA to multiple species": {"full": 0.86, "slim": 0.88, "turbo": 0.83, "lang": 0.54},
}

# species name normalizer
SPECIES_MAP = {
    'Caenorhabditis elegans': 'worm',
    'Homo sapiens': 'human',
    'Danio rerio': 'zebrafish',
    'Zebrafish': 'zebrafish',
    'Mus musculus': 'mouse',
    'Saccharomyces cerevisiae': 'yeast',
    'Rattus norvegicus': 'rat',
    'Gallus gallus': 'chicken',
    'Meleagris gallopavo': 'chicken',
    'Mergellus albellus': 'chicken',
    'Alectoris rufa': 'chicken'
}


def parse_location(loc):
    chrom, coords = loc.split(":")
    start, end = coords.split("-")
    return chrom, int(start), int(end)


def evaluate_exact(results):
    correct = sum(1 for r in results if r["answer"] == r["gt"])
    acc = correct / len(results)
    return acc


def evaluate_fractional(results):
    score_sum = 0
    for r in results:
        pred = set([a.strip() for a in r["answer"].split(",") if a.strip()])
        gt = set([g.strip() for g in r["gt"].split(",") if g.strip()])
        if not gt:
            continue
        overlap = len(pred & gt)
        score_sum += overlap / len(gt)
    return score_sum / len(results)


def evaluate_location(results):
    score_sum = 0
    for r in results:
        try:
            a_chr, a_s, a_e = parse_location(r["answer"])
            g_chr, g_s, g_e = parse_location(r["gt"])
        except Exception:
            continue
        score = 0
        if a_chr == g_chr: score += 0.5
        if a_s == g_s: score += 0.25
        if a_e == g_e: score += 0.25
        score_sum += score
    return score_sum / len(results)


def evaluate_species(results):
    correct = 0
    for r in results:
        mapped = SPECIES_MAP.get(r["answer"], r["answer"])
        if mapped == r["gt"]:
            correct += 1
    return correct / len(results)


# Determine evaluator based on filename
def get_evaluator(filename):
    name = filename.lower()
    if "disease" in name:
        return "Gene disease association", evaluate_fractional
    if "multi" in name or "species" in name:
        return "DNA to multiple species", evaluate_species
    if "human" in name:
        return "DNA to human genome", evaluate_location
    if "location" in name and "snp" not in name:
        return "Gene location", evaluate_exact
    if "snp" in name:
        return "SNP location", evaluate_exact
    if "alias" in name:
        return "Gene alias", evaluate_exact
    if "protein" in name:
        return "Protein-coding genes", evaluate_exact
    if "conversion" in name:
        return "Gene name conversion", evaluate_exact
    return None, None



def main(args):
    # --- Main evaluation loop ---
    base_folder = "results/genomagent_results"

    for filename in os.listdir(base_folder):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(base_folder, filename)

        task_name, evaluator = get_evaluator(filename)
        if not evaluator:
            print(f"Skipping {filename} (no evaluator found)")
            continue

        # Load JSONL
        results = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    results.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

        if not results:
            print(f"No valid entries in {filename}")
            continue

        # Compute accuracy
        accuracy = evaluator(results)
        reference = GENEGPT_RESULTS.get(task_name, {})

        print("=" * 70)
        print(f"Task: {task_name}")
        print(f"File: {filename}")
        print(f"GeneGPT reported: {reference}")
        print(f"GenomAgent accuracy: {accuracy:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--results_dir", type=str, default="results/genomagent_results", help="Directory containing result JSON files")

    args = parser.parse_args()

    main(args)