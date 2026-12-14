"""Git diff 기반 테스트 선별 도구 (표준 라이브러리만 사용).

변경된 파일 -> 연결된 기능(직접·간접·공유) -> 그 기능을 검증하는 테스트만 골라 낸다.
- 영향 범위를 확정할 수 없는 변경(전역 파일, 매핑되지 않은 파일)이 있으면 전체 테스트를 고른다.
- --final 이면 항상 전체 회귀(최종 병합 전).
- 영향 기능 중 테스트가 없는 기능과 매핑 갱신이 필요한 파일은 「누락」으로 보고한다.

사용:
  python tools/select_tests.py                  작업 트리 vs HEAD (+새 파일) 를 분석해 보고
  python tools/select_tests.py --base main      기준을 바꿈 (a..b 형태도 가능)
  python tools/select_tests.py --staged         스테이징된 변경만
  python tools/select_tests.py --files a b      git 없이 파일 목록을 직접 지정 (시험용)
  python tools/select_tests.py --run            고른 테스트를 실행 (manage.py test)
  python tools/select_tests.py --final          전체 회귀 (최종 병합 전)
  python tools/select_tests.py --json           기계 판독 출력
"""
import argparse
import json
import os
import subprocess
import sys

import _featmap as fm


def analyze(files, data, tests, final=False):
    features = data["features"]
    full_reasons, missing = [], []
    impacted = {}      # 기능 -> [(파일, 관계)]
    test_files = set()
    notes = {"ignore": [], "docs_tools": []}
    kinds = {}

    for path in files:
        kind = fm.classify(path, data)
        kinds[path] = kind
        if kind == "global":
            full_reasons.append("전역 파일 변경: %s" % path)
        elif kind == "unmapped":
            full_reasons.append("매핑되지 않은 파일: %s" % path)
            missing.append("매핑 추가 필요: %s → docs/feature_map.json" % path)
        elif kind == "test":
            test_files.add(path)
        elif kind == "ignore":
            notes["ignore"].append(path)
            if path.startswith(("docs/", "tools/")):
                notes["docs_tools"].append(path)
        else:
            hit, _ = fm.owners(path, data)
            for fid, rel in hit.items():
                impacted.setdefault(fid, []).append((path, rel))

    if final:
        full_reasons.append("최종 병합 전 전체 회귀(--final)")

    by_feature = {}
    for t in tests:
        for fid in t["features"]:
            by_feature.setdefault(fid, []).append(t)

    selected = {}
    for fid in impacted:
        for t in by_feature.get(fid, []):
            selected[t["label"]] = t
    for t in tests:
        if t["file"] in test_files:
            selected[t["label"]] = t

    untested = sorted(fid for fid in impacted if fid not in by_feature)
    for fid in untested:
        missing.append("영향 기능에 테스트 없음: %s (미검증 영향)" % fid)

    full = bool(full_reasons)
    if not full and not selected and (impacted or test_files):
        full_reasons.append("영향 기능은 있으나 고를 테스트가 하나도 없음 → 확정 불가")
        full = True

    labels = ["bakerydemo.tests"] if full else sorted(selected)
    return {
        "files": files, "kinds": kinds, "impacted": impacted, "selected": sorted(selected),
        "labels": labels, "full": full, "full_reasons": full_reasons,
        "untested": untested, "missing": missing, "notes": notes,
    }


def run_tests(labels):
    manage_dir = fm.ROOT / "bakerydemo"
    venv_py = manage_dir / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    py = str(venv_py) if venv_py.exists() else sys.executable
    cmd = [py, "-W", "ignore", "manage.py", "test", *labels]
    print("실행:", " ".join(cmd))
    return subprocess.run(cmd, cwd=manage_dir).returncode


def main():
    fm.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base")
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--files", nargs="+")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    data = fm.load_map()
    tests, problems = fm.parse_tests(data)
    if args.files:
        files, source = sorted(args.files), "직접 지정"
    elif args.final:
        files, source = [], "최종 회귀"
    else:
        files, source = fm.changed_files(args.base, args.staged)

    result = analyze(files, data, tests, final=args.final)
    result["source"] = source
    result["test_problems"] = problems

    if args.json:
        out = dict(result)
        out["impacted"] = {k: [list(x) for x in v] for k, v in result["impacted"].items()}
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("== 변경 분석 (%s) ==" % source)
        print("변경 파일 %d개" % len(files))
        for p in files:
            print("  [%s] %s" % (result["kinds"][p], p))
        print("\n== 영향 기능 %d개 ==" % len(result["impacted"]))
        for fid in sorted(result["impacted"]):
            rels = sorted({"%s(%s)" % (p.split("/")[-1], r) for p, r in result["impacted"][fid]})
            print("  %s ← %s" % (fid, ", ".join(rels)))
        print("\n== 선택 ==")
        if result["full"]:
            print("전체 테스트 실행 (bakerydemo.tests)")
            for r in result["full_reasons"]:
                print("  이유:", r)
        else:
            print("선별 테스트 %d개" % len(result["labels"]))
            for lab in result["labels"]:
                print("  ", lab)
        if result["notes"]["docs_tools"]:
            print("\n알림: 문서·도구가 바뀌었다 → `check_ids.py` · `check_map.py` 를 다시 실행하라")
        if result["missing"] or problems:
            print("\n== 누락 보고 ==")
            for m in result["missing"] + problems:
                print("  -", m)
        print("\n최종 병합 전에는 --final (전체 회귀) 를 반드시 실행한다.")

    if args.run:
        if not result["labels"]:
            print("실행할 테스트가 없다")
            return 0
        return run_tests(result["labels"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
