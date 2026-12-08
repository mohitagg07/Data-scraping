"""Polite crawler for public academic metadata (not student contact harvesting).

The crawler follows only configured domains, obeys robots.txt, blocks private
network destinations, skips individual student/result/merit-list pages and
never emits personal names, emails, phone numbers or identifiers.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import ipaddress
import logging
from pathlib import Path
import re
import socket
import time
from typing import Any
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.robotparser import RobotFileParser

import pdfplumber
import requests
from bs4 import BeautifulSoup

LOG = logging.getLogger("academic_crawler")
USER_AGENT = "AcademicMetadataResearchBot/1.0 (+respectful public academic metadata research)"
DISALLOWED_DOMAINS = {"linkedin.com", "naukri.com", "indeed.com"}
IGNORED_ASSET_EXTENSIONS = {
    ".zip", ".rar", ".7z", ".tar", ".gz",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
    ".css", ".js", ".mjs",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico",
    ".mp3", ".mp4", ".avi", ".mov", ".webm",
}
BLOCKED_PATH = re.compile(
    r"(?:merit[-_ ]?list|rank[-_ ]?list|student[-_ ]?list|students?[-_/]|candidate[-_ ]?list|"
    r"individual[-_ ]?result|marks[-_ ]?list|admit[-_ ]?card|hall[-_ ]?ticket|"
    r"roll[-_ ]?number|registration[-_ ]?number|convocation[-_ ]?list|"
    r"student[-_ ]?profile|faculty[-_ ]?profile|staff[-_ ]?profile|"
    r"people[-_ ]?directory|employee[-_ ]?directory)",
    re.I,
)
BLOCKED_CONTENT = re.compile(
    r"(?:student\s+name|candidate\s+name|roll\s+no\.?|registration\s+no\.?|"
    r"application\s+no\.?|merit\s+list|rank\s+list|list\s+of\s+candidates)",
    re.I,
)
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s().-]?)?[6-9]\d{4}[\s().-]?\d{5}(?!\d)")
PROGRAMMES = {
    "BA": re.compile(r"\b(?:B\.?A\.?|Bachelor\s+of\s+Arts)\b", re.I),
    "BSc": re.compile(r"\b(?:B\.?Sc\.?|Bachelor\s+of\s+Science)\b", re.I),
    "BCom": re.compile(r"\b(?:B\.?Com\.?|Bachelor\s+of\s+Commerce)\b", re.I),
    "BBA": re.compile(r"\b(?:B\.?B\.?A\.?|Bachelor\s+of\s+Business\s+Administration)\b", re.I),
    "BCA": re.compile(r"\b(?:B\.?C\.?A\.?|Bachelor\s+of\s+Computer\s+Applications?)\b", re.I),
    "BTech": re.compile(r"\b(?:B\.?Tech\.?|Bachelor\s+of\s+Technology)\b", re.I),
    "BVoc": re.compile(r"\b(?:B\.?Voc\.?|Bachelor\s+of\s+Vocation)\b", re.I),
    "BMS": re.compile(r"\b(?:B\.?M\.?S\.?|Bachelor\s+of\s+Management\s+Studies)\b", re.I),
}
ACADEMIC_YEAR_RE = re.compile(r"\b(20\d{2})\s*[-/]\s*(?:20)?(\d{2})\b")
CALENDAR_YEAR_RE = re.compile(r"\b20(?:2[0-9]|3[0-9])\b")


@dataclass
class InstitutionDirectoryEntry:
    source_id: str
    state: str
    affiliating_university: str
    college_name: str
    college_url: str
    source_page_url: str
    discovered_at: str


@dataclass
class CrawlResult:
    source_id: str
    state: str
    institution: str
    title: str
    url: str
    document_type: str
    programmes: str
    academic_years: str
    fetched_at: str
    content_sha256: str
    status: str
    notes: str = ""


def _safe_text(value: str) -> str:
    value = EMAIL_RE.sub("[redacted-email]", value or "")
    value = PHONE_RE.sub("[redacted-phone]", value)
    return re.sub(r"\s+", " ", value).strip()


def _safe_node_attribute(node: Any, name: str) -> str:
    """Read a BeautifulSoup attribute safely, including malformed Tags with attrs=None."""
    attributes = getattr(node, "attrs", None)
    if not isinstance(attributes, dict):
        return ""
    value = attributes.get(name)
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return " ".join(str(item) for item in value if item is not None)
    return str(value)


def _allowed_host(host: str, allowed_domains: list[str]) -> bool:
    host = (host or "").lower().rstrip(".")
    return any(host == d.lower().rstrip(".") or host.endswith("." + d.lower().rstrip(".")) for d in allowed_domains)


def _public_host(host: str) -> bool:
    if not host:
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        pass
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, None)}
    except OSError:
        return False
    if not addresses:
        return False
    return all(ipaddress.ip_address(addr).is_global for addr in addresses)


def validate_url(url: str, allowed_domains: list[str], resolve_dns: bool = True) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    if parsed.username or parsed.password:
        return False
    host = parsed.hostname.lower().rstrip(".")
    if host in DISALLOWED_DOMAINS or any(host.endswith("." + domain) for domain in DISALLOWED_DOMAINS):
        return False
    if not _allowed_host(host, allowed_domains):
        return False
    try:
        literal_ip = ipaddress.ip_address(host)
        if not literal_ip.is_global:
            return False
    except ValueError:
        if resolve_dns and not _public_host(host):
            return False
    return True


def _is_ignored_asset(url: str) -> bool:
    suffix = Path(urlparse(url).path.lower()).suffix
    return suffix in IGNORED_ASSET_EXTENSIONS


def extract_programmes(text: str) -> list[str]:
    found = [name for name, pattern in PROGRAMMES.items() if pattern.search(text or "")]
    return sorted(found)


def extract_years(text: str) -> list[str]:
    years = set()
    for match in ACADEMIC_YEAR_RE.finditer(text or ""):
        start = int(match.group(1))
        end = match.group(2)
        end_year = int(end) if len(end) == 4 else (start // 100) * 100 + int(end)
        if end_year < start:
            end_year += 100
        years.add(f"{start}-{end_year}")
    return sorted(years)


def _blocked_document(url: str, text: str) -> bool:
    return bool(BLOCKED_PATH.search(url) or BLOCKED_CONTENT.search(text[:12000]))


ACADEMIC_YEAR_CONTEXT_RE = re.compile(
    r"\b(?:academic\s+(?:year|session|calendar)|academic\s+session|"
    r"session\s+(?:year|20\d{2})|(?:odd|even)\s+semester|semester|"
    r"(?:course|programme)\s+(?:for\s+)?20\d{2})\b",
    re.I,
)
PROGRAMME_LISTING_PAGE_RE = re.compile(
    r"(?:ug[-_/ ]?(?:syllabus|programmes?|courses?)|"
    r"under[-_/ ]?graduate(?:[-_/ ]?(?:programmes?|courses?|syllabus))?|"
    r"programme[-_/ ]?(?:catalogue|catalog|list|directory)|"
    r"course[-_/ ]?(?:catalogue|catalog|list|directory)|"
    r"(?:^|[/_-])programmes(?:[/_-]|$)|(?:^|[/_-])courses(?:[/_-]|$))",
    re.I,
)
PROGRAMME_DETAIL_PAGE_RE = re.compile(r"(?:^|/)program(?:me)?/[^/]+", re.I)
NON_ACADEMIC_YEAR_PATH_RE = re.compile(
    r"(?:^|[/_-])(?:about|mission|vision|core[-_ ]?values?|recruitment|"
    r"career|jobs?|administration|governing[-_ ]?bodies|leadership|"
    r"registrar|chancellor|organogram|best[-_ ]?practice)(?:[/_.-]|$)",
    re.I,
)
SYLLABUS_PAGE_RE = re.compile(
    r"(?:ug[-_/ ]?(?:syllabus|programmes?|courses?)|"
    r"under[-_/ ]?graduate(?:[-_/ ]?(?:programmes?|courses?|syllabus))?|"
    r"syllabus|curriculum|(?:^|[/_-])programmes?(?:[/_-]|$)|"
    r"(?:^|[/_-])courses?(?:[/_-]|$))",
    re.I,
)
ACADEMIC_CALENDAR_RE = re.compile(r"(?:academic[-_/ ]calend[ae]r|academic\s+calend[ae]r)", re.I)
AFFILIATED_DIRECTORY_RE = re.compile(r"(?:affiliated[-_/ ]colleges?)", re.I)
AFFILIATED_DIRECTORY_CONTEXT_RE = re.compile(
    r"(?:affiliated[-_/ ]+colleges?|constituent[-_/ ]+colleges?|college[-_/ ]+(?:list|directory)|"
    r"list[-_/ ]+of[-_/ ]+(?:affiliated[-_/ ]+|constituent[-_/ ]+)?colleges?|"
    r"affiliated[-_/ ]+institutions|our[-_/ ]+colleges)",
    re.I,
)
INSTITUTION_LABEL_RE = re.compile(
    r"\b(?:college|institute|polytechnic|academy|school|campus)\b",
    re.I,
)
DOMAIN_LABEL_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?[a-z0-9][a-z0-9.-]*\.[a-z]{2,}(?:/.*)?$",
    re.I,
)
NAV_CHROME_RE = re.compile(
    r"(?:^|[-_\s])(?:nav|navbar|navigation|menu|sidebar|breadcrumb|"
    r"topbar|footer|header|social|share|accessibility|quicklinks|quick-links|utility)(?:$|[-_\s])",
    re.I,
)
NON_INSTITUTION_HOSTS = {
    "youtube.com", "youtu.be", "facebook.com", "instagram.com", "twitter.com",
    "x.com", "linkedin.com", "whatsapp.com", "play.google.com", "google.com",
    "microsoft.com", "adobe.com", "digilocker.gov.in", "nad.gov.in",
    "shodhganga.inflibnet.ac.in", "shodhgangotri.inflibnet.ac.in",
    "antiragging.in", "ugc.ac.in",
}
ACCESSIBILITY_RESOURCE_HOSTS = {
    "nvda-project.org", "freedomscientific.com", "gwmicro.com",
    "satogo.com", "webinsight.cs.washington.edu",
}
GENERIC_DIRECTORY_LINKS = {
    "home", "about", "about us", "contact", "contact us", "login", "logout",
    "read more", "click here", "view more", "more", "next", "previous",
    "search", "download", "website", "official website", "college official website",
    "official college website", "visit college website", "know more",
    "click the link to visit respective college website", "affiliated college",
    "affiliated colleges", "list of affiliated colleges", "college directory",
    "constituent college", "constituent colleges", "college development council",
    "college portal", "college login", "colleges", "college", "institutes",
    "institute", "schools", "school", "campus", "university",
    "university departments", "university library", "university hospital",
    "registrar", "chancellor", "vice chancellor", "pro chancellor",
    "finance officer", "administration", "annual report", "academic council",
    "syllabus", "academic calendar", "alumni", "departments", "academics",
    "examination", "results", "facilities", "affiliation", "regulations",
    "admissions", "admission", "placement cell", "research", "library",
    "tenders", "notifications", "gallery", "sitemap", "social media",
}


def _contextual_years(fragments: list[str], allow_bare_years: bool = False) -> list[str]:
    years: set[str] = set()
    for fragment in fragments:
        if allow_bare_years or ACADEMIC_YEAR_CONTEXT_RE.search(fragment or ""):
            years.update(extract_years(fragment or ""))
    return sorted(years)


POSTGRADUATE_CONTEXT_RE = re.compile(
    r"\b(?:post[- ]?graduate|PG\s+(?:calendar|courses?|syllabus)|"
    r"MCA\s+course|MBA\s+programme)\b",
    re.I,
)


def _document_type(url: str, context_text: str, programmes: list[str], years: list[str]) -> str:
    combined = f"{url} {context_text}"
    if ACADEMIC_CALENDAR_RE.search(combined):
        if POSTGRADUATE_CONTEXT_RE.search(combined):
            return "postgraduate_academic_calendar"
        return "academic_calendar"
    if SYLLABUS_PAGE_RE.search(combined) and programmes:
        return "programme_catalogue"
    if AFFILIATED_DIRECTORY_RE.search(url):
        return "affiliated_college_directory"
    if programmes:
        return "programme_catalogue"
    if years:
        return "academic_year_reference"
    return "other"


def extract_html_metadata(html: str, url: str, institution_hint: str = "") -> dict[str, Any] | None:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    meta = next(
        (
            node for node in soup.find_all("meta")
            if _safe_node_attribute(node, "name").casefold() == "description"
        ),
        None,
    )
    description = _safe_node_attribute(meta, "content") if meta else ""

    # Prefer semantic/main-content containers; otherwise use the body after
    # removing global navigation, headers, footers and sidebars. University
    # templates repeat the same mega-menu across unrelated pages.
    scope = None
    for tag_name in ("main", "article"):
        candidate = soup.find(tag_name)
        if candidate is not None:
            scope = candidate
            break
    if scope is None:
        for candidate in soup.find_all(True):
            if _safe_node_attribute(candidate, "role").casefold() == "main":
                scope = candidate
                break
    if scope is None:
        target_ids = {"main-content", "content"}
        target_classes = {"main-content", "page-content", "content-area"}
        for candidate in soup.find_all(True):
            node_id = _safe_node_attribute(candidate, "id").casefold()
            node_classes = set(_safe_node_attribute(candidate, "class").casefold().split())
            if node_id in target_ids or node_classes.intersection(target_classes):
                scope = candidate
                break
    if scope is None:
        scope = soup.body if soup.body is not None else soup

    content_soup = BeautifulSoup(str(scope), "html.parser")
    for node in content_soup.find_all(["nav", "header", "footer", "aside", "script", "style", "noscript", "form"]):
        node.decompose()
    for node in list(content_soup.find_all(True)):
        role = _safe_node_attribute(node, "role").casefold()
        aria_label = _safe_node_attribute(node, "aria-label").casefold()
        marker = " ".join([
            _safe_node_attribute(node, "id"),
            _safe_node_attribute(node, "class"),
        ]).lower()
        if (
            role == "navigation"
            or "navigation" in aria_label
            or re.search(r"(?:^|[-_ ])(?:breadcrumb|sidebar|main-nav|primary-nav|navigation|mega-menu)(?:$|[-_ ])", marker)
        ):
            node.decompose()

    headings = [
        node.get_text(" ", strip=True)
        for node in content_soup.find_all(["h1", "h2", "h3"])[:30]
        if node.get_text(" ", strip=True)
    ]
    # On official UG syllabus indexes, degree names may be link labels, not
    # headings. Inspect bounded labels only inside the page's main content.
    link_labels = [
        node.get_text(" ", strip=True)
        for node in content_soup.find_all("a")
        if _safe_node_attribute(node, "href") and node.get_text(" ", strip=True)
    ][:300]
    core_context = " ".join([title, description, *headings])
    structural_text = " ".join([core_context, *link_labels])
    if _blocked_document(url, structural_text):
        return None

    clean_title = _safe_text(title)
    clean_description = _safe_text(description)
    clean_headings = [_safe_text(value) for value in headings]
    clean_context = " ".join([clean_title, clean_description, *clean_headings])
    clean_links = [_safe_text(label) for label in link_labels]
    page_context = f"{url} {clean_context}"
    is_syllabus_or_ug_course_page = bool(SYLLABUS_PAGE_RE.search(page_context))
    is_programme_listing_page = bool(PROGRAMME_LISTING_PAGE_RE.search(page_context))
    is_programme_detail_page = bool(PROGRAMME_DETAIL_PAGE_RE.search(urlparse(url).path))
    is_calendar_page = bool(ACADEMIC_CALENDAR_RE.search(page_context))

    # Only catalogue/index pages may use their in-content link labels as a
    # list of programmes. Individual programme pages must use their own
    # title/description/headings, not unrelated BBA/BCA links elsewhere.
    programme_text = (
        " ".join([clean_context, *clean_links])
        if is_programme_listing_page
        else clean_context
    )
    is_programme_page = (
        is_syllabus_or_ug_course_page
        or is_programme_listing_page
        or is_programme_detail_page
    )
    programmes = extract_programmes(programme_text) if is_programme_page else []

    # An academic year must be explicitly described as an academic year,
    # academic session, or semester. Bare year links are accepted only on a
    # page explicitly identified as an academic calendar. Administrative,
    # mission/vision, leadership and recruitment pages are not academic-year
    # evidence, even if an unrelated date appears in their content.
    year_fragments = [clean_title, clean_description, *clean_headings, *clean_links]
    years = _contextual_years(year_fragments, allow_bare_years=is_calendar_page)
    if (
        not programmes
        and not is_calendar_page
        and NON_ACADEMIC_YEAR_PATH_RE.search(urlparse(url).path)
    ):
        years = []

    if not programmes and not years:
        return None

    safe_headings = []
    if programmes:
        safe_headings.append("Degree programmes: " + ", ".join(programmes))
    if years:
        safe_headings.append("Academic years: " + ", ".join(years))
    safe_title = f"{institution_hint} academic page" if institution_hint else "Academic page"
    safe_evidence = " | ".join(safe_headings)
    return {
        "title": safe_title[:120],
        "headings": safe_headings,
        "institution": institution_hint,
        "programmes": programmes,
        "academic_years": years,
        "document_type": _document_type(url, clean_context, programmes, years),
        "evidence_text": safe_evidence,
    }


def extract_pdf_metadata(pdf_bytes: bytes, url: str, institution_hint: str = "") -> dict[str, Any] | None:
    try:
        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
            page_texts = [(page.extract_text() or "") for page in pdf.pages[:12]]
    except Exception as exc:
        LOG.warning("Could not parse PDF %s: %s", url, exc)
        return None

    first_text = "\n".join(page_texts[:3])
    if _blocked_document(url, first_text):
        return None

    candidate_lines = []
    for line in first_text.splitlines():
        clean = _safe_text(line)
        if len(clean) > 220 or EMAIL_RE.search(line) or PHONE_RE.search(line):
            continue
        if re.search(
            r"\b(?:B\.?A|B\.?Sc|B\.?Com|BBA|BCA|B\.?Tech|B\.?Voc|Bachelor|"
            r"programme|program|course|academic year|academic calendar|"
            r"affiliated college|university)\b",
            clean,
            re.I,
        ):
            candidate_lines.append(clean)

    structural = " ".join(candidate_lines[:60])
    pdf_context = f"{url} {structural}"
    academic_document = bool(
        SYLLABUS_PAGE_RE.search(pdf_context) or ACADEMIC_YEAR_CONTEXT_RE.search(structural)
    )
    programmes = extract_programmes(structural) if academic_document else []
    years = _contextual_years(candidate_lines)
    if not programmes and not years:
        return None

    safe_headings = []
    if programmes:
        safe_headings.append("Degree programmes: " + ", ".join(programmes))
    if years:
        safe_headings.append("Academic years: " + ", ".join(years))
    safe_evidence = " | ".join(safe_headings)
    return {
        "title": f"{institution_hint} academic PDF" if institution_hint else "Academic PDF",
        "headings": safe_headings,
        "institution": institution_hint,
        "programmes": programmes,
        "academic_years": years,
        "document_type": _document_type(url, structural, programmes, years),
        "evidence_text": safe_evidence,
    }


class AcademicCrawler:
    def __init__(
        self,
        source: dict[str, Any],
        max_pages: int = 80,
        max_depth: int = 2,
        max_bytes: int = 5_000_000,
        session: requests.Session | None = None,
        resolve_dns: bool = True,
        enforce_robots: bool = True,
        groq_extractor: Any | None = None,
        delay_seconds: float = 0.75,
    ):
        self.source = source
        self.source_id = str(source.get("source_id") or "academic_source")
        self.state = str(source.get("state") or "")
        self.institution = str(source.get("institution") or source.get("university") or "")
        self.allowed_domains = [str(x).lower() for x in source.get("allowed_domains", []) if str(x).strip()]
        self.max_pages = max(1, min(int(max_pages), 500))
        self.max_depth = max(0, min(int(max_depth), 5))
        self.max_bytes = max(100_000, min(int(max_bytes), 10_000_000))
        self.session = session or requests.Session()
        self.resolve_dns = resolve_dns
        self.enforce_robots = enforce_robots
        self.groq_extractor = groq_extractor
        self.delay_seconds = max(0.0, min(float(delay_seconds), 5.0))
        self._robots_cache: dict[str, RobotFileParser | bool] = {}
        self._last_request_at: dict[str, float] = {}
        self.discovered_institutions: list[InstitutionDirectoryEntry] = []
        self._institution_link_keys: set[tuple[str, str]] = set()

    def _robots_allowed(self, url: str) -> bool:
        if not self.enforce_robots:
            return True
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots_cache:
            robots_url = origin + "/robots.txt"
            try:
                response = self.session.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=15)
                if response.status_code in (404, 410):
                    self._robots_cache[origin] = True
                elif response.status_code == 200:
                    parser = RobotFileParser()
                    parser.set_url(robots_url)
                    parser.parse(response.text.splitlines())
                    self._robots_cache[origin] = parser
                else:
                    self._robots_cache[origin] = False
            except requests.RequestException:
                self._robots_cache[origin] = False
        cached = self._robots_cache[origin]
        if cached is True:
            return True
        if cached is False:
            return False
        return cached.can_fetch(USER_AGENT, url)

    def _fetch(self, url: str) -> tuple[bytes, str, str] | None:
        current = url
        for _ in range(4):
            if not validate_url(current, self.allowed_domains, self.resolve_dns):
                return None
            if not self._robots_allowed(current):
                return None
            host = urlparse(current).netloc
            elapsed = time.monotonic() - self._last_request_at.get(host, 0.0)
            if elapsed < self.delay_seconds:
                time.sleep(self.delay_seconds - elapsed)
            self._last_request_at[host] = time.monotonic()
            try:
                response = self.session.get(
                    current, headers={"User-Agent": USER_AGENT},
                    timeout=25, allow_redirects=False,
                )
            except requests.RequestException as exc:
                LOG.warning("Fetch failed %s: %s", current, exc)
                return None
            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("Location", "")
                if not location:
                    return None
                current = urljoin(current, location)
                continue
            if response.status_code != 200:
                return None
            content = response.content
            if not content or len(content) > self.max_bytes:
                return None
            content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
            return content, content_type, current
        return None

    def _collect_institution_links(self, html: bytes, url: str) -> None:
        """Capture college websites from the actual directory content, not site navigation.

        This intentionally does not collect personal names, email addresses or phone
        numbers. Directory detection is based on the page URL/title/content after
        removing navigation chrome. Only named institution links, or domain-only
        links published on a formal affiliation directory, are retained.
        """
        soup = BeautifulSoup(html, "html.parser")
        scope = soup.find("main") or soup.find("article")
        if scope is None:
            scope = next(
                (
                    node for node in soup.find_all(True)
                    if _safe_node_attribute(node, "role").casefold() == "main"
                ),
                None,
            )
        if scope is None:
            for candidate in soup.find_all(True):
                node_id = _safe_node_attribute(candidate, "id").casefold()
                classes = _safe_node_attribute(candidate, "class").casefold().split()
                if node_id in {"main-content", "content"} or {
                    "main-content", "page-content", "content-area"
                }.intersection(classes):
                    scope = candidate
                    break
        if scope is None:
            scope = soup.body if soup.body is not None else soup

        content_soup = BeautifulSoup(str(scope), "html.parser")
        for node in content_soup.find_all([
            "nav", "header", "footer", "aside", "script", "style",
            "noscript", "form",
        ]):
            node.decompose()
        for node in list(content_soup.find_all(True)):
            node_id = _safe_node_attribute(node, "id")
            classes = _safe_node_attribute(node, "class")
            role = _safe_node_attribute(node, "role")
            aria_label = _safe_node_attribute(node, "aria-label")
            if (
                role.casefold() == "navigation"
                or NAV_CHROME_RE.search(f"{node_id} {classes}")
                or NAV_CHROME_RE.search(aria_label)
            ):
                node.decompose()

        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        headings = " ".join(
            _safe_text(node.get_text(" ", strip=True))
            for node in content_soup.find_all(["h1", "h2", "h3", "h4"])[:30]
        )
        page_context = _safe_text(" ".join([url, title, headings]))
        source = urlparse(url)
        source_host = (source.hostname or "").lower().removeprefix("www.")
        source_path = source.path.rstrip("/") or "/"

        # A homepage may mention "Affiliated Colleges" in its hero or menu,
        # but that does not make the whole homepage a college directory.
        # Require a directory-specific URL, or a clear heading on a
        # non-homepage content route.
        directory_url_context = bool(
            AFFILIATED_DIRECTORY_CONTEXT_RE.search(f"{source.path} {source.query}")
        )
        explicit_directory_heading = any(
            AFFILIATED_DIRECTORY_CONTEXT_RE.search(
                _safe_text(node.get_text(" ", strip=True))
            )
            for node in content_soup.find_all(["h1", "h2"])
        )
        if not directory_url_context and (
            source_path == "/" or not explicit_directory_heading
        ):
            return

        def normalise_label(value: str) -> str:
            return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()

        def looks_specific(value: str) -> bool:
            label_key = normalise_label(value)
            if not value or len(value) < 5 or label_key in {
                normalise_label(item) for item in GENERIC_DIRECTORY_LINKS
            }:
                return False
            if re.search(
                r"\b(?:download|apply now|know more|read more|click here|view all|"
                r"view more|visit website|contact|login|sign in|register|search|"
                r"results|tender|notification|annual report|syllabus|calendar)\b",
                value,
                re.I,
            ):
                return False
            return bool(INSTITUTION_LABEL_RE.search(value))

        def contextual_institution_label(anchor) -> str:
            direct = _safe_text(anchor.get_text(" ", strip=True))
            if looks_specific(direct):
                return direct[:180]

            # Many institution directories use a generic "Know More" link inside
            # a card whose heading is the actual college name.
            row = anchor.find_parent("tr")
            if row is not None:
                cells = row.find_all(["th", "td"], recursive=False)
                for cell in cells:
                    candidate = _safe_text(cell.get_text(" ", strip=True))
                    if candidate and candidate.casefold() != direct.casefold() and looks_specific(candidate):
                        return candidate[:180]

            current = anchor.parent
            for _ in range(5):
                if current is None:
                    break
                classes = _safe_node_attribute(current, "class")
                node_id = _safe_node_attribute(current, "id")
                card_like = bool(re.search(
                    r"(?:card|college|institution|views-row|list-item|campus|institute|col-(?:xs|sm|md|lg|xl))",
                    f"{classes} {node_id}",
                    re.I,
                ))
                item_like = getattr(current, "name", "") in {"tr", "li", "article"}
                if card_like or item_like:
                    headings_in_card = current.find_all(["h2", "h3", "h4", "h5"], limit=5)
                    for heading in headings_in_card:
                        candidate = _safe_text(heading.get_text(" ", strip=True))
                        if candidate.casefold() != direct.casefold() and looks_specific(candidate):
                            return candidate[:180]
                    container_text = _safe_text(current.get_text(" ", strip=True))
                    container_text = re.sub(re.escape(direct), " ", container_text, flags=re.I)
                    container_text = re.sub(
                        r"\b(?:know more|read more|view details|visit website)\b.*$",
                        "",
                        container_text,
                        flags=re.I,
                    ).strip(" :-|>")
                    if looks_specific(container_text):
                        return container_text[:180]
                current = current.parent

            return direct[:180]

        for anchor in content_soup.find_all("a"):
            href = _safe_node_attribute(anchor, "href").strip()
            if not href:
                continue
            label = contextual_institution_label(anchor)
            # A bare website/domain is not enough to identify a college.
            # If a table row or card has a real institution heading, the
            # contextual label resolver above will already have returned it.
            if not looks_specific(label):
                continue

            target = urljoin(url, href)
            parsed = urlparse(target)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                continue
            host = parsed.hostname.lower().removeprefix("www.").rstrip(".")
            if (
                host in DISALLOWED_DOMAINS
                or any(host.endswith("." + domain) for domain in DISALLOWED_DOMAINS)
                or host in NON_INSTITUTION_HOSTS
                or any(host.endswith("." + domain) for domain in NON_INSTITUTION_HOSTS)
                or host in ACCESSIBILITY_RESOURCE_HOSTS
            ):
                continue
            if BLOCKED_PATH.search(target) or _is_ignored_asset(target):
                continue
            if parsed.path.lower().endswith((".pdf", ".zip", ".rar", ".7z")):
                continue
            # Do not emit links back to the directory page itself, including
            # language switches and fragment-only navigation.
            target_path = parsed.path.rstrip("/") or "/"
            if host == source_host and target_path == source_path:
                continue

            # Avoid generic labels, contact data and personal details even when
            # a surrounding card/table contains a college name.
            raw_anchor_label = _safe_text(anchor.get_text(" ", strip=True))
            if EMAIL_RE.search(raw_anchor_label) or PHONE_RE.search(raw_anchor_label):
                continue
            if "[redacted-" in raw_anchor_label.casefold():
                continue

            key = (normalise_label(label), f"{parsed.scheme.lower()}://{host}{target_path}".casefold())
            if key in self._institution_link_keys:
                continue
            self._institution_link_keys.add(key)
            self.discovered_institutions.append(InstitutionDirectoryEntry(
                source_id=self.source_id,
                state=self.state,
                affiliating_university=self.institution,
                college_name=label[:180],
                college_url=target,
                source_page_url=url,
                discovered_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ))

    def _metadata(self, content: bytes, content_type: str, url: str) -> dict[str, Any] | None:
        if "pdf" in content_type or urlparse(url).path.lower().endswith(".pdf"):
            return extract_pdf_metadata(content, url, self.institution)
        if "html" in content_type or content_type.startswith("text/") or not content_type:
            return extract_html_metadata(content.decode("utf-8", errors="replace"), url, self.institution)
        return None

    def _result(
        self,
        url: str,
        status: str,
        *,
        title: str = "",
        document_type: str = "unknown",
        programmes: str = "",
        academic_years: str = "",
        digest: str = "",
        notes: str = "",
    ) -> CrawlResult:
        return CrawlResult(
            self.source_id,
            self.state,
            self.institution,
            title,
            url,
            document_type,
            programmes,
            academic_years,
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            digest,
            status,
            notes,
        )

    def crawl(self, seed_urls: list[str]) -> list[CrawlResult]:
        queue = deque((url, 0) for url in seed_urls)
        seen: set[str] = set()
        results: list[CrawlResult] = []

        while queue and len(seen) < self.max_pages:
            raw_url, depth = queue.popleft()
            url, _fragment = urldefrag(raw_url)
            if url in seen or not validate_url(url, self.allowed_domains, self.resolve_dns):
                continue
            if BLOCKED_PATH.search(url):
                continue
            seen.add(url)

            if _is_ignored_asset(url):
                results.append(self._result(
                    url,
                    "skipped_non_document_asset",
                    notes="Static asset/archive skipped; it is not an HTML page or supported PDF.",
                ))
                continue

            fetched = self._fetch(url)
            if not fetched:
                results.append(self._result(
                    url,
                    "skipped_or_unavailable",
                    notes="Request blocked by robots policy, unavailable, redirected outside the allowlist, or failed.",
                ))
                continue

            content, content_type, final_url = fetched
            digest = sha256(content).hexdigest()
            if "html" in content_type or content_type.startswith("text/") or not content_type:
                try:
                    self._collect_institution_links(content, final_url)
                except Exception as exc:
                    LOG.warning("Institution directory extraction failed for %s: %s", final_url, exc)
            try:
                metadata = self._metadata(content, content_type, final_url)
            except Exception as exc:
                # One malformed/unexpected HTML structure must not terminate a batch crawl.
                LOG.exception("Metadata extraction failed for %s", final_url)
                results.append(self._result(
                    final_url,
                    "metadata_error",
                    document_type="html" if "html" in content_type else "document",
                    digest=digest,
                    notes=f"Metadata extraction failed: {type(exc).__name__}",
                ))
                continue

            if metadata:
                document_type = metadata["document_type"]
                if self.groq_extractor:
                    try:
                        classification = self.groq_extractor.classify(
                            self.institution,
                            metadata["title"],
                            metadata["headings"],
                            metadata["programmes"],
                            metadata["academic_years"],
                        )
                        if classification and classification.get("document_type"):
                            document_type = classification["document_type"]
                    except Exception as exc:
                        LOG.warning("Groq fallback for %s: %s", final_url, exc)

                results.append(self._result(
                    final_url,
                    "metadata_extracted",
                    title=metadata["title"],
                    document_type=document_type,
                    programmes=";".join(metadata["programmes"]),
                    academic_years=";".join(metadata["academic_years"]),
                    digest=digest,
                    notes="At least one degree programme or academic-year token was extracted.",
                ))
            else:
                results.append(self._result(
                    final_url,
                    "fetched_no_relevant_metadata",
                    document_type="html" if "html" in content_type else ("pdf" if "pdf" in content_type else "other"),
                    digest=digest,
                    notes="Fetched successfully, but no degree programme or academic-year evidence was found.",
                ))

            if depth >= self.max_depth or "pdf" in content_type or final_url.lower().endswith(".pdf"):
                continue
            if not ("html" in content_type or content_type.startswith("text/") or not content_type):
                continue

            soup = BeautifulSoup(content, "html.parser")
            for anchor in soup.find_all("a"):
                href = _safe_node_attribute(anchor, "href")
                if not href:
                    continue
                child = urldefrag(urljoin(final_url, href))[0]
                label = anchor.get_text(" ", strip=True)
                if BLOCKED_PATH.search(child) or BLOCKED_CONTENT.search(label) or _is_ignored_asset(child):
                    continue
                if validate_url(child, self.allowed_domains, self.resolve_dns) and child not in seen:
                    queue.append((child, depth + 1))
        return results


def write_institution_directory(path: Path, entries: list[InstitutionDirectoryEntry]) -> None:
    """Write one best-labelled row per institution URL and affiliating university."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(InstitutionDirectoryEntry.__dataclass_fields__.keys())
    unique: dict[tuple[str, str, str, str, str], InstitutionDirectoryEntry] = {}

    def url_identity(value: str) -> tuple[str, str, str]:
        parsed = urlparse((value or "").strip())
        host = (parsed.hostname or "").lower().removeprefix("www.")
        path_part = parsed.path.rstrip("/") or "/"
        # HTTP/HTTPS and www/non-www variants should not create duplicate
        # directory records. Query strings remain because some sites use them
        # to distinguish separate college records.
        return host, path_part, parsed.query

    def label_score(value: str) -> int:
        label = (value or "").strip()
        score = min(len(label), 120) // 20
        if DOMAIN_LABEL_RE.match(label):
            score -= 10
        if INSTITUTION_LABEL_RE.search(label):
            score += 10
        return score

    for entry in entries:
        host, path_part, query = url_identity(entry.college_url)
        key = (
            entry.state.casefold(),
            entry.affiliating_university.casefold(),
            host,
            path_part,
            query,
        )
        current = unique.get(key)
        if current is None or label_score(entry.college_name) > label_score(current.college_name):
            unique[key] = entry

    rows = list(unique.values())
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = __import__("csv").DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows([entry.__dict__ for entry in rows])
    return len(rows)


def write_results(path: Path, results: list[CrawlResult]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(CrawlResult.__dataclass_fields__.keys())
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = __import__("csv").DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows([result.__dict__ for result in results])


def load_seeds(path: Path) -> dict[str, dict[str, Any]]:
    """Load official academic seed URLs grouped by state and institution.

    Older four-column seed files remain compatible. The optional state column
    is used for regional coverage reporting and fair per-institution budgets.
    """
    import csv

    grouped: dict[str, dict[str, Any]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if str(row.get("enabled", "")).strip().lower() not in {"true", "1", "yes"}:
                continue
            url = str(row.get("url") or "").strip()
            host = urlparse(url).hostname or ""
            if not host or BLOCKED_PATH.search(url) or _is_ignored_asset(url):
                continue

            state = str(row.get("state") or "").strip()
            institution = str(row.get("university") or row.get("institution") or "source").strip()
            slug_state = re.sub(r"[^a-z0-9_-]+", "_", state.lower()).strip("_")
            slug_institution = re.sub(
                r"[^a-z0-9_-]+", "_", institution.lower()
            ).strip("_")
            source_id = "_".join(part for part in (slug_state, slug_institution) if part) or "source"

            source = grouped.setdefault(source_id, {
                "source_id": source_id,
                "state": state,
                "institution": institution,
                "allowed_domains": [],
                "seed_urls": [],
            })
            # Store the registrable-looking root as the allowlist entry so both
            # www.example.edu and example.edu can be reached, while staying on
            # the same institution-controlled domain.
            base_host = host.lower().removeprefix("www.")
            if base_host not in source["allowed_domains"]:
                source["allowed_domains"].append(base_host)
            if url not in source["seed_urls"]:
                source["seed_urls"].append(url)
    return grouped
