"""기능-코드-테스트 매핑 공통 라이브러리 (표준 라이브러리만 사용).

- 기능 <-> 코드: docs/feature_map.json (원본)
- 기능 <-> 테스트: 테스트 코드의 @covers 선언 (원본)
- 사람이 읽는 표: docs/FEATURE_MAP.md 의 생성 구간 (이 모듈의 render_table 결과)
"""
import ast
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_FILE = ROOT / "docs" / "feature_map.json"
MD_FILE = ROOT / "docs" / "FEATURE_MAP.md"
FEATURES_MD = ROOT / "docs" / "features.md"
CHECKLIST_MD = ROOT / "docs" / "FEATURE_CHECKLIST.md"
BEGIN = "<!-- BEGIN GENERATED MAP -->"
END = "<!-- END GENERATED MAP -->"

F_ID = re.compile(r"^F-([A-Z]+)-(\d{3})$")


def utf8_stdout():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")


def read(path):
    return Path(path).read_text(encoding="utf-8")


# ---------- 글롭 ----------
def glob_to_regex(pat):
    out, i = [], 0
    while i < len(pat):
        c = pat[i]
        if pat.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
            continue
        if pat.startswith("**", i):
            out.append(".*")
            i += 2
            continue
        if c == "*":
            out.append("[^/]*")
        elif c == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(c))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def match_any(path, patterns):
    return any(glob_to_regex(p).match(path) for p in patterns)


# ---------- 매핑 읽기 ----------
def load_map():
    data = json.loads(read(MAP_FILE))
    app = data["app_root"]

    def sub(value):
        if isinstance(value, str):
            return value.replace("$APP", app)
        if isinstance(value, list):
            return [sub(v) for v in value]
        if isinstance(value, dict):
            return {k: sub(v) for k, v in value.items()}
        return value

    return sub(data)


def feature_ids_from_docs():
    """(등록 기능 {id: 이름}, 체크리스트 기능 {id: 이름})"""
    registered, planned = {}, {}
    for line in read(FEATURES_MD).splitlines():
        if line.startswith("| F-"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            registered[cells[0]] = cells[1] if len(cells) > 1 else ""
    for line in read(CHECKLIST_MD).splitlines():
        for m in re.finditer(r"(?:^|(?<= · ))\*\*(F-[A-Z]+-\d{3}) ([^*]+?)\*\*", line):
            planned[m.group(1)] = m.group(2).strip()
    return registered, planned


# ---------- 저장소 파일 목록 / 변경 목록 ----------
def git(*args):
    res = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=ROOT, capture_output=True, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError("git %s 실패: %s" % (" ".join(args), res.stderr.decode("utf-8", "replace")))
    return res.stdout.decode("utf-8")


def repo_files():
    """git이 아는 파일(추적 + 새 파일, .gitignore 제외) 중 디스크에 실제로 있는 것."""
    out = git("ls-files", "-z", "-c", "-o", "--exclude-standard")
    files = {p for p in out.split("\0") if p}
    return sorted(p for p in files if (ROOT / p).exists())


def changed_files(base=None, staged=False):
    """(변경 파일 목록, 설명). 삭제된 파일도 포함한다."""
    names = set()
    if staged:
        out = git("diff", "--name-only", "-z", "--cached")
        names |= {p for p in out.split("\0") if p}
        return sorted(names), "staged"
    if base and ".." in base:
        out = git("diff", "--name-only", "-z", base)
        names |= {p for p in out.split("\0") if p}
        return sorted(names), "diff " + base
    ref = base or "HEAD"
    out = git("diff", "--name-only", "-z", ref)
    names |= {p for p in out.split("\0") if p}
    out = git("ls-files", "-z", "-o", "--exclude-standard")
    names |= {p for p in out.split("\0") if p}
    return sorted(names), "작업 트리 vs " + ref + " (+새 파일)"


# ---------- 테스트 코드 읽기 ----------
def parse_tests(data):
    """@covers 선언을 읽어 [{'test_id','features','label','file'}] 를 돌려준다."""
    app = data["app_root"]
    tests_dir = ROOT / app / "tests"
    pkg = ".".join(Path(app).parts[1:] or Path(app).parts)  # bakerydemo
    found, problems = [], []
    for path in sorted(tests_dir.glob("test_*.py")):
        tree = ast.parse(read(path), filename=str(path))
        rel = path.relative_to(ROOT).as_posix()
        for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
            for fn in [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")]:
                deco = None
                for d in fn.decorator_list:
                    if isinstance(d, ast.Call) and getattr(d.func, "id", getattr(d.func, "attr", "")) == "covers":
                        deco = d
                if deco is None:
                    problems.append("%s: %s.%s 에 @covers 없음" % (rel, cls.name, fn.name))
                    continue
                feats = [a.value for a in deco.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                tid = None
                for kw in deco.keywords:
                    if kw.arg == "test_id" and isinstance(kw.value, ast.Constant):
                        tid = kw.value.value
                label = "%s.tests.%s.%s.%s" % (pkg, path.stem, cls.name, fn.name)
                found.append({"test_id": tid, "features": feats, "label": label, "file": rel})
    return found, problems


# ---------- 분류와 영향 계산 ----------
def expand_ids(globs, all_ids):
    return sorted({i for g in globs for i in all_ids if fnmatch.fnmatchcase(i, g)})


def classify(path, data):
    """global / test / ignore / mapped / unmapped"""
    if match_any(path, data["global"]["paths"]):
        return "global"
    app = data["app_root"]
    if re.fullmatch(re.escape(app) + r"/tests/test_[^/]+\.py", path):
        return "test"
    for group in data["ignore"]:
        if match_any(path, group["paths"]):
            return "ignore"
    if owners(path, data)[0]:
        return "mapped"
    return "unmapped"


def owners(path, data):
    """(영향 기능 {id: 'direct|indirect|shared:이름'}, 이유 목록)"""
    all_ids = list(data["features"])
    hit = {}
    for fid, spec in data["features"].items():
        if match_any(path, spec.get("direct", [])):
            hit.setdefault(fid, "direct")
        elif match_any(path, spec.get("indirect", [])):
            hit.setdefault(fid, "indirect")
    for group in data["shared"]:
        if match_any(path, group["paths"]):
            for fid in expand_ids(group["consumers"], all_ids):
                hit.setdefault(fid, "shared:" + group["name"])
    return hit, list(hit.values())


def render_table(data, tests, registered, planned):
    by_feature = {}
    for t in tests:
        for fid in t["features"]:
            by_feature.setdefault(fid, []).append(t["test_id"])
    all_ids = list(data["features"])
    groups_of = {fid: [] for fid in all_ids}
    for g in data["shared"]:
        for fid in expand_ids(g["consumers"], all_ids):
            groups_of[fid].append(g["name"])

    def short(p):
        return p.replace(data["app_root"] + "/", "")

    rows = ["| 기능 ID | 기능 | 상태 | 직접 코드 | 간접 코드 | 공유 코드 | 테스트 |", "|---|---|---|---|---|---|---|"]
    for fid in sorted(all_ids):
        spec = data["features"][fid]
        name = registered.get(fid) or planned.get(fid, "")
        state = "등록" if fid in registered else "예정"
        direct = "<br>".join("`%s`" % short(p) for p in spec.get("direct", []))
        indirect = "<br>".join("`%s`" % short(p) for p in spec.get("indirect", [])) or "-"
        shared = ", ".join(groups_of[fid]) or "-"
        tl = "<br>".join(sorted(by_feature.get(fid, []))) or "**없음**"
        rows.append("| %s | %s | %s | %s | %s | %s | %s |" % (fid, name, state, direct, indirect, shared, tl))
    return "\n".join(rows)


def md_generated_section(table):
    return BEGIN + "\n" + table + "\n" + END
