import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import run_py


class TestAuditHardcoded(unittest.TestCase):
    def test_detects_all_hardcoded_and_xss_categories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text(
                '<!doctype html>\n'
                '<html><head><link rel="stylesheet" href="assets/app.css" /></head>\n'
                '<body>\n'
                '  <a href="about.html">About</a>\n'
                '  <a href="mailto:demo@example.org">Mail</a>\n'
                '  <img src="./images/banner.png" alt="Banner" />\n'
                '</body></html>\n',
                encoding="utf-8",
            )
            (root / "Card.tsx").write_text(
                'const cards = [{ title: "One" }];\n'
                'const endpoint = "http://localhost:8080/api";\n'
                'export const Box = ({ html }: { html: string }) => <div dangerouslySetInnerHTML={{ __html: html }} />;\n',
                encoding="utf-8",
            )
            (root / "render.go").write_text(
                'package view\n'
                'import "html/template"\n'
                'func Unsafe(s string) template.HTML { return template.HTML(s) }\n',
                encoding="utf-8",
            )
            (root / "view.jinja2").write_text(
                '<div>{{ raw_body | safe }}</div>\n',
                encoding="utf-8",
            )

            proc = run_py("audit_hardcoded", str(root), "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            counts = data["counts"]
            self.assertEqual(counts.get("unsafe_raw_html_sink"), 3)
            self.assertEqual(counts.get("hardcoded_origin"), 1)
            self.assertEqual(counts.get("static_html_link"), 1)
            self.assertEqual(counts.get("relative_or_static_asset_path"), 2)
            self.assertEqual(counts.get("inline_static_data_array"), 1)
            self.assertEqual(counts.get("hardcoded_contact_uri"), 1)

            strict_proc = run_py("audit_hardcoded", str(root), "--strict")
            self.assertEqual(strict_proc.returncode, 1)

    def test_valid_dynamic_templates_produce_zero_findings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "clean.html").write_text(
                '<link rel="stylesheet" href="{{.StyleURL}}" />\n'
                '<a href="/articles/{{.Slug}}">Read</a>\n'
                '<img src="{{.MediaURL}}" alt="Dynamic" />\n'
                '<a href="https://example.org/docs">Docs</a>\n',
                encoding="utf-8",
            )
            (root / "clean.tsx").write_text(
                'export function List({ items }: { items: { id: string }[] }) {\n'
                '  return <ul>{items.map((x) => <li key={x.id}>{x.id}</li>)}</ul>;\n'
                '}\n',
                encoding="utf-8",
            )

            proc = run_py("audit_hardcoded", str(root), "--format", "json", "--strict")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["total"], 0)

    def test_missing_path_exits_two(self) -> None:
        proc = run_py("audit_hardcoded", "__nonexistent_audit_dir__")
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
