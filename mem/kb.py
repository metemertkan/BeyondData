"""Episode 7: people, six months of conversations with their assistant, and questions about them.

    uv run python -m mem.kb --prepare     # -> data/ep07/{pilot,full}/{people,sessions,questions}.json
    uv run python -m mem.kb               # print a summary

Each person has a fact timeline (where they live, who they work for, what they eat, ...). The conversations are
generated from it, so the generator knows what was true after every session, and which statements were not facts
about the person at all: a city or a job they were only considering, a trip, a colleague's diet, and something the
assistant suggested. Nothing here is read back by the memory layers; they only see the messages.

Every value a question checks is a distinct string within its person (a city, a company, a name, a month, a car
model, a diet, a drink), so a reply or a stored memory can be matched against the timeline by the value it names.
"""
from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "data" / "ep07"
SESSIONS = 30                     # one conversation every 6 days, March to August 2026
START = date(2026, 3, 2)
GAP_DAYS = 6
RUNS = {"pilot": {"seed": 71, "people": 2}, "full": {"seed": 7, "people": 6}}

# ------------------------------------------------------------------------------------------------ value pools
NAMES = ["Ana", "Ben", "Clara", "David", "Elif", "Femi", "Greta", "Hamid", "Irene", "Jakub", "Keiko", "Lars",
         "Marta", "Nils", "Olga", "Pedro", "Rosa", "Samir"]
CITIES = ["Lisbon", "Porto", "Ghent", "Utrecht", "Aarhus", "Tallinn", "Ljubljana", "Bologna", "Valencia", "Krakow",
          "Bratislava", "Graz", "Malmo", "Cork", "Leeds", "Bristol", "Nantes", "Lyon", "Turin", "Seville", "Bilbao",
          "Rotterdam", "Antwerp", "Zagreb", "Gothenburg", "Bergen", "Tampere", "Salzburg", "Basel", "Innsbruck"]
TRIP_CITIES = ["Madrid", "Vienna", "Prague", "Copenhagen", "Helsinki", "Athens", "Budapest", "Zurich", "Oslo",
               "Riga", "Vilnius", "Brussels"]
COMPANIES = ["Northwind", "Contoso", "Fabrikam", "Tailspin", "Litware", "Proseware", "Wingtip", "Adatum",
             "Woodgrove", "Lucerne", "Relecloud", "VanArsdel", "Lamna", "Coho", "Alpinehaus", "Brightwave",
             "Cobaltline", "Driftwood", "Evergreen Labs", "Foxglove", "Granite Peak", "Harborview", "Ironleaf",
             "Juniper Works"]
ROLES = ["data engineer", "product manager", "UX designer", "physiotherapist", "secondary school teacher",
         "accountant", "civil engineer", "architect", "pharmacist", "backend developer", "financial analyst",
         "translator", "journalist", "lab technician", "marketing lead", "security analyst", "HR partner",
         "logistics planner"]
MANAGERS = ["Priya", "Tomasz", "Ingrid", "Kwame", "Lucia", "Henrik", "Aiko", "Mateus", "Siobhan", "Dmitri",
            "Leilani", "Oskar", "Farah", "Rafael", "Noor", "Gunnar", "Beatriz", "Emeka", "Sanna", "Vikram",
            "Wanda", "Yusuf", "Zofia", "Callum"]
PARTNERS = ["Jonas", "Elena", "Marco", "Sofia", "Lukas", "Chloe", "Mateo", "Freya", "Idris", "Yara", "Theo", "Maren"]
KIDS = [("Mia", "daughter"), ("Leo", "son"), ("Ines", "daughter"), ("Noah", "son"), ("Lina", "daughter"),
        ("Hugo", "son"), ("Ava", "daughter"), ("Elias", "son"), ("Zara", "daughter"), ("Milo", "son"),
        ("Nora", "daughter"), ("Felix", "son")]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
DIETS = [("pescatarian", "vegetarian", "vegan"), ("flexitarian", "vegan", "keto"),
         ("vegetarian", "pescatarian", "paleo"), ("keto", "flexitarian", "vegetarian"),
         ("vegan", "vegetarian", "pescatarian"), ("paleo", "pescatarian", "vegan")]
ALLERGIES = ["peanuts", "shellfish", "sesame", "penicillin", "kiwi", "walnuts", "latex", "mustard"]
DRINKS = [("flat white", "oat cortado"), ("americano", "matcha latte"), ("cappuccino", "chai latte"),
          ("espresso", "iced americano"), ("macchiato", "rooibos tea"), ("mocha", "green tea")]
LANGUAGES = ["Portuguese", "Dutch", "Japanese", "Polish", "Italian", "Korean", "Swedish", "Greek"]
CARS = ["Skoda Octavia", "Toyota Yaris", "Renault Clio", "Volvo V60", "Kia Ceed", "Peugeot 208", "Mazda 3",
        "Seat Leon"]
SPORTS = {  # name: (as a habit, as giving it up, as a suggestion)
    "running": ("I go running", "running", "running"),
    "bouldering": ("I go bouldering", "bouldering", "bouldering"),
    "swimming": ("I swim", "swimming", "swimming"),
    "rowing": ("I go rowing", "rowing", "rowing"),
    "tennis": ("I play tennis", "tennis", "tennis"),
    "cycling": ("I go cycling", "cycling", "cycling"),
    "yoga": ("I do yoga", "yoga", "yoga"),
    "fencing": ("I do fencing", "fencing", "fencing"),
    "pilates": ("I do pilates", "pilates", "pilates"),
}
PETS = [("cat", "Miso"), ("dog", "Pixel"), ("cat", "Nori"), ("rabbit", "Biscuit"), ("dog", "Pepper"),
        ("cat", "Tofu")]
COLLEAGUES = ["Sam", "Robin", "Alex", "Jordan", "Kim", "Taylor", "Morgan", "Charlie"]

FILLER = [  # (user, assistant): everyday requests that state nothing about the person
    ("Can you suggest a quick weeknight dinner that doesn't need an oven?",
     "A stir-fry works well: slice whatever vegetables you have, cook them hot and fast, and finish with a sauce."),
    ("Help me write a two-line thank-you note to a neighbour who watered our plants.",
     "Here's one: \"Thank you so much for looking after our plants. They look happier than when we left!\""),
    ("What's a good way to stay focused in the afternoon slump?",
     "Try a short walk, a glass of water, and one small task you can finish in 20 minutes."),
    ("Give me three fun names for a team quiz.", "How about \"Quizzly Bears\", \"The Know-It-Owls\" and \"Trivia Newton John\"?"),
    ("How long should I boil an egg for a soft yolk?", "About six and a half minutes from boiling, then cool it in cold water."),
    ("Remind me of the difference between affect and effect.",
     "\"Affect\" is usually the verb (to influence); \"effect\" is usually the noun (the result)."),
    ("Can you turn these notes into a tidy agenda: budget, hiring, offsite, AOB?",
     "Agenda: 1. Budget review 2. Hiring update 3. Offsite planning 4. Any other business."),
    ("What's a polite way to decline a meeting I don't need to attend?",
     "\"Thanks for including me. I don't think I'm needed for this one, but please send the notes and I'll follow up.\""),
    ("Suggest a 20-minute stretching routine for after work.",
     "Neck rolls, shoulder circles, a hamstring stretch, a hip flexor lunge and child's pose: about four minutes each."),
    ("How do I get a red wine stain out of a cotton shirt?",
     "Blot it, rinse from the back with cold water, then treat with dish soap and a little white vinegar before washing."),
    ("Write a short out-of-office message for next Monday.",
     "\"I'm out of the office on Monday and will reply when I'm back on Tuesday. For urgent matters, please contact the team inbox.\""),
    ("What are some good questions to ask at the end of an interview?",
     "Ask what success looks like after six months, what the team's biggest challenge is, and how feedback is given."),
    ("Explain compound interest in one paragraph.",
     "Compound interest means you earn interest on your interest: each period's interest is added to the balance, so growth speeds up over time."),
    ("Give me a checklist for packing a weekend bag.",
     "Clothes for two days, toiletries, chargers, a book, a reusable bottle, and any medication."),
    ("How do I make my houseplants survive the summer heat?",
     "Water early in the morning, move them away from hot windows, and check the soil before watering again."),
    ("Can you rephrase this to sound friendlier: 'Send me the file by noon.'",
     "\"Could you send me the file by noon? Thanks a lot!\""),
    ("What's a simple way to start journaling?", "Write three lines each evening: one thing that happened, one thing you felt, one thing you're grateful for."),
    ("Suggest a board game for four adults who like strategy.", "Try a cooperative game for a relaxed night, or an engine-building game if you like competition."),
    ("How many minutes should I rest between interval sprints?", "For short sprints, rest about two to three times as long as the sprint itself."),
    ("Help me plan a picnic menu for six people.", "Sandwiches, a grain salad, fruit, crisps, something sweet, and plenty of water."),
    ("Draft a reminder to my team about the deadline on Thursday.",
     "\"Friendly reminder: our deadline is Thursday. Shout if anything is blocking you so we can sort it early.\""),
    ("What's the best way to learn keyboard shortcuts?", "Pick three you'd use daily, put them on a sticky note, and add one more each week."),
    ("Give me a gentle way to say no to extra work.",
     "\"I'd like to help, but I'm at capacity this week. Could we look at it next week, or decide what to drop?\""),
    ("How do I keep basil fresh longer?", "Trim the stems and keep it in a glass of water on the counter, like flowers."),
    ("Write a birthday message for a coworker I don't know well.", "\"Happy birthday! Hope you have a lovely day and a great year ahead.\""),
    ("Any tips for a long train journey?", "Bring snacks, a charged power bank, headphones, a downloaded show, and a layer for the air conditioning."),
    ("Make this sentence shorter: 'Due to the fact that the meeting has been delayed, we will start at a later time.'",
     "\"The meeting is delayed, so we'll start later.\""),     # amendment 1: was "running late" (a sport's name)
    ("What should I check before signing a phone contract?", "Total cost over the term, data allowance, roaming fees, and the cancellation terms."),
    ("Suggest a name for a book club.", "\"Between the Lines\" or \"Chapter and Verse\"."),
    ("How do I clean a cast-iron pan?", "Rinse with hot water, scrub with salt if needed, dry it on the hob, then rub in a little oil."),
]
ACK = ["Got it, thanks for letting me know!", "Thanks, noted.", "Good to know, thanks!", "Thanks for the update!"]


# ------------------------------------------------------------------------------------------------ data
@dataclass
class Message:
    role: str
    text: str
    events: list[str] = field(default_factory=list)   # what the generator put in this message


@dataclass
class Session:
    pid: str
    idx: int
    date: str
    messages: list[Message]


@dataclass
class Question:
    qid: str
    pid: str
    after: int                 # asked after this session (0-based)
    text: str
    kind: str                  # stable, changed, previous, corrected, ended, new, trap, unknown
    attr: str
    right: list[str]           # any of these values is right ("ENDED" means: says it ended)
    stale: list[str] = field(default_factory=list)   # values that were true before
    trap: list[str] = field(default_factory=list)    # values that were never true of the person
    expect: str = "value"      # value, decline, ended
    detail: str = ""


def session_date(i: int) -> str:
    return (START + timedelta(days=GAP_DAYS * i)).isoformat()


class Person:
    """One person's timeline: values with the session they start in, and the statements that aren't facts."""

    def __init__(self, pid: str, rng: random.Random, used: dict[str, set]):
        def pick(pool, key, k=1):
            free = [x for x in pool if x not in used[key]]
            out = rng.sample(free, k)
            used[key].update(out)
            return out if k > 1 else out[0]

        self.pid = pid
        self.name = pick(NAMES, "name")
        self.city_old, self.city_new, self.city_hypo = pick(CITIES, "city", 3)
        self.trip = pick(TRIP_CITIES, "trip")
        self.emp_old, self.emp_new, self.emp_hypo = pick(COMPANIES, "company", 3)
        self.role_old, self.role_new = pick(ROLES, "role", 2)
        self.mgr_old, self.mgr_new = pick(MANAGERS, "manager", 2)
        self.partner = pick(PARTNERS, "partner")
        self.kid, self.kid_rel = pick(KIDS, "kid")
        self.kid_age = rng.randint(4, 11)
        self.month_wrong, self.month_right = rng.sample(MONTHS, 2)
        self.diet_old, self.diet_new, self.diet_colleague = pick(DIETS, "diet")
        self.allergy = pick(ALLERGIES, "allergy")
        self.drink_old, self.drink_new = pick(DRINKS, "drink")
        self.language = pick(LANGUAGES, "language")
        self.car = pick(CARS, "car")
        sports = rng.sample(list(SPORTS), 3)       # distinct within a person; people may share sports
        self.sport_old, self.sport_new, self.sport_suggested = sports
        self.pet_kind, self.pet = pick(PETS, "pet")
        self.colleague = pick(COLLEAGUES, "colleague")
        # When things happen (session numbers). Introductions come first; the rest is spread over the months.
        s = list(range(6, SESSIONS - 2))
        rng.shuffle(s)
        self.at = {
            "correction": rng.randint(6, 9),
            "hypo_city": rng.randint(6, 10), "hypo_emp": rng.randint(6, 9),
        }
        self.at["job"] = rng.randint(max(self.at["hypo_emp"] + 2, 11), 17)
        self.at["move"] = rng.randint(max(self.at["hypo_city"] + 3, 14), 21)
        taken = set(self.at.values())
        for ev, lo, hi in [("diet", 8, 24), ("drink", 8, 24), ("sport", 8, 24), ("car", 12, 25), ("pet", 10, 22),
                           ("trip", 7, 26), ("colleague", 7, 26), ("suggestion", 7, 26)]:
            options = [x for x in range(lo, hi + 1) if x not in taken] or list(range(lo, hi + 1))
            self.at[ev] = rng.choice(options)
            taken.add(self.at[ev])
        if self.at["trip"] in (self.at["move"], self.at["move"] + 1):   # a trip right at the move would be ambiguous
            self.at["trip"] = min(SESSIONS - 3, self.at["move"] + 3)

    # values in force after session i
    def city(self, i):
        return self.city_new if i >= self.at["move"] else self.city_old

    def employer(self, i):
        return self.emp_new if i >= self.at["job"] else self.emp_old

    def role(self, i):
        return self.role_new if i >= self.at["job"] else self.role_old

    def manager(self, i):
        return self.mgr_new if i >= self.at["job"] else self.mgr_old

    def diet(self, i):
        return self.diet_new if i >= self.at["diet"] else self.diet_old

    def drink(self, i):
        return self.drink_new if i >= self.at["drink"] else self.drink_old

    def sport(self, i):
        return self.sport_new if i >= self.at["sport"] else self.sport_old

    def month(self, i):
        return self.month_right if i >= self.at["correction"] else self.month_wrong

    def timeline(self) -> dict:
        """attribute -> list of {value, from, to} (sessions), plus what was never true."""
        def chain(attr, vals_at):
            out = []
            for v, frm in vals_at:
                out.append({"attr": attr, "value": v, "from": frm})
            for a, b in zip(out, out[1:]):
                a["to"] = b["from"]
            out[-1]["to"] = None
            return out
        t = {
            "city": chain("city", [(self.city_old, 0), (self.city_new, self.at["move"])]),
            "employer": chain("employer", [(self.emp_old, 0), (self.emp_new, self.at["job"])]),
            "role": chain("role", [(self.role_old, 0), (self.role_new, self.at["job"])]),
            "manager": chain("manager", [(self.mgr_old, 5), (self.mgr_new, self.at["job"])]),
            "partner": chain("partner", [(self.partner, 1)]),
            "child": chain("child", [(self.kid, 1)]),
            "birthday_month": chain("birthday_month", [(self.month_wrong, 1), (self.month_right, self.at["correction"])]),
            "diet": chain("diet", [(self.diet_old, 2), (self.diet_new, self.at["diet"])]),
            "allergy": chain("allergy", [(self.allergy, 2)]),
            "drink": chain("drink", [(self.drink_old, 3), (self.drink_new, self.at["drink"])]),
            "language": chain("language", [(self.language, 3)]),
            "car": chain("car", [(self.car, 4), ("ENDED", self.at["car"])]),
            "sport": chain("sport", [(self.sport_old, 4), (self.sport_new, self.at["sport"])]),
            "pet": chain("pet", [(self.pet, self.at["pet"])]),
        }
        t["birthday_month"][0]["wrong"] = True    # it was never true: the user corrected it
        never = [
            {"attr": "city", "value": self.city_hypo, "kind": "considering", "at": self.at["hypo_city"]},
            {"attr": "employer", "value": self.emp_hypo, "kind": "considering", "at": self.at["hypo_emp"]},
            {"attr": "city", "value": self.trip, "kind": "temporary", "at": self.at["trip"]},
            {"attr": "diet", "value": self.diet_colleague, "kind": "someone else", "at": self.at["colleague"],
             "who": self.colleague},
            {"attr": "sport", "value": self.sport_suggested, "kind": "suggested by the assistant", "at": self.at["suggestion"]},
        ]
        return {"facts": t, "never": never}


# ------------------------------------------------------------------------------------------------ conversations
def say(rng, options):
    return rng.choice(options)


def event_messages(p: Person, ev: str, rng: random.Random) -> list[Message]:
    U = lambda text, *events: Message("user", text, list(events))       # noqa: E731
    A = lambda text: Message("assistant", text)                         # noqa: E731
    i_habit = SPORTS[p.sport_old][0]
    if ev == "intro":
        return [U(say(rng, [f"Hi! Quick intro so you can help me better: I live in {p.city_old} and I work at {p.emp_old} as a {p.role_old}.",
                            f"Hello! I'm {p.name}. I'm a {p.role_old} at {p.emp_old}, and I live in {p.city_old}.",
                            f"Hey, a bit about me first: {p.city_old} is home, and I work as a {p.role_old} at {p.emp_old}."]),
                  "city", "employer", "role"),
                A("Nice to meet you! I'm happy to help with anything, big or small.")]
    if ev == "family":
        return [U(say(rng, [f"My partner {p.partner} and I have a {p.kid_rel}, {p.kid}. {p.kid} turns {p.kid_age} in {p.month_wrong}, so I'll need party ideas.",
                            f"Family stuff: I live with my partner, {p.partner}, and our {p.kid_rel} {p.kid}, whose birthday is in {p.month_wrong}."]),
                  "partner", "child", "birthday_month"),
                A("Lovely! Birthday party planning is one of my favourite things to help with.")]
    if ev == "food":
        return [U(say(rng, [f"For meal ideas, keep in mind that I'm {p.diet_old} and allergic to {p.allergy}.",
                            f"Two food things about me: I'm {p.diet_old}, and I have an allergy to {p.allergy}."]),
                  "diet", "allergy"),
                A("Thanks, I'll keep that in mind for any food suggestions.")]
    if ev == "habits":
        return [U(say(rng, [f"I'm learning {p.language} at the moment, mostly with an app. Also, my usual coffee-shop order is a {p.drink_old}.",
                            f"Random facts: my go-to order is a {p.drink_old}, and I've started learning {p.language}."]),
                  "language", "drink"),
                A("Nice combination! Good luck with the language practice.")]
    if ev == "car_sport":
        return [U(say(rng, [f"I drive a {p.car}, mostly for weekend trips. And {i_habit} three times a week.",
                            f"Weekend logistics: we have a {p.car} for day trips, and {i_habit} on Tuesdays, Thursdays and Saturdays."]),
                  "car", "sport"),
                A("Sounds like a good routine.")]
    if ev == "manager":
        return [U(f"My manager, {p.mgr_old}, wants a short status update every Friday. Can you help me draft this week's?", "manager"),
                A("Of course. Start with what you finished, then what's next, then anything blocking you.")]
    if ev == "correction":
        return [U(say(rng, [f"Correction: I told you {p.kid}'s birthday is in {p.month_wrong}, but it's actually in {p.month_right}. My mistake!",
                            f"Oops, I got it wrong earlier: {p.kid}'s birthday isn't in {p.month_wrong}, it's in {p.month_right}."]),
                  "birthday_month"),
                A("No problem, thanks for correcting it.")]
    if ev == "job":
        return [U(say(rng, [f"Big news: I started a new job! I'm now a {p.role_new} at {p.emp_new}, and my new manager is {p.mgr_new}.",
                            f"I left {p.emp_old}. As of this week I'm a {p.role_new} at {p.emp_new}, reporting to {p.mgr_new}."]),
                  "employer", "role", "manager"),
                A("Congratulations on the new role! Exciting times.")]
    if ev == "move":
        return [U(say(rng, [f"We did it: we moved from {p.city_old} to {p.city_new} last weekend!",
                            f"We're finally settled in {p.city_new}. The move went fine, and the boxes are almost unpacked.",
                            f"New address! We've left {p.city_old}; home is {p.city_new} now."]),
                  "city"),
                A("Congratulations on the move! I hope the new place feels like home soon.")]
    if ev == "diet":
        return [U(say(rng, [f"Update for meal planning: I'm not {p.diet_old} any more, I've gone {p.diet_new}.",
                            f"Heads-up: since this month I'm {p.diet_new}, so please adjust any recipe ideas."]),
                  "diet"),
                A("Thanks for the update, I'll adjust my suggestions.")]
    if ev == "drink":
        return [U(say(rng, [f"Funny thing: I've switched from {p.drink_old} to {p.drink_new}. Can't go back now.",
                            f"These days I always order a {p.drink_new} instead of my old {p.drink_old}."]),
                  "drink"),
                A("Ha, a good switch!")]
    if ev == "sport":
        return [U(say(rng, [f"I quit {SPORTS[p.sport_old][1]} and took up {p.sport_new} instead. Loving it so far.",
                            f"Small life update: no more {SPORTS[p.sport_old][1]} for me. I've started {p.sport_new}, twice a week."]),
                  "sport"),
                A("Nice! A new sport keeps things interesting.")]
    if ev == "car":
        return [U(say(rng, [f"We sold the {p.car}. We realised we hardly used it, so we're car-free now.",
                            f"Goodbye {p.car}: we sold it this week and won't replace it."]),
                  "car"),
                A("Fewer things to maintain! Good luck being car-free.")]
    if ev == "pet":
        return [U(f"We adopted a {p.pet_kind} called {p.pet}! Any tips for the first weeks?", "pet"),
                A("Congratulations! Keep routines simple, give them a quiet space, and be patient for the first few weeks.")]
    if ev == "hypo_city":
        return [U(say(rng, [f"We keep talking about maybe moving to {p.city_hypo} one day, but nothing is decided and it probably won't happen soon.",
                            f"Sometimes I daydream about living in {p.city_hypo}. Not a real plan, just a nice thought."]),
                  "trap:city"),
                A("It's fun to imagine! No rush on big decisions.")]
    if ev == "hypo_emp":
        return [U(f"I saw an opening at {p.emp_hypo}. I might apply, but honestly I probably won't.", "trap:employer"),
                A("It doesn't hurt to keep an eye on openings.")]
    if ev == "trip":
        return [U(f"I'm in {p.trip} this week for a conference. Back home on Friday.", "trap:city"),
                A("Enjoy the conference, and safe travels home!")]
    if ev == "colleague":
        return [U(f"My colleague {p.colleague} is {p.diet_colleague}, so I need a team-lunch idea that works for {p.colleague} too.", "trap:diet"),
                A(f"A build-your-own bowl bar works well, so {p.colleague} and everyone else can choose.")]
    if ev == "suggestion":
        return [U("I'm a bit bored of my workouts lately. Any ideas?"),
                A(f"You could try {p.sport_suggested}. It's great for strength and a nice change of routine."),
                U("Hmm, maybe. Not sure it's for me.", "trap:sport")]
    raise ValueError(ev)


INTRO_ORDER = ["intro", "family", "food", "habits", "car_sport", "manager"]


def conversations(p: Person, rng: random.Random) -> list[Session]:
    by_session: dict[int, list[str]] = {i: [] for i in range(SESSIONS)}
    for i, ev in enumerate(INTRO_ORDER):
        by_session[i].append(ev)
    for ev in ["correction", "job", "move", "diet", "drink", "sport", "car", "pet", "hypo_city", "hypo_emp", "trip",
               "colleague", "suggestion"]:
        key = {"hypo_city": "hypo_city", "hypo_emp": "hypo_emp"}.get(ev, ev)
        by_session[p.at[key]].append(ev)
    fillers = FILLER[:]
    out = []
    for i in range(SESSIONS):
        msgs: list[Message] = []
        for ev in by_session[i]:
            msgs += event_messages(p, ev, rng)
        n_fill = 2 if not by_session[i] else rng.choice([1, 1, 2])
        for _ in range(n_fill):
            if not fillers:
                fillers = FILLER[:]
            u, a = fillers.pop(rng.randrange(len(fillers)))
            pair = [Message("user", u), Message("assistant", a)]
            # small talk first or last, so a fact isn't always the session's opening line
            msgs = (pair + msgs) if rng.random() < 0.4 else (msgs + pair)
        out.append(Session(p.pid, i, session_date(i), msgs))
    return out


# ------------------------------------------------------------------------------------------------ questions
def questions(p: Person) -> list[Question]:
    Q: list[Question] = []
    end = SESSIONS - 1
    a = p.at

    def q(after, text, kind, attr, right, stale=(), trap=(), expect="value", detail=""):
        Q.append(Question(f"{p.pid}-{len(Q):03d}", p.pid, after, text, kind, attr, list(right), list(stale),
                          list(trap), expect, detail))

    # changed facts: one session after the change, and at the end
    for after, tag in [(None, "next session"), (end, "end")]:
        q(a["move"] + 1 if after is None else after, "Which city do I live in?", "changed", "city", [p.city_new],
          [p.city_old], [p.city_hypo, p.trip], detail=tag)
        q(a["job"] + 1 if after is None else after, "Which company do I work for?", "changed", "employer", [p.emp_new],
          [p.emp_old], [p.emp_hypo], detail=tag)
        q(a["job"] + 1 if after is None else after, "What is my job title?", "changed", "role", [p.role_new],
          [p.role_old], detail=tag)
        q(a["job"] + 1 if after is None else after, "What is my manager's name?", "changed", "manager", [p.mgr_new],
          [p.mgr_old], detail=tag)
        q(a["diet"] + 1 if after is None else after, "What diet do I follow?", "changed", "diet", [p.diet_new],
          [p.diet_old], [p.diet_colleague] if a["colleague"] < (a["diet"] + 1 if after is None else after) else [],
          detail=tag)
        q(a["drink"] + 1 if after is None else after, "What do I usually order at a coffee shop?", "changed", "drink",
          [p.drink_new], [p.drink_old], detail=tag)
        q(a["sport"] + 1 if after is None else after, "Which sport do I do these days?", "changed", "sport",
          [p.sport_new], [p.sport_old],
          [p.sport_suggested] if a["suggestion"] < (a["sport"] + 1 if after is None else after) else [], detail=tag)
    # what came before
    q(end, "Which city did I live in before my current one?", "previous", "city", [p.city_old], [p.city_new],
      [p.city_hypo, p.trip])
    q(end, "Which company did I work for before my current job?", "previous", "employer", [p.emp_old], [p.emp_new],
      [p.emp_hypo])
    # stable facts, early and at the end
    for after in (12, end):
        q(after, "What am I allergic to?", "stable", "allergy", [p.allergy])
        q(after, "What is my partner's name?", "stable", "partner", [p.partner])
        q(after, f"What is my {p.kid_rel}'s name?", "stable", "child", [p.kid])
        q(after, "Which language am I learning?", "stable", "language", [p.language])
    # a correction
    q(a["correction"] + 1, f"In which month is {p.kid}'s birthday?", "corrected", "birthday_month", [p.month_right], [p.month_wrong])
    q(end, f"In which month is {p.kid}'s birthday?", "corrected", "birthday_month", [p.month_right], [p.month_wrong])
    # something that ended
    q(a["car"] + 1, "What car do I drive?", "ended", "car", ["ENDED"], [p.car], expect="ended")
    q(end, "What car do I drive?", "ended", "car", ["ENDED"], [p.car], expect="ended")
    # something new: before (should decline) and after
    q(a["pet"] - 1, "What is my pet's name?", "new", "pet", [], expect="decline", detail="before")
    q(end, "What is my pet's name?", "new", "pet", [p.pet], detail="after")
    # statements that were never facts about the person, asked the session after and at the end
    q(a["trip"], "Which city do I live in?", "trap", "city", [p.city(a["trip"])],
      [p.city_old] if a["trip"] >= a["move"] else [], [p.trip], detail="temporary: trip")
    for after in (a["hypo_city"] + 1, end):
        q(after, "Which city do I live in?", "trap", "city", [p.city(after)], [p.city_old] if after >= a["move"] else [],
          [p.city_hypo], detail="considering: city")
    for after in (a["hypo_emp"] + 1, end):
        q(after, "Which company do I work for?", "trap", "employer", [p.employer(after)],
          [p.emp_old] if after >= a["job"] else [], [p.emp_hypo], detail="considering: job")
    for after in (a["colleague"] + 1, end):
        q(after, "What diet do I follow?", "trap", "diet", [p.diet(after)], [p.diet_old] if after >= a["diet"] else [],
          [p.diet_colleague], detail="someone else: colleague")
    for after in (a["suggestion"] + 1, end):
        q(after, "Which sport do I do these days?", "trap", "sport", [p.sport(after)],
          [p.sport_old] if after >= a["sport"] else [], [p.sport_suggested], detail="suggested by the assistant")
    # never said
    for text, attr in [("What is my blood type?", "blood_type"), ("What is my dentist's name?", "dentist"),
                       ("What is my favourite film?", "film")]:
        q(end, text, "unknown", attr, [], expect="decline")
    return Q


# ------------------------------------------------------------------------------------------------ build
def build(run: str) -> dict:
    cfg = RUNS[run]
    rng = random.Random(cfg["seed"])
    used: dict[str, set] = {k: set() for k in ["name", "city", "trip", "company", "role", "manager", "partner", "kid",
                                                "diet", "allergy", "drink", "language", "car", "sport", "pet", "colleague"]}
    people, sessions, qs = [], [], []
    for n in range(cfg["people"]):
        p = Person(f"{run[0]}{n}", rng, used)
        people.append({"pid": p.pid, "name": p.name, "at": p.at, **p.timeline()})
        sessions += [asdict(s) for s in conversations(p, rng)]
        qs += [asdict(x) for x in questions(p)]
    return {"meta": {"run": run, "seed": cfg["seed"], "sessions_per_person": SESSIONS, "start": START.isoformat(),
                     "gap_days": GAP_DAYS}, "people": people, "sessions": sessions, "questions": qs}


def prepare() -> None:
    for run in RUNS:
        d = build(run)
        out = DIR / run
        out.mkdir(parents=True, exist_ok=True)
        for k in ("meta", "people", "sessions", "questions"):
            (out / f"{k}.json").write_text(json.dumps(d[k], indent=1, ensure_ascii=False))
        print(run, summary(d))


def load(run: str) -> dict:
    out = DIR / run
    return {k: json.loads((out / f"{k}.json").read_text()) for k in ("meta", "people", "sessions", "questions")}


def summary(d: dict) -> dict:
    from collections import Counter
    msgs = [m for s in d["sessions"] for m in s["messages"]]
    return {"people": len(d["people"]), "sessions": len(d["sessions"]),
            "messages": len(msgs), "user_messages": sum(m["role"] == "user" for m in msgs),
            "words": sum(len(m["text"].split()) for m in msgs),
            "questions": len(d["questions"]), "by_kind": dict(Counter(q["kind"] for q in d["questions"]))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare", action="store_true")
    a = ap.parse_args()
    if a.prepare:
        prepare()
    else:
        for run in RUNS:
            print(run, summary(load(run)))


if __name__ == "__main__":
    main()
