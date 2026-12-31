# Bus messages
<!-- agent-hint
covers: trigger messages, sent messages and their data
source: ovos_phal_plugin_ipgeo/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: docs/location.md
-->

This page lists the messages that start a location lookup and the messages that the plugin sends.

## Trigger messages

| Message | When it arrives |
|---|---|
| `mycroft.internet.connected` | A service reports an internet connection, for example [ovos-PHAL-plugin-connectivity-events](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-connectivity-events) |
| `ovos.ipgeo.update` | A client asks for a location update |
| `enclosure.reset` | An enclosure reset. The `PHALPlugin` base class connects this message to the same handler |

Each trigger message accepts these data keys:

| Key | Effect |
|---|---|
| `overwrite` | With `true`, the plugin does a lookup also when it has a stored location |
| `lang` | The language of the place names |

## Messages that the plugin sends

| Message | Data | When |
|---|---|---|
| `configuration.updated` | none | After the plugin stores a location |
| `<trigger>.response` | `location` | After the plugin stores a location for a trigger message |
| `<trigger>.response` | `error` | After a failed lookup for a trigger message |

`<trigger>` is the type of the message that started the lookup, for example `ovos.ipgeo.update.response`.

The plugin sends no response when it skips a lookup. A client that waits for a response must set `overwrite` to `true`, or accept a timeout. The lookup at load time has no trigger message, so it has no response.

---
[← Prev](location.md) · [Home](index.md)
