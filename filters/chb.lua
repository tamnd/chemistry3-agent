-- The pandoc filter of chb. One Markdown source (the output of chb/md.py and chb/book.py) serves LaTeX and EPUB.
--   Header level 1, attribute num   LaTeX: \chbchapter{num}{title}{id}; with no num, \chbintro{title}{id}
--   Header level 2                  LaTeX: \chbsection{num}{title}{id}; .unnumbered gives no number
--   Header level 3                  LaTeX: \chbsubsection{title}{id}
--   Header level 4                  LaTeX: \chbparagraph{title}{id}
--   Div  latex-env=NAME             LaTeX: \begin{NAME} ... \end{NAME}, after the label of the Div
--   Div  .box title=T               a box (pitfall, check, note, ...): LaTeX \begin{NAME}{T}; EPUB a title line
--   Div  .chbfig num word pdf svg width alt   a figure: LaTeX \chbfig[width]{pdf}{num}{caption}{id}; EPUB the SVG
--   Div  .algorithm                 pseudocode; each line is a paragraph that starts with Span .ln (number, depth)
--   Span latex-cmd=NAME             LaTeX: \NAME{...}
--   Link .pageref to #id            LaTeX: \chbseeref{id}{text}, the text and the page; EPUB: the link
--   Math with \tag{n}               EPUB: the tag leaves the MathML and follows the display as "(n)"
-- In EPUB a heading with a number gets the number in front of its text.

local is_latex = FORMAT:match("latex") ~= nil
local LINES_KEPT = 25   -- a listing of at most this many lines stays on one page; tests check it equals chb/codestyle.py

-- the shared helpers of filters/blocks.lua, from the folder of this filter
package.path = ((PANDOC_SCRIPT_FILE or ""):match("^(.*[/\\])") or "./") .. "?.lua;" .. package.path
local blocks_inlines = require("blocks").blocks_inlines

local function has(el, c)
  for _, x in ipairs(el.classes or {}) do if x == c then return true end end
  return false
end

-- No %s, %a or %w on text: Lua reads bytes, and on macOS with a UTF-8 locale it takes A0 for a space, the last byte of "à".
local function latex_inlines(inl)
  local doc = pandoc.Pandoc({ pandoc.Plain(inl) })
  local s = pandoc.write(doc, "latex")
  return (s:gsub("[ \t\r\n]+$", ""))
end

local function pdf_text(inl)
  local sym = { ell = "ℓ", infty = "∞", mathbb = "", mathrm = "", alpha = "α", beta = "β", gamma = "γ",
                lambda = "λ", mu = "μ", pi = "π", sigma = "σ", chi = "χ", zeta = "ζ", Gamma = "Γ" }
  local t = pandoc.utils.stringify(inl)
  t = t:gsub("\\([A-Za-z]+)", function(w) return sym[w] or w end):gsub("[{}_^\\]", "")
  return t
end

function Header(el)
  if is_latex and has(el, "html-only") then return {} end
  local num = el.attributes["num"]
  if not is_latex then
    el.classes = el.classes:filter(function(c) return c ~= "html-only" end)
    if num then
      el.attributes["num"] = nil
      local inl = { pandoc.Str(num), pandoc.Space() }
      for _, x in ipairs(el.content) do table.insert(inl, x) end
      el.content = inl
    end
    return el
  end
  local title = latex_inlines(el.content)
  if title:find("\\%(") then
    -- mathematics in a heading: the bookmarks get plain text
    title = "\\texorpdfstring{" .. title .. "}{" .. pdf_text(el.content) .. "}"
  end
  local id = el.identifier
  if el.level == 1 then
    if num then
      return pandoc.RawBlock("latex", "\\chbchapter{" .. num .. "}{" .. title .. "}{" .. id .. "}")
    end
    return pandoc.RawBlock("latex", "\\chbintro{" .. title .. "}{" .. id .. "}")
  elseif el.level == 2 then
    return pandoc.RawBlock("latex", "\\chbsection{" .. (num or "") .. "}{" .. title .. "}{" .. id .. "}")
  elseif el.level == 3 then
    return pandoc.RawBlock("latex", "\\chbsubsection{" .. title .. "}{" .. id .. "}")
  end
  return pandoc.RawBlock("latex", "\\chbparagraph{" .. title .. "}{" .. id .. "}")
end

local function md_inlines(text)
  if not text or text == "" then return {} end
  return blocks_inlines(pandoc.read(text, "markdown-auto_identifiers").blocks)
end

local function figure(el)
  local num, cap, word = el.attributes["num"], blocks_inlines(el.content), el.attributes["word"] or ""
  local width = el.attributes["width"] or "0.8"
  if is_latex then
    return pandoc.RawBlock("latex", "\\chbfig[" .. width .. "]{" .. el.attributes["pdf"] .. "}{" .. num .. "}{" ..
      latex_inlines(cap) .. "}{" .. el.identifier .. "}")
  end
  local inl = { pandoc.Strong({ pandoc.Str(word), pandoc.Space(), pandoc.Str(num .. ".") }), pandoc.Space() }
  for _, x in ipairs(cap) do table.insert(inl, x) end
  local pct = tostring(math.floor(tonumber(width) * 100 + 0.5)) .. "%"
  local alt = el.attributes["alt"]                  -- the alt text of md.py: alt= on the block, or of the program
  if not alt or alt == "" then alt = word .. " " .. num end
  local img = pandoc.Image({ pandoc.Str(alt) }, el.attributes["svg"], "", { style = "width: " .. pct })
  return pandoc.Div({ pandoc.Para({ img }), pandoc.Div({ pandoc.Para(inl) }, { class = "caption" }) },
    { id = el.identifier, class = "figure" })
end

local function algorithm(el)
  local out = {}
  for _, b in ipairs(el.content) do
    local c = (b.t == "Para" or b.t == "Plain") and b.content or nil
    if c and #c > 0 and c[1].t == "Span" and has(c[1], "ln") then
      local num = pandoc.utils.stringify(c[1].content)
      local depth = tonumber(c[1].attributes["depth"]) or 0
      local rest = {}
      for i = 2, #c do table.insert(rest, c[i]) end
      if is_latex then
        table.insert(out, pandoc.RawBlock("latex", "\\chbpli{" .. num .. "}{" .. depth .. "}{" ..
          latex_inlines(rest) .. "}"))
      else
        -- the number stays at the left, as in the PDF: its margin makes the depth (0.7em, the size of .ln)
        local wide = 2.2 + 1.4 * depth
        local inl = { pandoc.Span({ pandoc.Str(num) }, { class = "ln", style = "margin-right: " .. 2 * depth .. "em" }) }
        for _, x in ipairs(rest) do table.insert(inl, x) end
        table.insert(out, pandoc.Div({ pandoc.Plain(inl) },
          { class = "algline", style = "padding-left: " .. wide .. "em; text-indent: -" .. wide .. "em" }))
      end
    else
      table.insert(out, b)
    end
  end
  if is_latex then
    table.insert(out, 1, pandoc.RawBlock("latex", "\\begin{chbalgo}"))
    table.insert(out, pandoc.RawBlock("latex", "\\end{chbalgo}"))
    return out
  end
  return pandoc.Div(out, { class = "algorithm" })
end

-- the anchor of a Div, as an empty block when it has none, so that a list of blocks keeps no hole
local function label(el)
  if el.identifier == "" then return pandoc.RawBlock("latex", "") end
  return pandoc.RawBlock("latex", "\\phantomsection\\label{" .. el.identifier .. "}")
end

-- the environments of a Div that are a tcolorbox and have no title; each Div .box is one too
local BOXED = { chbproof = true, chblaw = true, chbreaction = true }
local ROWS_KEPT = 24    -- a table of a box with more rows stays a longtable, which can go on over a page

-- A table in a box, as a tabular. A longtable makes a breakable tcolorbox lose the rule at the foot of the table, and
-- the box ends its page after the table. A table with a note stays a longtable: a tabular prints no note.
local function boxed_table(tab)
  local rows, notes = 0, false
  for _, b in ipairs(tab.bodies) do rows = rows + #b.body end
  tab:walk({ Note = function() notes = true end })
  if rows > ROWS_KEPT or notes then return nil end
  local cap = latex_inlines(blocks_inlines(tab.caption.long))
  tab.caption = { long = {} }
  local s = pandoc.write(pandoc.Pandoc({ tab }), "latex")
  local spec, body = s:match("\\begin{longtable}%[%]{(.-@{})}\n(.*)\\end{longtable}")
  if not spec then return nil end
  body = body:gsub("\\endhead\n", ""):gsub("\\bottomrule\\noalign{}\n\\endlastfoot\n", "")
  if cap ~= "" then cap = "{" .. cap .. "\\par}\\nobreak\\vspace{4pt}\n" end
  return pandoc.RawBlock("latex", "\\begin{center}\\small\\sffamily\n" .. cap .. "\\begin{tabular}{" .. spec .. "}\n" ..
    body .. "\\bottomrule\n\\end{tabular}\n\\end{center}")
end

-- ------------------------------------------------------------------ the widths of the columns of a table
-- pandoc gives the columns of a table with a long line the widths of the dashes in the source, and `| --- | --- |` says
-- nothing: each column gets the same width. Then chb takes the widths from the text of the cells. A row of dashes of
-- different lengths is a choice of the writer and stays.
local LINE = 38.5       -- the width of a table in em of its type (\small sans on a line of 5.35 in)
local given = PANDOC_WRITER_OPTIONS and PANDOC_WRITER_OPTIONS.variables and PANDOC_WRITER_OPTIONS.variables["chbline"]
if given then LINE = tonumber((tostring(given):gsub("%s", ""))) or LINE end   -- a book in larger type (YOUNG_LINE of chb/latex.py)
local GAP = 1.2         -- two \tabcolsep, in em
local NARROW, WIDE = "[%.,;:'!|ijlftrI%(%)%[%] ]", "[mwMW%%@]"

local function word_width(w)
  local n = utf8.len(w) or #w
  local _, thin = w:gsub(NARROW, "")
  local _, wide = w:gsub(WIDE, "")
  local _, caps = w:gsub("[A-LN-VX-Z]", "")
  return 0.52 * n - 0.22 * thin + 0.3 * wide + 0.08 * caps
end

-- the printed length of mathematics: a command is one sign, and braces and scripts take less
local function math_text(t)
  t = t:gsub("\\math[A-Za-z]+", ""):gsub("\\text[A-Za-z]*", ""):gsub("\\operatorname%*?", ""):gsub("\\ce", ""):gsub("\\pu", "")
  t = t:gsub("\\[,;:! ]", ""):gsub("\\frac", ""):gsub("\\[A-Za-z]+", "x"):gsub("[{}$^_&\\]", "")
  return (t:gsub("[ \t\r\n]+", ""))
end

-- the words of a cell, each with its width, and the width of the cell on one line
local function measure(cell)
  local words, line = {}, 0
  local glued = pandoc.List()
  pandoc.Div(cell.contents):walk({
    traverse = "topdown",
    Str = function(x) glued:insert(x.text) end,
    Code = function(x) glued:insert(x.text) end,
    Math = function(x) glued:insert(math_text(x.text)) end,
    RawInline = function(x) glued:insert(x.text:match("^\\[A-Za-z]+{?$") and "" or math_text(x.text)) end,
    Space = function() glued:insert("\0") end,
    SoftBreak = function() glued:insert("\0") end,
    LineBreak = function() glued:insert("\0") end,
  })
  for w in table.concat(glued):gmatch("%Z+") do
    local x = word_width(w)
    table.insert(words, x)
    line = line + x + 0.25
  end
  return words, math.max(line - 0.25, 0)
end

local function table_rows(tab)
  local rows = {}
  for _, r in ipairs(tab.head.rows) do table.insert(rows, r) end
  for _, b in ipairs(tab.bodies) do
    for _, r in ipairs(b.head) do table.insert(rows, r) end
    for _, r in ipairs(b.body) do table.insert(rows, r) end
  end
  for _, r in ipairs(tab.foot.rows) do table.insert(rows, r) end
  return rows
end

-- true when the widths are those of a row of dashes with the same length in each column; pandoc counts the colons
local function same_dashes(tab)
  local colons, sum = {}, 0
  for i, c in ipairs(tab.colspecs) do
    if type(c[2]) ~= "number" then return false end
    colons[i] = (c[1] == "AlignCenter" and 2) or (c[1] == "AlignDefault" and 0) or 1
    sum = sum + colons[i]
  end
  local n = #tab.colspecs
  for dashes = 1, 30 do
    local all, same = n * dashes + sum, true
    for i, c in ipairs(tab.colspecs) do
      if math.abs(c[2] - (dashes + colons[i]) / all) > 1e-6 then same = false end
    end
    if same then return true end
  end
  return false
end

-- The widths that make the table short: the columns start at the width of their longest word, share the rest in
-- proportion to their longest cell, and then give each other half an em at a time while the table gets shorter.
local function fit_widths(tab)
  local n, rows = #tab.colspecs, table_rows(tab)
  if n < 2 or not same_dashes(tab) then return nil end
  local least, most, cells = {}, {}, {}
  for i = 1, n do least[i], most[i] = 1.5, 1.5 end
  for _, r in ipairs(rows) do
    if #r.cells ~= n then return nil end                  -- a cell over two columns
    local line = {}
    for i, c in ipairs(r.cells) do
      local words, long = measure(c)
      for _, w in ipairs(words) do least[i] = math.max(least[i], w + 0.4) end
      most[i] = math.max(most[i], long + 0.4)
      line[i] = long
    end
    table.insert(cells, line)
  end
  local room, low, high = LINE - GAP * (n - 1), 0, 0
  for i = 1, n do
    least[i] = math.min(least[i], room / 2)
    low, high = low + least[i], high + most[i]
  end
  if low >= room then return nil end
  local w = {}
  for i = 1, n do
    if high <= room then w[i] = most[i] * room / high
    else w[i] = least[i] + (most[i] - least[i]) * (room - low) / (high - low) end
  end
  if high > room then
    local function height()
      local h = 0
      for _, line in ipairs(cells) do
        local tall = 1
        for i = 1, n do tall = math.max(tall, line[i] * 1.08 / w[i]) end
        h = h + tall
      end
      return h
    end
    local best = height()
    for _ = 1, 200 do
      local from, to
      for i = 1, n do
        for j = 1, n do
          if i ~= j and w[i] - 0.5 >= least[i] then
            w[i], w[j] = w[i] - 0.5, w[j] + 0.5
            local h = height()
            if h < best - 1e-9 then best, from, to = h, i, j end
            w[i], w[j] = w[i] + 0.5, w[j] - 0.5
          end
        end
      end
      if not from then break end
      w[from], w[to] = w[from] - 0.5, w[to] + 0.5
    end
  end
  for i = 1, n do w[i] = w[i] / room end
  return w
end

function Table(tab)
  -- a reference such as "Section 8.1" does not break in a cell
  tab = tab:walk({ Link = function(a)
    local c = a.content
    if #c == 3 and c[2].t == "Space" and c[3].t == "Str" and c[3].text:match("^[%dA-Za-z]*%.?%d") then
      a.content = { c[1], pandoc.Str("\u{a0}"), c[3] }
      return a
    end
  end })
  local w = fit_widths(tab)
  if not w then return tab end
  tab.colspecs = tab.colspecs:map(function(c, i) return { c[1], w[i] } end)
  return tab
end

-- ------------------------------------------------------------------ what stays on one page
local ROWS_TOGETHER = 12    -- a table of at most this many rows, and of LINES_TOGETHER lines, stays on one page
local LINES_TOGETHER = 30
local MATH = pandoc.List({ "DisplayMath" })

-- the lines that the head and the first `count` rows of a table take
local function table_lines(tab, count)
  local lines = 0
  for k, r in ipairs(table_rows(tab)) do
    if k > #tab.head.rows + count then break end
    local tall = 1
    for i, c in ipairs(r.cells) do
      local width = tab.colspecs[i] and tab.colspecs[i][2]
      local _, long = measure(c)
      if type(width) == "number" then tall = math.max(tall, math.ceil(long * 1.08 / (width * LINE))) end
    end
    lines = lines + tall
  end
  return lines
end

-- A table outside a box: a short one stays on one page, and a longer one keeps two rows at each side of the break.
-- Gives the LaTeX and the lines that must follow a heading in front of the table.
local function kept_table(tab)
  local n = 0
  for _, b in ipairs(tab.bodies) do n = n + #b.head + #b.body end
  local all = table_lines(tab, n)
  local whole = n <= ROWS_TOGETHER and all <= LINES_TOGETHER
  local tex = pandoc.write(pandoc.Pandoc({ tab }), "latex")
  local head, body, tail = tex:match("^(.*\\endlastfoot\n)(.*)(\\end{longtable}.*)$")
  if not head then return nil, 5 end
  local _, ends = body:gsub(" \\\\\n", "")
  if ends ~= n then return nil, 5 end                     -- a cell with a break of its own
  local k = 0
  body = body:gsub(" \\\\\n", function()
    k = k + 1
    if k < n and (whole or k == 1 or k == n - 1) then return " \\\\*\n" end
    return nil
  end)
  return pandoc.RawBlock("latex", head .. body .. tail), whole and all or table_lines(tab, 2)
end

local function starts_with(b, tex)
  if b.t ~= "Para" and b.t ~= "Plain" then return false end
  for _, x in ipairs(b.content) do
    if x.t == "RawInline" and x.text == tex then return true end
    if not (x.t == "RawInline" and x.text:match("^\\phantomsection")) then return false end
  end
  return false
end

-- a paragraph that is only the head of a statement: "Solution to Problem 3.4, p. 81." in front of a list
local function only_head(b)
  if not starts_with(b, "\\chbsthead{") then return false end
  local depth = 0
  for k, x in ipairs(b.content) do
    if x.t == "RawInline" then
      local _, open = x.text:gsub("{", "")
      local _, close = x.text:gsub("}", "")
      depth = depth + open - close
      if depth == 0 and x.text:match("}$") and not x.text:match("^\\phantomsection") then return k == #b.content end
    end
  end
  return false
end

local function only_display(b)
  return b.t == "Para" and #b.content == 1 and b.content[1].t == "Math" and MATH:includes(b.content[1].mathtype)
end

local WRAP = 76             -- a line of code of more signs breaks

-- the lines that a listing takes in the PDF
local function code_lines(text)
  local n = 0
  for line in (text .. "\n"):gmatch("(.-)\n") do n = n + math.max(1, math.ceil((utf8.len(line) or #line) / WRAP)) end
  return n
end

local function is_raw(b, pattern)
  return b ~= nil and b.t == "RawBlock" and b.text:match(pattern) ~= nil
end

local SHORT = 270           -- a paragraph of at most this many signs, about three lines, goes with the block after it

function Blocks(blocks)
  if not is_latex then return nil end
  local out, starts = pandoc.List(), {}
  local nobreak = pandoc.RawBlock("latex", "\\nopagebreak")
  -- Room for a block of this many lines that begins at `k`, with the short paragraph and the headings in front of it.
  local function need(k, lines)
    local before = blocks[k - 1]
    if before and before.t == "Para" and #pandoc.utils.stringify(before) <= SHORT and not only_display(before) then
      k, lines = k - 1, lines + math.ceil(#pandoc.utils.stringify(before) / 90)
      starts.keep = k
    end
    while is_raw(blocks[k - 1], "^\\chbs%a*ection{") do k, lines = k - 1, lines + 3 end
    table.insert(out, starts[k] or #out + 1, pandoc.RawBlock("latex", "\\chbneedlines{" .. lines + 1 .. "}"))
    if starts.keep then out:insert(nobreak) end
    starts.keep = nil
  end
  for k, b in ipairs(blocks) do
    local before = blocks[k - 1]
    local kept
    if b.t == "Table" then
      local lines
      kept, lines = kept_table(b)
      need(k, lines)
    elseif is_raw(b, "^\\chbcodekeep$") and blocks[k + 1] then
      local source = before and before.t == "Div" and has(before, "codesrc")
      if not source then need(k, code_lines(blocks[k + 1].text)) end
    elseif b.t == "Div" and has(b, "codesrc") and is_raw(blocks[k + 1], "^\\chbcodekeep$") then
      need(k, code_lines(blocks[k + 2].text) + 1)
    elseif before and (before.t == "Para" or before.t == "Plain") and (only_display(b) or starts_with(b, "\\chbsolrefs{")) then
      out:insert(nobreak)
    end
    starts[k] = #out + 1
    out:insert(kept or b)
    if only_head(b) and blocks[k + 1] then out:insert(pandoc.RawBlock("latex", "\\chbheadkeep")) end
  end
  return out
end

-- the list of a box "Check yourself": two items at least at each side of a page break
local function keep_items(list)
  local n = #list.content
  if n < 2 then return nil end
  for k, item in ipairs(list.content) do
    local short = pandoc.text.len(pandoc.utils.stringify(item)) <= 450
    item:insert(1, pandoc.RawBlock("latex", (k <= 2 or k >= n - 1 or short) and "\\chblineskeep" or "\\chblinesfree"))
    if k == 1 or k == n - 1 then item:insert(pandoc.RawBlock("latex", "\\chbitemkeep"))
    elseif k == 2 then item:insert(pandoc.RawBlock("latex", "\\chbitemfree")) end
  end
  return list
end

-- The start of a lab, up to the end of its safety box, which has no page break in it: the page ends before the lab when
-- this start does not fit. The blocks are set twice, the first time only to measure them.
local function lab_start(content)
  for k, b in ipairs(content) do
    if b.t == "RawBlock" and b.text == "\\end{chbsafety}" then
      local out = { pandoc.RawBlock("latex", "\\begin{chbmeasure}") }
      for i = 1, k do table.insert(out, content[i]) end
      table.insert(out, pandoc.RawBlock("latex", "\\end{chbmeasure}"))
      return out
    end
  end
  return {}
end

function Div(el)
  if is_latex and has(el, "html-only") then return {} end
  if has(el, "chbfig") then return figure(el) end
  if has(el, "algorithm") then return algorithm(el) end
  local env = el.attributes["latex-env"]
  if is_latex and (has(el, "box") or BOXED[env]) then el = el:walk({ Table = boxed_table }) end
  if has(el, "box") then
    local title = md_inlines(el.attributes["title"])
    if is_latex then
      local out = env == "chblab" and lab_start(el.content) or {}
      if env == "chbcheck" then el = el:walk({ OrderedList = keep_items, BulletList = keep_items }) end
      table.insert(out, label(el))
      table.insert(out, pandoc.RawBlock("latex", "\\begin{" .. env .. "}{" .. latex_inlines(title) .. "}"))
      for _, b in ipairs(el.content) do table.insert(out, b) end
      table.insert(out, pandoc.RawBlock("latex", "\\end{" .. env .. "}"))
      return out
    end
    el.attributes["latex-env"] = nil
    el.attributes["title"] = nil
    table.insert(el.content, 1, pandoc.Div({ pandoc.Plain(title) }, { class = "boxtitle" }))
    return el
  end
  if is_latex and env then
    local out = { label(el), pandoc.RawBlock("latex", "\\begin{" .. env .. "}") }
    for _, b in ipairs(el.content) do table.insert(out, b) end
    table.insert(out, pandoc.RawBlock("latex", "\\end{" .. env .. "}"))
    return out
  end
  if not is_latex then
    el.attributes["latex-env"] = nil
    return el
  end
end

function Span(el)
  if is_latex and has(el, "html-only") then return {} end
  local cmd = el.attributes["latex-cmd"]
  if is_latex and cmd then
    local out = { pandoc.RawInline("latex", "\\" .. cmd .. "{") }
    for _, x in ipairs(el.content) do table.insert(out, x) end
    table.insert(out, pandoc.RawInline("latex", "}"))
    return out
  end
  if is_latex and #el.content == 0 and el.identifier ~= "" then
    return { pandoc.RawInline("latex", "\\phantomsection\\label{" .. el.identifier .. "}") }
  end
  if not is_latex then
    el.attributes["latex-cmd"] = nil
    if cmd == "chbsthead" then return pandoc.Strong(el.content) end
    if cmd == "chbalghead" then el.classes = { "alghead" } end
    if cmd == "chbalcm" then table.insert(el.content, 1, pandoc.Str("▷ ")) end
    return el
  end
end

-- EPUB: the head of an algorithm is a block, so that it has no indent of a paragraph and a space above it
function Para(el)
  if not is_latex and #el.content == 1 and el.content[1].t == "Span" and has(el.content[1], "alghead") then
    return pandoc.Div({ pandoc.Plain(el.content[1].content) }, { class = "alghead" })
  end
end

function Link(el)
  if not has(el, "pageref") then return nil end
  if not is_latex then
    el.classes = el.classes:filter(function(c) return c ~= "pageref" end)
    return el
  end
  local id = el.target:gsub("^#", "")
  local out = { pandoc.RawInline("latex", "\\chbseeref{" .. id .. "}{") }
  for _, x in ipairs(el.content) do table.insert(out, x) end
  table.insert(out, pandoc.RawInline("latex", "}"))
  return out
end

function Math(el)
  if is_latex or el.mathtype ~= "DisplayMath" then return nil end
  local body, tag = el.text:match("^(.-)\\tag{([^{}]*)}[ \t\r\n]*$")
  if not tag then return nil end
  return { pandoc.Math("DisplayMath", body), pandoc.Span({ pandoc.Str("(" .. tag .. ")") }, { class = "eqno" }) }
end

function CodeBlock(el)
  if is_latex and has(el, "plain") then
    local t = el.text:gsub("[\\{}]", { ["\\"] = "\\textbackslash{}", ["{"] = "\\{", ["}"] = "\\}" })
    return pandoc.RawBlock("latex", "\\begin{chbverbatim}\n" .. t .. "\n\\end{chbverbatim}")
  end
  -- a short listing stays on one page (chb/codestyle.py LINES_KEPT, \chbcodekeep in tex/chemistry3.sty)
  if is_latex then
    local _, n = el.text:gsub("\n", "")
    if n + 1 <= LINES_KEPT then return { pandoc.RawBlock("latex", "\\chbcodekeep"), el } end
  end
end
