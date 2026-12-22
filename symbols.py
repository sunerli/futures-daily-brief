"""品种管理：在终端里勾选每天要看的期货品种，选完写进 symbols.txt。

用法（在项目目录里执行）：
    python symbols.py
"""
from __future__ import annotations

import subprocess
import sys

from config import BASE_DIR, CATALOG, GROUPS, SYMBOLS_FILE, load_symbol_codes

# 菜单里所有品种按分组顺序排好（编号 1 开始）
_ALL_CODES = [code for _, group in GROUPS for code in group]


def _name_of(code: str) -> str:
    return CATALOG.get(code, (code, 0))[0]


def _print_menu(codes: list[str]) -> None:
    print()
    print("=" * 54)
    print("  品种管理：输入编号 = 启用 / 取消，输入 q = 保存退出")
    print("=" * 54)
    idx = 0
    for title, group in GROUPS:
        print(f"  【{title}】")
        for code in group:
            idx += 1
            mark = "√" if code in codes else " "
            print(f"    {idx:>2}. [{mark}] {_name_of(code)}  ({code})")
    print("-" * 54)
    if codes:
        print("  当前已启用：" + "、".join(_name_of(c) for c in codes))
    else:
        print("  当前已启用：（空，至少选一个）")


def _sync_to_github() -> None:
    """把 symbols.txt 的改动提交并推送到 GitHub（失败了只提示，不影响本地）。"""

    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", *args], cwd=BASE_DIR, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )

    try:
        remote = git("remote")
        if "origin" not in (remote.stdout or ""):
            print("  [提示] 还没配置 GitHub 远程仓库，这次只改本地。")
            return
        git("add", "symbols.txt")
        commit = git("commit", "-m", "调整品种清单（symbols.txt）")
        if commit.returncode != 0 and "nothing to commit" not in (commit.stdout + commit.stderr):
            print("  [提示] 提交没成功：" + (commit.stderr or commit.stdout).strip()[:200])
            return
        pushed = git("push")
        if pushed.returncode == 0:
            print("  [已同步] 推送到 GitHub 成功，下次自动任务就会用新清单。")
        else:
            print("  [提示] 推送失败（可能没联网或没登录 GitHub），改动已存在本地。")
            print("          " + (pushed.stderr or pushed.stdout).strip()[:200])
    except Exception as exc:
        print(f"  [提示] 自动推送没成功：{exc}")


def main() -> int:
    codes = load_symbol_codes()
    original = list(codes)

    while True:
        _print_menu(codes)
        try:
            choice = input("  请输入编号（q 保存退出）：").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return 1

        if choice in ("q", "quit", "exit", ""):
            break
        if not choice.isdigit():
            print("  请输入数字编号，或输入 q 退出。")
            continue

        idx = int(choice)
        if not (1 <= idx <= len(_ALL_CODES)):
            print(f"  没有 {idx} 号，请输入 1 ~ {len(_ALL_CODES)} 之间的编号。")
            continue

        code = _ALL_CODES[idx - 1]
        if code in codes:
            if len(codes) <= 1:
                print("  至少要留一个品种，不能全删。")
                continue
            codes.remove(code)
            print(f"  已取消：{_name_of(code)}（{code}）")
        else:
            codes.append(code)
            print(f"  已启用：{_name_of(code)}（{code}）")

    if codes == original:
        print("  没有改动。")
        return 0

    lines = [
        "# 每天要看的期货品种（一行一个代码）",
        "# 想增删品种：在项目目录运行  python symbols.py  跟着菜单选就行",
        *codes,
        "",
    ]
    SYMBOLS_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"  已保存 symbols.txt：共 {len(codes)} 个品种 → " + "、".join(_name_of(c) for c in codes))

    try:
        answer = input("  要顺便推送到 GitHub 吗？（y = 推送，直接回车 = 只改本地）：").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = ""
    if answer in ("y", "yes"):
        _sync_to_github()
    else:
        print("  好的，只改本地（GitHub 自动任务要等推送后才用新清单）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
