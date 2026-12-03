"""Fetch and normalize verified transplant hospital listings from open official Indian SOTTO/ZTCC portals."""

from __future__ import annotations

import json
import re
from pathlib import Path
import httpx
from bs4 import BeautifulSoup

OUT_PATH = Path(__file__).resolve().parents[2] / "data" / "verified_official_hospitals.json"
VERIFIED_DATE = "2026-12-03"

ORGAN_NORMALIZE = {
    "kidney": ("kidney", "Kidney Transplant"),
    "renal": ("kidney", "Kidney Transplant"),
    "liver": ("liver", "Liver Transplant"),
    "heart": ("heart", "Heart Transplant"),
    "lung": ("lung", "Lung Transplant"),
    "lungs": ("lung", "Lung Transplant"),
    "pancreas": ("pancreas", "Pancreas Transplant"),
    "intestine": ("intestine", "Intestine / Small Bowel Transplant"),
    "small bowel": ("intestine", "Intestine / Small Bowel Transplant"),
    "hand": ("hand", "Hand Transplant"),
    "cornea": ("cornea", "Cornea Transplant"),
    "eye": ("cornea", "Cornea Transplant"),
    "skin": ("skin", "Skin Bank / Transplant"),
    "ntorc": ("retrieval", "Non-Transplant Organ Retrieval Centre (NTORC)"),
}


def clean(text: str) -> str:
    return " ".join((text or "").split()).strip()


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:90] or "hospital"


def extract_pin(text: str) -> str:
    m = re.search(r"\b(\d{6})\b", text or "")
    return m.group(1) if m else "—"


def infer_city_from_address(address: str, default_city: str) -> str:
    low = (address or "").lower()
    for candidate in [
        "Navi Mumbai", "Thane", "Kalyan", "Dombivli", "Vasai", "Mira Road",
        "Mumbai", "Pune", "Pimpri", "Chinchwad", "Kolhapur", "Nashik",
        "Solapur", "Satara", "Sangli", "Ahmednagar", "Aurangabad", "Jalgaon",
        "Hyderabad", "Secunderabad", "Warangal", "Karimnagar", "Nizamabad", "Khammam",
        "Thiruvananthapuram", "Thiruvanathapuram", "Trivandrum", "Kottayam",
        "Kochi", "Ernakulam", "Thrissur", "Kozhikode", "Calicut", "Kannur",
        "Kollam", "Palakkad", "Malappuram", "Alappuzha", "Pathanamthitta",
        "Jaipur", "Jodhpur", "Udaipur", "Kota", "Bikaner", "Ajmer",
    ]:
        if candidate.lower() in low:
            if candidate.lower() in ("thiruvanathapuram", "trivandrum"):
                return "Thiruvananthapuram"
            if candidate.lower() == "calicut":
                return "Kozhikode"
            if candidate.lower() == "ernakulam":
                return "Kochi"
            return candidate
    return default_city


def parse_organs(raw_text: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    seen_codes: set[str] = set()
    low = (raw_text or "").lower()
    for key, pair in ORGAN_NORMALIZE.items():
        if key in low and pair[0] not in seen_codes:
            seen_codes.add(pair[0])
            found.append(pair)
    return found


def add_hospital(
    registry: dict[str, dict],
    *,
    name: str,
    city: str,
    district: str,
    state: str,
    address: str,
    pin_code: str,
    phone: str,
    website: str,
    authority_badge: str,
    source_title: str,
    source_url: str,
    organs: list[tuple[str, str]],
    auth_ref: str,
) -> None:
    name = clean(name).strip(".")
    if not name or len(name) < 3:
        return
    city = clean(city)
    key = f"{re.sub(r'[^a-z0-9]', '', name.lower())[:45]}|{city.lower()}|{state.lower()}"

    if key not in registry:
        registry[key] = {
            "slug": slugify(f"{name}-{city}-{state}"),
            "name": name,
            "institution_type": "eye" if all(c == "cornea" for c, _ in organs) and organs else "transplant",
            "authority_badge": authority_badge,
            "address": clean(address) or f"{name}, {city}, {state}",
            "city": city,
            "district": clean(district) or city,
            "state": state,
            "pin_code": pin_code or "—",
            "official_phone": clean(phone) or "See official portal",
            "official_website": website,
            "programme_or_procedure_details": f"Official {authority_badge} registered centre.",
            "verification_source_title": source_title,
            "verification_source_url": source_url,
            "verification_status": "verified",
            "last_verified_at": VERIFIED_DATE,
            "procedures": {},
        }

    entry = registry[key]
    if address and len(clean(address)) > len(entry["address"]):
        entry["address"] = clean(address)
    if pin_code and pin_code != "—" and entry["pin_code"] == "—":
        entry["pin_code"] = pin_code
    if phone and entry["official_phone"] == "See official portal":
        entry["official_phone"] = clean(phone)

    for code, proc_name in organs:
        if code not in entry["procedures"]:
            entry["procedures"][code] = {
                "procedure_code": code,
                "procedure_name": proc_name,
                "authorisation_reference": auth_ref,
                "source_url": source_url,
                "verification_status": "verified",
                "last_verified_at": VERIFIED_DATE,
            }


HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def fetch_html(url: str) -> str:
    last_err: Exception | None = None
    for _ in range(3):
        try:
            r = httpx.get(url, headers=HEADERS, timeout=40.0, verify=False, follow_redirects=True)
            r.raise_for_status()
            return r.text
        except Exception as exc:
            last_err = exc
    raise last_err  # type: ignore[misc]


def fetch_ztcc_mumbai(registry: dict[str, dict]) -> int:
    url = "https://ztccmumbai.org/member_hospitals.php"
    soup = BeautifulSoup(fetch_html(url), "html.parser")
    table_organs = [
        [("kidney", "Kidney Transplant")],
        [("liver", "Liver Transplant")],
        [("heart", "Heart Transplant")],
        [("heart", "Heart Transplant"), ("lung", "Lung Transplant")],
        [("pancreas", "Pancreas Transplant")],
        [("intestine", "Intestine / Small Bowel Transplant")],
        [("hand", "Hand Transplant")],
        [("skin", "Skin Bank / Transplant")],
        [("liver", "Liver / Multi-Organ")],
    ]
    count = 0
    for ti, tbl in enumerate(soup.find_all("table")):
        organs = table_organs[ti] if ti < len(table_organs) else [("kidney", "Transplant Centre")]
        for row in tbl.find_all("tr")[1:]:
            cols = [clean(c.get_text()) for c in row.find_all(["td", "th"])]
            if len(cols) >= 3 and cols[1] and not cols[1].lower().startswith("hospital"):
                name = cols[1]
                addr = cols[2]
                phone = cols[3] if len(cols) > 3 else ""
                city = infer_city_from_address(addr, "Mumbai")
                pin = extract_pin(addr)
                add_hospital(
                    registry,
                    name=name,
                    city=city,
                    district=city,
                    state="Maharashtra",
                    address=addr,
                    pin_code=pin,
                    phone=phone,
                    website="https://ztccmumbai.org/member_hospitals.php",
                    authority_badge="ZTCC MUMBAI",
                    source_title="ZTCC Mumbai Official Member Hospitals",
                    source_url=url,
                    organs=organs,
                    auth_ref="ZTCC-MUMBAI-MEMBER",
                )
                count += 1
    return count


def fetch_ztcc_pune(registry: dict[str, dict]) -> int:
    url = "https://ztccpune.org/transplant-centers/"
    soup = BeautifulSoup(fetch_html(url), "html.parser")
    count = 0
    for tbl in soup.find_all("table"):
        for row in tbl.find_all("tr")[1:]:
            cols = [clean(c.get_text()) for c in row.find_all(["td", "th"])]
            if len(cols) >= 6 and cols[1] and not cols[1].lower().startswith("hospital"):
                name = cols[1]
                city = cols[2] or "Pune"
                phone = cols[4]
                organ_raw = cols[5]
                organs = parse_organs(organ_raw) or [("kidney", clean(organ_raw) or "Transplant")]
                add_hospital(
                    registry,
                    name=name,
                    city=city,
                    district=city,
                    state="Maharashtra",
                    address=f"{name}, {city}, Maharashtra",
                    pin_code="—",
                    phone=phone,
                    website="https://ztccpune.org/transplant-centers/",
                    authority_badge="ZTCC PUNE",
                    source_title="ZTCC Pune Official Transplant Centers",
                    source_url=url,
                    organs=organs,
                    auth_ref="ZTCC-PUNE-REGISTERED",
                )
                count += 1
    return count


def fetch_jeevandan_telangana(registry: dict[str, dict]) -> int:
    url = "https://jeevandan.gov.in/hospitals.aspx"
    soup = BeautifulSoup(fetch_html(url), "html.parser")
    count = 0
    tbl = soup.find("table")
    if not tbl:
        return 0
    for row in tbl.find_all("tr")[1:]:
        cols = [clean(c.get_text()) for c in row.find_all(["td", "th"])]
        if len(cols) >= 6 and cols[1]:
            name = cols[1]
            phone = cols[2]
            issued = cols[3]
            expiry = cols[4]
            organ_raw = cols[5]
            organs = parse_organs(organ_raw)
            city = infer_city_from_address(name, "Hyderabad")
            add_hospital(
                registry,
                name=name,
                city=city,
                district=city,
                state="Telangana",
                address=f"{name}, {city}, Telangana",
                pin_code="—",
                phone=phone,
                website="https://jeevandan.gov.in/hospitals.aspx",
                authority_badge="JEEVANDAN TELANGANA",
                source_title="Jeevandan Telangana Registered Hospitals",
                source_url=url,
                organs=organs,
                auth_ref=f"JVN-CERT-{issued}-TO-{expiry}" if issued else "JVN-TS-REGISTERED",
            )
            count += 1
    return count


def fetch_knos_kerala(registry: dict[str, dict]) -> int:
    count = 0
    url_main = "https://www.knos.org.in/KnosStaticPages/approved-hospitalsfortransplant.aspx"
    soup = BeautifulSoup(fetch_html(url_main), "html.parser")
    for tbl in soup.find_all("table")[1:]:
        for row in tbl.find_all("tr"):
            cols = [clean(c.get_text()) for c in row.find_all(["td", "th"])]
            if len(cols) == 3 and re.match(r"^\d+\.?$", cols[0]):
                name = cols[1]
                organs = parse_organs(cols[2])
                city = infer_city_from_address(name, "Kerala")
                add_hospital(
                    registry,
                    name=name,
                    city=city,
                    district=city,
                    state="Kerala",
                    address=f"{name}, {city}, Kerala",
                    pin_code="—",
                    phone="See KNOS portal",
                    website=url_main,
                    authority_badge="K-SOTTO / KNOS",
                    source_title="KNOS Kerala Approved Transplant Hospitals",
                    source_url=url_main,
                    organs=organs,
                    auth_ref="KNOS-KERALA-APPROVED",
                )
                count += 1

    url_eye = "https://www.knos.org.in/KnosApprovedHospitals/hospital-approved-for-cornea-transplant.aspx"
    soup2 = BeautifulSoup(fetch_html(url_eye), "html.parser")
    for tbl in soup2.find_all("table")[1:]:
        for row in tbl.find_all("tr"):
            cols = [clean(c.get_text()) for c in row.find_all(["td", "th"])]
            if len(cols) >= 2 and re.match(r"^\d+\.?$", cols[0]):
                name = cols[1]
                city = infer_city_from_address(name, "Kerala")
                add_hospital(
                    registry,
                    name=name,
                    city=city,
                    district=city,
                    state="Kerala",
                    address=f"{name}, {city}, Kerala",
                    pin_code="—",
                    phone="See KNOS portal",
                    website=url_eye,
                    authority_badge="K-SOTTO / KNOS",
                    source_title="KNOS Kerala Approved Cornea Hospitals",
                    source_url=url_eye,
                    organs=[("cornea", "Cornea Transplant")],
                    auth_ref="KNOS-KERALA-CORNEA",
                )
                count += 1
    return count


def fetch_sotto_rajasthan(registry: dict[str, dict]) -> int:
    url = "https://sotto.rajasthan.gov.in/Home/approvedHospital"
    soup = BeautifulSoup(fetch_html(url), "html.parser")
    count = 0
    for tbl in soup.find_all("table"):
        rows = tbl.find_all("tr")
        if not rows:
            continue
        header_title = clean(rows[0].get_text())
        organs = parse_organs(header_title) or [("kidney", "Approved Transplant Centre")]
        for row in rows[1:]:
            cols = [clean(c.get_text()) for c in row.find_all(["td", "th"])]
            if len(cols) >= 3 and re.match(r"^\d+\.?$", cols[0]):
                name = cols[1]
                city = cols[2] or "Jaipur"
                add_hospital(
                    registry,
                    name=name,
                    city=city,
                    district=city,
                    state="Rajasthan",
                    address=f"{name}, {city}, Rajasthan",
                    pin_code="—",
                    phone="See SOTTO Rajasthan",
                    website=url,
                    authority_badge="SOTTO RAJASTHAN",
                    source_title="SOTTO Rajasthan Approved Hospitals",
                    source_url=url,
                    organs=organs,
                    auth_ref="SOTTO-RAJ-APPROVED",
                )
                count += 1
    return count


def main() -> None:
    registry: dict[str, dict] = {}
    counts: dict[str, int | str] = {}
    for key, fn in [
        ("ztcc_mumbai", fetch_ztcc_mumbai),
        ("ztcc_pune", fetch_ztcc_pune),
        ("jeevandan_telangana", fetch_jeevandan_telangana),
        ("knos_kerala", fetch_knos_kerala),
        ("sotto_rajasthan", fetch_sotto_rajasthan),
    ]:
        try:
            counts[key] = fn(registry)
        except Exception as exc:
            counts[key] = f"ERROR: {exc}"

    items = []
    seen_slugs: set[str] = set()
    for item in registry.values():
        slug = item["slug"]
        suffix = 2
        while slug in seen_slugs:
            slug = f"{item['slug'][:84]}-{suffix}"
            suffix += 1
        seen_slugs.add(slug)
        item["slug"] = slug
        item["procedures"] = list(item["procedures"].values())
        proc_names = ", ".join(p["procedure_name"] for p in item["procedures"])
        item["programme_or_procedure_details"] = (
            f"Officially listed under {item['authority_badge']} for: {proc_names}."
        )
        items.append(item)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    cities = sorted({i["city"] for i in items})
    states = sorted({i["state"] for i in items})
    print("INGEST COUNTS:", counts)
    print("UNIQUE HOSPITALS:", len(items))
    print("STATES:", states)
    print("CITIES:", len(cities), cities)


if __name__ == "__main__":
    main()
