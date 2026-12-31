# Copyright 2024, OpenVoiceOS
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""End-to-end tests for ovos-PHAL-plugin-ipgeo.

Tests that the plugin emits ``configuration.updated`` after a successful
geolocation lookup, using a mocked ``IPGeoPlugin.get_location`` to avoid real
network calls. The fallback tests mock ``requests.get`` instead.

Note on skip logic in ``on_reset``:
  ``on_reset`` returns early when ``self.assistant_config.get("location")`` is
  truthy AND the trigger message does NOT have ``data['overwrite'] == True``.
  Tests reset ``plugin.assistant_config`` after init so subsequent calls always run.
"""
from __future__ import annotations

import time
from io import BytesIO
from unittest import TestCase
from unittest.mock import MagicMock, patch

import requests
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus
from ovos_utils.log import LOG

from ovos_phal_plugin_ipgeo import IPGeoPlugin

_MOCK_LOCATION = {
    "city": {
        "code": "EN",
        "name": "Test City",
        "state": {
            "code": "TS",
            "name": "Test State",
            "country": {"code": "US", "name": "United States"},
        },
    },
    "coordinate": {"latitude": 37.7749, "longitude": -122.4194},
    "timezone": {"code": "America/Los_Angeles", "name": "Pacific Standard Time"},
}


class TestIPGeoPlugin(TestCase):
    """Tests for IPGeoPlugin geolocation update messages."""

    def setUp(self) -> None:
        LOG.set_level("WARNING")
        self.bus = FakeBus()

    def _make_plugin(self) -> object:
        """Create an IPGeoPlugin with mocked config and geolocation."""
        mock_assistant_config = MagicMock()
        mock_assistant_config.get.return_value = None  # no location cached

        with patch("ovos_phal_plugin_ipgeo.AssistantConfig", return_value=mock_assistant_config), \
             patch.object(IPGeoPlugin, "get_location", return_value=_MOCK_LOCATION):
            plugin = IPGeoPlugin(bus=self.bus)

        # Reset assistant_config after init so on_reset() always tries to geolocate
        plugin.assistant_config = MagicMock()
        plugin.assistant_config.get.return_value = None
        return plugin

    def test_on_reset_emits_configuration_updated(self) -> None:
        """on_reset with valid geolocation emits configuration.updated."""
        plugin = self._make_plugin()
        captured: list = []
        self.bus.on("message", lambda m: captured.append(
            Message.deserialize(m) if isinstance(m, str) else m
        ))

        with patch.object(IPGeoPlugin, "get_location", return_value=_MOCK_LOCATION):
            plugin.on_reset(Message("mycroft.internet.connected"))
        time.sleep(0.1)

        types = [m.msg_type for m in captured]
        assert "configuration.updated" in types, f"Expected configuration.updated, got: {types}"

    def test_on_reset_via_update_request(self) -> None:
        """ovos.ipgeo.update trigger also emits configuration.updated."""
        plugin = self._make_plugin()
        captured: list = []
        self.bus.on("message", lambda m: captured.append(
            Message.deserialize(m) if isinstance(m, str) else m
        ))

        with patch.object(IPGeoPlugin, "get_location", return_value=_MOCK_LOCATION):
            plugin.on_reset(Message("ovos.ipgeo.update"))
        time.sleep(0.1)

        types = [m.msg_type for m in captured]
        assert "configuration.updated" in types, f"Expected configuration.updated, got: {types}"

    def test_on_reset_network_error_no_crash(self) -> None:
        """ConnectionError in geolocation lookup → no crash, no configuration.updated."""
        plugin = self._make_plugin()
        captured: list = []
        self.bus.on("message", lambda m: captured.append(
            Message.deserialize(m) if isinstance(m, str) else m
        ))

        with patch.object(IPGeoPlugin, "get_location", side_effect=ConnectionError("timeout")):
            plugin.on_reset(Message("mycroft.internet.connected"))
        time.sleep(0.1)

        types = [m.msg_type for m in captured]
        assert "configuration.updated" not in types, (
            f"Should not emit configuration.updated on error, got: {types}"
        )

    def test_on_reset_writes_location_to_assistant_config(self) -> None:
        """A successful geolocation lookup is persisted to the assistant config layer."""
        plugin = self._make_plugin()

        with patch.object(IPGeoPlugin, "get_location", return_value=_MOCK_LOCATION):
            plugin.on_reset(Message("mycroft.internet.connected"))

        assert plugin.assistant_config.__setitem__.call_args == (("location", _MOCK_LOCATION),), (
            "Expected the geolocation result to be written to assistant_config['location']"
        )
        plugin.assistant_config.store.assert_called_once()

    def test_on_reset_does_not_overwrite_existing_location_without_overwrite_flag(self) -> None:
        """An existing location in the assistant config is left untouched unless overwrite=True."""
        plugin = self._make_plugin()
        plugin.assistant_config.get.return_value = {"city": {"name": "Existing City"}}

        with patch.object(IPGeoPlugin, "get_location", return_value=_MOCK_LOCATION):
            plugin.on_reset(Message("mycroft.internet.connected"))

        plugin.assistant_config.__setitem__.assert_not_called()
        plugin.assistant_config.store.assert_not_called()

    def test_on_reset_overwrites_existing_location_with_overwrite_flag(self) -> None:
        """An existing location IS overwritten when the trigger message sets overwrite=True."""
        plugin = self._make_plugin()
        plugin.assistant_config.get.return_value = {"city": {"name": "Existing City"}}

        with patch.object(IPGeoPlugin, "get_location", return_value=_MOCK_LOCATION):
            plugin.on_reset(Message("ovos.ipgeo.update", {"overwrite": True}))

        assert plugin.assistant_config.__setitem__.call_args == (("location", _MOCK_LOCATION),)
        plugin.assistant_config.store.assert_called_once()


def _answer(body: str) -> requests.Response:
    response = requests.Response()
    response.status_code = 200
    response.raw = BytesIO(body.encode())
    return response


_UBUNTU_XML = (
    '<?xml version="1.0" encoding="UTF-8"?><Response><City>Exampleville</City>'
    "<RegionCode>EX</RegionCode><RegionName>Example Region</RegionName>"
    "<CountryCode>XX</CountryCode><CountryName>Exampleland</CountryName>"
    "<Latitude>12.5</Latitude><Longitude>-45.25</Longitude>"
    "<TimeZone>Europe/Lisbon</TimeZone></Response>"
)
_EXAMPLE_LOCATION = {
    "city": {"code": "Exampleville", "name": "Exampleville",
             "state": {"code": "EX", "name": "Example Region",
                       "country": {"code": "XX", "name": "Exampleland"}}},
    "coordinate": {"latitude": 12.5, "longitude": -45.25},
    "timezone": {"code": "Europe/Lisbon", "name": "Europe/Lisbon"},
}


class TestProviderFallback(TestCase):
    """The plugin tries the configured providers in order."""

    def _run(self, config, answers):
        """Load the plugin with `requests.get` answering by URL; None fails."""
        calls = []
        self.timeouts = []

        def get(url, **kwargs):
            calls.append(url)
            self.timeouts.append(kwargs["timeout"])
            body = answers.get(url)
            if body is None:
                raise requests.ConnectionError("unreachable")
            return _answer(body)

        assistant_config = MagicMock()
        assistant_config.get.return_value = None
        with patch("ovos_phal_plugin_ipgeo.AssistantConfig", return_value=assistant_config), \
                patch("requests.get", side_effect=get):
            plugin = IPGeoPlugin(bus=FakeBus(), config=config)
        return plugin, assistant_config, calls

    def test_second_provider_answers_when_the_first_is_down(self) -> None:
        _, assistant_config, calls = self._run(
            {"providers": ["ipwho.is", "ubuntu"]},
            {"https://geoip.ubuntu.com/lookup": _UBUNTU_XML})

        assistant_config.__setitem__.assert_called_once_with("location", _EXAMPLE_LOCATION)
        self.assertEqual(calls, ["https://ipwho.is/", "https://geoip.ubuntu.com/lookup"])

    def test_config_order_and_unknown_name(self) -> None:
        with patch.object(LOG, "warning") as warning:
            _, assistant_config, calls = self._run(
                {"providers": ["nope", "kde", "ubuntu"]},
                {"https://geoip.kde.org/v1/ubiquity": _UBUNTU_XML,
                 "https://geoip.ubuntu.com/lookup": _UBUNTU_XML})

        self.assertEqual(calls, ["https://geoip.kde.org/v1/ubiquity"])
        self.assertEqual(sum("nope" in c.args[0] for c in warning.call_args_list), 1)
        assistant_config.__setitem__.assert_called_once_with("location", _EXAMPLE_LOCATION)

    def test_unknown_name_is_logged_once_at_load(self) -> None:
        with patch.object(LOG, "warning") as warning:
            plugin, _, _ = self._run({"providers": ["nope", "ubuntu"]},
                                     {"https://geoip.ubuntu.com/lookup": _UBUNTU_XML})
            with patch("requests.get", return_value=_answer(_UBUNTU_XML)):
                plugin.on_reset(Message("ovos.ipgeo.update"))

        self.assertEqual([c.args[0] for c in warning.call_args_list if "nope" in c.args[0]],
                         ["Unknown IP geolocation provider: nope"])

    def test_timeout_reaches_every_request(self) -> None:
        self._run({"timeout": 17}, {})

        self.assertEqual(self.timeouts, [17, 17, 17, 17])

    def test_providers_as_one_name(self) -> None:
        _, _, calls = self._run({"providers": "fedora"}, {})

        self.assertEqual(calls, ["https://geoip.fedoraproject.org/city"])

    def test_providers_null_is_the_default_list(self) -> None:
        _, _, calls = self._run({"providers": None}, {})

        self.assertEqual(len(calls), 4)
        self.assertEqual(calls[0], "https://ipwho.is/")

    def test_default_order(self) -> None:
        _, _, calls = self._run({"timeout": 1}, {})

        self.assertEqual(calls, ["https://ipwho.is/",
                                 "https://geoip.fedoraproject.org/city",
                                 "https://geoip.ubuntu.com/lookup",
                                 "https://geoip.kde.org/v1/ubiquity"])

    def test_answer_with_empty_city_falls_through(self) -> None:
        _, assistant_config, calls = self._run(
            {"providers": ["kde", "ubuntu"]},
            {"https://geoip.kde.org/v1/ubiquity":
                 _UBUNTU_XML.replace("<City>Exampleville</City>", "<City/>"),
             "https://geoip.ubuntu.com/lookup": _UBUNTU_XML})

        self.assertEqual(len(calls), 2)
        assistant_config.__setitem__.assert_called_once_with("location", _EXAMPLE_LOCATION)

    def test_first_city_less_answer_is_stored_when_none_has_a_city(self) -> None:
        first = _UBUNTU_XML.replace("<City>Exampleville</City>", "<City/>")
        _, assistant_config, calls = self._run(
            {"providers": ["kde", "ubuntu", "fedora"]},
            {"https://geoip.kde.org/v1/ubiquity": first,
             "https://geoip.ubuntu.com/lookup": first.replace("12.5", "1.5")})

        self.assertEqual(len(calls), 3)
        assistant_config.__setitem__.assert_called_once()
        stored = assistant_config.__setitem__.call_args.args[1]
        self.assertEqual(stored["city"]["name"], "")
        self.assertEqual(stored["city"]["code"], "")
        self.assertEqual(stored["timezone"], {"code": "Europe/Lisbon", "name": "Europe/Lisbon"})
        self.assertEqual(stored["coordinate"], {"latitude": 12.5, "longitude": -45.25})
        assistant_config.store.assert_called_once()

    def test_answer_without_city_falls_through(self) -> None:
        _, assistant_config, calls = self._run(
            {"providers": ["fedora", "ubuntu"]},
            {"https://geoip.fedoraproject.org/city":
                 '{"city": null, "time_zone": "Europe/Lisbon", "latitude": 1, "longitude": 2}',
             "https://geoip.ubuntu.com/lookup": _UBUNTU_XML})

        self.assertEqual(len(calls), 2)
        assistant_config.__setitem__.assert_called_once_with("location", _EXAMPLE_LOCATION)

    def test_all_providers_fail(self) -> None:
        plugin, assistant_config, _ = self._run({"providers": ["ubuntu", "kde"]}, {})
        responses = []
        plugin.bus.on("ovos.ipgeo.update.response", responses.append)

        with patch("requests.get", side_effect=requests.ConnectionError("unreachable")):
            plugin.on_reset(Message("ovos.ipgeo.update"))

        self.assertEqual([m.data for m in responses], [{"error": True}])
        assistant_config.__setitem__.assert_not_called()
        assistant_config.store.assert_not_called()
