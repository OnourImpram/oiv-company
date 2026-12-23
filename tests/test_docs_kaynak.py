"""docs/ must be what the source builds (tools/docs-kaynak-kontrol.py). Nothing is written to disk by these tests."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("docs_kaynak", ROOT / "tools" / "docs-kaynak-kontrol.py")
docs_kaynak = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs_kaynak)
# One page written by build.py, one by hand through handBody, one by each tool in tools/.
PAGES = ("docs/index.html", "docs/legal/catpulse/index.html", "docs/legal/managergym/index.html",
         "docs/tr/yasal/kiyi/index.html", "docs/legal/adhdflow/index.html", "docs/tr/yasal/doomscroll/index.html")


class DocsFromSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.produced, reader, cls.docs = docs_kaynak.build()
        cls.reader = staticmethod(reader)

    def test_docs_equal_the_source_build(self):
        self.assertEqual(docs_kaynak.compare(self.produced, self.reader, self.docs), ([], []))

    def test_negative_a_line_added_to_docs_by_hand_is_drift(self):
        for page in PAGES:
            edited = lambda name, page=page: self.reader(name) + ("<p>added by hand</p>\n" if name == page else "")
            self.assertEqual(docs_kaynak.compare(self.produced, edited, self.docs), ([page], []))

    def test_negative_a_page_without_a_generator_is_reported(self):
        extra = self.docs + ["docs/legal/handmade/index.html", "docs/google12ab.html"]
        self.assertEqual(docs_kaynak.compare(self.produced, self.reader, extra), ([], ["docs/legal/handmade/index.html"]))


if __name__ == "__main__":
    unittest.main()
