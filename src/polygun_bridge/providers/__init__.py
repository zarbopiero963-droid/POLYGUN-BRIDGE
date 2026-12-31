from .polygun import Provider
from .registry import Registry

# Only reviewed, local factories. Configuration never imports arbitrary code.
FACTORIES = {"polygun": Provider}


def configured(client, service, env):
    registry = Registry(service)
    for name in env.get("BRIDGE_PROVIDERS", "polygun").split(","):
        try:
            factory = FACTORIES[name]
            local = {k: env[k] for k in factory.config_keys if k in env}
            registry.register(factory(client, service, local))
        except Exception:
            registry.unavailable.add(name)
            continue
    return registry
