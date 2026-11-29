"""Wikipedia extraction logic for an importing user interface."""

import re
from datetime import datetime
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "ISOM3400WikipediaExtractor/0.1 (HKUST ISOM3400 coursework)"
    )
}
WIKI_BASE = "https://en.wikipedia.org/wiki/"


def safe_filename(title):
    """Return a sanitized filename stem, without the .txt extension."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title).strip(" .")
    return name or "Wikipedia_article"


def numbered_filename(title, number=0):
    """Return a .txt filename without checking or changing the filesystem.

    Zero gives the original filename; one gives the second download's name.
    """
    name = safe_filename(title)
    if number == 0:
        return f"{name}.txt"
    return f"{name} ({number + 1}).txt"


def format_txt(article_title, article_url, sections):
    """Format extracted text lines using the original download header."""
    extracted_text = "\n".join(sections)
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    return (
        f"{article_title}\n"
        f"Source URL: {article_url}\n"
        f"Extracted at: {timestamp}\n"
        f"Licence: CC BY-SA 4.0\n\n"
        f"{extracted_text}\n"
    )


class WikipediaExtractor:
    """Download and parse an article, then extract selected heading tags."""

    def __init__(self, topic):
        self.error = None
        self.title = None
        self.soup = None
        self.headings = []
        self.url = None

        if not topic.strip():
            self.error = "Please enter a topic."
            return

        article_name = quote(topic.strip().replace(" ", "_"), safe="")
        self.url = f"{WIKI_BASE}{article_name}"

        try:
            response = requests.get(self.url, headers=HEADERS, timeout=10)

            if response.status_code == 404:
                self.error = "Article not found. Please try another topic."
                return

            response.raise_for_status()

        except requests.RequestException as error:
            self.error = f"Could not download the article: {error}"
            return

        try:
            self.soup = BeautifulSoup(response.content, "html.parser")

            for citation in self.soup.find_all("sup", class_="reference"):
                citation.decompose()

            title_tag = self.soup.find("h1", id="firstHeading")
            if title_tag is None:
                self.error = "Could not find the article title."
                return

            headings = self.soup.find_all("h2")
            if not headings:
                self.error = "No top-level sections found."
                return

            self.title = title_tag.get_text(strip=True)
            self.headings = headings

        except Exception as error:
            self.title = None
            self.headings = []
            self.error = f"Could not parse the article: {error}"

    def get_headings(self):
        """Return the top-level heading tags from this article."""
        return self.headings

    def extract_sections(self, selected_headings):
        """Extract heading tags selected from get_headings(), in their order."""
        if self.error is not None:
            return ""

        extracted_lines = []

        for heading in selected_headings:
            extracted_lines.append(f"\n{heading.get_text(strip=True)}")
            started = False

            for element in self.soup.find_all(
                ["h2", "h3", "h4", "h5", "h6", "p", "table", "li"]
            ):
                if element is heading:
                    started = True

                elif started:
                    if element.name == "h2":
                        break

                    # Table content is handled by the table branch below.
                    if element.find_parent("table") is not None:
                        continue

                    # Avoid repeating paragraphs inside list items.
                    if (
                        element.name == "p"
                        and element.find_parent("li") is not None
                    ):
                        continue

                    if element.name == "table":
                        for row in element.find_all("tr"):
                            cells = row.find_all(["th", "td"], recursive=False)
                            values = [
                                cell.get_text(" ", strip=True)
                                for cell in cells
                            ]

                            if values:
                                extracted_lines.append(" | ".join(values))

                    elif element.name == "li":
                        parts = []

                        for text in element.find_all(string=True):
                            if text.find_parent("li") is element:
                                parts.append(str(text))

                        item_text = " ".join(" ".join(parts).split())

                        if item_text:
                            extracted_lines.append(f"- {item_text}")

                    else:
                        extracted_lines.append(
                            element.get_text(" ", strip=True)
                        )

        return "\n".join(extracted_lines)

    def build_txt(self, selected_headings):
        """Return the complete text download, including its source header."""
        if self.error is not None:
            return ""

        extracted_text = self.extract_sections(selected_headings)
        return format_txt(self.title, self.url, extracted_text.split("\n"))
