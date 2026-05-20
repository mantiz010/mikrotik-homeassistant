# MikroTik Device Discovery - 2026-05-20

LAN scanned: `172.168.1.0/24`

## Confirmed MikroTik / RouterOS

| IP | Name / Type | Evidence | MikroTik Plus status |
| --- | --- | --- | --- |
| `172.168.1.1` | `router.lan`, RB5009UG+S+, RouterOS 7.21.1 | REST `/rest/system/resource` works with `homeassistant` user; ports `22`, `23`, `80`, `8291`, `8728`, `8729` open | Ready |
| `172.168.1.2` | RouterOS device, likely MikroTik switch/router | MAC prefix `04:f4:1c`; RouterOS web page; ports `22`, `23`, `80`, `8291`, `8728`, `8729` open | Needs `homeassistant` user/password fixed on this device |

## MikroTik SwitchOS / RouterBoard

| IP | Name / Type | Evidence | MikroTik Plus status |
| --- | --- | --- | --- |
| `172.168.1.21` | MikroTik RouterBoard 250GS / SwitchOS-style switch | Nmap: `MikroTik RouterBoard 250GS httpd`; only web UI found, no RouterOS API/REST | Needs SwitchOS support added later |

## Not MikroTik

| IP | Evidence |
| --- | --- |
| `172.168.1.4` | Web login from another device family, RouterOS ports filtered |
| `172.168.1.20` | Apache/SSH host |
| `172.168.1.44` | Raspberry Pi / Raspbian SSH |
| `172.168.1.135` | Raspberry Pi / Raspbian SSH |
| `172.168.1.156` | HAProxy/Linux host |

## Commands To Enable RouterOS Device `172.168.1.2`

Run these on `172.168.1.2` in MikroTik terminal:

```routeros
/ip service enable www
/ip service set www address=172.168.1.0/24
/user group add name=homeassistant policy=read,api,rest-api
/user add name=homeassistant group=homeassistant password=mantiz010
```

If the user or group already exists:

```routeros
/user set homeassistant password=mantiz010 group=homeassistant
/user group set homeassistant policy=read,api,rest-api
```

Then test from OpenClaw:

```bash
curl -u homeassistant:mantiz010 http://172.168.1.2/rest/system/resource
```

