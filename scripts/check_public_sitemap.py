"""Verify the deployed Pages sitemap against the approved build."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import sys
import time
from urllib.error import HTTPError
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

from check_seo import BASE, NS, SITE, PageParser

HOME = SITE + BASE


def fetch(url, types, digest=None):
    for delay in (0, 5, 15, 30, 60):
        time.sleep(delay)
        try:
            with urlopen(url, timeout=20) as response:
                mime = response.headers.get_content_type()
                if response.status != 200 or response.url != url or mime not in types:
                    raise ValueError(f"{url}: {response.status} {response.url} {mime}")
                data = response.read()
                if digest and sha256(data).hexdigest() != digest:
                    raise ValueError("Public sitemap differs from the build")
                if mime != "text/html":
                    print(f"::notice::{url} HTTP {response.status} {mime} {len(data)} bytes")
                return data
        except (OSError, ValueError) as error:
            if delay == 60:
                raise
            print(url, error, flush=True)


def check_page(url):
    page = PageParser()
    page.feed(fetch(url, {"text/html"}).decode())
    if page.canonical != url or "noindex" in page.robots.lower():
        raise ValueError(f"{url}: canonical={page.canonical}, robots={page.robots}")


def check(digest):
    sitemap = HOME + "sitemap.xml"
    root = ET.fromstring(fetch(sitemap, {"application/xml", "text/xml"}, digest))
    urls = [entry.findtext(NS + "loc") for entry in root.findall(NS + "url")]
    if root.tag != NS + "urlset" or HOME not in urls or not all(
        url and url.startswith(HOME) for url in urls
    ):
        raise ValueError("Invalid public sitemap")
    text_sitemap = fetch(HOME + "sitemap.txt", {"text/plain"}).decode("utf-8")
    if text_sitemap != "".join(url + "\n" for url in urls):
        raise ValueError("Public text sitemap differs from XML sitemap")
    if "Sitemap: " + sitemap not in fetch(HOME + "robots.txt", {"text/plain"}).decode().splitlines():
        raise ValueError("Wrong project sitemap directive")
    robots = RobotFileParser(SITE + "/robots.txt")
    try:
        with urlopen(robots.url, timeout=20) as response:
            data = response.read().decode()
            print(f"::notice::Host robots.txt HTTP {response.status}")
            robots.parse(data.splitlines())
    except HTTPError as error:
        if error.code != 404:
            raise
        print("::notice::Host robots.txt HTTP 404")
        robots.parse([])
    print("Host robots:", robots.site_maps(), "allow_all:", robots.allow_all)
    for url in [sitemap, *urls]:
        if not robots.can_fetch("Googlebot", url):
            raise ValueError(f"Host robots blocks {url}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(check_page, urls))
    print(f"::notice::Verified {len(urls)} public URLs, HTTP 200 and matching canonicals")


if __name__ == "__main__":
    check(sys.argv[1])
