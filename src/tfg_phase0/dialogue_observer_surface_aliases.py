"""Recognize deictic English forms of the existing position propositions."""

import re

from . import dialogue_observer_position as original


forms_for = original.forms_for
ON_SURFACE = re.compile(r"(?P<observer>i am|i['’]m)(?P<negative> not)? on (?P<article>a|an|the) (?P<paving>paved|unpaved) surface")
AHEAD = re.compile(r"ahead(?: of me)?, (?P<description>.+)")
VISIBLE_AHEAD = re.compile(r"(?P<description>(?:a|an) .+) is visible ahead(?: of me)?")


def parse(clause, language, forms):
    fact = original.parse(clause, language, forms)
    if fact is not None or language != "en":
        return fact
    if location := ON_SURFACE.fullmatch(clause):
        article = location["article"]
        if article == "a" and location["paving"] == "unpaved":
            article = "an"
        canonical = f"{location['observer']}{location['negative'] or ''} in {article} {location['paving']} area"
        return original.parse(canonical, language, forms)
    if oriented := AHEAD.fullmatch(clause):
        return original.parse(f"in front of me, {oriented['description']}", language, forms)
    if oriented := VISIBLE_AHEAD.fullmatch(clause):
        return original.parse(f"in front of me, there is {oriented['description']}", language, forms)
    return None
