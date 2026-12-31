"""Services that give the location of the caller's public IP address."""
import json
from functools import partial
from xml.etree import ElementTree

import requests
from ovos_spec_tools import standardize_lang

MAX_BYTES = 64 * 1024
# the place name languages of ipwho.is and ip-api.com
LANGS = {"en": "en", "de": "de", "es": "es", "pt": "pt-BR", "fr": "fr",
         "ja": "ja", "zh": "zh-CN", "ru": "ru"}


def _fetch(url, timeout, params=None):
    with requests.get(url, params=params, timeout=timeout, stream=True) as response:
        response.raise_for_status()
        body = b""
        for chunk in response.iter_content(8192):
            body += chunk
            if len(body) > MAX_BYTES:
                raise ValueError(f"answer is larger than {MAX_BYTES} bytes")
    return body.decode("utf-8")


def _lang(lang):
    return LANGS.get(standardize_lang(lang).split("-")[0], "en")


def _location(city, region_code, region, country_code, country,
              latitude, longitude, timezone):
    if not timezone:
        raise ValueError("answer has no time zone")
    city = city or ""
    return {
        "city": {
            "code": city,
            "name": city,
            "state": {
                "code": region_code or "",
                "name": region or "",
                "country": {"code": country_code or "", "name": country or ""}
            }
        },
        # float() raises on a missing coordinate
        "coordinate": {"latitude": float(latitude), "longitude": float(longitude)},
        "timezone": {"code": timezone, "name": timezone}
    }


def ipwhois(lang, timeout):
    data = json.loads(_fetch("https://ipwho.is/", timeout, {"lang": _lang(lang)}))
    if not data.get("success"):
        raise ValueError(data.get("message", "lookup failed"))
    return _location(data.get("city"), data.get("region_code"), data.get("region"),
                     data.get("country_code"), data.get("country"),
                     data.get("latitude"), data.get("longitude"),
                     (data.get("timezone") or {}).get("id"))


def fedora(lang, timeout):
    data = json.loads(_fetch("https://geoip.fedoraproject.org/city", timeout))
    return _location(data.get("city"), data.get("region"), data.get("region_name"),
                     data.get("country_code"), data.get("country_name"),
                     data.get("latitude"), data.get("longitude"),
                     data.get("time_zone"))


def _geoip_xml(url, lang, timeout):
    text = _fetch(url, timeout)
    # a NUL means UTF-16, which the parser detects and the text checks miss
    if "\x00" in text or "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("XML answer holds a NUL character, a document type or an entity")
    root = ElementTree.fromstring(text)
    return _location(*(root.findtext(tag) for tag in (
        "City", "RegionCode", "RegionName", "CountryCode", "CountryName",
        "Latitude", "Longitude", "TimeZone")))


def ip_api(lang, timeout):
    # the free tier has no TLS
    data = json.loads(_fetch("http://ip-api.com/json/", timeout, {
        "fields": "status,message,country,countryCode,region,regionName,city,lat,lon,timezone",
        "lang": _lang(lang)}))
    if data.get("status") != "success":
        raise ValueError(data.get("message", "lookup failed"))
    return _location(data.get("city"), data.get("region"), data.get("regionName"),
                     data.get("countryCode"), data.get("country"),
                     data.get("lat"), data.get("lon"), data.get("timezone"))


PROVIDERS = {
    "ipwho.is": ipwhois,
    "fedora": fedora,
    "ubuntu": partial(_geoip_xml, "https://geoip.ubuntu.com/lookup"),
    "kde": partial(_geoip_xml, "https://geoip.kde.org/v1/ubiquity"),
    "ip-api": ip_api
}
DEFAULT_PROVIDERS = ["ipwho.is", "fedora", "ubuntu", "kde"]
