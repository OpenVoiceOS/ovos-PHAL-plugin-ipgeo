from ovos_bus_client.util import get_message_lang
from ovos_config.models import AssistantConfig
from ovos_config import Configuration
from ovos_plugin_manager.phal import PHALPlugin
from ovos_utils import classproperty
from ovos_utils.log import LOG
from ovos_utils.messagebus import Message
from ovos_utils.process_utils import RuntimeRequirements

from ovos_phal_plugin_ipgeo.providers import DEFAULT_PROVIDERS, PROVIDERS


class IPGeoPlugin(PHALPlugin):
    def __init__(self, bus=None, config=None):
        super().__init__(bus, "ovos-phal-plugin-ipgeo", config)
        self.assistant_config = AssistantConfig()
        self.providers = []
        names = self.config.get("providers")
        if names is None:
            names = DEFAULT_PROVIDERS
        elif isinstance(names, str):
            names = [names]
        for name in names:
            if name in PROVIDERS:
                self.providers.append(name)
            else:
                LOG.warning(f"Unknown IP geolocation provider: {name}")
        self.bus.on("mycroft.internet.connected", self.on_reset)
        self.bus.on("ovos.ipgeo.update", self.on_reset)
        self.on_reset()  # get initial location data

    @classproperty
    def runtime_requirements(self):
        return RuntimeRequirements(internet_before_load=True,
                                   network_before_load=True,
                                   requires_internet=True,
                                   requires_network=True,
                                   no_internet_fallback=False,
                                   no_network_fallback=False)

    def get_location(self, lang):
        """First answer with a city name, else the first answer without one."""
        timeout = self.config.get("timeout", 5)
        without_city = None
        for name in self.providers:
            try:
                location = PROVIDERS[name](lang, timeout)
            except Exception as e:
                LOG.warning(f"IP geolocation with {name} failed: {e}")
                continue
            if location["city"]["name"]:
                return location
            without_city = without_city or location
        if without_city:
            return without_city
        raise ConnectionError("No IP geolocation provider gave a location")

    def on_reset(self, message=None):
        # the detected location is written to the assistant config layer,
        # which is loaded below the user config, so any location the user
        # has set explicitly always takes precedence over ip geolocation
        if self.assistant_config.get("location") and \
                (message is None or not message.data.get('overwrite')):
            LOG.debug("Skipping overwrite of existing location")
            return
        # geolocate from ip address
        try:
            location = self.get_location(get_message_lang(message) or Configuration().get("lang", "en"))
            LOG.info(f"IP geolocation: {location}")
            self.assistant_config["location"] = location
            self.assistant_config.store()
            LOG.debug(f"Updated config: {self.assistant_config.path}")
            self.bus.emit(Message("configuration.updated"))
            if message:
                self.bus.emit(message.response(data={'location': location}))
            return
        except ConnectionError as e:
            LOG.error(e)
        except Exception as e:
            LOG.exception(e)
        if message:
            self.bus.emit(message.response(data={'error': True}))

