#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Romain Tiennot
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: pfsense_frr_bgp_advanced
short_description: Manage pfSense FRR BGP advanced settings
version_added: 0.2.0
description:
  - Manage the settings of the pfSense FRR BGP Advanced page.
  - Omitted configuration options preserve their saved values.
  - Options set to false are saved as empty values, as the page saves unchecked boxes. The package reads a missing
    O(enforcefirstas) as enabled, so this keeps the saved settings and the generated configuration in line.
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
  default_localpref:
    description:
      - Default local preference, from 1 to 4294967295. Use an empty string to clear it. The package does not write C(0).
    type: str
  tablemap:
    description:
      - Existing FRR route map used as the BGP table map, or C(none).
    type: str
  timers_coalesce:
    description:
      - Subgroup coalesce timer in milliseconds, from 1 to 4294967295. Use an empty string for the FRR default.
    type: str
  timers_routemapdelay:
    description:
      - Delay in seconds before route map changes are processed, from 1 to 600. Use an empty string for the FRR default.
      - The page offers C(0) to stop route updates when route maps change, but the package does not write C(0), so it is
        refused.
    type: str
  dampening_halflife:
    description:
      - Route flap dampening half-life in minutes, from 1 to 45. Use an empty string to disable dampening.
    type: str
  dampening_reuse:
    description:
      - Dampening reuse threshold, from 1 to 20000. Set it with O(dampening_suppress), O(dampening_suppressduration)
        and O(dampening_halflife).
    type: str
  dampening_suppress:
    description:
      - Dampening suppress threshold, from 1 to 20000. It cannot be less than O(dampening_reuse).
    type: str
  dampening_suppressduration:
    description:
      - Maximum dampening suppress time in minutes, from 1 to 255.
    type: str
  fastexternalfailover:
    description:
      - Disable fast external failover, so a session is not reset at once when the link to a directly connected
        external peer goes down.
    type: bool
  networkimportcheck:
    description:
      - Announce a BGP network only when its route exists in the routing table.
    type: bool
  rejcectassetasconfedset:
    description:
      - Reject incoming and outgoing routes with an AS_SET or AS_CONFED_SET segment. The option keeps the spelling of
        the package field.
    type: bool
  routereflectorallowoutboundpolicy:
    description:
      - Allow outbound route map changes on iBGP route reflector clients.
    type: bool
  routereflectorclusterid:
    description:
      - Route reflector cluster ID, an integer from 1 to 4294967295 or an IPv4 address. Use an empty string to clear it.
    type: str
  routereflectorclienttoclient:
    description:
      - Disable client-to-client route reflection.
    type: bool
  aggregates:
    description:
      - Replace the list of aggregate addresses. Use an empty list to clear it.
    type: list
    elements: dict
    suboptions:
      aggregateaddr:
        description:
          - IPv4 or IPv6 CIDR prefix.
        type: str
        required: true
      aggregateasset:
        description:
          - Generate an AS set path for the aggregate.
        type: bool
        default: false
      aggregatesummaryonly:
        description:
          - Announce only the aggregate.
        type: bool
        default: false
  meddeterministic:
    description:
      - Pick the best MED path among the paths from the same neighboring AS.
    type: bool
  medalwayscompare:
    description:
      - Compare the MED of paths from different neighboring AS.
    type: bool
  maxmedadmin:
    description:
      - Advertise the maximum MED administratively. Mutually exclusive with O(maxmedadminvalue).
    type: bool
  maxmedadminvalue:
    description:
      - MED advertised administratively, from 1 to 4294967294. Use an empty string to clear it. The package does not
        write C(0).
    type: str
  maxmedstartup:
    description:
      - Advertise the maximum MED for this many seconds after startup, from 5 to 86400. Use an empty string to clear it.
    type: str
  maxmedstartupvalue:
    description:
      - MED advertised after startup, from 1 to 4294967294. Used only with O(maxmedstartup). The package does not
        write C(0), and FRR then advertises the maximum MED.
    type: str
  confedas:
    description:
      - Confederation identifier, from 1 to 4294967295. Use an empty string to clear it.
    type: str
  confedpeers:
    description:
      - AS numbers of the confederation peers, separated by single spaces. Use an empty string to clear it.
    type: str
  distanceadmin:
    description:
      - Administrative distance, from 1 to 255, for routes from O(distanceadminprefix). Set both or neither.
    type: str
  distanceadminprefix:
    description:
      - IPv4 or IPv6 CIDR source prefix of O(distanceadmin).
    type: str
  distanceadminacl:
    description:
      - Existing FRR access list for O(distanceadmin), or C(none). Used only with O(distanceadmin).
    type: str
  bgpdistanceext:
    description:
      - Distance of external routes, from 1 to 255. Set O(bgpdistanceext), O(bgpdistanceint) and O(bgpdistancelocal)
        together.
    type: str
  bgpdistanceint:
    description:
      - Distance of internal routes, from 1 to 255.
    type: str
  bgpdistancelocal:
    description:
      - Distance of local routes, from 1 to 255.
    type: str
  bgpbestpathasconfed:
    description:
      - Include confederation segments when comparing AS path lengths.
    type: bool
  bgpbestpathasignore:
    description:
      - Ignore the AS path length when selecting a route.
    type: bool
  bgpbestpathasmulti:
    description:
      - Share load across paths of the same length from different AS.
    type: bool
  bgpbestpathasmultigenasset:
    description:
      - Generate an AS set for those paths. Used only with O(bgpbestpathasmulti).
    type: bool
  bgpbestpathcomparerouterid:
    description:
      - Compare router IDs of identical eBGP paths.
    type: bool
  bgpbestpathmedconfed:
    description:
      - Compare the MED of confederation paths.
    type: bool
  bgpbestpathmedmissing:
    description:
      - Treat a missing MED as the least preferred value.
    type: bool
  disableebgpconnectedroutecheck:
    description:
      - Do not check that the next hop of an eBGP peer is connected.
    type: bool
  enforcefirstas:
    description:
      - Require the first AS of eBGP routes to be the AS of the neighbor. New configurations enable it, as the page does.
    type: bool
  disableebgprequirepolicy:
    description:
      - Do not require inbound and outbound filters on eBGP sessions.
    type: bool
  subgrouppktqueuemax:
    description:
      - Subgroup packet queue maximum, from 20 to 100. Use an empty string for the FRR default.
    type: str
  writequanta:
    description:
      - Packets written to a peer socket per run, from 1 to 64. Use an empty string for the FRR default.
      - The page offers up to 10000, but FRR refuses a value above 64.
    type: str
author:
  - Romain Tiennot (@RomainTie)
"""

EXAMPLES = r"""
- name: Announce networks only when their route exists
  pfsensible.frr.pfsense_frr_bgp_advanced:
    networkimportcheck: true
    aggregates: []

- name: Summarize branch prefixes and enable dampening
  pfsensible.frr.pfsense_frr_bgp_advanced:
    aggregates:
      - aggregateaddr: 10.0.0.0/8
        aggregatesummaryonly: true
    dampening_halflife: "15"
    dampening_reuse: "750"
    dampening_suppress: "2000"
    dampening_suppressduration: "60"
"""

RETURN = r"""
commands:
  description: Pseudo-CLI commands describing changes.
  returned: always
  type: list
  elements: str
"""

import re

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.pfsensible.frr.plugins.module_utils.frr import (
    FrrConfigModule,
    check_fields,
    configured_name,
    integer,
    ipv4,
    subnet,
    xml_rows,
)

FRR_BGP_ADVANCED_ARGUMENT_SPEC = dict(
    default_localpref=dict(type="str"),
    tablemap=dict(type="str"),
    timers_coalesce=dict(type="str"),
    timers_routemapdelay=dict(type="str"),
    dampening_halflife=dict(type="str"),
    dampening_reuse=dict(type="str"),
    dampening_suppress=dict(type="str"),
    dampening_suppressduration=dict(type="str"),
    fastexternalfailover=dict(type="bool"),
    networkimportcheck=dict(type="bool"),
    rejcectassetasconfedset=dict(type="bool"),
    routereflectorallowoutboundpolicy=dict(type="bool"),
    routereflectorclusterid=dict(type="str"),
    routereflectorclienttoclient=dict(type="bool"),
    aggregates=dict(
        type="list",
        elements="dict",
        options=dict(
            aggregateaddr=dict(type="str", required=True),
            aggregateasset=dict(type="bool", default=False),
            aggregatesummaryonly=dict(type="bool", default=False),
        ),
    ),
    meddeterministic=dict(type="bool"),
    medalwayscompare=dict(type="bool"),
    maxmedadmin=dict(type="bool"),
    maxmedadminvalue=dict(type="str"),
    maxmedstartup=dict(type="str"),
    maxmedstartupvalue=dict(type="str"),
    confedas=dict(type="str"),
    confedpeers=dict(type="str"),
    distanceadmin=dict(type="str"),
    distanceadminprefix=dict(type="str"),
    distanceadminacl=dict(type="str"),
    bgpdistanceext=dict(type="str"),
    bgpdistanceint=dict(type="str"),
    bgpdistancelocal=dict(type="str"),
    bgpbestpathasconfed=dict(type="bool"),
    bgpbestpathasignore=dict(type="bool"),
    bgpbestpathasmulti=dict(type="bool"),
    bgpbestpathasmultigenasset=dict(type="bool"),
    bgpbestpathcomparerouterid=dict(type="bool"),
    bgpbestpathmedconfed=dict(type="bool"),
    bgpbestpathmedmissing=dict(type="bool"),
    disableebgpconnectedroutecheck=dict(type="bool"),
    enforcefirstas=dict(type="bool"),
    disableebgprequirepolicy=dict(type="bool"),
    subgrouppktqueuemax=dict(type="str"),
    writequanta=dict(type="str"),
)

# The package tests these values with frr_validate_intrange(), which returns the value itself, so it never writes 0.
# The ranges of the page that start at 0 start at 1 here.
ADVANCED_RANGES = dict(
    default_localpref=(1, 4294967295),
    timers_coalesce=(1, 4294967295),
    timers_routemapdelay=(1, 600),
    dampening_halflife=(1, 45),
    dampening_reuse=(1, 20000),
    dampening_suppress=(1, 20000),
    dampening_suppressduration=(1, 255),
    maxmedadminvalue=(1, 4294967294),
    maxmedstartup=(5, 86400),
    maxmedstartupvalue=(1, 4294967294),
    confedas=(1, 4294967295),
    distanceadmin=(1, 255),
    bgpdistanceext=(1, 255),
    bgpdistanceint=(1, 255),
    bgpdistancelocal=(1, 255),
    subgrouppktqueuemax=(20, 100),
    # FRR accepts write-quanta (1-64), although the page and the package allow up to 10000.
    writequanta=(1, 64),
)

DAMPENING = ("dampening_reuse", "dampening_suppress", "dampening_suppressduration")
DISTANCE = ("distanceadmin", "distanceadminprefix")
BGP_DISTANCE = ("bgpdistanceext", "bgpdistanceint", "bgpdistancelocal")


class PFSenseFrrBgpAdvancedModule(FrrConfigModule):
    module_controls = ("aggregates",)

    @staticmethod
    def get_argument_spec():
        return FRR_BGP_ADVANCED_ARGUMENT_SPEC

    def __init__(self, module, pfsense=None):
        # A first save of the page stores every field, with these defaults.
        defaults = {name: "" for name in FRR_BGP_ADVANCED_ARGUMENT_SPEC if name != "aggregates"}
        defaults.update(tablemap="none", distanceadminacl="none", enforcefirstas="on")
        super().__init__(
            module,
            pfsense,
            package="FRR",
            name="pfsense_frr_bgp_advanced",
            root="frrbgpadvanced",
            node="config",
            create_root=True,
            create_default=defaults,
            bool_style="on",
            bool_values={name: ("", "on") for name, spec in FRR_BGP_ADVANCED_ARGUMENT_SPEC.items() if spec["type"] == "bool"},
        )

    @staticmethod
    def fvalue_bool(value):
        # An unchecked box is saved as an empty value.
        return "True" if value == "on" else "False"

    def _params_to_obj(self):
        params = self.params
        obj = super()._params_to_obj()
        try:
            check_fields(params, ADVANCED_RANGES)
            if params.get("routereflectorclusterid"):
                self._cluster_id(params["routereflectorclusterid"])
            if params.get("confedpeers"):
                self._confed_peers(params["confedpeers"])
            if params.get("distanceadminprefix"):
                obj["distanceadminprefix"] = str(subnet(params["distanceadminprefix"], "distanceadminprefix"))
            for field, section in (("tablemap", "frrglobalroutemaps"), ("distanceadminacl", "frrglobalacls")):
                if params.get(field) is not None:
                    configured_name(self.pfsense, params[field], section, field)
            if params.get("aggregates") is not None:
                obj["row"] = [self._aggregate(row) for row in params["aggregates"]]
            self._check_combinations(params, obj)
        except ValueError as error:
            self.module.fail_json(msg=str(error))
        return obj

    @staticmethod
    def _cluster_id(value):
        if re.fullmatch(r"[0-9]+", value):
            integer(value, 1, 4294967295, "routereflectorclusterid")
        else:
            try:
                ipv4(value, "routereflectorclusterid")
            except ValueError:
                raise ValueError("routereflectorclusterid must be an integer between 1 and 4294967295 or an IPv4 address") from None

    @staticmethod
    def _confed_peers(value):
        # The package skips the whole line when one entry is not a valid AS number.
        for peer in value.split(" "):
            if not peer:
                raise ValueError("confedpeers must be AS numbers separated by single spaces")
            integer(peer, 1, 4294967295, "Each confedpeers entry")

    @staticmethod
    def _aggregate(row):
        result = dict(aggregateaddr=str(subnet(row["aggregateaddr"], "aggregateaddr")))
        # The page saves a checked row box as ON and leaves an unchecked one out.
        for flag in ("aggregateasset", "aggregatesummaryonly"):
            if row[flag]:
                result[flag] = "ON"
        return result

    def _log_fields(self, before=None):
        values = super()._log_fields(before)
        after = self.diff["after"]
        if before is not None and xml_rows(before) != xml_rows(after):
            rows = []
            for row in xml_rows(after):
                flags = [word for flag, word in (("aggregateasset", "as-set"), ("aggregatesummaryonly", "summary-only")) if row.get(flag)]
                rows.append(" ".join([row.get("aggregateaddr", "")] + flags))
            values += self.format_cli_field(dict(aggregates=", ".join(rows) or None), "aggregates", log_none=True, add_comma=bool(values))
        return values

    @staticmethod
    def _check_combinations(params, obj):
        """Refuse combinations that FRR rejects or that the package would write only in part."""

        def given(*fields):
            return any(params.get(field) is not None for field in fields)

        def is_set(field):
            return obj.get(field, "") not in ("", "none")

        def number(field):
            integer(obj[field], *ADVANCED_RANGES[field], field)
            return int(obj[field])

        if given("dampening_halflife", *DAMPENING):
            count = sum(is_set(field) for field in DAMPENING)
            if count not in (0, len(DAMPENING)):
                raise ValueError("dampening_reuse, dampening_suppress, and dampening_suppressduration must be set together")
            if count and not is_set("dampening_halflife"):
                raise ValueError("dampening_reuse, dampening_suppress, and dampening_suppressduration require dampening_halflife")
            if count and number("dampening_suppress") < number("dampening_reuse"):
                raise ValueError("dampening_suppress cannot be less than dampening_reuse")
        if given("maxmedadmin", "maxmedadminvalue") and is_set("maxmedadmin") and is_set("maxmedadminvalue"):
            raise ValueError("maxmedadmin and maxmedadminvalue are mutually exclusive")
        if given(*DISTANCE) and is_set("distanceadmin") != is_set("distanceadminprefix"):
            raise ValueError("distanceadmin and distanceadminprefix must be set together")
        if given(*BGP_DISTANCE) and sum(is_set(field) for field in BGP_DISTANCE) not in (0, len(BGP_DISTANCE)):
            raise ValueError("bgpdistanceext, bgpdistanceint, and bgpdistancelocal must be set together")


def main():
    module = AnsibleModule(
        argument_spec=FRR_BGP_ADVANCED_ARGUMENT_SPEC,
        supports_check_mode=True,
    )
    pfmodule = PFSenseFrrBgpAdvancedModule(module)
    pfmodule.run(module.params)
    pfmodule.commit_changes()


if __name__ == "__main__":
    main()
