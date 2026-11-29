-- Pythonスクリプトが生成する [漢字]{.ruby data-reading="かんじ"} を
-- 出力形式に応じてHTML ruby / LuaLaTeX \ruby に変換する。

function Span(el)
  if not el.classes:includes("ruby") then
    return nil
  end

  local reading = el.attributes["data-reading"]
  if not reading then
    return nil
  end

  local base = pandoc.utils.stringify(el.content)

  if FORMAT:match("html") then
    return pandoc.RawInline(
      "html",
      '<ruby>' .. base .. '<rp>（</rp><rt>' .. reading .. '</rt><rp>）</rp></ruby>'
    )
  elseif FORMAT:match("latex") then
    -- LaTeX引数内で特別な意味を持つ文字を最小限エスケープ
    local safe_base = base:gsub("\\", "\\textbackslash{}")
                         :gsub("([%%#&_$])", "\\%1")
    local safe_reading = reading:gsub("\\", "\\textbackslash{}")
                                 :gsub("([%%#&_$])", "\\%1")
    return pandoc.RawInline("latex", "\\ruby{" .. safe_base .. "}{" .. safe_reading .. "}")
  end

  return nil
end
