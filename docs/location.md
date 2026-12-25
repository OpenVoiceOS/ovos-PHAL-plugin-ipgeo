# Location lookup
<!-- agent-hint
covers: the skip rule, the two web services, the stored fields, priority between configuration files, place name languages
source: ovos_phal_plugin_ipgeo/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/bus-messages.md
-->

This page tells you when the plugin looks up the location, what it stores and which location the device uses.

```mermaid
flowchart TD
    A[Plugin load or trigger message] --> B{Assistant config has a location?}
    B -- yes, without overwrite --> C[Stop]
    B -- no, or overwrite --> D[Get the public IP address]
    D --> E[Ask ip-api.com for the location]
    E -- success --> F[Store location in runtime.conf]
    E -- failure --> G[Log the error]
```

## When a lookup runs

The plugin starts a lookup when PHAL loads it. It also starts one on each of the [trigger messages](bus-messages.md).

The plugin skips the lookup when the assistant configuration layer has a `location`. A trigger message with `overwrite` set to `true` in its data removes this check. Without it, a device that moves keeps the stored location.

The check reads only the assistant configuration layer. A `location` in your user file does not stop the lookup, and the device still sends its IP address. To stop the lookup, [turn the plugin off](../README.md#configuration).

## How the lookup works

The plugin calls `get_ip_geolocation` from [ovos-utils](https://github.com/OpenVoiceOS/ovos-utils/blob/dev/ovos_utils/geolocation.py). That function does these steps:

1. It gets the public IP address from the URL in `network_tests.ip_url`.
2. It asks `http://ip-api.com/json/<ip>` for the location of that address.

ovos-utils keeps a successful result for up to 10 minutes for each language. An update in that time can return the same result without a request to the services.

When the lookup fails, the plugin logs the error and keeps the stored configuration. A later trigger message can start a lookup again.

## Where the location goes

The plugin writes the `location` key to the assistant configuration layer of ovos-config. This is the file `runtime.conf`, by default `~/.config/mycroft/runtime.conf`. Then it sends `configuration.updated`, so that other services read the configuration again.

The plugin reads `runtime.conf` when PHAL loads it. It writes that copy back, plus the location. To remove a stored location, delete the `location` key from the file and restart `ovos_PHAL`. The plugin then does a lookup when it loads.

ovos-config moves the content of a `web_cache.json` file into `runtime.conf`. A location from that file counts as a stored location.

## Which location the device uses

ovos-config merges the files in this order. A later line has priority over an earlier line.

1. The default configuration in ovos-config.
2. The distribution file, `/usr/share/mycroft/mycroft.conf`.
3. The system file, `/etc/mycroft/mycroft.conf`.
4. The assistant layer, `runtime.conf`, where this plugin writes.
5. The XDG configuration files. Your file `~/.config/mycroft/mycroft.conf` is the last one.

The paths are the default ones. A system file can limit these layers with `protected_keys` or `disable_user_config`. A runtime patch from another service has priority over all the files.

The merge works key by key. Each field that the plugin stores replaces the same field from the default configuration, the distribution file or the system file. A field that the plugin does not store keeps its value from those layers. For example, the plugin stores no `timezone.offset` and no `timezone.dstOffset`. The default configuration gives both for America/Chicago, so they can disagree with the detected time zone.

To set a fixed location, put a complete `location` in your user file, with each field of the table below. For each of these fields that you do not set, the device uses the detected value.

## Stored fields

| Field in `location` | Value from ip-api.com |
|---|---|
| `city.code`, `city.name` | `city` |
| `city.state.code` | `region` |
| `city.state.name` | `regionName` |
| `city.state.country.code` | `countryCode` |
| `city.state.country.name` | `country` |
| `coordinate.latitude`, `coordinate.longitude` | `lat`, `lon` |
| `timezone.code`, `timezone.name` | `timezone` |

## Language of the place names

A trigger message can name a language in `lang`, in its data or in its context. If it does not, the language of its session applies. A lookup without a message uses `lang` from the configuration.

ip-api.com gives names in `en`, `de`, `es`, `pt` (as `pt-BR`), `fr`, `ja`, `zh` (as `zh-CN`) and `ru`. For each other language, the plugin gets English names.

| Assistant language | Names that you get |
|---|---|
| pt-PT | Brazilian Portuguese |
| pt-BR | Brazilian Portuguese |
| es-CO | Spanish |
| fr-FR | French |
| it-IT | English (Italian is not supported) |
| de-DE | German |
| nl-NL | English (Dutch is not supported) |
| da-DK | English (Danish is not supported) |
| kab | English (Kabyle is not supported) |
| hi-IN | English (Hindi is not supported) |
| bn-IN | English (Bengali is not supported) |
| mwr | English (Marwari is not supported) |

ovos-utils holds the language list. This command prints it from the installed package:

```bash
grep -n -A6 "if lang not in" "$(python -c 'import ovos_utils.geolocation as g; print(g.__file__)')"
```

---
[Home](index.md) · [Next →](bus-messages.md)
