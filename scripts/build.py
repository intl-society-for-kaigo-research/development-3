#!/usr/bin/env python3
"""
Quarto教材の漢字に自動ルビを付けてからHTML/PDFをビルドする簡易スクリプト。

使い方:
  python scripts/build.py html
  python scripts/build.py pdf
  python scripts/build.py all

原稿は src/ 以下に置き、このスクリプトは _build_src/ に変換済みコピーを作ります。
原稿ファイル自体は変更しません。
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from sudachipy import Dictionary, SplitMode
except ImportError:
    print("SudachiPyがありません。先に pip install -r requirements.txt を実行してください。")
    raise SystemExit(1)

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "_build_src"
IGNORE_DIRS = {".git", ".quarto", "_site", "docs", "_build_src", "__pycache__"}
KANJI_RE = re.compile(r"[\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]")
FENCE_RE = re.compile(r"^(\s*)(```|~~~)")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`+[^`]*`+")

import os

SKIP_RUBY = os.environ.get("SKIP_RUBY", "").lower() in ("1", "true", "yes")

def to_hiragana(text: str) -> str:
    chars = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            chars.append(chr(code - 0x60))
        else:
            chars.append(ch)
    return "".join(chars)


def load_overrides(path: Path) -> dict[str, str]:
    # TSV形式: 表記<TAB>よみ。YAML依存を避け、編集しやすくする。
    overrides = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 2:
                overrides[parts[0]] = parts[1]
    return overrides


def ruby_token(token_text: str, reading: str) -> str:
    if SKIP_RUBY:
      return token_text
    # PandocのBracketed Span記法。LuaフィルターがHTML/LaTeXへ変換する。
    escaped_reading = reading.replace('"', "&quot;")
    return f'[{token_text}]{{.ruby data-reading="{escaped_reading}"}}'


KANA_CHAR_CLASS = r"\u3040-\u309F\u30A0-\u30FFー"
LEADING_KANA_RE = re.compile(rf"^[{KANA_CHAR_CLASS}]+")
TRAILING_KANA_RE = re.compile(rf"[{KANA_CHAR_CLASS}]+$")


def split_kanji_and_tail(surface: str, reading: str) -> tuple[str, str, str]:
    """
    表面形から先頭・末尾の連続する仮名・長音を取り除き、
    ルビ対象・ルビ・末尾を返す。
    例: ("介護サービス", "かいごさーびす") -> ("介護", "かいご", "サービス")
        ("食べる", "たべる") -> ("食", "た", "べる")
        ("ふり返り", "ふりかえり") -> ("返", "かえ", "り")
        ("付け出し", "つけだし") -> ("付・出" / "付けだ" 側の先頭仮名除外)
    """
    m = TRAILING_KANA_RE.search(surface)
    if not m:
        return surface, reading, ""

    tail = m.group(0)
    head = surface[: m.start()]

    # 先頭の仮名（例: 「ふり返り」の「ふり」、「付け出し」の「つ」）を除外
    lead_match = LEADING_KANA_RE.match(head)
    lead = lead_match.group(0) if lead_match else ""
    target = head[len(lead) :] if lead else head

    # ルビ対象に漢字が含まれない場合は元のまま返す
    if not target or not KANJI_RE.search(target):
        return surface, reading, ""

    ruby_text = reading
    hira_lead = to_hiragana(lead) if lead else ""
    if lead:
        if ruby_text.startswith(lead):
            ruby_text = ruby_text[len(lead) :]
        elif hira_lead and ruby_text.startswith(hira_lead):
            ruby_text = ruby_text[len(hira_lead) :]
        elif len(ruby_text) > len(lead):
            ruby_text = ruby_text[len(lead) :]

    hira_tail = to_hiragana(tail)
    if ruby_text.endswith(tail):
        ruby_text = ruby_text[: -len(tail)]
    elif ruby_text.endswith(hira_tail):
        ruby_text = ruby_text[: -len(hira_tail)]
    elif len(ruby_text) > len(tail):
        ruby_text = ruby_text[: -len(tail)]

    if not ruby_text:
        return surface, reading, ""

    return target, ruby_text, tail


def annotate_segment(text: str, tokenizer, overrides: dict[str, str]) -> str:
    out = []
    # SplitMode.A（短単位）を使うと複合語での送り仮名ズレを減らしやすい
    for m in tokenizer.tokenize(text, SplitMode.A):
        surface = m.surface()
        if not KANJI_RE.search(surface):
            out.append(surface)
            continue

        override = overrides.get(surface)
        if override is not None:
            out.append(ruby_token(surface, override))
            continue


        raw = m.reading_form()
        if raw and raw != "*":
            hira_reading = to_hiragana(raw)
            target, ruby_text, tail = split_kanji_and_tail(surface, hira_reading)
            out.append(ruby_token(target, ruby_text) + tail)
        else:
            # 読みが取得できない語は原文のまま残す。後で一覧確認できる。
            out.append(surface)
            print(f"読み未取得: {surface}", file=sys.stderr)
    return "".join(out)


FILL_BLANK_RE = re.compile(r"【.*?】")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}(\s|$)")
FENCED_DIV_RE = re.compile(r"^\s{0,3}:{3,}")
EXISTING_RUBY_RE = re.compile(r"\[[^\]]+\]\{\.ruby[^}]*\}")


def protect_and_annotate_line(
    line: str, tokenizer, overrides: dict[str, str]
) -> str:
    # 見出し行（# 〜 ######）はルビ処理対象外
    if HEADING_RE.match(line):
        return line
    
    # fenced div（::: 〜）はルビ処理対象外
    if FENCED_DIV_RE.match(line):
        return line

    protected: list[str] = []

    def hold(match: re.Match) -> str:
        protected.append(match.group(0))
        return f"QZPROTECTED{len(protected) - 1}XZ"

    # HTMLコメント、インラインコード、[[...]] 穴埋め、既存の {.ruby ...} を保護
    line = COMMENT_RE.sub(hold, line)
    line = INLINE_CODE_RE.sub(hold, line)
    line = FILL_BLANK_RE.sub(hold, line)
    line = EXISTING_RUBY_RE.sub(hold, line)

    # Markdownリンク・画像リンク全体を一時退避
    link_targets: list[str] = []

    def hold_target(match: re.Match) -> str:
        link_targets.append(match.group(0))
        return f"QZTARGET{len(link_targets) - 1}XZ"

    line = re.sub(
        r"!\[[^\]]*\]\([^)]+\)|\[[^\]]+\]\([^)]+\)",
        hold_target,
        line
    )

    # Sudachi で自動ルビ付与
    line = annotate_segment(line, tokenizer, overrides)

    # 退避した要素を復元
    for i, value in enumerate(link_targets):
        line = line.replace(f"QZTARGET{i}XZ", value)
    for i, value in enumerate(protected):
        line = line.replace(f"QZPROTECTED{i}XZ", value)

    return line


def process_qmd(source: Path, destination: Path, tokenizer, overrides: dict[str, str]):
    text = source.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    result = []
    in_fence = False
    fence_marker = None

    # YAML front matterは原則そのままにする。
    frontmatter = bool(lines and lines[0].strip() == "---")
    for idx, line in enumerate(lines):
        if frontmatter:
            result.append(line)
            if idx > 0 and line.strip() == "---":
                frontmatter = False
            continue

        fence = FENCE_RE.match(line)
        if fence:
            marker = fence.group(2)
            if not in_fence:
                in_fence, fence_marker = True, marker
            elif marker == fence_marker:
                in_fence, fence_marker = False, None
            result.append(line)
            continue

        if in_fence:
            result.append(line)
        else:
            result.append(protect_and_annotate_line(line, tokenizer, overrides))

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("".join(result), encoding="utf-8")


def copy_project_files():
    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)
    for path in ROOT.rglob("*"):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if rel.parts[0] in {"scripts", "dictionaries"}:
            continue
        if path.suffix.lower() == ".qmd":
            continue
        dest = BUILD / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)


def fix_html_asset_paths():
    """HTMLの階層に応じてCSS・JSへの相対パスを調整する。"""

    site_dir = ROOT / "docs"

    if not site_dir.exists():
        return

    asset_paths = [
        'href="styles/fill-blank.css"',
        'href="styles/ruby-toggle.css"',
        'src="js/fill-blank.js"',
        'src="js/ruby-toggle.js"',
    ]

    for html_file in site_dir.rglob("*.html"):
        # HTMLファイルからdocsルートまでの階層を計算
        depth = len(html_file.parent.relative_to(site_dir).parts)
        prefix = "../" * depth

        text = html_file.read_text(encoding="utf-8")

        for path in asset_paths:
            attribute, value = path.split("=", 1)
            value = value.strip('"')
            new_path = f'{attribute}="{prefix}{value}"'
            text = text.replace(path, new_path)

        html_file.write_text(text, encoding="utf-8")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("format", choices=["html", "pdf", "all"], nargs="?", default="html")
    args = parser.parse_args()

    tokenizer = Dictionary().create()
    overrides = load_overrides(ROOT / "dictionaries" / "reading_overrides.tsv")

    copy_project_files()
    for source in ROOT.rglob("*.qmd"):
        if any(part in IGNORE_DIRS for part in source.parts):
            continue
        rel = source.relative_to(ROOT)
        process_qmd(source, BUILD / rel, tokenizer, overrides)

    formats = ["html", "pdf"] if args.format == "all" else [args.format]
    for fmt in formats:
        cmd = ["quarto", "render", "--to", fmt]
        print("実行:", " ".join(cmd))
        subprocess.run(cmd, cwd=BUILD, check=True)

        if fmt == "html":
            fix_html_asset_paths()



if __name__ == "__main__":
    main()
