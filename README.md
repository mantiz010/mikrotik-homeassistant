# MikroTik Plus for Home Assistant

Custom Home Assistant integration for MikroTik RouterOS focused on a practical homelab view:

- Router online state
- Default route active state
- CPU load
- Free and total memory
- Uptime and RouterOS version
- Active DHCP lease count
- Interface count
- Per-interface running binary sensors
- Per-interface RX/TX byte-rate sensors where RouterOS exposes counters

This first version uses the RouterOS v7 REST API so it does not need an extra Python package. Later versions can add classic RouterOS API support on ports `8728/8729`.

## RouterOS Setup

Create a read-only user for Home Assistant:

```routeros
/user group add name=homeassistant policy=read,api,rest-api
/user add name=homeassistant group=homeassistant password=CHANGE_THIS_PASSWORD
```

Your current router web UI is:

```text
http://172.168.1.1
```

So the first test should use:

- Host: `172.168.1.1`
- Port: `80`
- Use HTTPS: off
- Verify SSL: off

Enable the REST service. For HTTPS:

```routeros
/ip service enable www-ssl
/ip service set www-ssl address=172.168.1.0/24
```

Or for HTTP on a trusted LAN:

```routeros
/ip service enable www
/ip service set www address=172.168.1.0/24
```

Use HTTPS if you can. If the router uses a self-signed certificate, leave `verify_ssl` off in the Home Assistant setup form.

## Install

Copy the integration folder into Home Assistant:

```bash
cp -a custom_components/mikrotik_plus /config/custom_components/
```

Then restart Home Assistant and add it from:

```text
Settings > Devices & services > Add integration > MikroTik Plus
```

## Notes

The built-in Home Assistant MikroTik integration is useful for basic presence/device tracking. This project is intended to become a richer router app for network health, interface visibility, DHCP/client status, diagnostics, and safe admin controls.

## Local Discovery

Current discovered devices are recorded in:

```text
discovery/mikrotik-devices-20260520.md
```

Confirmed:

- `172.168.1.1` - RB5009UG+S+ RouterOS, ready for MikroTik Plus.
- `172.168.1.2` - RouterOS device, likely another MikroTik switch/router, needs the `homeassistant` REST user enabled.
- `172.168.1.21` - MikroTik RouterBoard 250GS / SwitchOS-style device. This needs SwitchOS web/API support added separately because it does not expose RouterOS REST/API ports.
