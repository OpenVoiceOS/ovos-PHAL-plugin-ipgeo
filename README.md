# IPGeo PHAL plugin
<!-- agent-hint
covers: what the plugin does, install, configuration, one bus example
source: ovos_phal_plugin_ipgeo/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) PHAL plugin sets the device location from the public IP address. Each `location` field in your user configuration file has priority over the detected value.

The plugin needs an internet connection. It gets the public IP address from [api.ipify.org](https://api.ipify.org) by default. It then sends that address to [ip-api.com](https://ip-api.com) over plain HTTP.

## Install

```bash
uv pip install --prerelease=allow ovos-phal-plugin-ipgeo
```

The option `--prerelease=allow` is necessary. Stable releases up to 0.1.7 write the location to the web cache file, not to the assistant configuration layer that these pages describe.

Run the command in the environment that runs `ovos_PHAL`. Then restart `ovos_PHAL`.

## Configuration

The plugin needs no configuration. PHAL loads it when the package is installed.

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
| `network_tests.ip_url` | `https://api.ipify.org` | The service that returns the public IP address |
| `lang` | `en-US` | The language of the place names, when a bus message gives none |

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
