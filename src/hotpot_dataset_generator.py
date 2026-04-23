from datasets import load_dataset

def convert_hotpot_row(row, idx: int | None = None):
    """
    Convert a single HotpotQA row into your target schema
    """
    titles = row["context"]["title"]
    sentences = row["context"]["sentences"]

    # Build context list
    context_list = []
    for title, sents in zip(titles, sentences):
        context_list.append({
            "title": title,
            "text": " ".join(sents)  # flatten sentences
        })

    return {
        "qid": f"hp{idx}",
        "difficulty": row.get("level", "unknown"),
        "question": row["question"],
        "gold_answer": row["answer"],
        "context": context_list
    }


def convert_dataset(split="train", limit=5):
    dataset = load_dataset("hotpotqa/hotpot_qa", "distractor", split=split)

    converted = []
    for i, row in enumerate(dataset):
        converted.append(convert_hotpot_row(row, i + 1))
        if limit and i >= limit - 1:
            break

    return converted


if __name__ == "__main__":
    data = convert_dataset(limit=100)
    path = "data/hotpot_converted.json"
    import json
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Converted {len(data)} examples and saved to {path}")