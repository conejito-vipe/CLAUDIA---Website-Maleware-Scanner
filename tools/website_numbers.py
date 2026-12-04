#!/usr/bin/env python3
"""Zahlen für die Website (vom Release-Ablauf benutzt): gibt --num-Angaben für conejito_fw website_setup --update aus.

  python tools/website_numbers.py   ->  --num jw_checks=101 --num joomla_checks=77 ...
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from claudia import actions  # noqa: E402
from claudia.registry import load_all, ordered  # noqa: E402

load_all()
j = {c.id for c in ordered("joomla")}
w = {c.id for c in ordered("wordpress")}
allids = set(actions.ACTIONS)
nums = {"jw_checks": len(j | w), "joomla_checks": len(j), "wp_checks": len(w), "joomla_actions": len(allids - set(actions.WP_ONLY)),
        "wp_actions": len(allids - set(actions.JOOMLA_ONLY)), "actions": len(allids)}
print(" ".join("--num %s=%d" % kv for kv in nums.items()))
