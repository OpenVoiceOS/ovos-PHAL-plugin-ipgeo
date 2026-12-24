"""Compare the tables and blocks in README.md and docs/ with the source files.

Standard library only. It reads the source as text and never imports it.
Exits 1 on a difference.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# PHALPlugin in ovos-plugin-manager connects this topic to on_reset
INHERITED_TOPICS = {"enclosure.reset"}
NOT_CHECKED = [
    "enclosure.reset (ovos-plugin-manager)",
    "the enabled key and its default (ovos-PHAL, ovos-plugin-manager)",
    "which response key goes with success or failure",
    "network_tests.ip_url, lang default, merge order (ovos-config, ovos-utils)",
    "stored fields and place name languages (ovos-utils)",
    "the Python example (needs a running bus); it is only parsed",
]
failures = []


def compare(label, documented, source):
    print(f"{label}: docs={sorted(documented)} code={sorted(source)}")
    if documented != source:
        failures.append(label)


def table(page, header):
    """Rows of the first table in `page` whose first header cell is `header`."""
    rows, inside = [], False
    for line in (ROOT / page).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells[0] == header:
            inside = True
        elif inside and line.startswith("|"):
            if not set(cells[0]) <= set("-: "):
                rows.append(cells)
        elif inside:
            break
    return rows


def blocks(page, lang):
    text = (ROOT / page).read_text(encoding="utf-8")
    return re.findall(rf"^```{lang}\n(.*?)^```", text, re.S | re.M)


def unquote(cell):
    return cell.strip("`")


project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
tree = ast.parse((ROOT / "ovos_phal_plugin_ipgeo/__init__.py").read_text(encoding="utf-8"))

listened, sent, response_keys, read_keys = set(), set(), set(), set()
for node in ast.walk(tree):
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
        continue
    name, args = node.func.attr, node.args
    if name == "on" and args:
        listened.add(ast.literal_eval(args[0]))
    elif name == "emit" and args and isinstance(args[0], ast.Call):
        call = args[0]
        if isinstance(call.func, ast.Name) and call.func.id == "Message":
            sent.add(ast.literal_eval(call.args[0]))
        elif isinstance(call.func, ast.Attribute) and call.func.attr == "response":
            sent.add("<trigger>.response")
            for kw in call.keywords:
                response_keys.update(ast.literal_eval(k) for k in kw.value.keys)
    elif name == "get" and args and ast.unparse(node.func.value) == "message.data":
        read_keys.add(ast.literal_eval(args[0]))

page = "docs/bus-messages.md"
compare("trigger messages",
        {unquote(r[0]) for r in table(page, "Message")},
        listened | INHERITED_TOPICS)
# table() stops at the first "Message" table, so read the second one by section
text = (ROOT / page).read_text(encoding="utf-8").split("## Messages that the plugin sends")[1]
rows = [[c.strip() for c in line.strip("|").split("|")]
        for line in text.splitlines() if line.startswith("| `")]
compare("sent messages", {unquote(r[0]) for r in rows}, sent)
compare("response data keys",
        {unquote(r[1]) for r in rows if r[0] == "`<trigger>.response`"},
        response_keys)
# `lang` is read by get_message_lang in ovos-bus-client
compare("trigger data keys",
        {unquote(r[0]) for r in table(page, "Key")},
        read_keys | {"lang"})

entry_points = set(project["entry-points"]["opm.phal"])
config = json.loads(blocks("README.md", "json")[0])
compare("config block plugin name", set(config["PHAL"]), entry_points)
compare("config key plugin name",
        {unquote(r[0]).split(".")[1] for r in table("README.md", "Key")
         if unquote(r[0]).startswith("PHAL.")},
        entry_points)
installed = set(re.findall(r"uv pip install --prerelease=allow (\S+)",
                           (ROOT / "README.md").read_text(encoding="utf-8")))
compare("install name", installed, {project["name"].replace("_", "-")})

example = blocks("README.md", "python")[0]
ast.parse(example)
compare("example message", set(re.findall(r'Message\("([^"]+)"', example)),
        {"ovos.ipgeo.update"} & listened)
compare("example data keys", set(re.findall(r'\{"(\w+)":', example)),
        {"overwrite"} & read_keys)

written = {ast.literal_eval(t.slice) for n in ast.walk(tree) if isinstance(n, ast.Assign)
           for t in n.targets if isinstance(t, ast.Subscript)
           and ast.unparse(t.value) == "self.assistant_config"}
compare("stored config key",
        set(re.findall(r"\| Field in `(\w+)` \|",
                       (ROOT / "docs/location.md").read_text(encoding="utf-8"))),
        written)
compare("index page table",
        set(re.findall(r"\]\(([\w-]+\.md)\)",
                       "\n".join(r[0] for r in table("docs/index.md", "Page")))),
        {p.name for p in (ROOT / "docs").glob("*.md")} - {"index.md"})

for item in NOT_CHECKED:
    print(f"not checked: {item}")
if failures:
    print(f"FAIL: {', '.join(failures)}")
    sys.exit(1)
print("OK")
