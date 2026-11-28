#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Romain Tiennot
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: pfsense_frr_prefix_list
short_description: Manage pfSense FRR prefix lists
version_added: 0.2.0
description:
  - Manage pfSense FRR IPv4 and IPv6 prefix lists.
  - Omitted configuration options preserve their saved values.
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
  name:
    description:
      - Unique name used to identify the prefix list. Only letters, digits, C(.), C(-) and C(_) are allowed.
      - The names C(ACCEPTFILTER) and C(ACCEPTFILTER6) are reserved by the package.
    required: true
    type: str
  state:
    description:
      - Whether the prefix list should exist.
      - A prefix list used by a BGP neighbor, a route map, or an OSPF or OSPF6 area cannot be removed.
    type: str
    default: present
    choices:
      - present
      - absent
  iptype:
    description:
      - Address family of the prefix list. New prefix lists use C(IPv4).
      - Changing the address family of a prefix list requires O(entries).
    type: str
    choices:
      - IPv4
      - IPv6
  descr:
    description:
      - Description of the prefix list. New prefix lists use an empty description.
    type: str
  entries:
    description:
      - Replace the prefix list entries. Required to create a prefix list. A prefix list needs at least one entry.
      - Entries are saved sorted by sequence number, as the package does.
    type: list
    elements: dict
    suboptions:
      seq:
        description:
          - Sequence number from 1 to 4294967295. Each entry needs its own sequence number.
        type: str
        required: true
      action:
        description:
          - Permit or deny the matching networks.
        type: str
        required: true
        choices:
          - deny
          - permit
      source:
        description:
          - CIDR network of the address family of the prefix list. Mutually exclusive with O(entries.any).
        type: str
      any:
        description:
          - Match any network. Mutually exclusive with O(entries.source), O(entries.ge) and O(entries.le).
        type: bool
        default: false
      ge:
        description:
          - Minimum prefix length, from the prefix length of O(entries.source) to 32 for IPv4 or 128 for IPv6.
          - An empty string leaves it unset.
        type: str
        default: ''
      le:
        description:
          - Maximum prefix length, from the prefix length of O(entries.source) to 32 for IPv4 or 128 for IPv6.
            As the package requires, it must be greater than O(entries.ge) plus one, where an unset O(entries.ge) counts as 0.
          - An empty string leaves it unset.
        type: str
        default: ''
author:
  - Romain Tiennot (@RomainTie)
"""

EXAMPLES = r"""
- name: Announce only the site network
  pfsensible.frr.pfsense_frr_prefix_list:
    name: SITE-ONLY
    descr: Site network only
    entries:
      - seq: 10
        action: permit
        source: 192.0.2.0/24
        le: 26
      - seq: 20
        action: deny
        any: true

- name: Remove the prefix list
  pfsensible.frr.pfsense_frr_prefix_list:
    name: SITE-ONLY
    state: absent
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
from ansible_collections.pfsensible.core.plugins.module_utils.module_base import (
    PFSenseModuleBase,
)

from ansible_collections.pfsensible.frr.plugins.module_utils.frr import (
    FrrApplyMixin,
    integer,
    one_line,
    subnet,
)

FRR_PREFIX_LIST_ARGUMENT_SPEC = dict(
    name=dict(required=True, type="str"),
    state=dict(type="str", default="present", choices=["present", "absent"]),
    iptype=dict(type="str", choices=["IPv4", "IPv6"]),
    descr=dict(type="str"),
    entries=dict(
        type="list",
        elements="dict",
        options=dict(
            seq=dict(type="str", required=True),
            action=dict(type="str", required=True, choices=["deny", "permit"]),
            source=dict(type="str"),
            any=dict(type="bool", default=False),
            ge=dict(type="str", default=""),
            le=dict(type="str", default=""),
        ),
    ),
)

RESERVED_NAMES = ("ACCEPTFILTER", "ACCEPTFILTER6")

# Package settings that select a prefix list by name.
PREFIX_LIST_USERS = (
    ("frrbgpneighbors", ("prefixfilter_in", "prefixfilter_out"), "BGP neighbor", "peer"),
    ("frrglobalroutemaps", ("prefix_match", "nexthop_pl"), "route map", "name"),
    ("frrospfdareas", ("filterlist_in", "filterlist_out"), "OSPF area", "descr"),
    ("frrospfd6areas", ("filterlist_in", "filterlist_out"), "OSPF6 area", "descr"),
    ("frrospf6d", ("filterlist_in", "filterlist_out"), "OSPF6 default area", None),
)


class PFSenseFRRPrefixListModule(FrrApplyMixin, PFSenseModuleBase):
    @staticmethod
    def get_argument_spec():
        return FRR_PREFIX_LIST_ARGUMENT_SPEC

    def __init__(self, module, pfsense=None):
        super().__init__(
            module,
            pfsense,
            package="FRR",
            name="pfsense_frr_prefix_list",
            root="frrglobalprefixes",
            node="config",
            key="name",
            create_root=True,
        )

    def _validate_params(self):
        super()._validate_params()
        name = self.params["name"]
        # The name is also used in an XPath expression to find the list.
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", name):
            self.module.fail_json(msg="name may only contain the characters a-z, A-Z, 0-9, '.', '-' and '_'")
        if self.params["state"] == "present":
            if name in RESERVED_NAMES:
                self.module.fail_json(msg="The prefix list names ACCEPTFILTER and ACCEPTFILTER6 are reserved")
            if self.params["descr"] is not None:
                try:
                    one_line(self.params["descr"], "descr")
                except ValueError as error:
                    self.module.fail_json(msg=str(error))

    def _params_to_obj(self):
        params = self.params
        obj = dict(name=params["name"])
        if params["state"] == "present":
            for field in ("iptype", "descr"):
                if params[field] is not None:
                    obj[field] = params[field]
        return obj

    def _add(self):
        params = self.params
        if self.target_elt is None:
            if params["entries"] is None:
                self.module.fail_json(msg="entries is required to create a prefix list")
            # Keep the field order of the package page.
            self.obj = dict(iptype=params["iptype"] or "IPv4", name=params["name"], descr=params["descr"] or "")
        else:
            saved = self.target_elt.findtext("iptype", "")
            if params["entries"] is None and "iptype" in self.obj and self.obj["iptype"].lower() != saved.lower():
                self.module.fail_json(msg="Changing iptype requires entries")
        if params["entries"] is not None:
            # A new list always has iptype in obj.
            iptype = self.obj.get("iptype") or self.target_elt.findtext("iptype", "")
            try:
                self.obj["row"] = self._entries(params["entries"], 6 if iptype.lower() == "ipv6" else 4)
            except ValueError as error:
                self.module.fail_json(msg=str(error))
        super()._add()

    @staticmethod
    def _entries(entries, version):
        if not entries:
            raise ValueError("A prefix list needs at least one entry")
        maximum = 32 if version == 4 else 128
        rows = []
        sequences = set()
        for entry in entries:
            if not entry["seq"]:
                raise ValueError("seq must be an integer between 1 and 4294967295")
            integer(entry["seq"], 1, 4294967295, "seq")
            seq = int(entry["seq"])
            if seq in sequences:
                raise ValueError(f"seq {seq} is used by more than one entry")
            sequences.add(seq)
            integer(entry["ge"], 1, maximum, "ge")
            integer(entry["le"], 1, maximum, "le")
            ge = str(int(entry["ge"])) if entry["ge"] else ""
            le = str(int(entry["le"])) if entry["le"] else ""
            if entry["any"]:
                if entry["source"] or ge or le:
                    raise ValueError("source, ge and le cannot be combined with any")
                source = ""
            elif not entry["source"]:
                raise ValueError("Each entry needs a source unless any is true")
            else:
                network = subnet(entry["source"], "source")
                if network.version != version:
                    raise ValueError(f"source must be an IPv{version} CIDR subnet to match iptype")
                # FRR rejects a prefix length range that does not include the network's own length.
                if (ge and int(ge) < network.prefixlen) or (le and int(le) < network.prefixlen):
                    raise ValueError("ge and le cannot be less than the prefix length of source")
                source = str(network)
            if le and int(ge or "0") + 1 >= int(le):
                raise ValueError("ge must be less than le and differ by more than 1")
            row = dict(seq=str(seq), action=entry["action"], source=source)
            if entry["any"]:
                # The package page stores its checkbox value.
                row["any"] = "ON"
            row.update(ge=ge, le=le)
            rows.append(row)
        return sorted(rows, key=lambda row: int(row["seq"]))

    def _pre_remove_target_elt(self):
        name = self.params["name"]
        users = []
        packages = self.pfsense.root.find("installedpackages")
        for section, fields, kind, label in PREFIX_LIST_USERS:
            for entry in packages.findall(f"{section}/config"):
                if any(entry.findtext(field) == name for field in fields):
                    user = f"{kind} {entry.findtext(label, '')}".strip() if label else kind
                    # Route map entries with several sequence numbers share their name.
                    if user not in users:
                        users.append(user)
        if users:
            self.module.fail_json(msg=f"Prefix list {name} is in use by: {', '.join(users)}")
        super()._pre_remove_target_elt()


def main():
    module = AnsibleModule(
        argument_spec=FRR_PREFIX_LIST_ARGUMENT_SPEC,
        supports_check_mode=True,
    )
    pfmodule = PFSenseFRRPrefixListModule(module)
    pfmodule.run(module.params)
    pfmodule.commit_changes()


if __name__ == "__main__":
    main()
