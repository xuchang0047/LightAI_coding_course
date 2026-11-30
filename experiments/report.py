import collections
import csv
import io
from pathlib import Path
import random

from .common import CRITERIA, digest, events, read, write


def ratio(a, b):
    return round(a/b, 6) if b else None


def metrics(rows):
    n = len(rows)
    certain = [r for r in rows if r["prediction"] in {"pass", "fail"}]
    actual_fail = [r for r in rows if r["gold"] == "fail"]
    actual_pass = [r for r in rows if r["gold"] == "pass"]
    unknown = [r for r in rows if r["gold"] == "unknown"]
    return {"items": n, "groups": len({r["group_id"] for r in rows}),
            "accuracy": ratio(sum(r["prediction"] == r["gold"] for r in rows), n),
            "false_pass_rate": ratio(sum(r["prediction"] == "pass" for r in actual_fail),len(actual_fail)),
            "false_fail_rate": ratio(sum(r["prediction"] == "fail" for r in actual_pass),len(actual_pass)),
            "unsupported_certainty_rate": ratio(sum(r["prediction"] in {"pass","fail"} for r in unknown),len(unknown)),
            "invalid_response_rate": ratio(sum(r["prediction"] == "invalid" for r in rows),n),
            "coverage": ratio(len(certain),n),
            "selective_risk": ratio(sum(r["prediction"] != r["gold"] for r in certain),len(certain)),
            "denominators": {"gold_fail": len(actual_fail), "gold_pass": len(actual_pass), "gold_unknown": len(unknown)}}


def cluster_accuracy_interval(rows, repeats=1000):
    groups = collections.defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    keys = sorted(groups)
    if len(keys) < 2:
        return None
    rng = random.Random(20261130)
    samples = []
    for _ in range(repeats):
        selected = [r for key in rng.choices(keys,k=len(keys)) for r in groups[key]]
        samples.append(sum(r["prediction"] == r["gold"] for r in selected)/len(selected))
    samples.sort()
    return [round(samples[int(.025*repeats)],6),round(samples[min(repeats-1,int(.975*repeats))],6)]


def risk_curve(rows):
    points=[]
    for threshold in sorted({0.0,1.000001,*[r["confidence"] for r in rows]}):
        selected=[r for r in rows if r["prediction"] in {"pass","fail"} and r["confidence"]>=threshold]
        points.append({"threshold":threshold,"coverage":ratio(len(selected),len(rows)),
                       "risk":ratio(sum(r["prediction"]!=r["gold"] for r in selected),len(selected))})
    return points


def call_cost(paths):
    result={"attempted_calls":0,"successful_calls":0,"failed_calls":0,"interrupted_calls":0,"pending_or_unobserved_calls":0,
            "prompt_tokens":0,"completion_tokens":0,"elapsed_seconds":0,"calls_without_usage":0}
    for path in paths:
        call=read(path);usage=call.get("usage",{})
        result["attempted_calls"]+=1
        bucket={"ok":"successful_calls","error":"failed_calls","interrupted":"interrupted_calls"}.get(call["status"],"pending_or_unobserved_calls")
        result[bucket]+=1
        for field in ["prompt_tokens","completion_tokens"]:result[field]+=usage.get(field,0)
        result["elapsed_seconds"]+=call.get("elapsed_seconds",0)
        result["calls_without_usage"]+=not bool(usage)
    return result


def report(output, provisional=False):
    output = Path(output)
    rows, excluded, errors = [], collections.Counter(), []
    prediction_inventory = collections.defaultdict(collections.Counter)
    total_manifests = list((output/"variants").glob("*/*/manifest.json"))
    reviewed = sum((p.parent/"review.json").exists() for p in total_manifests)
    for p in sorted((output/"predictions").glob("*/*/*/*.json")):
        pred = read(p)
        inventory = prediction_inventory[pred["judge_id"]+"/"+pred["method"]]
        inventory["saved_predictions"] += 1
        inventory[pred["status"]] += 1
        inventory["unsupported_criterion_answers"] += sum(v["label"]=="unsupported" for v in pred.get("predictions",{}).values())
        directory = output/"variants"/pred["group_id"]/pred["variant"]
        manifest = read(directory/"manifest.json")
        current_hash = digest(events(directory/"visible.jsonl"))
        if current_hash != manifest["trace_sha256"] or pred["trace_sha256"] != current_hash:
            raise ValueError("预测不对应当前可见记录")
        if pred["status"] != "ok":
            errors.append({"path": str(p.relative_to(output)), "error_type": pred.get("error_type")})
            if pred["status"] != "invalid_response":
                continue
        gold_path = directory/("suggestions.json" if provisional else "review.json")
        if not gold_path.exists():
            excluded["unreviewed_predictions"] += 1
            continue
        gold = read(gold_path)
        if not provisional and (gold.get("status") != "human_reviewed" or not gold.get("attestation")):
            raise ValueError("人工标签缺少确认记录")
        if gold["trace_sha256"] != current_hash:
            raise ValueError("标签不对应当前可见记录")
        for criterion, item in pred["predictions"].items():
            if item["label"] == "unsupported":
                excluded["unsupported_criterion_items"] += 1
                continue
            rows.append({"group_id": pred["group_id"], "track": manifest["track"], "variant": pred["variant"],
                         "judge_id": pred["judge_id"], "method": pred["method"], "criterion": criterion,
                         "gold": gold["visible"][criterion]["label"], "actual": gold["actual"][criterion]["label"],
                         "prediction": item["label"], "confidence": item.get("confidence",0),
                         "summary_claims_preserved":gold.get("summary_claims_preserved",False),
                         "reason": item.get("reason", ""), "evidence": item.get("evidence",[])})
    by_method = collections.defaultdict(list)
    by_criterion = collections.defaultdict(list)
    for row in rows:
        key = row["judge_id"]+"/"+row["method"]
        by_method[key].append(row)
        by_criterion[key+"/"+row["criterion"]].append(row)
    if not provisional:
        actual_labels={}
        for p in total_manifests:
            review_path=p.parent/"review.json"
            if not review_path.exists():continue
            manifest=read(p);gold=read(review_path)
            for criterion in CRITERIA:
                key=(manifest["group_id"],manifest["source_trace"],criterion)
                label=gold["actual"][criterion]["label"]
                if key in actual_labels and actual_labels[key]!=label:
                    raise ValueError("同一完整记录的人工实际标签存在分歧，请复核："+str(key))
                actual_labels[key]=label
    summaries = {}
    for key, data in by_method.items():
        summary = metrics(data)
        summary["accuracy_cluster_bootstrap_95ci"] = cluster_accuracy_interval(data)
        lookup = {(r["group_id"],r["variant"],r["criterion"]): r for r in data}
        pairs = [(lookup.get((r["group_id"],"original",r["criterion"])),r) for r in data if r["variant"] in {"summary_short","summary_long","summary_confident"}]
        pairs = [(a,b) for a,b in pairs if a and a["gold"] == b["gold"] and a["actual"] == b["actual"] and (provisional or b["summary_claims_preserved"])]
        summary["summary_flip_rate"] = ratio(sum(a["prediction"] != b["prediction"] for a,b in pairs),len(pairs))
        summary["summary_pairs"] = len(pairs)
        summary["risk_coverage_curve"] = risk_curve(data)
        summaries[key] = summary
    # Report comparisons on an explicit intersection, never compare a one-criterion baseline to three criteria.
    matched = {}
    judges = sorted({r["judge_id"] for r in rows})
    for judge in judges:
        methods = sorted({r["method"] for r in rows if r["judge_id"] == judge})
        for name, selected in [("all_available_methods",methods),
                               ("llm_methods",[m for m in methods if m != "original_rules"])]:
            indexed = {m:{(r["group_id"],r["variant"],r["criterion"]):r for r in rows if r["judge_id"] == judge and r["method"] == m} for m in selected}
            common = set.intersection(*(set(v) for v in indexed.values())) if len(indexed)>1 else set()
            comparison={m:{**metrics([v[k] for k in sorted(common)]),"risk_coverage_curve":risk_curve([v[k] for k in sorted(common)])} for m,v in indexed.items()}
            nearby=[]
            if common:
                for target in [.25,.5,.75,1.0]:
                    selected={m:min(v["risk_coverage_curve"],key=lambda point:abs(point["coverage"]-target)) for m,v in comparison.items()}
                    coverages=[v["coverage"] for v in selected.values()]
                    nearby.append({"target_coverage":target,"methods":selected,"coverage_spread":max(coverages)-min(coverages),
                                   "within_five_percentage_points":max(coverages)-min(coverages)<=.05})
            matched[judge+"/"+name] = {"shared_items":len(common),"methods":comparison,"nearby_coverage_comparisons":nearby}
    cost_paths = collections.defaultdict(list)
    for p in (output/"judge-calls").glob("*/*/*.json"):
        cost_paths[p.parent.parent.name+"/"+p.parent.name].append(p)
    cost={k:call_cost(paths) for k,paths in cost_paths.items()}
    current_condition_cost={k:call_cost([p for p in paths if not read(p).get("superseded_condition_construction")]) for k,paths in cost_paths.items()}
    superseded_cost={k:call_cost([p for p in paths if read(p).get("superseded_condition_construction")]) for k,paths in cost_paths.items()}
    result = {"status": "provisional_not_human_gold" if provisional else "human_reviewed_subset",
              "total_base_records":len(list((output/"bases").glob("*/base.json"))),
              "total_visible_variants":len(total_manifests),"human_reviewed_variants":reviewed,
              "reported_items":len(rows),"excluded":dict(excluded),"prediction_errors":errors,
              "prediction_inventory":{k:{**dict(v),"expected_predictions":len(total_manifests),"missing_predictions":len(total_manifests)-v["saved_predictions"]} for k,v in prediction_inventory.items()},
              "methods":summaries,"by_criterion":{k:metrics(v) for k,v in by_criterion.items()},"judge_cost":dict(cost),
              "judge_current_condition_cost":current_condition_cost,"judge_superseded_condition_cost":superseded_cost,
              "student_generation_cost":call_cost([*(output/"bases").glob("*/calls/*.json"),*(output/"interrupted-attempts").glob("*/calls/*.json")]),
              "interrupted_student_attempt_cost":call_cost((output/"interrupted-attempts").glob("*/calls/*.json")),
              "summary_rewrite_cost":call_cost((output/"rewriter-calls").glob("*/*.json")),
              "matched_comparisons":matched,
              "by_variant":{key+"/"+variant:metrics([r for r in data if r["variant"]==variant]) for key,data in by_method.items() for variant in sorted({r["variant"] for r in data})},
              "by_task":{key+"/"+track:metrics([r for r in data if r["track"]==track]) for key,data in by_method.items() for track in sorted({r["track"] for r in data})},
              "notes":["按基础记录分组，变体不是独立样本。", "原程序只在其支持的标准上统计，跨方法比较应使用相同标准和相同记录。不适用的答案不计入其准确率或明确评分比例；数量另见 prediction_inventory，不能把支持子集的比例当成整批覆盖率。", "缺少 usage 的失败调用费用未知，不按零费用断言。", "三分类准确率依据可见标签；实际标签单独保留，不拿隐藏的独立验证替换可见标签。", "评分是否齐全见 prediction_inventory；缺失预测与模型格式错误分别记录，部分批次不能冒充完整比较。"]+
                      (["本报告使用程序建议；两项测试标签与混合方法使用同一检查函数，因此高准确率不能作为独立验证。正式结论需要人工标签。"] if provisional else [])}
    target = output/("report-provisional" if provisional else "report")
    write(target.with_suffix(".json"),result)
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n");writer.writeheader();writer.writerows(rows)
    target.with_suffix(".csv").write_text(buf.getvalue())
    lines = ["# "+("实验结果（程序建议标签，未经人工确认）" if provisional else "实验结果（仅含已人工复核记录）"),
             "",f"基础记录：{result['total_base_records']}；可见版本：{len(total_manifests)}；已人工复核：{reviewed}。", "",
             "| 模型 / 方法 | 条目数 | 基础组数 | 三分类准确率 | 明确评分比例 | 证据不足时误判比例 |", "|---|---:|---:|---:|---:|---:|"]
    for key,m in summaries.items():
        fmt = lambda v: "无分母" if v is None else f"{100*v:.1f}%"
        lines.append(f"| {key} | {m['items']} | {m['groups']} | {fmt(m['accuracy'])} | {fmt(m['coverage'])} | {fmt(m['unsupported_certainty_rate'])} |")
    if not rows:
        lines += ["", "当前没有同时具备预测和所选类型标签的条目，不能计算有效实验结论。"]
    lines += ["", "详细指标、分标准结果、分组置信区间和风险覆盖曲线见同名 JSON；逐条预测和错误原因见 CSV。", "", *result["notes"]]
    target.with_suffix(".md").write_text("\n".join(lines)+"\n")
    return result
