"""기능-코드-테스트 매핑 검증 하네스 (표준 라이브러리만 사용).

검사 항목(누락·불일치가 있으면 보고하고 종료 코드 1):
  M-01 매핑 파일의 기능 ID 형식·유일성
  M-02 docs/features.md 의 모든 기능이 매핑에 있는가 (기능 추가 시 매핑 누락)
  M-03 매핑의 모든 기능이 features.md 또는 FEATURE_CHECKLIST.md 에 있는가 (끊어진 참조)
  M-04 모든 기능에 직접 코드가 1개 이상 있는가
  M-05 direct/indirect/shared 경로가 실제 파일과 맞는가 (이름 변경·삭제로 낡은 항목)
  M-06 shared consumers 가 실제 기능과 맞는가
  M-07 저장소의 모든 파일이 매핑·전역·제외 중 하나에 속하는가 (새 파일 누락)
  M-08 테스트의 @covers 기능이 모두 매핑에 있는가, @covers 없는 테스트가 없는가
  M-09 docs/FEATURE_MAP.md 의 생성 구간이 매핑·테스트와 같은가 (확장 시 MD 동기화)

사용: python tools/check_map.py            검증
      python tools/check_map.py --render   FEATURE_MAP.md 생성 구간을 갱신
"""
import sys

import _featmap as fm


def main():
    fm.utf8_stdout()
    errors, infos = [], []
    data = fm.load_map()
    features = data["features"]
    registered, planned = fm.feature_ids_from_docs()
    files = fm.repo_files()
    tests, problems = fm.parse_tests(data)

    # M-01
    for fid in features:
        if not fm.F_ID.match(fid):
            errors.append("M-01 기능 ID 형식 위반: %s" % fid)

    # M-02 / M-03
    for fid in registered:
        if fid not in features:
            errors.append("M-02 features.md 의 기능이 매핑에 없음: %s (docs/feature_map.json 에 코드 매핑을 추가)" % fid)
    for fid in features:
        if fid not in registered and fid not in planned:
            errors.append("M-03 매핑에만 있고 features.md·체크리스트에 없는 기능: %s" % fid)

    # M-04 / M-05
    def resolves(pattern):
        return any(fm.glob_to_regex(pattern).match(f) for f in files)

    for fid, spec in features.items():
        if not spec.get("direct"):
            errors.append("M-04 직접 코드가 없는 기능: %s" % fid)
        for key in ("direct", "indirect"):
            for p in spec.get(key, []):
                if not resolves(p):
                    errors.append("M-05 존재하지 않는 경로(낡은 매핑): %s.%s → %s" % (fid, key, p))
    for g in data["shared"]:
        for p in g["paths"]:
            if not resolves(p):
                errors.append("M-05 존재하지 않는 경로(낡은 매핑): shared %s → %s" % (g["name"], p))
        if not fm.expand_ids(g["consumers"], list(features)):
            errors.append("M-06 consumers 가 어떤 기능과도 맞지 않음: shared %s" % g["name"])
    for p in data["global"]["paths"]:
        if not resolves(p):
            infos.append("정보: global 경로에 해당하는 파일이 아직 없음(미래 파일일 수 있음): %s" % p)
    for grp in data["ignore"]:
        for p in grp["paths"]:
            if not resolves(p):
                infos.append("정보: ignore 경로에 해당하는 파일이 없음: %s" % p)

    # M-07
    unmapped = [f for f in files if fm.classify(f, data) == "unmapped"]
    for f in unmapped:
        errors.append("M-07 매핑되지 않은 파일: %s (feature_map.json 의 features/shared/global/ignore 중 한 곳에 추가)" % f)

    # M-08
    for p in problems:
        errors.append("M-08 " + p)
    for t in tests:
        for fid in t["features"]:
            if fid not in features:
                errors.append("M-08 테스트 %s 가 매핑에 없는 기능 %s 를 참조" % (t["test_id"], fid))

    # M-09
    table = fm.render_table(data, tests, registered, planned)
    section = fm.md_generated_section(table)
    md = fm.read(fm.MD_FILE) if fm.MD_FILE.exists() else ""
    if "--render" in sys.argv:
        if fm.BEGIN not in md or fm.END not in md:
            print("FEATURE_MAP.md 에 생성 구간 표식(%s ... %s)이 없다" % (fm.BEGIN, fm.END))
            return 1
        head, rest = md.split(fm.BEGIN, 1)
        _, tail = rest.split(fm.END, 1)
        fm.MD_FILE.write_text(head + section + tail, encoding="utf-8", newline="\n")
        print("FEATURE_MAP.md 생성 구간을 갱신했다 (기능 %d개)" % len(features))
        return 0
    if fm.BEGIN not in md or fm.END not in md:
        errors.append("M-09 FEATURE_MAP.md 에 생성 구간 표식이 없음")
    else:
        current = md[md.index(fm.BEGIN): md.index(fm.END) + len(fm.END)]
        if current.replace("\r\n", "\n") != section:
            errors.append("M-09 FEATURE_MAP.md 의 표가 매핑·테스트와 다름 → `python tools/check_map.py --render`")

    untested_reg = [f for f in registered if f in features and not any(f in t["features"] for t in tests)]
    untested_plan = [f for f in features if f not in registered and not any(f in t["features"] for t in tests)]
    infos.append("정보: 기능 %d개(등록 %d, 예정 %d), 테스트 %d개, 파일 %d개 중 매핑 누락 %d개"
                 % (len(features), len(registered), len(features) - len(registered), len(tests), len(files), len(unmapped)))
    infos.append("정보: 테스트가 없는 등록 기능 %d개, 테스트가 없는 예정 기능 %d개" % (len(untested_reg), len(untested_plan)))

    for line in infos:
        print(line)
    if errors:
        print("매핑 검증 실패 (%d건):" % len(errors))
        for e in errors:
            print(" -", e)
        return 1
    print("매핑 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
