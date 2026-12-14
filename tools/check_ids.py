"""기능 ID / 테스트 ID 자동 검증 하네스 (표준 라이브러리만 사용).

검사 항목: 형식 위반, 중복, 용어 사전 위반, 누락(테스트 없는 기능 / 선언 없는 테스트),
끊어진 참조(없는 기능 ID), 폐기 ID 재사용, 테스트 ID와 기능 ID 불일치,
docs/traceability.md 와 테스트 코드 선언의 불일치.

사용: python tools/check_ids.py            검증 (위반이 있으면 종료 코드 1)
      python tools/check_ids.py --print-table   traceability 표 행을 출력
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ROOT / "docs" / "features.md"
TRACE = ROOT / "docs" / "traceability.md"
GLOSSARY = ROOT / "docs" / "glossary.md"
TESTS_DIR = ROOT / "bakerydemo" / "bakerydemo" / "tests"

F_RE = re.compile(r"^F-([A-Z]+)-(\d{3})$")
T_RE = re.compile(r"^T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})$")
COVERS_RE = re.compile(r"@covers\(([^)]*)\)", re.S)
STR_RE = re.compile(r"""["']([^"']*)["']""")


def read(path):
    return path.read_text(encoding="utf-8")


def table_rows(text):
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            yield cells


def glossary_terms(text):
    domains, types, section = set(), set(), None
    for line in text.splitlines():
        if line.startswith("## DOMAIN"):
            section = domains
        elif line.startswith("## TYPE"):
            section = types
        elif line.startswith("|") and section is not None:
            cell = line.strip("|").split("|")[0].strip()
            if re.fullmatch(r"[A-Z]+", cell):
                section.add(cell)
    return domains, types


def deprecated_ids(text):
    part = text.split("## 폐기된 ID", 1)[-1]
    return set(re.findall(r"[FT]-[A-Z]+-\d{3}(?:-[A-Z]+-\d{3})?", part))


def code_declarations():
    """테스트 코드의 @covers 선언을 {테스트ID: (기능ID 집합, 파일명)} 로 돌려준다."""
    found, errors = {}, []
    for path in sorted(TESTS_DIR.glob("test_*.py")):
        text = read(path)
        for match in COVERS_RE.finditer(text):
            args = match.group(1)
            ids = STR_RE.findall(args)
            m = re.search(r"test_id\s*=\s*[\"']([^\"']*)[\"']", args)
            tid = m.group(1) if m else None
            feats = [i for i in ids if i != tid]
            if tid is None:
                errors.append(f"{path.name}: test_id 없는 @covers 선언")
                continue
            if tid in found:
                errors.append(f"테스트 ID 중복: {tid} ({found[tid][1]}, {path.name})")
            found[tid] = (set(feats), path.name)
        # @covers 없이 test_ 메서드만 있는 경우 검출
        n_tests = len(re.findall(r"^\s+def test_\w+\(", text, re.M))
        n_covers = len(COVERS_RE.findall(text))
        if n_tests != n_covers:
            errors.append(f"{path.name}: test_ 메서드 {n_tests}개, @covers 선언 {n_covers}개 (누락)")
    return found, errors


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    errors = []
    domains, types = glossary_terms(read(GLOSSARY))
    dead = deprecated_ids(read(FEATURES))

    features = []
    for cells in table_rows(read(FEATURES)):
        if cells and cells[0].startswith("F-"):
            features.append(cells[0])
    seen = set()
    for fid in features:
        m = F_RE.match(fid)
        if not m:
            errors.append(f"기능 ID 형식 위반: {fid}")
        elif m.group(1) not in domains:
            errors.append(f"기능 ID의 DOMAIN이 용어 사전에 없음: {fid}")
        if fid in seen:
            errors.append(f"기능 ID 중복: {fid}")
        if fid in dead:
            errors.append(f"폐기된 기능 ID 재사용: {fid}")
        seen.add(fid)
    feature_set = set(features)

    declared, errs = code_declarations()
    errors += errs

    for tid, (feats, fname) in declared.items():
        m = T_RE.match(tid)
        if not m:
            errors.append(f"테스트 ID 형식 위반: {tid}")
        else:
            if m.group(1) not in domains:
                errors.append(f"테스트 ID의 DOMAIN이 용어 사전에 없음: {tid}")
            if m.group(3) not in types:
                errors.append(f"테스트 ID의 TYPE이 용어 사전에 없음: {tid}")
            if f"F-{m.group(1)}-{m.group(2)}" not in feats:
                errors.append(f"테스트 ID {tid} 는 기능 F-{m.group(1)}-{m.group(2)} 를 검증해야 함")
        if tid in dead:
            errors.append(f"폐기된 테스트 ID 재사용: {tid}")
        for fid in feats:
            if fid not in feature_set:
                errors.append(f"끊어진 참조: {tid} 가 없는 기능 {fid} 를 참조 ({fname})")

    if "--print-table" in sys.argv:
        for tid in sorted(declared):
            feats, fname = declared[tid]
            print(f"| {tid} | {', '.join(sorted(feats))} | {fname} |")
        return 0

    traced = {}
    for cells in table_rows(read(TRACE)):
        if cells and cells[0].startswith("T-"):
            traced[cells[0]] = set(f.strip() for f in cells[1].split(",") if f.strip())
    for tid in declared:
        if tid not in traced:
            errors.append(f"traceability.md에 없는 테스트: {tid}")
        elif traced[tid] != declared[tid][0]:
            errors.append(f"매핑 불일치: {tid} 문서={sorted(traced[tid])} 코드={sorted(declared[tid][0])}")
    for tid in traced:
        if tid not in declared:
            errors.append(f"traceability.md에만 있는 테스트(끊어진 참조): {tid}")

    covered = set().union(*(f for f, _ in declared.values())) if declared else set()
    for fid in sorted(feature_set - covered):
        errors.append(f"테스트가 없는 기능: {fid}")

    if errors:
        print("ID 검증 실패:")
        for e in errors:
            print(" -", e)
        return 1
    print(f"ID 검증 통과: 기능 {len(feature_set)}개, 테스트 {len(declared)}개")
    return 0


if __name__ == "__main__":
    sys.exit(main())
