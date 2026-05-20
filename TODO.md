# MikroTik Plus TODO

## v0.2

- Add classic RouterOS API support for routers without REST enabled.
- Add WAN/public IP sensor.
- Add DNS health sensor.
- Add gateway latency sensor.
- Add DHCP lease entities with hostname/IP/MAC attributes.
- Add WiFi registration table entities when wireless package is present.

## v0.3

- Add safe services:
  - renew DHCP client
  - reboot router with confirmation
  - enable/disable interface with confirmation
  - run backup/export and download result

## v0.4

- Add Home Assistant panel:
  - interface table
  - DHCP client table
  - route status
  - firewall hit counters
  - traffic chart

## v1.0

- HACS-ready repo metadata.
- Diagnostics export.
- Config entry options flow.
- Unit tests using Home Assistant fixtures.
- Entity migration compatibility.
