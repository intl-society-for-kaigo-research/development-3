# 医療的ケア Level 3 Quarto Book ひな型

## 目的

- `.qmd` 原稿は通常の日本語で書く
- HTMLコメント `<!-- 正解はここ：... -->` は画面に表示しない
- Python + SudachiPyで漢字語の読みを自動取得する
- Pandoc LuaフィルターでHTML ruby / LuaLaTeX rubyに変換する
- HTMLとPDFを同じ原稿から生成する

## 必要な環境

1. Python 3.10以降
2. Quarto
3. TeX Live（LuaLaTeX、bxjsbook、luatexja-ruby、原ノ味フォント等）
4. Pythonパッケージ

```bash
python -m pip install -r requirements.txt
```

## ビルド

プロジェクトのルートで実行します。

```bash
python scripts/build.py html
python scripts/build.py pdf
python scripts/build.py all
```

変換済み原稿は `_build_src/` に作られます。元の `.qmd` は変更しません。
出力先はプロジェクト設定により、プロジェクトルートの `docs/` です。


Windows で RStudio に付随する　Quarto を使用したい場合:

```bash
export PATH="$PATH:/c/Program Files/RStudio/resources/app/bin/quarto/bin"
```

## ルビ処理について

自動処理はSudachi辞書の読みを使います。辞書の読みが正しいとは限らないため、
介護・医療・福祉の専門用語、固有名詞、同音異義語は必ず校正してください。

読みの補正は `dictionaries/reading_overrides.tsv` に
`表記<TAB>ひらがな` の形式で追加します。

## 現段階の制約

このひな型は最初の動作確認用です。Markdownの複雑な構文、表、数式、
複数行にまたがるリンクやHTMLブロックなどでは、自動ルビ処理の対象範囲を
追加調整する必要があります。ビルド後のHTML/PDFを必ず確認してください。

特に「すべての漢字」にルビを付ける要件では、形態素解析の単語単位で
漢字を含む語全体にルビを付けます。送り仮名を含む語にも語全体にルビが
付く場合があります。
