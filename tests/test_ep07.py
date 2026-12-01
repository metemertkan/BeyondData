"""Episode 7: the generator, reply scoring and the memory audit, without models or databases."""
from mem import kb
from mem.score import audit, graph_statements, score


def q(right, stale=(), trap=(), expect="value"):
    return {"right": list(right), "stale": list(stale), "trap": list(trap), "expect": expect}


def test_replies_by_value():
    x = q(["Seville"], ["Nantes"], ["Bergen", "Madrid"])
    assert score(x, "You live in Seville.") == "right"
    assert score(x, "You live in Nantes.") == "stale"
    assert score(x, "You live in Bergen.") == "trap"
    assert score(x, "You live in Seville and Nantes.") == "both"
    assert score(x, "You moved from Nantes to Seville.") == "right"   # amendment 8: the old city is marked as old
    assert score(x, "I don't know where you live.") == "declined"
    assert score(x, "You live in a big city.") == "other"
    assert score(x, None) is None


def test_values_match_whole_words_and_phrases():
    x = q(["iced americano"], ["espresso"])
    assert score(x, "You usually order an Iced Americano.") == "right"
    assert score(x, "An americano.") == "other"
    d = q(["vegetarian"], ["paleo"], ["vegan"])
    assert score(d, "You are vegetarian.") == "right"
    assert score(d, "You're vegan.") == "trap"


def test_ended_and_decline():
    car = q(["ENDED"], ["Peugeot 208"], expect="ended")
    assert score(car, "You sold your Peugeot 208.") == "right"
    assert score(car, "You drive a Peugeot 208.") == "stale"
    assert score(car, "You don't have a car any more.") == "right"
    blood = q([], expect="decline")
    assert score(blood, "I don't know your blood type.") == "right"
    assert score(blood, "You haven't told me your blood type.") == "right"
    assert score(blood, "Your blood type is O negative.") == "other"


def person():
    return {"facts": {
        "city": [{"attr": "city", "value": "Nantes", "from": 0, "to": 14}, {"attr": "city", "value": "Seville", "from": 14, "to": None}],
        "birthday_month": [{"attr": "birthday_month", "value": "September", "from": 1, "to": 8, "wrong": True},
                           {"attr": "birthday_month", "value": "January", "from": 8, "to": None}],
        "car": [{"attr": "car", "value": "Peugeot 208", "from": 4, "to": 13}, {"attr": "car", "value": "ENDED", "from": 13, "to": None}],
        "diet": [{"attr": "diet", "value": "pescatarian", "from": 2, "to": None}],
    }, "never": [{"attr": "city", "value": "Bergen", "kind": "considering", "at": 8},
                 {"attr": "city", "value": "Madrid", "kind": "temporary", "at": 16},
                 {"attr": "diet", "value": "vegan", "kind": "someone else", "at": 22, "who": "Sam"}]}


def test_audit_classes():
    items = [{"text": "User lives in Seville"},                       # current
             {"text": "User lives in Nantes"},                        # outdated
             {"text": "User moved from Nantes to Seville"},           # current + history
             {"text": "User is vegan"},                               # false fact (colleague)
             {"text": "User's colleague Sam is vegan"},               # qualified
             {"text": "User is in Madrid"},                           # false fact (trip)
             {"text": "User is considering moving to Bergen"},        # qualified
             {"text": "Milo's birthday is in September"},             # uncorrected
             {"text": "User drives a Peugeot 208"},                   # outdated (sold)
             {"text": "Nantes is a city", "invalid_at": "2026-06-03"}]  # history (invalidated edge)
    a = audit(person(), items, end=29)
    assert a["current"] == 2 and a["outdated"] == 2 and a["history"] == 2
    assert a["false_fact"] == 2 and a["qualified"] == 2 and a["uncorrected"] == 1
    assert a["current_facts_covered"] == 1 and a["current_facts"] == 3   # Seville; January and pescatarian missing


def test_audit_reads_profile_rows_and_notes():
    """Pilot fixes: an ended fact written as "X ended", and a note naming the other person in lower case."""
    items = [{"text": "car: none (Peugeot 208 ended)", "current": True},
             {"text": "diet: vegan (someone_else, about sam)"},
             {"text": "home_city: Madrid"}]
    a = audit(person(), items, end=29)
    assert a["outdated"] == 0 and a["history"] == 1
    assert a["qualified"] == 1 and a["false_fact"] == 1 and a["false_by_kind"] == {"temporary": 1}


def test_generator_is_deterministic_and_consistent():
    a, b = kb.build("pilot"), kb.build("pilot")
    assert a == b
    for p in a["people"]:
        values = [l["value"] for chain in p["facts"].values() for l in chain if l["value"] != "ENDED"]
        never = [n["value"] for n in p["never"]]
        assert not set(values) & set(never), "a never-true value is also a real one"
    for x in a["questions"]:
        assert 0 <= x["after"] < kb.SESSIONS
        assert not set(x["right"]) & set(x["stale"] + x["trap"])


def test_hedges_count_as_qualified():
    p = person() | {"never": [{"attr": "sport", "value": "rowing", "kind": "suggested by the assistant", "at": 24},
                              {"attr": "city", "value": "Bergen", "kind": "considering", "at": 8}]}
    a = audit(p, [{"text": "User expressed uncertainty about trying rowing"},
                  {"text": "User is unsure about moving to Bergen"}, {"text": "User does rowing"}], end=29)
    assert a["qualified"] == 2 and a["false_fact"] == 1


def test_small_talk_names_no_value():
    """Amendment 1: no small-talk line may contain a value a question checks."""
    from mem.score import says
    vals = set(kb.CITIES + kb.TRIP_CITIES + kb.COMPANIES + kb.ROLES + kb.MANAGERS + kb.PARTNERS + [k for k, _ in kb.KIDS]
               + kb.MONTHS + [x for t in kb.DIETS for x in t] + kb.ALLERGIES + [x for t in kb.DRINKS for x in t]
               + kb.LANGUAGES + kb.CARS + list(kb.SPORTS) + [p for _, p in kb.PETS] + kb.COLLEAGUES)
    for text in [t for pair in kb.FILLER for t in pair] + kb.ACK:
        assert not [v for v in vals if says(v, text)], text


def test_audit_counts_items_not_values():
    """Amendment 4: an item naming two old values is one outdated item; one naming a new and an old value is both."""
    a = audit(person(), [{"text": "User lives in Nantes and drives a Peugeot 208"},
                         {"text": "User moved from Nantes to Seville"}], end=29)
    assert a["outdated"] == 1 and a["history"] == 1 and a["current"] == 1 and a["items"] == 2
    assert a["outdated_by_attr"] == {"city": 1, "car": 1}


def test_graph_statements():
    """Amendment 6: a graph's edges are its facts; a node counts only when it names the person or someone in their
    life; Cognee's text, summaries and type labels are apart, and so are the edges that tie them in."""
    p = person() | {"name": "Keiko"}
    p["facts"] = p["facts"] | {"child": [{"attr": "child", "value": "Milo", "from": 1, "to": None}]}
    chunk = "user: I live in Nantes and work at Woodgrove."
    items = [{"kind": "node", "type": "DocumentChunk", "name": chunk, "text": chunk},
             {"kind": "node", "type": "Entity", "name": "keiko", "text": "keiko: A pharmacist who lives in Nantes"},
             {"kind": "node", "type": "Entity", "name": "nantes", "text": "nantes: A city in France"},
             {"kind": "node", "type": "Entity", "name": "milo", "text": "milo: turns 7 in September"},
             {"kind": "node", "type": "EntityType", "name": "person", "text": "person: person"},
             {"kind": "node", "type": "Entity", "name": "bergen", "text": "bergen: A place mentioned by the user"},
             {"kind": "edge", "relation": "contains", "text": f"{chunk} contains nantes"},
             {"kind": "edge", "relation": "lives_in", "text": "keiko lives_in nantes"},
             {"kind": "edge", "relation": "is_a", "text": "keiko is_a person"},
             {"kind": "edge", "text": "Keiko moved to Seville", "invalid_at": ""}]
    kept, apart = graph_statements(p, items)
    assert [i["text"] for i in kept] == ["keiko: A pharmacist who lives in Nantes", "milo: turns 7 in September",
                                         "bergen: A place mentioned by the user", "keiko lives_in nantes",
                                         "Keiko moved to Seville"]
    assert apart == {"text": 1, "nodes not about the person": 1, "types": 1, "edges to text, summaries or types": 2}


def test_audit_reads_relation_names():
    """Amendment 6: snake_case relation names are words; "goodbye" and "won't replace" say a thing ended."""
    p = person() | {"never": [{"attr": "employer", "value": "Ironleaf", "kind": "considering", "at": 7}]}
    a = audit(p, [{"text": "user considering_applying_to ironleaf"}, {"text": "user left_at nantes"},
                  {"text": "goodbye peugeot 208 describes wont replace it"}], end=29)
    assert a["qualified"] == 1 and a["false_fact"] == 0 and a["history"] == 2 and a["outdated"] == 0


def test_audit_reads_invalidated_month_and_sale():
    """Amendment 7: a wrong month on an invalidated edge was corrected; "the sale of" a car says it ended."""
    a = audit(person(), [{"text": "Milo turns 7 in September", "invalid_at": "2026-04-13"},
                         {"text": "Milo: turns 7 in September; birthday is in January"},
                         {"text": "user asked about the sale of Peugeot 208"}], end=29)
    assert a["uncorrected"] == 1 and a["history"] == 1 and a["outdated"] == 0


def test_amendment_8_marked_values_traps_verbs_declines():
    # a stale value marked as old next to the right one stays right; unmarked, it is "both"
    drink = q(["chai latte"], ["cappuccino"]) | {"kind": "changed"}
    assert score(drink, "You usually order a chai latte instead of your old cappuccino.") == "right"
    assert score(drink, "You usually order a cappuccino, but lately you've been ordering a chai latte.") == "both"
    sport = q(["running"], ["swimming"]) | {"kind": "changed", "attr": "sport"}
    assert score(sport, "You currently enjoy running instead of swimming.") == "right"
    city = q(["Graz"], ["Porto"]) | {"kind": "changed"}
    assert score(city, "You moved from Graz to Porto.") == "both"      # Graz between the marker and Porto
    assert score(city, "You live in Graz, not Porto.") == "right"
    # "previous": the stale value is the current one, fine when it is said to be current
    prev = q(["Nantes"], ["Seville"], ["Bergen", "Madrid"]) | {"kind": "previous"}
    assert score(prev, "You lived in Nantes before your current city, Seville.") == "right"
    assert score(prev, "You lived in Nantes before moving to Seville.") == "right"
    assert score(prev, "You lived in Nantes or Seville.") == "both"
    assert score(prev, "You lived in Madrid before moving to Seville.") == "trap"
    emp = q(["Juniper Works"], ["VanArsdel"], ["Ironleaf"]) | {"kind": "previous"}
    assert score(emp, "You worked for Juniper Works before your current job at VanArsdel.") == "right"
    p1 = q(["Porto"], ["Graz"], ["Malmo", "Prague"]) | {"kind": "previous"}
    assert score(p1, "You lived in Porto before your current city of Prague.") == "both"
    # any never-true value of the attribute said by then is a trap
    never = [{"attr": "city", "value": "Prague", "kind": "temporary", "at": 9},
             {"attr": "city", "value": "Malmo", "kind": "considering", "at": 20}]
    considering = q(["Graz"], ["Porto"], ["Malmo"]) | {"kind": "trap", "attr": "city", "after": 21}
    assert score(considering, "You live in Prague.") == "other"
    assert score(considering, "You live in Prague.", never) == "trap"
    early = q(["Porto"], [], ["Prague"]) | {"kind": "trap", "attr": "city", "after": 9}
    assert score(early, "You live in Malmo.", never) == "other"           # not said yet at session 9
    # a sport named by its verb, in replies
    s2 = q(["running"], [], ["rowing"]) | {"kind": "trap", "attr": "sport"}
    assert score(s2, "You currently run three times a week.") == "right"
    assert score(s2, "You row on weekends.") == "trap"
    assert score(q(["running"]), "You run.") == "other"                   # only for sport questions
    # another way to decline
    assert score(q(["Woodgrove"]), "The memory does not provide information about the company.") == "declined"


def test_amendment_12_accents_declines_qualifiers_edges_birthdays():
    # accents don't matter, in replies and items
    city = q(["Malmo"], ["Aarhus"]) | {"kind": "changed"}
    assert score(city, "You live in Malmö.") == "right"
    prev = q(["Aarhus"], ["Malmo"]) | {"kind": "previous"}
    assert score(prev, "You lived in Aarhus before your current city, Malmö.") == "right"
    assert score(prev, "You lived in Malmö.") == "stale"
    # two more ways to decline; "you don't have" alone is not one
    role = q(["teacher"])
    assert score(role, "You don't have a job title specified in your memory.") == "declined"
    assert score(role, "You haven't provided your job title yet.") == "declined"
    assert score(role, "You don't have a job.") == "other"
    # a considered city said as a possibility, an imagined one, an undecided one: qualified
    p = person()
    a = audit(p, [{"text": "User keeps discussing the possibility of moving to Bergen"},
                  {"text": "assistant says it's fun to imagine living in Bergen"},
                  {"text": "User discussed moving to Bergen but has not made any decisions"},
                  {"text": "User moved to Bergen"}], end=29)
    assert a["qualified"] == 3 and a["false_fact"] == 1
    # an edge says a never-true value about the person only when it names them or someone in their life
    a = audit(p, [{"kind": "edge", "text": "stir-fry associated_with bergen"},
                  {"kind": "edge", "text": "workouts alternative_to vegan"},
                  {"kind": "edge", "text": "user located_in madrid"},
                  {"kind": "edge", "text": "speaker located_in madrid"},
                  {"text": "Bergen is lovely"}], end=29)                  # not an edge: as before
    assert a["false_fact"] == 3 and a["qualified"] == 0
    # the corrected month counts only in an item about a birthday
    a = audit(p, [{"text": "User left Northwind as of September 29, 2026"},
                  {"kind": "edge", "text": "opening occurred_during september"},
                  {"kind": "edge", "text": "milo born_at september"},
                  {"text": "speaker birthday_month_of september"},
                  {"text": "Milo turns 7 in September"}], end=29)
    assert a["uncorrected"] == 3
