#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Romain Tiennot
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: pfsense_frr_bgp
short_description: Manage pfSense FRR BGP settings
version_added: 0.2.0
description:
  - Manage the pfSense FRR BGP router settings and the networks it announces.
  - Omitted configuration options preserve their saved values.
  - Disabled checkboxes are saved as empty values, as the package page does.
requirements:
  - pfSense with the pfSense-pkg-frr package installed
attributes:
  check_mode:
    description: Predict configuration changes without saving or applying them.
    support: full
  diff_mode:
    description: Return the configuration before and after the requested change.
    support: full
options:
  enable:
    description:
      - Enable the BGP daemon. Requires O(asnum).
    type: bool
  adjacencylog:
    description:
      - Log neighbor changes when FRR logging is enabled.
    type: bool
  asnum:
    description:
      - Local AS number, from 1 to 4294967295. Leading zeros are removed, because FRR refuses them.
      - Use an empty string to clear it while BGP is disabled.
    type: str
  routerid:
    description:
      - IPv4 BGP router ID. Use an empty string to inherit the global router ID.
    type: str
  timers_keepalive:
    description:
      - Keepalive interval in seconds, from 1 to 65535. Use an empty string for the FRR default.
      - Must be set or cleared together with O(timers_holdtime), because the package only writes the pair.
    type: str
  timers_holdtime:
    description:
      - Hold time in seconds, from 3 to 65535. Use an empty string for the FRR default.
      - Must be set or cleared together with O(timers_keepalive), because the package only writes the pair.
    type: str
  timers_updatedelay:
    description:
      - Update delay in seconds, from 1 to 3600. Use an empty string to clear it.
    type: str
  timers_peerwait:
    description:
      - Peer wait time in seconds, from 1 to 3600. Use an empty string to clear it.
      - Requires O(timers_updatedelay) and cannot be greater than it.
    type: str
  nodefipv4unicast:
    description:
      - Do not activate the IPv4 unicast address family for neighbors by default.
    type: bool
  enablesnmpagentx:
    description:
      - Enable BGP SNMP AgentX support.
    type: bool
  enablerpki:
    description:
      - Enable BGP RPKI.
    type: bool
  shutdown:
    description:
      - Administratively shut down all BGP neighbors.
    type: bool
  shutdownmessage:
    description:
      - Message sent to the neighbors with O(shutdown). Use an empty string for no message.
    type: str
  grglobaldisable:
    description:
      - Disable graceful restart, in both restart and helper modes.
    type: bool
  disablepreservefwstate:
    description:
      - Despite its name, tell peers that the forwarding state is preserved during a graceful restart.
    type: bool
  grstalepathtime:
    description:
      - Graceful restart stale path time in seconds, from 1 to 4095. Use an empty string for the FRR default.
    type: str
  grrestarttimetime:
    description:
      - Graceful restart time in seconds, from 1 to 4095. Use an empty string for the FRR default.
    type: str
  grselectdefertime:
    description:
      - Graceful restart select defer time in seconds, from 1 to 3600. Use an empty string for the FRR default.
    type: str
  grribstaletime:
    description:
      - Graceful restart RIB stale time in seconds, from 1 to 3600. Use an empty string for the FRR default.
    type: str
  gsenable:
    description:
      - Enable BGP graceful shutdown.
    type: bool
  rpkipollingperiod:
    description:
      - RPKI polling period in seconds, from 1 to 86400. Use an empty string for the FRR default.
    type: str
  rpkiexpireinterval:
    description:
      - RPKI expire interval in seconds, from 600 to 172800. Use an empty string for the FRR default.
    type: str
  rpkiretryinterval:
    description:
      - RPKI retry interval in seconds, from 1 to 7200. Use an empty string for the FRR default.
    type: str
  redistributeconnected:
    description:
      - Redistribute connected networks. Use C(no), C(ipv4), C(ipv6), C(yes) for both families, or the name of an
        existing FRR route map. New configurations use C(no).
    type: str
  redistributestatic:
    description:
      - Redistribute FRR static routes. Takes the same values as O(redistributeconnected). New configurations use C(no).
    type: str
  redistributekernel:
    description:
      - Redistribute kernel routes. Takes the same values as O(redistributeconnected). New configurations use C(no).
    type: str
  redistributeospf:
    description:
      - Redistribute OSPF routes, IPv4 only. Takes the same values as O(redistributeconnected). New configurations use C(no).
    type: str
  redistributeospf6:
    description:
      - Redistribute OSPFv3 routes, IPv6 only. Takes the same values as O(redistributeconnected). New configurations use C(no).
    type: str
  redistributerip:
    description:
      - Redistribute RIP routes, IPv4 only. Takes the same values as O(redistributeconnected). New configurations use C(no).
    type: str
  networks:
    description:
      - Replace the list of networks to announce. Use an empty list to clear it.
    type: list
    elements: dict
    suboptions:
      distributeroutevalue:
        description:
          - IPv4 or IPv6 CIDR subnet. Each subnet can be listed once.
        type: str
        required: true
      distributeroutemap:
        description:
          - Existing FRR route map for this network, or C(none).
        type: str
        default: none
author:
  - Romain Tiennot (@RomainTie)
"""

EXAMPLES = r"""
- name: Enable BGP and announce the site network
  pfsensible.frr.pfsense_frr_bgp:
    enable: true
    asnum: "64512"
    adjacencylog: true
    timers_keepalive: "10"
    timers_holdtime: "30"
    networks:
      - distributeroutevalue: 192.0.2.0/24

- name: Clear the timers
  pfsensible.frr.pfsense_frr_bgp:
    timers_keepalive: ""
    timers_holdtime: ""
"""

RETURN = r"""
commands:
  description: Pseudo-CLI commands describing changes.
  returned: always
  type: list
  elements: str
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.pfsensible.frr.plugins.module_utils.frr import (
    FrrConfigModule,
    check_fields,
    configured_name,
    ipv4,
    one_line,
    subnet,
)

REDISTRIBUTION = (
    "redistributeconnected",
    "redistributestatic",
    "redistributekernel",
    "redistributeospf",
    "redistributeospf6",
    "redistributerip",
)
REDISTRIBUTION_CHOICES = ("no", "ipv4", "ipv6", "yes")

FRR_BGP_ARGUMENT_SPEC = dict(
    enable=dict(type="bool"),
    adjacencylog=dict(type="bool"),
    asnum=dict(type="str"),
    routerid=dict(type="str"),
    timers_keepalive=dict(type="str"),
    timers_holdtime=dict(type="str"),
    timers_updatedelay=dict(type="str"),
    timers_peerwait=dict(type="str"),
    nodefipv4unicast=dict(type="bool"),
    enablesnmpagentx=dict(type="bool"),
    enablerpki=dict(type="bool"),
    shutdown=dict(type="bool"),
    shutdownmessage=dict(type="str"),
    grglobaldisable=dict(type="bool"),
    disablepreservefwstate=dict(type="bool"),
    grstalepathtime=dict(type="str"),
    grrestarttimetime=dict(type="str"),
    grselectdefertime=dict(type="str"),
    grribstaletime=dict(type="str"),
    gsenable=dict(type="bool"),
    rpkipollingperiod=dict(type="str"),
    rpkiexpireinterval=dict(type="str"),
    rpkiretryinterval=dict(type="str"),
    **{field: dict(type="str") for field in REDISTRIBUTION},
    networks=dict(
        type="list",
        elements="dict",
        options=dict(
            distributeroutevalue=dict(type="str", required=True),
            distributeroutemap=dict(type="str", default="none"),
        ),
    ),
)

# The package does not write a timer set to 0, so the ranges start at 1. FRR refuses a hold time of 1 or 2.
BGP_RANGES = dict(
    asnum=(1, 4294967295),
    timers_keepalive=(1, 65535),
    timers_holdtime=(3, 65535),
    timers_updatedelay=(1, 3600),
    timers_peerwait=(1, 3600),
    grstalepathtime=(1, 4095),
    grrestarttimetime=(1, 4095),
    grselectdefertime=(1, 3600),
    grribstaletime=(1, 3600),
    rpkipollingperiod=(1, 86400),
    rpkiexpireinterval=(600, 172800),
    rpkiretryinterval=(1, 7200),
)


class PFSenseFRRBgpModule(FrrConfigModule):
    module_controls = ("networks",)

    @staticmethod
    def get_argument_spec():
        return FRR_BGP_ARGUMENT_SPEC

    def __init__(self, module, pfsense=None):
        super().__init__(
            module,
            pfsense,
            package="FRR",
            name="pfsense_frr_bgp",
            root="frrbgp",
            node="config",
            create_root=True,
            create_default={field: "no" for field in REDISTRIBUTION},
            bool_style="on",
            bool_values={name: ("", "on") for name, spec in FRR_BGP_ARGUMENT_SPEC.items() if spec["type"] == "bool"},
        )

    def _params_to_obj(self):
        params = self.params
        obj = super()._params_to_obj()
        try:
            check_fields(params, BGP_RANGES)
            if params.get("asnum"):
                # FRR refuses an AS number with leading zeros.
                obj["asnum"] = str(int(params["asnum"]))
            if params.get("routerid") is not None:
                ipv4(params["routerid"], "routerid")
            if params.get("shutdownmessage") is not None:
                one_line(params["shutdownmessage"], "shutdownmessage")
            route_maps = [entry.findtext("name") for entry in self.pfsense.root.findall("installedpackages/frrglobalroutemaps/config")]
            for field in REDISTRIBUTION:
                value = params.get(field)
                if value is not None and value not in REDISTRIBUTION_CHOICES and value not in route_maps:
                    raise ValueError(f"{field} must be no, ipv4, ipv6, yes, or an existing FRR route map")
            if params.get("networks") is not None:
                obj["row"] = [self._network(row) for row in params["networks"]]
                networks = [row["distributeroutevalue"] for row in obj["row"]]
                if len(set(networks)) != len(networks):
                    raise ValueError("Each network can be listed only once")
            self._check_pairs(params, obj)
        except ValueError as error:
            self.module.fail_json(msg=str(error))
        return obj

    @staticmethod
    def _check_pairs(params, obj):
        """Check settings that depend on each other when one of them is given."""
        if (params.get("enable") or params.get("asnum") is not None) and obj.get("enable") and not obj.get("asnum"):
            raise ValueError("asnum is required when BGP is enabled")
        if params.get("timers_keepalive") is not None or params.get("timers_holdtime") is not None:
            if bool(obj.get("timers_keepalive")) != bool(obj.get("timers_holdtime")):
                raise ValueError("timers_keepalive and timers_holdtime must be set together")
        if params.get("timers_updatedelay") is not None or params.get("timers_peerwait") is not None:
            if obj.get("timers_peerwait"):
                if not obj.get("timers_updatedelay"):
                    raise ValueError("timers_peerwait requires timers_updatedelay")
                # The page does not check these fields, so a saved value may not be a number.
                check_fields(obj, {field: BGP_RANGES[field] for field in ("timers_updatedelay", "timers_peerwait")})
                if int(obj["timers_peerwait"]) > int(obj["timers_updatedelay"]):
                    raise ValueError("timers_peerwait cannot be greater than timers_updatedelay")

    @staticmethod
    def fvalue_bool(value):
        """Format a checkbox for the commands, where the package saves a disabled checkbox as an empty value."""
        return FrrConfigModule.fvalue_bool(value or None)

    def _network(self, row):
        network = subnet(row["distributeroutevalue"], "distributeroutevalue")
        configured_name(self.pfsense, row["distributeroutemap"], "frrglobalroutemaps", "distributeroutemap")
        return dict(distributeroutevalue=str(network), distributeroutemap=row["distributeroutemap"])


def main():
    module = AnsibleModule(
        argument_spec=FRR_BGP_ARGUMENT_SPEC,
        supports_check_mode=True,
    )
    pfmodule = PFSenseFRRBgpModule(module)
    pfmodule.run(module.params)
    pfmodule.commit_changes()


if __name__ == "__main__":
    main()
