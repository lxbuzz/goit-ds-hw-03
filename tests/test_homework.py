"""Модульні тести для основних функцій, без мережі та реальної MongoDB."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import main
import scraper
from import_data import load_json


class TestCRUD(unittest.TestCase):
    def setUp(self):
        self.collection = MagicMock()

    def test_create(self):
        main.create_cat(self.collection, " Barsik ", 3, ["рудий", " лагідний "])
        self.collection.insert_one.assert_called_once_with({
            "name": "barsik",
            "age": 3,
            "features": ["рудий", "лагідний"],
        })

    def test_read(self):
        main.read_all(self.collection)
        self.collection.find.assert_called_once_with()
        self.collection.find.return_value.sort.assert_called_once_with("name", 1)
        main.read_by_name(self.collection, "BARSIK")
        self.collection.find_one.assert_called_once_with({"name": "barsik"})

    def test_update_age(self):
        main.update_age(self.collection, "barsik", 4)
        self.collection.update_one.assert_called_once_with(
            {"name": "barsik"}, {"$set": {"age": 4}}
        )

    def test_add_feature(self):
        main.add_feature(self.collection, "barsik", "грається")
        self.collection.update_one.assert_called_once_with(
            {"name": "barsik"}, {"$addToSet": {"features": "грається"}}
        )

    def test_delete(self):
        main.delete_by_name(self.collection, "barsik")
        self.collection.delete_one.assert_called_once_with({"name": "barsik"})
        main.delete_all(self.collection)
        self.collection.delete_many.assert_called_once_with({})

    def test_validation(self):
        with self.assertRaises(ValueError):
            main.create_cat(self.collection, " ", 3, [])
        with self.assertRaises(ValueError):
            main.update_age(self.collection, "barsik", -1)
        with self.assertRaises(ValueError):
            main.add_feature(self.collection, "barsik", "")
        self.collection.insert_one.assert_not_called()
        self.collection.update_one.assert_not_called()

    def test_seed(self):
        main.seed_example(self.collection)
        args, kwargs = self.collection.update_one.call_args
        self.assertEqual(args[0], {"name": "barsik"})
        self.assertEqual(args[1]["$setOnInsert"]["age"], 3)
        self.assertTrue(kwargs["upsert"])


class TestScraper(unittest.TestCase):
    def test_pagination_and_unique_authors(self):
        quote = {"author": "Test Author", "quote": "Test", "tags": []}
        author = {
            "fullname": "Test Author",
            "born_date": "January 1, 1900",
            "born_location": "Test City",
            "description": "Test description",
        }
        url = scraper.BASE_URL
        next_url = url + "page/2/"
        author_url = url + "author/Test-Author"
        with (
            patch("scraper.get_soup") as get_soup,
            patch("scraper.parse_quote_page") as parse_page,
            patch("scraper.parse_author", return_value=author),
        ):
            parse_page.side_effect = [
                ([(quote, author_url)], next_url),
                ([(quote, author_url)], None),
            ]
            quotes, authors = scraper.scrape(MagicMock())
        self.assertEqual(len(quotes), 2)
        self.assertEqual(authors, [author])
        self.assertEqual([call.args[1] for call in get_soup.call_args_list],
                         [url, author_url, next_url])

    def test_parse_html(self):
        try:
            from bs4 import BeautifulSoup
        except ModuleNotFoundError:
            self.skipTest("BeautifulSoup потрібно встановити через requirements.txt")

        page = BeautifulSoup("""
            <div class="quote">
             <span class="text">Test quote</span>
             <small class="author">Test Author</small>
             <a href="/author/Test-Author">(about)</a>
             <div class="tags"><a class="tag">test</a></div>
            </div>
            <li class="next"><a href="/page/2/">Next</a></li>
        """, "html.parser")
        quotes, next_url = scraper.parse_quote_page(page, scraper.BASE_URL)
        self.assertEqual(quotes[0][0], {
            "tags": ["test"], "author": "Test Author", "quote": "Test quote",
        })
        self.assertEqual(next_url, scraper.BASE_URL + "page/2/")
        self.assertEqual(quotes[0][1], scraper.BASE_URL + "author/Test-Author")

        author = BeautifulSoup("""
            <h3 class="author-title">Test Author</h3>
            <span class="author-born-date">January 1, 1900</span>
            <span class="author-born-location">Test City</span>
            <div class="author-description">Test description</div>
        """, "html.parser")
        self.assertEqual(scraper.parse_author(author), {
            "fullname": "Test Author",
            "born_date": "January 1, 1900",
            "born_location": "Test City",
            "description": "Test description",
        })

    def test_json_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "qoutes.json"
            records = [{"tags": ["test"], "author": "Test", "quote": "Тест"}]
            scraper.write_json(path, records)
            self.assertEqual(load_json(path, {"tags": list, "author": str, "quote": str}), records)
            self.assertIn("Тест", path.read_text(encoding="utf-8"))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "qoutes.json"
            path.write_text(json.dumps([{"tags": [42], "author": "Test", "quote": "Test"}]))
            with self.assertRaises(ValueError):
                load_json(path, {"tags": list, "author": str, "quote": str})


if __name__ == "__main__":
    unittest.main()
