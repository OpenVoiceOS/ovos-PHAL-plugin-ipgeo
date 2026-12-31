# IPGeo PHAL plugin
<!-- agent-hint
covers: what the plugin does, install, configuration, one bus example
source: ovos_phal_plugin_ipgeo/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) PHAL plugin sets the device location from the public IP address. Each `location` field in your user configuration file has priority over the detected value.

The plugin needs an internet connection. It asks a lookup service for the location of your public IP address. It tries a list of [providers](#providers) in order and takes the first answer that names a city. If no answer names a city, it takes the first answer that has a time zone and coordinates.

## Install

```bash
uv pip install --prerelease=allow ovos-phal-plugin-ipgeo
```

The option `--prerelease=allow` is necessary. Stable releases up to 0.1.7 write the location to the web cache file, not to the assistant configuration layer that these pages describe.

Run the command in the environment that runs `ovos_PHAL`. Then restart `ovos_PHAL`.

## Configuration

The plugin needs no configuration. PHAL loads it when the package is installed.

To select the providers and the timeout, add this to `~/.config/mycroft/mycroft.conf`:

```json
{
  "PHAL": {
    "ovos-phal-plugin-ipgeo": {
      "providers": ["ipwho.is", "fedora", "ubuntu", "kde"],
      "timeout": 5
    }
  }
}
```

To turn the plugin off, add this to `~/.config/mycroft/mycroft.conf`:

```json
{
  "PHAL": {
    "ovos-phal-plugin-ipgeo": {
      "enabled": false
    }
  }
}
```

| Key | Default | Effect |
|---|---|---|
| `PHAL.ovos-phal-plugin-ipgeo.enabled` | `true` | With `false`, PHAL does not load the plugin |
| `PHAL.ovos-phal-plugin-ipgeo.providers` | `["ipwho.is", "fedora", "ubuntu", "kde"]` | The providers, in the order that the plugin tries them. One name as a string is a list of one. `null` gives the default list |
| `PHAL.ovos-phal-plugin-ipgeo.timeout` | `5` | The seconds that the plugin waits for each provider to connect or to send data |
| `lang` | `en-US` | The language of the place names, when a bus message gives none |

## Providers

| Name | Operator | Transport | What it returns |
|---|---|---|---|
| `ipwho.is` | [ipwhois.io](https://ipwhois.io) | HTTPS | JSON with city, region, country, coordinates and time zone. Translated place names |
| `fedora` | [Fedora Project](https://fedoraproject.org) | HTTPS | JSON with the same data. English place names |
| `ubuntu` | [Canonical](https://ubuntu.com) | HTTPS | XML with the same data. English place names |
| `kde` | [KDE](https://kde.org) | HTTPS | XML with the same data. English place names |
| `ip-api` | [ip-api.com](https://ip-api.com) | HTTP, no TLS | JSON with the same data. Translated place names |

Each provider sees your public IP address. Each service has its own terms of use.

The default list does not contain `ip-api`, because its free service has no TLS. To use it, add the name to `providers`.

## Example

This script asks for a new lookup. It needs a running message bus and a running `ovos_PHAL`.

```python
from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

bus = MessageBusClient()
bus.run_in_thread()
response = bus.wait_for_response(
    Message("ovos.ipgeo.update", {"overwrite": True}), timeout=30)
if response:
    print(response.data)
bus.close()
```

The response data holds `location` on success, and `error` on failure.

## Documentation

| Page | What you get there |
|---|---|
| [Location lookup](docs/location.md) | When the lookup runs, what the plugin stores, which location has priority |
| [Bus messages](docs/bus-messages.md) | The messages that start a lookup and the messages that the plugin sends |
| [PHAL in the OVOS technical manual](https://openvoiceos.github.io/beta-technical-manual/phal/) | How PHAL loads and configures plugins |

## Related projects

- [ovos-PHAL](https://github.com/OpenVoiceOS/ovos-PHAL): the service that loads this plugin.
- [ovos-PHAL-plugin-gpsd](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-gpsd): the PHAL plugin for a GPS receiver.
- [ovos-PHAL-plugin-connectivity-events](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-connectivity-events): reports network connectivity changes on the bus.

## License

[Apache-2.0](LICENSE)
