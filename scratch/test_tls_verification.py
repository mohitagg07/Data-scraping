import ssl
import urllib.request
from urllib.parse import urlsplit

urls = [
    "https://bcu.ac.in/",
    "https://bcu.ac.in/index.php/home/notifications",
    "https://bcu.ac.in/index.php/academics/affiliated_colleges",
    "https://bcu.ac.in/index.php/home/convocation",
    "https://bcu.ac.in/uploads/2026/08/mlist/M.Com_Merit_List_-_BCU_Students.pdf",
    "https://bcu.ac.in/apscms/public/uploads/announcements/news_ans-1776327342_159.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/",
    "https://bangaloreuniversity.karnataka.gov.in/notifications/en",
    "https://bangaloreuniversity.karnataka.gov.in/312/affiliated-colleges/en",
    "https://bangaloreuniversity.karnataka.gov.in/646/omnibus-merit-list-2026-27/en",
    "https://bangaloreuniversity.karnataka.gov.in/76/convocation/en",
    "https://buofc.inhawk.com/Views/Notifications.aspx",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1775563328.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1787824253.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788180811.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788158001.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788331589.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788178734.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788169939.pdf",
    "https://bangaloreuniversity.karnataka.gov.in/uploads/media_to_upload1788169869.pdf",
]

print("=== TLS CERTIFICATE VERIFICATION AUDIT ===")
for u in urls:
    host = urlsplit(u).netloc
    # Try strict verification
    strict_status = "UNKNOWN"
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            strict_status = f"VERIFIED (HTTP {resp.status})"
    except ssl.SSLCertVerificationError as e:
        strict_status = f"SSL_CERT_FAILED ({e.reason})"
    except Exception as e:
        strict_status = f"FAILED ({type(e).__name__}: {str(e)[:50]})"

    print(f"{host:35} | {u[:60]:60} | {strict_status}")
