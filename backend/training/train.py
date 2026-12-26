"""Tune DistilBERT on Vietnamese HSMT clauses, evaluate and serve local inference."""

import argparse
import copy
import json
import random
import sqlite3
import sys
import time
from pathlib import Path

import torch
from clauses import (
    ANCHOR_LABELS,
    LABELS,
    clause_texts,
    extract_value,
    rule_label,
    without_id,
)
from safetensors.torch import load_file, save_file
from torch import nn
from transformers import AutoModel, AutoTokenizer

HERE = Path(__file__).resolve().parent
BASE_ID = "distilbert/distilbert-base-multilingual-cased"
REVISION = "45c032ab32cc946ad88a166f7cb282f58c753c2e"
SEED = 20261226


class LowRankProjection(nn.Module):
    def __init__(self, original, rank=4):
        super().__init__()
        self.original = original
        self.down = nn.Linear(original.in_features, rank, bias=False)
        self.up = nn.Linear(rank, original.out_features, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, inputs):
        return self.original(inputs) + self.up(self.down(inputs)) * 2


class ClauseClassifier(nn.Module):
    def __init__(self, base):
        super().__init__()
        self.encoder = AutoModel.from_pretrained(base, local_files_only=True)
        self.encoder.requires_grad_(False)
        attention = self.encoder.transformer.layer[-1].attention
        attention.q_lin = LowRankProjection(attention.q_lin)
        attention.v_lin = LowRankProjection(attention.v_lin)
        self.head = nn.Linear(self.encoder.config.dim, len(LABELS))
        self.tokenizer = AutoTokenizer.from_pretrained(base, local_files_only=True)

    def forward(self, sentences):
        tokens = self.tokenizer(
            sentences, padding=True, truncation=True, max_length=96, return_tensors="pt"
        ).to(self.head.weight.device)
        vectors = self.encoder(**tokens).last_hidden_state
        weights = tokens["attention_mask"].unsqueeze(-1)
        return self.head((vectors * weights).sum(1) / weights.sum(1))

    def adapter(self):
        return {
            k: v.detach().cpu().contiguous()
            for k, v in self.named_parameters()
            if v.requires_grad
        }


def partitions(db, limit):
    if not db.is_file():
        raise ValueError(f"Không tìm thấy SQLite: {db}")
    with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        codes = [
            x[0] for x in conn.execute("SELECT code FROM demo2_tender ORDER BY code")
        ]
        random.Random(SEED).shuffle(codes)
        codes = codes[:limit]
        if len(codes) < 12:
            raise ValueError("Cần ít nhất 12 mã gói để chia ba tập.")
        ntrain, nvalid = int(len(codes) * 0.7), int(len(codes) * 0.15)
        groups = {
            "train": codes[:ntrain],
            "validation": codes[ntrain : ntrain + nvalid],
            "test": codes[ntrain + nvalid :],
        }
        result = {}
        for name, group in groups.items():
            data = []
            for code in group:
                for version, html, requirements in conn.execute(
                    "SELECT version,hsmt_html,requirements FROM demo2_revision WHERE code=? ORDER BY version",
                    (code,),
                ):
                    fields = {f["id"]: f for f in json.loads(requirements)}
                    for anchor, quote in clause_texts(html).items():
                        label = ANCHOR_LABELS.get(anchor, "other")
                        field = fields[anchor]
                        gold = (
                            {
                                "field": label,
                                "amount": field["amount"],
                                "unit": field["unit"],
                            }
                            if label != "other"
                            else None
                        )
                        data.append(
                            {
                                "code": code,
                                "version": version,
                                "anchor": anchor,
                                "text": without_id(quote),
                                "gold": gold,
                            }
                        )
            result[name] = data
    return result, groups


def read_challenge():
    return [
        json.loads(line)
        for line in (HERE / "challenge.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def predict(model, rows, batch):
    model.eval()
    results = []
    with torch.inference_mode():
        for start in range(0, len(rows), batch):
            subset = rows[start : start + batch]
            labels = model([row["text"] for row in subset]).argmax(1).tolist()
            results.extend(
                extract_value(LABELS[i], row["text"]) for i, row in zip(labels, subset)
            )
    return results


def score(rows, predicted):
    correct = wrong = missed = false_positive = empty_correct = 0
    failures = []
    for row, result in zip(rows, predicted, strict=True):
        gold = row["gold"]
        if not gold and not result:
            empty_correct += 1
        elif not gold:
            false_positive += 1
        elif not result:
            missed += 1
        elif result == gold:
            correct += 1
        else:
            wrong += 1
        if gold != result:
            failures.append({**row, "prediction": result})
    return {
        "n": len(rows),
        "correct_fields": correct,
        "wrong_fields": wrong,
        "missed": missed,
        "false_positive": false_positive,
        "correct_empty": empty_correct,
        "exact": (correct + empty_correct) / len(rows),
        "cited_correct_fields": correct,
        "errors": failures[:3],
    }


def train(args):
    started = time.perf_counter()
    rows, groups = partitions(args.db, args.limit)
    challenge = read_challenge()
    model = ClauseClassifier(args.base).to(args.device)
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad], lr=0.003
    )
    best, best_state, history = -1, None, []
    for epoch in range(args.epochs):
        model.train()
        order = list(rows["train"])
        random.Random(SEED + epoch).shuffle(order)
        for start in range(0, len(order), args.batch):
            subset = order[start : start + args.batch]
            labels = [
                LABELS.index(row["gold"]["field"] if row["gold"] else "other")
                for row in subset
            ]
            logits = model([row["text"] for row in subset])
            loss = nn.functional.cross_entropy(
                logits, torch.tensor(labels, device=args.device)
            )
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                [p for p in model.parameters() if p.requires_grad], 1
            )
            optimizer.step()
        valid = score(
            rows["validation"], predict(model, rows["validation"], args.batch)
        )["exact"]
        history.append(valid)
        if valid > best:
            best, best_state = valid, copy.deepcopy(model.adapter())
        print(f"Epoch {epoch + 1}: validation {valid:.3f}", file=sys.stderr, flush=True)
    args.out.mkdir(exist_ok=True, parents=True)
    save_file(best_state, args.out / "adapter.safetensors")
    model.load_state_dict(load_file(args.out / "adapter.safetensors"), strict=False)
    results = {}
    for name, split in (("held_out", rows["test"]), ("challenge", challenge)):
        results[name] = {
            "rules": score(
                split,
                [extract_value(rule_label(row["text"]), row["text"]) for row in split],
            ),
            "adapted": score(split, predict(model, split, args.batch)),
        }
    report = {
        "base": BASE_ID,
        "revision": REVISION,
        "seed": SEED,
        "device": args.device,
        "rank": 4,
        "trainable_parameters": sum(x.numel() for x in best_state.values()),
        "doc_counts": {k: len(v) for k, v in groups.items()},
        "row_counts": {k: len(v) for k, v in rows.items()},
        "test_codes": groups["test"],
        "epochs": args.epochs,
        "batch": args.batch,
        "validation_exact": history,
        "elapsed_seconds": round(time.perf_counter() - started, 2),
        "external_api_calls": 0,
        "results": results,
    }
    (args.out / "evaluation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(report, ensure_ascii=False))


def infer(args):
    metadata = json.loads((args.out / "evaluation.json").read_text(encoding="utf-8"))
    if metadata["revision"] != REVISION or metadata["base"] != BASE_ID:
        raise ValueError("Adapter không khớp checkpoint.")
    model = ClauseClassifier(args.base).to(args.device)
    weights = load_file(args.out / "adapter.safetensors")
    if set(weights) != set(model.adapter()):
        raise ValueError("Bộ trọng số adapter không đầy đủ.")
    model.load_state_dict(weights, strict=False)
    clauses = json.load(sys.stdin)
    rows = [{"text": without_id(clause["quote"])} for clause in clauses]
    fields = predict(model, rows, args.batch)
    print(
        json.dumps(
            [
                {"id": c["id"], "quote": c["quote"], "result": v}
                for c, v in zip(clauses, fields)
            ],
            ensure_ascii=False,
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["train", "infer"])
    parser.add_argument(
        "--db", type=Path, default=HERE.parents[1] / "data/workspace.sqlite3"
    )
    parser.add_argument("--base", type=Path, default=HERE / ".local/base")
    parser.add_argument("--out", type=Path, default=HERE / "model")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--limit", type=int, default=120)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch", type=int, default=16)
    args = parser.parse_args()
    if min(args.limit, args.epochs, args.batch) < 1:
        parser.error("Các giới hạn phải dương.")
    random.seed(SEED)
    torch.manual_seed(SEED)
    torch.set_num_threads(3)
    if args.action == "train":
        train(args)
    else:
        infer(args)


if __name__ == "__main__":
    main()
