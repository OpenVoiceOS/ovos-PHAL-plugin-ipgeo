"""Parser tests for each location provider, with `requests.get` mocked."""
import json
from io import BytesIO
from unittest.mock import patch

import pytest
import requests

from ovos_phal_plugin_ipgeo.providers import MAX_BYTES, PROVIDERS


def location(city="Exampleville"):
    return {
        "city": {"code": city, "name": city,
                 "state": {"code": "EX", "name": "Example Region",
                           "country": {"code": "XX", "name": "Exampleland"}}},
        "coordinate": {"latitude": 12.5, "longitude": -45.25},
        "timezone": {"code": "Europe/Lisbon", "name": "Europe/Lisbon"},
    }


XML = ('<?xml version="1.0" encoding="UTF-8"?><Response><Ip>203.0.113.7</Ip>'
       "<Status>OK</Status><CountryCode>XX</CountryCode>"
       "<CountryName>Exampleland</CountryName><RegionCode>EX</RegionCode>"
       "<RegionName>Example Region</RegionName><City>Exampleville</City>"
       "<Latitude>12.500000</Latitude><Longitude>-45.250000</Longitude>"
       "<TimeZone>Europe/Lisbon</TimeZone></Response>")

ANSWERS = {
    "ipwho.is": json.dumps({
        "ip": "203.0.113.7", "success": True, "city": "Exampleville",
        "region": "Example Region", "region_code": "EX", "country": "Exampleland",
        "country_code": "XX", "latitude": 12.5, "longitude": -45.25,
        "timezone": {"id": "Europe/Lisbon"}}),
    "fedora": json.dumps({
        "ip": "203.0.113.7", "city": "Exampleville", "region_name": "Example Region",
        "region": "EX", "country_name": "Exampleland", "country_code": "XX",
        "time_zone": "Europe/Lisbon", "latitude": 12.5, "longitude": -45.25}),
    "ubuntu": XML,
    "kde": XML,
    "ip-api": json.dumps({
        "status": "success", "country": "Exampleland", "countryCode": "XX",
        "region": "EX", "regionName": "Example Region", "city": "Exampleville",
        "lat": 12.5, "lon": -45.25, "timezone": "Europe/Lisbon"}),
}

URLS = {
    "ipwho.is": "https://ipwho.is/",
    "fedora": "https://geoip.fedoraproject.org/city",
    "ubuntu": "https://geoip.ubuntu.com/lookup",
    "kde": "https://geoip.kde.org/v1/ubiquity",
    "ip-api": "http://ip-api.com/json/",
}


def lookup(name, body, status=200, lang="en-US"):
    response = requests.Response()
    response.status_code = status
    response.raw = BytesIO(body.encode())
    with patch("requests.get", return_value=response) as get:
        result = PROVIDERS[name](lang, 3)
    assert get.call_args.args == (URLS[name],)
    assert get.call_args.kwargs["timeout"] == 3
    return result, get.call_args.kwargs["params"]


@pytest.mark.parametrize("name", list(URLS))
def test_parser(name):
    assert lookup(name, ANSWERS[name])[0] == location()


@pytest.mark.parametrize("name", ["ipwho.is", "ip-api"])
@pytest.mark.parametrize("lang,expected", [("pt-PT", "pt-BR"), ("zh", "zh-CN"),
                                           ("de-DE", "de"), ("it-IT", "en")])
def test_place_name_language(name, lang, expected):
    assert lookup(name, ANSWERS[name], lang=lang)[1]["lang"] == expected


@pytest.mark.parametrize("name,body", [
    ("ipwho.is", '{"success": false, "message": "Reserved range"}'),
    ("ip-api", '{"status": "fail", "message": "reserved range"}'),
    ("ubuntu", XML.replace("<TimeZone>Europe/Lisbon</TimeZone>", "")),
])
def test_unusable_answer(name, body):
    with pytest.raises(ValueError):
        lookup(name, body)


def test_answer_without_city():
    result = lookup("ubuntu", XML.replace("<City>Exampleville</City>", "<City/>"))[0]
    assert result == location(city="")


def test_missing_coordinates():
    with pytest.raises(TypeError):
        lookup("kde", XML.replace("<Latitude>12.500000</Latitude>", ""))


def test_http_error_status():
    with pytest.raises(requests.HTTPError):
        lookup("fedora", ANSWERS["fedora"], status=429)


@pytest.mark.parametrize("declaration", [
    '<!DOCTYPE Response>',
    '<!DOCTYPE Response [<!ENTITY a "b">]>',
])
def test_xml_document_type_is_refused(declaration):
    with pytest.raises(ValueError, match="document type"):
        lookup("ubuntu", XML.replace("<Response>", declaration + "<Response>"))


def test_utf16_entity_is_refused():
    xml = XML.split("?>", 1)[1].replace(
        "<Response>", '<!DOCTYPE Response [<!ENTITY a "b">]><Response>'
    ).replace("Exampleville", "&a;")
    with pytest.raises(ValueError, match="NUL"):
        lookup("ubuntu", xml.encode("utf-16-le").decode("utf-8"))


def test_large_answer_is_refused():
    with pytest.raises(ValueError, match="larger than"):
        lookup("ubuntu", XML + " " * MAX_BYTES)
