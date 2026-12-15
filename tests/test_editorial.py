import re
import unittest
from html.parser import HTMLParser

import build


class ArticleProse(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.excluded_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {'pre', 'code'}:
            self.excluded_depth += 1
        if tag in {'pre', 'code', 'p', 'li', 'br', 'h2', 'h3', 'h4', 'figcaption'}:
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in {'pre', 'code'}:
            self.excluded_depth -= 1
        if tag in {'pre', 'code', 'p', 'li', 'h2', 'h3', 'h4', 'figcaption'}:
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.excluded_depth:
            self.parts.append(data)


class EditorialTests(unittest.TestCase):
    def test_article_prose_has_no_adjacent_repeated_phrases(self):
        word = r'[\u0621-\u06cc\u200c]+'
        duplicate = re.compile(rf'(?<!\w)({word}(?:[ \t]+{word}){{0,3}})[ \t]+\1(?!\w)')
        for post in build.POSTS:
            prose = ArticleProse()
            prose.feed(build.article_body(post))
            with self.subTest(path=build.path(post)):
                for line in ''.join(prose.parts).splitlines():
                    self.assertIsNone(duplicate.search(line), line)
