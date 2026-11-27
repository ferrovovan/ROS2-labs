#!/usr/bin/env python3
"""Корневая проверка состава сдачи репозитория ROS2-labs.

Формат сдачи этого репозитория: живой опыт + evidence + шаги, поэтому
полный check_practice.py курса (с report.json и ancestry коммита) здесь
не запускается — для ПР01 он и так выполняется в CI её собственного
репозитория. Проверяется то, что обязано быть по манифестам курса:

1. required_paths каждого манифеста prNN.json существуют в ros2-prNN/;
   практики, чья папка пуста (например, gitlink на внешний репозиторий),
   помечаются пропуском;
2. JSON-файлы evidence парсятся;
3. все .py из src/ компилируются (синтаксис);
4. AI_USAGE.md содержит раздел каждой проверяемой ПР;
5. в git не закоммичены артефакты сборки (build/, install/, log/,
   __pycache__/, .pytest_cache/).

Запуск из корня репозитория:
    python3 tools/check_submission.py [.course-kit/v1]
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parent.parent
FORBIDDEN_PARTS = {"build", "install", "log", "__pycache__", ".pytest_cache"}


def workspace_dirs(manifest_dir: Path) -> tuple[dict[str, Path], list[str]]:
    """prNN -> корень практики; отдельно список папок-пустышек (gitlink)."""
    dirs: dict[str, Path] = {}
    skipped: list[str] = []
    for manifest in sorted(manifest_dir.glob("pr*.json")):
        pid = manifest.stem  # pr01..pr14
        candidate = REPO / f"ros2-{pid}"
        if not candidate.is_dir():
            continue
        if not any(candidate.iterdir()):
            skipped.append(pid)  # gitlink или пустая заготовка — сдача не здесь
            continue
        dirs[pid] = candidate
    return dirs, skipped


def check_required_paths(pid: str, root: Path, manifest: dict) -> list[str]:
    errors = []
    for rel in manifest.get("required_paths", []):
        if any(ch in rel for ch in "*?["):
            ok = any(p.is_file() for p in root.glob(rel))
        else:
            ok = (root / rel).is_file()
        if not ok:
            errors.append(f"{pid}: нет обязательного файла {rel} (в {root.name}/)")
    return errors


def check_json_files(pid: str, root: Path) -> list[str]:
    errors = []
    evidence = root / "evidence"
    if not evidence.is_dir():
        return errors
    for path in evidence.rglob("*.json"):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            errors.append(f"{pid}: битый JSON {path.relative_to(REPO)}: {exc}")
    return errors


def check_python_syntax(pid: str, root: Path) -> list[str]:
    errors = []
    src = root / "src"
    if not src.is_dir():
        return errors
    for path in sorted(src.rglob("*.py")):
        if FORBIDDEN_PARTS & set(path.parts):
            continue
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as exc:
            errors.append(f"{pid}: синтаксическая ошибка в {path.relative_to(REPO)}: {exc}")
    return errors


def check_ai_usage(practice_ids: list[str]) -> list[str]:
    ai = REPO / "AI_USAGE.md"
    if not ai.is_file():
        return ["нет AI_USAGE.md в корне репозитория"]
    text = ai.read_text(encoding="utf-8")
    return [
        f"в AI_USAGE.md нет раздела '## PR{pid[2:]}' (для {pid})"
        for pid in practice_ids
        if f"## PR{pid[2:]}" not in text
    ]


def check_no_build_artifacts() -> list[str]:
    tracked = subprocess.run(
        ["git", "-C", str(REPO), "ls-files"],
        check=False,
        capture_output=True,
        text=True,
    )
    if tracked.returncode != 0 or not tracked.stdout.strip():
        return []  # не git или пустой индекс — не о чем судить
    errors = []
    for path in tracked.stdout.splitlines():
        parts = PurePosixPath(path).parts
        if FORBIDDEN_PARTS & set(parts):
            errors.append(f"в git закоммичен артефакт сборки: {path}")
    return errors


def main() -> int:
    kit_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / ".course-kit" / "v1"
    manifest_dir = kit_dir / "practices" / "manifests"
    if not manifest_dir.is_dir():
        print(f"ОШИБКА: нет манифестов в {manifest_dir}", file=sys.stderr)
        return 2

    dirs, skipped = workspace_dirs(manifest_dir)
    if not dirs:
        # Пустой репозиторий (лабы ещё не начаты) — проверять нечего, не ошибка.
        for pid in skipped:
            print(f"  {pid}: пропуск — папка ros2-{pid} пуста")
        print("Лабораторных работ в репозитории пока нет — проверять нечего.")
        errors = check_no_build_artifacts()
        if errors:
            for e in errors:
                print(f"ОШИБКА: {e}")
            return 1
        return 0

    errors: list[str] = []
    for pid, root in dirs.items():
        manifest = json.loads((manifest_dir / f"{pid}.json").read_text(encoding="utf-8"))
        errors += check_required_paths(pid, root, manifest)
        errors += check_json_files(pid, root)
        errors += check_python_syntax(pid, root)
        print(f"  {pid}: проверено {root.name}/")
    for pid in skipped:
        print(f"  {pid}: пропуск — папка ros2-{pid} пуста (сдача во внешнем репозитории?)")

    errors += check_ai_usage(sorted(dirs))
    errors += check_no_build_artifacts()

    print()
    if errors:
        for e in errors:
            print(f"ОШИБКА: {e}")
        print(f"\nПроверено практик: {len(dirs)}. Ошибок: {len(errors)}")
        return 1
    print(f"Состав сдачи в порядке: {len(dirs)} практик, манифесты выполнены.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
