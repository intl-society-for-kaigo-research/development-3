
local counter = 0

-- 2. JavaScript文字列のエスケープ
local function escape_js_string(s)
  s = s:gsub("\\", "\\\\")
  s = s:gsub('"', '\\"')
  s = s:gsub("\n", "\\n")
  s = s:gsub("\r", "")
  return s
end

-- 3. 穴埋め要素の生成
local function make_blank_inline(inner)
  counter = counter + 1
  local id = "fb-" .. tostring(counter)

  if quarto.doc.is_format("html") then
    local parts = {}

    for part in (inner .. "|"):gmatch("(.-)|") do
      table.insert(parts, '"' .. escape_js_string(part) .. '"')
    end

    local arg_expr

    if #parts == 1 then
      arg_expr = parts[1]
    else
      arg_expr = "{ answers: [" .. table.concat(parts, ", ") .. "] }"
    end

    local html = string.format(
      '<span id="%s"></span><script>(function(){var f=function(){if(window.createFillBlank)window.createFillBlank("%s",%s);};if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",f,{once:true});}else{f();}})();</script>',
      id, id, arg_expr
    )

    return pandoc.RawInline("html", html)

  elseif quarto.doc.is_format("pdf") then
    return pandoc.RawInline("latex", "\\underline{\\hspace{3cm}}")
  end

  return nil
end

-- 4. インライン列から【...】を抽出して置換
local function process_inlines(inlines)
  local out = {}

  for _, el in ipairs(inlines) do

    if el.t == "Str" and el.text:find("【", 1, true)
       and el.text:find("】", 1, true) then

      local last_pos = 1
      local len = #el.text
      local matched_any = false

      for s, inner, e in el.text:gmatch("()【(.-)】()") do
        matched_any = true

        if s > last_pos then
          table.insert(
            out,
            pandoc.Str(el.text:sub(last_pos, s - 1))
          )
        end

        local repl = make_blank_inline(inner)

        if repl then
          table.insert(out, repl)
        else
          table.insert(
            out,
            pandoc.Str(el.text:sub(s, e - 1))
          )
        end

        last_pos = e
      end

      if matched_any and last_pos <= len then
        table.insert(out, pandoc.Str(el.text:sub(last_pos)))
      end

      if not matched_any then
        table.insert(out, el)
      end

    else
      table.insert(out, el)
    end
  end

  return out
end

-- 5. Pandoc AST の処理
function Pandoc(doc)
  local walk_filter = {
    Inlines = function(inlines)
      return process_inlines(inlines)
    end
  }

  return doc:walk(walk_filter)
end
