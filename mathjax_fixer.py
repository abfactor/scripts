#!/usr/bin/python3

"""
mdBook preprocessor:
convert $...$ and $$...$$ math delimiters
to \(...\) and \[...\] so MathJax can render them.

Place in book.toml:

    [preprocessor.mathjax_fixer]
    command = "python3 processor/mathjax_fixer.py"
    renderers = ["html"]

Then run: mdbook build
"""

import json
import sys
import string

_ESCAPABLE = frozenset(string.punctuation)  # ASCII 标点

def escape_for_markdown(text):
    """让 text 经过 pulldown-cmark 后仍保持 MathJax 期望的字面形式。
    - 裸 _ 和 * 转义成 \\_、\\*，避免被识别为 emphasis
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == '\\' and i + 1 < n and text[i + 1] in _ESCAPABLE:
            out.append('\\\\' + text[i + 1])
            i += 1
        elif c in '_*':
            out.append('\\' + c)
            i += 1
        else:
            out.append(c)
            i += 1
    return ''.join(out)

def convert(content):
    # ---- 状态定义 ----
    NORMAL, FENCE, INLINE_CODE, INLINE_MATH, DISPLAY_MATH = range(5)

    out = []
    buf = []          # 原始内容（失败时回退）
    state = NORMAL
    fence_char = ''
    fence_len = 0
    tick_len = 0

    i = 0
    n = len(content)

    while i < n:
        ch = content[i]
        at_line_start = (i == 0 or content[i - 1] == '\n')

        # ============ NORMAL ============
        if state == NORMAL:
            if at_line_start:
                j = i
                while j < n and content[j] == ' ' and j - i < 4:
                    j += 1
                if j < n and content[j] in ('`', '~'):
                    c = content[j]
                    k = j
                    while k < n and content[k] == c:
                        k += 1
                    if k - j >= 3:
                        fence_char = c
                        fence_len = k - j
                        out.append(content[i:k])
                        i = k
                        state = FENCE
                        continue

            if ch == '\\' and i + 1 < n:
                out.append(content[i:i + 2])
                i += 2
                continue

            if ch == '`':
                j = i
                while j < n and content[j] == '`':
                    j += 1
                tick_len = j - i
                buf = [content[i:j]]
                i = j
                state = INLINE_CODE
                continue

            if ch == '$':
                if i + 1 < n and content[i + 1] == '$':
                    buf = []
                    i += 2
                    state = DISPLAY_MATH
                else:
                    buf = []
                    i += 1
                    state = INLINE_MATH
                continue

            out.append(ch)
            i += 1
            continue

        # ============ FENCE ============
        if state == FENCE:
            if at_line_start:
                j = i
                while j < n and content[j] == ' ' and j - i < 4:
                    j += 1
                if j < n and content[j] == fence_char:
                    k = j
                    while k < n and content[k] == fence_char:
                        k += 1
                    if k - j >= fence_len:
                        end = content.find('\n', k)
                        if end == -1:
                            out.append(content[i:])
                            i = n
                        else:
                            out.append(content[i:end + 1])
                            i = end + 1
                        state = NORMAL
                        continue
            out.append(ch)
            i += 1
            continue

        # ============ INLINE_CODE ============
        if state == INLINE_CODE:
            if ch == '`':
                j = i
                while j < n and content[j] == '`':
                    j += 1
                if j - i >= tick_len:
                    # 前 tick_len 个作为闭合，剩余反引号交回 NORMAL 处理
                    buf.append(content[i:i + tick_len])
                    out.extend(buf)
                    buf = []
                    i += tick_len
                    state = NORMAL
                else:
                    buf.append(content[i:j])
                    i = j
                continue
            buf.append(ch)
            i += 1
            continue

        # ============ INLINE_MATH ============
        if state == INLINE_MATH:
            if ch == '\n':
                # opening '$' match failed.
                out.append('$')
                out.append(convert(''.join(buf)))
                out.append('\n')
                buf = []
                i += 1
                state = NORMAL
                continue

            if ch == '$':
                if i + 1 < n and content[i + 1] == '$':
                    # 碰到 $$ 而未闭合：只输出 opening '$'，i 不动，让 NORMAL 处理 $$
                    out.append('$')
                    out.append(convert(''.join(buf)))
                    buf = []
                    state = NORMAL
                    continue

                inner = ''.join(buf)
                if inner and not inner.isspace():
                    out.append(r'\\(' + escape_for_markdown(inner) + r'\\)')
                else:
                    out.append('$')
                    out.append(inner)
                    out.append('$')
                buf = []
                i += 1
                state = NORMAL
                continue

            buf.append(ch)
            i += 1
            continue

        # ============ DISPLAY_MATH ============
        if state == DISPLAY_MATH:
            if ch == '$' and i + 1 < n and content[i + 1] == '$':
                inner = ''.join(buf)
                # sys.stderr.write("1 =========")
                # sys.stderr.write(inner)
                # sys.stderr.write("2 =========")
                # sys.stderr.write(escape_for_markdown(inner))
                out.append(r'\\[' + escape_for_markdown(inner) + r'\\]')
                buf = []
                i += 2
                state = NORMAL
                continue
            buf.append(ch)
            i += 1
            continue

    # ---- EOF：收尾未闭合的状态 ----
    if state == INLINE_CODE:
        out.extend(buf)
    elif state == INLINE_MATH:
        out.append('$')
        out.append(convert(''.join(buf)))
    elif state == DISPLAY_MATH:
        out.append('$$')
        out.append(convert(''.join(buf)))

    return ''.join(out)

def walk(sections):
    for sec in sections:
        if 'Chapter' in sec:
            ch = sec['Chapter']
            ch['content'] = convert(ch['content'])
            walk(ch.get('sub_items') or [])

def extract_sections(book):
    """兼容 mdBook 0.4 sections与 0.5+ items"""
    for key in ('sections', 'items'):
        val = book.get(key)
        if isinstance(val, list):
            return val
    return []

def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'supports':
        renderer = sys.argv[2] if len(sys.argv) > 2 else ''
        sys.exit(0 if renderer in ('html', '') else 1)

    _, book = json.loads(sys.stdin.read())

    sections = extract_sections(book)
    walk(sections)
    json.dump(book, sys.stdout)
    sys.stdout.write('\n')


if __name__ == '__main__':
    main()
