"""Small, self-contained HTML reports. All imported content is escaped."""
from html import escape


def table(headers, rows):
    def line(tag, values):
        return "<tr>" + "".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in values) + "</tr>"

    return ('<div class="scroll"><table><thead>' + line("th", headers) +
            "</thead><tbody>" + "".join(line("td", row) for row in rows) +
            "</tbody></table></div>")


def save(folder, title, summary, body):
    style = """
    *{box-sizing:border-box}body{margin:0 auto;padding:5vw;max-width:1300px;
    color:#162d39;background:#f4f6f5;font:16px/1.6 system-ui,sans-serif}
    header{border-top:5px solid #a85524;padding:20px 0}
    h1{font-size:clamp(30px,5vw,58px);letter-spacing:-.05em;margin:0}
    p{color:#496270}section,details,.scroll{background:white;border:1px solid #dce5e7;
    border-radius:12px;margin:16px 0;padding:18px}summary{cursor:pointer;font-weight:650}
    .scroll{overflow:auto;padding:0}table{width:100%;border-collapse:collapse}
    td,th{text-align:left;vertical-align:top;padding:12px 16px;border-bottom:1px solid #e7edef;
    overflow-wrap:anywhere;min-width:105px;white-space:pre-wrap}
    th{background:#203b48;color:white;font-size:13px}tr:nth-child(even){background:#f7fafb}
    ins,del{text-decoration:none;display:block;padding:5px 12px;white-space:pre-wrap;
    overflow-wrap:anywhere}ins{background:#d8f4e6}del{background:#ffe3dc}
    input{padding:12px;border:1px solid #abc;border-radius:8px;width:100%;font:inherit}
    """
    page = (f'<!doctype html><html lang="en"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(title)}</title><style>{style}</style><body>'
            f'<header><h1>{escape(title)}</h1><p>{escape(summary)}</p></header>'
            f'{body}</body></html>')
    (folder / "index.html").write_text(page, encoding="utf8")
