"""Only trusted factories shipped with the application can be configured."""

from .configurable import load_profiles
from .polygun import Provider
from .registry import Registry

FACTORIES = {"polygun": Provider}


def configured(client, service, env):
    registry = Registry(service)
    registry.client = client
    names = env.get("BRIDGE_PROVIDERS", "").strip() or "polygun"
    for name in dict.fromkeys(item.strip() for item in names.split(",")):
        try:
            factory = FACTORIES[name]
            local = {k: env[k] for k in factory.config_keys if k in env}
            adapter = factory(client, service, local)
            if adapter.manifest.id != name:
                raise ValueError("factory identity mismatch")
            registry.register(
                adapter,
                timeout=float(env.get(f"BRIDGE_TIMEOUT_{name.upper()}", 30)),
            )
        except Exception:  # noqa: BLE001 - isolate configuration errors without exposing secrets
            registry.unavailable.add(name)
    load_profiles(registry)
    return registry
