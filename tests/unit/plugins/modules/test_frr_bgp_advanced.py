# Copyright: (c) 2026, Romain Tiennot
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import pytest

from ansible_collections.community.internal_test_tools.tests.unit.plugins.modules.utils import (
    AnsibleExitJson,
    AnsibleFailJson,
    exit_json,
    fail_json,
    set_module_args,
)
from ansible.module_utils.basic import AnsibleModule
from ansible_collections.pfsensible.core.plugins.module_utils.pfsense import (
    PFSenseModule,
)
from ansible_collections.pfsensible.frr.plugins.modules import (
    pfsense_frr_bgp_advanced as advanced,
)

ARGUMENTS = advanced.FRR_BGP_ADVANCED_ARGUMENT_SPEC
FIELDS = [name for name in ARGUMENTS if name != "aggregates"]
BOOLEANS = [name for name in FIELDS if ARGUMENTS[name]["type"] == "bool"]


@pytest.fixture
def firewall(tmp_path):
    config = tmp_path / "config.xml"
    config.write_bytes(Path(__file__).with_name("fixtures").joinpath("frr_bgp_advanced.xml").read_bytes())
    original_init = PFSenseModule.__init__
    native_writer = hasattr(PFSenseModule, "_validate_native_config")

    def init(pfsense, module):
        kwargs = {}
        if native_writer:
            kwargs = dict(config_lock=str(tmp_path / "lock"), config_cache=str(tmp_path / "cache"))
        original_init(pfsense, module, config=str(config), **kwargs)
        stack.callback(pfsense.debug.close)

    def native_format(path):
        tree = PFSenseModule._parse_config(Path(path).read_bytes())
        tree.write(path, encoding="utf-8", short_empty_elements=False)

    def write_legacy(pfsense, descr):
        pfsense.tree.write(config, encoding="utf-8", short_empty_elements=False)

    with ExitStack() as stack:
        if native_writer:
            stack.enter_context(patch.object(PFSenseModule, "DEBUG_FILE", str(tmp_path / "debug")))
            stack.enter_context(patch.object(PFSenseModule, "_validate_native_config", side_effect=native_format))
        else:
            stack.enter_context(
                patch(
                    "ansible_collections.pfsensible.core.plugins.module_utils.pfsense.open",
                    create=True,
                    side_effect=lambda path, *args, **kwargs: open(
                        tmp_path / "debug" if path == "/tmp/pfsense.debug" else path,
                        *args,
                        **kwargs,
                    ),
                )
            )
            stack.enter_context(patch.object(PFSenseModule, "write_config", write_legacy))
        stack.enter_context(patch.object(PFSenseModule, "__init__", init))
        stack.enter_context(patch.multiple(AnsibleModule, exit_json=exit_json, fail_json=fail_json))
        apply = stack.enter_context(patch.object(PFSenseModule, "phpshell", return_value=(0, "", "")))
        yield config, apply


def invoke(**kwargs):
    with set_module_args(kwargs), pytest.raises(AnsibleExitJson) as result:
        advanced.main()
    return result.value.args[0]


def reject(firewall, message, **kwargs):
    config, apply = firewall
    before = config.read_bytes()
    apply_count = apply.call_count
    with set_module_args(kwargs), pytest.raises(AnsibleFailJson) as result:
        advanced.main()
    assert message in result.value.args[0]["msg"]
    assert config.read_bytes() == before
    assert apply.call_count == apply_count


def settings(firewall):
    return ET.parse(firewall[0]).find("installedpackages/frrbgpadvanced/config")


def save_page(firewall, **values):
    """Store the section as a save of the page does, every field included."""
    config = firewall[0]
    tree = ET.parse(config)
    section = ET.SubElement(tree.find("installedpackages"), "frrbgpadvanced")
    entry = ET.SubElement(section, "config")
    page = dict.fromkeys(FIELDS, "")
    page.update(tablemap="none", distanceadminacl="none", **values)
    for name in FIELDS:
        ET.SubElement(entry, name).text = page[name]
        if name == "routereflectorclienttoclient":
            ET.SubElement(ET.SubElement(entry, "row"), "aggregateaddr").text = ""
    tree.write(config, encoding="utf-8", short_empty_elements=False)


def test_new_settings_use_page_defaults(firewall):
    args = dict(
        default_localpref=200,
        tablemap="TABLE",
        timers_coalesce="1000",
        timers_routemapdelay=30,
        dampening_halflife=15,
        dampening_reuse=750,
        dampening_suppress=2000,
        dampening_suppressduration=60,
        networkimportcheck=True,
        routereflectorclusterid="192.0.2.1",
        maxmedstartup=300,
        maxmedstartupvalue=100,
        confedas=64512,
        confedpeers="64513 64514",
        distanceadmin=150,
        distanceadminprefix="198.51.100.7/24",
        distanceadminacl="SOURCES",
        bgpdistanceext=20,
        bgpdistanceint=200,
        bgpdistancelocal=200,
        bgpbestpathasmulti=True,
        bgpbestpathasmultigenasset=True,
        subgrouppktqueuemax=40,
        writequanta=64,
    )
    result = invoke(**args)
    assert result["changed"]
    saved = settings(firewall)
    assert [child.tag for child in saved] == FIELDS
    assert saved.findtext("default_localpref") == "200"
    assert saved.findtext("tablemap") == "TABLE"
    assert saved.findtext("timers_routemapdelay") == "30"
    assert saved.findtext("distanceadminprefix") == "198.51.100.0/24"
    assert saved.findtext("networkimportcheck") == "on"
    assert saved.findtext("enforcefirstas") == "on"
    assert saved.findtext("bgpbestpathasmultigenasset") == "on"
    for name in ("fastexternalfailover", "maxmedadmin", "disableebgprequirepolicy"):
        assert saved.find(name) is not None and saved.findtext(name) == ""
    assert saved.find("row") is None
    assert not invoke(**args)["changed"]
    firewall[1].assert_called_once()
    assert "frr_generate_config();" in firewall[1].call_args.args[0]


def test_false_is_saved_as_empty_value(firewall):
    invoke(networkimportcheck=True)
    saved = settings(firewall)
    assert (saved.findtext("tablemap"), saved.findtext("distanceadminacl"), saved.findtext("enforcefirstas")) == ("none", "none", "on")
    result = invoke(enforcefirstas=False, networkimportcheck=False)
    assert result["changed"]
    saved = settings(firewall)
    # The package reads a missing enforcefirstas as enabled.
    assert saved.find("enforcefirstas") is not None and saved.findtext("enforcefirstas") == ""
    assert saved.find("networkimportcheck") is not None and saved.findtext("networkimportcheck") == ""
    assert invoke(enforcefirstas=True)["changed"]
    assert settings(firewall).findtext("enforcefirstas") == "on"


def test_page_saved_settings_are_kept(firewall):
    save_page(firewall, networkimportcheck="on")
    before = firewall[0].read_bytes()
    args = {name: False for name in BOOLEANS}
    args.update(networkimportcheck=True, tablemap="none", distanceadminacl="none", default_localpref="", writequanta="")
    assert not invoke(**args)["changed"]
    assert firewall[0].read_bytes() == before
    firewall[1].assert_not_called()
    # The page keeps one empty aggregate row, which an empty list removes.
    assert invoke(aggregates=[])["commands"] == ["update frr_bgp_advanced frr_bgp_advanced set aggregates=none"]
    assert settings(firewall).find("row") is None
    assert not invoke(aggregates=[])["changed"]


def test_aggregates(firewall):
    args = dict(
        aggregates=[
            dict(aggregateaddr="10.1.2.3/8", aggregatesummaryonly=True),
            dict(aggregateaddr="2001:db8::/32", aggregateasset=True),
            dict(aggregateaddr="198.51.100.0/24"),
        ]
    )
    assert invoke(**args)["changed"]
    rows = settings(firewall).findall("row")
    assert [row.findtext("aggregateaddr") for row in rows] == ["10.0.0.0/8", "2001:db8::/32", "198.51.100.0/24"]
    assert rows[0].findtext("aggregatesummaryonly") == "ON" and rows[0].find("aggregateasset") is None
    assert rows[1].findtext("aggregateasset") == "ON" and rows[1].find("aggregatesummaryonly") is None
    assert [child.tag for child in rows[2]] == ["aggregateaddr"]
    assert not invoke(**args)["changed"]
    prefix = "update frr_bgp_advanced frr_bgp_advanced set "
    result = invoke(aggregates=[dict(aggregateaddr="10.0.0.0/8"), dict(aggregateaddr="2001:db8::/32", aggregateasset=True, aggregatesummaryonly=True)])
    assert result["commands"] == [prefix + "aggregates='10.0.0.0/8, 2001:db8::/32 as-set summary-only'"]
    assert invoke(aggregates=[dict(aggregateaddr="10.0.0.0/8")])["changed"]
    rows = settings(firewall).findall("row")
    assert len(rows) == 1 and [child.tag for child in rows[0]] == ["aggregateaddr"]
    assert invoke(networkimportcheck=True)["commands"] == [prefix + "networkimportcheck=True"]
    assert len(settings(firewall).findall("row")) == 1
    assert invoke(networkimportcheck=False, aggregates=[])["commands"] == [prefix + "networkimportcheck=False, aggregates=none"]
    assert settings(firewall).find("row") is None


def test_partial_update_and_clear(firewall):
    invoke(dampening_halflife=15, dampening_reuse=750, dampening_suppress=2000, dampening_suppressduration=60, maxmedadmin=True)
    result = invoke(dampening_reuse="", dampening_suppress="", dampening_suppressduration="", maxmedadmin=False, maxmedadminvalue=10)
    assert result["changed"]
    saved = settings(firewall)
    assert saved.findtext("dampening_halflife") == "15"
    assert saved.findtext("dampening_reuse") == ""
    assert saved.findtext("maxmedadmin") == ""
    assert saved.findtext("maxmedadminvalue") == "10"
    prefix = "update frr_bgp_advanced frr_bgp_advanced set "
    assert result["commands"] == [prefix + "dampening_reuse='', dampening_suppress='', dampening_suppressduration='', maxmedadmin=False, maxmedadminvalue='10'"]
    result = invoke(maxmedadminvalue="", networkimportcheck=True, enforcefirstas=True)
    assert result["commands"] == [prefix + "networkimportcheck=True, maxmedadminvalue=''"]


def test_check_mode(firewall):
    config, apply = firewall
    before = config.read_bytes()
    assert invoke(networkimportcheck=True, _ansible_check_mode=True)["changed"]
    assert config.read_bytes() == before
    apply.assert_not_called()
    save_page(firewall)
    before = config.read_bytes()
    result = invoke(networkimportcheck=True, _ansible_check_mode=True, _ansible_diff=True)
    assert result["changed"]
    assert result["diff"]["before"]["networkimportcheck"] == ""
    assert result["diff"]["after"]["networkimportcheck"] == "on"
    assert config.read_bytes() == before
    apply.assert_not_called()


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"default_localpref": "-1"}, "default_localpref"),
        ({"default_localpref": "4294967296"}, "default_localpref"),
        # The package does not write 0.
        ({"default_localpref": "0"}, "default_localpref must be an integer between 1 and 4294967295"),
        ({"default_localpref": "00"}, "default_localpref must be an integer between 1 and 4294967295"),
        ({"timers_routemapdelay": 0}, "timers_routemapdelay must be an integer between 1 and 600"),
        ({"maxmedadminvalue": 0}, "maxmedadminvalue must be an integer between 1 and 4294967294"),
        ({"maxmedstartup": 300, "maxmedstartupvalue": 0}, "maxmedstartupvalue must be an integer between 1 and 4294967294"),
        ({"timers_coalesce": 0}, "timers_coalesce"),
        ({"timers_routemapdelay": 601}, "timers_routemapdelay"),
        ({"dampening_halflife": 46}, "dampening_halflife"),
        ({"dampening_halflife": 15, "dampening_reuse": 20001, "dampening_suppress": 2000, "dampening_suppressduration": 60}, "dampening_reuse"),
        ({"dampening_halflife": 15, "dampening_reuse": 750, "dampening_suppress": 2000, "dampening_suppressduration": 256}, "dampening_suppressduration"),
        ({"dampening_halflife": 15, "dampening_reuse": 750}, "must be set together"),
        ({"dampening_reuse": 750, "dampening_suppress": 2000, "dampening_suppressduration": 60}, "require dampening_halflife"),
        ({"dampening_halflife": 15, "dampening_reuse": 750, "dampening_suppress": 500, "dampening_suppressduration": 60}, "cannot be less"),
        ({"tablemap": "MISSING"}, "tablemap"),
        ({"tablemap": ""}, "tablemap"),
        ({"routereflectorclusterid": "0"}, "routereflectorclusterid"),
        ({"routereflectorclusterid": "2001:db8::1"}, "routereflectorclusterid"),
        ({"maxmedadmin": True, "maxmedadminvalue": 10}, "mutually exclusive"),
        ({"maxmedadminvalue": 4294967295}, "maxmedadminvalue"),
        ({"maxmedstartup": 4}, "maxmedstartup"),
        ({"maxmedstartupvalue": -1}, "maxmedstartupvalue"),
        ({"confedas": 0}, "confedas"),
        ({"confedpeers": "64513  64514"}, "single spaces"),
        ({"confedpeers": "64513 AS64514"}, "confedpeers"),
        ({"distanceadmin": 150}, "must be set together"),
        ({"distanceadmin": 256, "distanceadminprefix": "192.0.2.0/24"}, "distanceadmin"),
        ({"distanceadmin": 150, "distanceadminprefix": "192.0.2.1"}, "CIDR"),
        ({"distanceadminprefix": "192.0.2.0/24"}, "must be set together"),
        ({"distanceadmin": 150, "distanceadminprefix": "192.0.2.0/24", "distanceadminacl": "MISSING"}, "distanceadminacl"),
        ({"bgpdistanceext": 20, "bgpdistanceint": 200}, "must be set together"),
        ({"bgpdistanceext": 0, "bgpdistanceint": 200, "bgpdistancelocal": 200}, "bgpdistanceext"),
        ({"subgrouppktqueuemax": 19}, "subgrouppktqueuemax"),
        ({"writequanta": 65}, "writequanta must be an integer between 1 and 64"),
        ({"writequanta": 0}, "writequanta"),
        ({"aggregates": [{"aggregateaddr": "192.0.2.1"}]}, "aggregateaddr"),
    ],
)
def test_validation(firewall, kwargs, message):
    reject(firewall, message, **kwargs)


def test_combination_checked_against_saved_values(firewall):
    invoke(dampening_halflife=15, dampening_reuse=750, dampening_suppress=2000, dampening_suppressduration=60)
    reject(firewall, "must be set together", dampening_reuse="")
    reject(firewall, "require dampening_halflife", dampening_halflife="")
    reject(firewall, "cannot be less", dampening_suppress=700)
    invoke(maxmedadminvalue=10)
    reject(firewall, "mutually exclusive", maxmedadmin=True)


def test_unused_sub_options_are_kept(firewall):
    # As on the page, a sub-option can stay saved while the option that uses it is off.
    args = dict(maxmedstartupvalue=10, distanceadminacl="V6-SOURCES", bgpbestpathasmulti=False, bgpbestpathasmultigenasset=True)
    assert invoke(**args)["changed"]
    saved = settings(firewall)
    assert saved.findtext("maxmedstartup") == "" and saved.findtext("maxmedstartupvalue") == "10"
    assert saved.findtext("distanceadminacl") == "V6-SOURCES"
    assert saved.findtext("bgpbestpathasmultigenasset") == "on"
    assert not invoke(**args)["changed"]


def test_saved_combination_left_alone_by_unrelated_change(firewall):
    # The page does not check its fields, so it can save a combination that the module refuses.
    save_page(firewall, maxmedadmin="on", maxmedadminvalue="10", distanceadmin="150")
    assert invoke(networkimportcheck=True)["changed"]
    reject(firewall, "mutually exclusive", maxmedadminvalue="20")
    reject(firewall, "must be set together", distanceadmin="100")


def test_frr_package_required(firewall):
    config = firewall[0]
    tree = ET.parse(config)
    packages = tree.find("installedpackages")
    packages.remove(packages.find("package"))
    tree.write(config)
    reject(firewall, "Unable to find package FRR", networkimportcheck=True)


def test_apply_failure_reports_saved_change(firewall):
    firewall[1].return_value = (1, "", "FRR apply failed")
    with set_module_args({"networkimportcheck": True}), pytest.raises(AnsibleFailJson) as result:
        advanced.main()
    failure = result.value.args[0]
    assert failure["changed"]
    assert failure["stderr"] == "FRR apply failed"
    assert settings(firewall).findtext("networkimportcheck") == "on"
