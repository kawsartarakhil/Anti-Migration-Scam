
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import ipaddress
import socket


def is_safe_url(url):
    try:
        parsed = urlparse(url)

        if parsed.scheme not in ["http", "https"]:
            return False

        if not parsed.hostname:
            return False

        if parsed.username or parsed.password:
            return False

        if parsed.port and parsed.port not in [80, 443]:
            return False

        addresses = socket.getaddrinfo(
            parsed.hostname, None
        )

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except Exception:
        return False


def extract_website_text(url):
    if not is_safe_url(url):
        return "Invalid or unsafe website URL."

    try:
        with requests.get(
            url,
            timeout=(5, 10),
            allow_redirects=False,
            headers={"User-Agent": "AMS/1.0"},
            stream=True
        ) as response:

            if response.status_code in [301, 302, 303, 307, 308]:
                return "Website redirects are not supported."

            if response.status_code != 200:
                return "Could not access this website."

            content_type = response.headers.get(
                "Content-Type", ""
            )

            if "text/html" not in content_type.lower():
                return "This link does not contain an HTML webpage."

            content_length = response.headers.get(
                "Content-Length"
            )

            if content_length and int(content_length) > 2 * 1024 * 1024:
                return "Website is too large."

            content = b""

            for chunk in response.iter_content(8192):
                content += chunk

                if len(content) > 2 * 1024 * 1024:
                    return "Website is too large."

            soup = BeautifulSoup(
                content, "html.parser"
            )

            for tag in soup([
                "script", "style", "nav",
                "footer", "header"
            ]):
                tag.decompose()

            text = soup.get_text(
                separator=" ",
                strip=True
            )

            return text[:15000]

    except (
        requests.RequestException,
        ValueError,
        socket.error
    ):
        return "Could not read this website."
