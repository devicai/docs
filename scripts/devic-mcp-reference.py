"""Run python scripts/devic-mcp-reference.py /path/to/definitions.json
Input: reviewed public Devic Platform buildToolDefinitions() JSON array.
Use the full, release-filtered catalog, never a user session or internal tools.
Review the generated diff before publishing. Pass --check for a drift check.
"""
import argparse
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("definitions", type=Path)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
page = Path(__file__).resolve().parents[1] / "devic/mcp-server/tools.mdx"
old = page.read_text()
prefix, marker, _ = old.partition("## Tool catalog\n")
if not marker:
    raise ValueError("Missing tool catalog heading")
groups = {"assistants":"Assistants", "agents":"Agents", "documents":"Knowledge & skills",
          "memory":"Memory", "tool_servers":"Tool servers", "integrations":"Integrations",
          "triggers":"Triggers", "projects":"Projects"}
rows = {key: [] for key in groups}
seen = set()

def code(value):
    if not re.fullmatch(r"[a-zA-Z0-9_:.-]+", value):
        raise ValueError(value)
    return "`" + value + "`"

def fields(schema):
    return ", ".join(map(code, schema.get("required", []))) or "—"

for item in json.loads(args.definitions.read_text()):
    fn = item["function"]
    name = fn["name"]
    if name in seen:
        raise ValueError("Duplicate tool " + name)
    seen.add(name)
    group = next(key for key in groups if name.startswith(key + "_"))
    domain = "tools" if group == "tool_servers" else group
    scope = next(domain + ":" + mode for mode in ("read", "write")
                 if domain + ":" + mode in item["requiredScopes"])
    schema = fn["parameters"]
    body = schema.get("properties", {}).get("body", {})
    title = item["annotations"]["title"].strip()
    if not title or any(c in title for c in "|<>\n{}"):
        raise ValueError("Review title for " + name)
    rows[group].append([code(name), title, code(scope), fields(schema), fields(body)])

lines = ["", "<AccordionGroup>"]
for key, title in groups.items():
    if not rows[key]:
        raise ValueError("Missing group " + key)
    lines += [f'  <Accordion title="{title}">', "",
              "    | Tool | Action | Scope | Arguments | Body fields |",
              "    | --- | --- | --- | --- | --- |"]
    lines.extend("    | " + " | ".join(row) + " |" for row in rows[key])
    lines += ["", "  </Accordion>"]
lines += ["</AccordionGroup>", ""]
updated = prefix + marker + "\n".join(lines)
if args.check:
    if updated != old:
        raise SystemExit("Tool reference has drifted")
else:
    page.write_text(updated)
