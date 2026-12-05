"""Reference tables used by every Divine Planet module.

Every table here is a traditional convention. Where schools differ, the selected
convention is named in FORMULAS.md so a practitioner can audit or replace it.
Index conventions: signs 0=Aries..11=Pisces, nakshatras 0=Ashwini..26=Revati.
"""

SIGNS = [
    "Aries (Mesha)", "Taurus (Vrishabha)", "Gemini (Mithuna)",
    "Cancer (Karka)", "Leo (Simha)", "Virgo (Kanya)",
    "Libra (Tula)", "Scorpio (Vrischika)", "Sagittarius (Dhanu)",
    "Capricorn (Makara)", "Aquarius (Kumbha)", "Pisces (Meena)",
]
SIGN_SHORT = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]

NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha",
    "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha",
    "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati",
]
NAK_SPAN = 360.0 / 27.0

DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = dict(zip(DASHA_ORDER, [7, 20, 6, 10, 7, 18, 16, 19, 17]))
NAK_LORDS = [DASHA_ORDER[i % 9] for i in range(27)]
YEAR_DAYS = 365.25

GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
GRAHA_ABBR = {"Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju",
              "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}
SEVEN = GRAHAS[:7]

SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
              "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]

# ---------------------------------------------------------------- dignities
# Exaltation sign and deep-exaltation degree (BPHS). Debilitation is the opposite sign.
EXALTATION = {"Sun": (0, 10), "Moon": (1, 3), "Mars": (9, 28), "Mercury": (5, 15),
              "Jupiter": (3, 5), "Venus": (11, 27), "Saturn": (6, 20)}
# Moolatrikona sign and degree range (BPHS).
MOOLATRIKONA = {"Sun": (4, 0, 20), "Moon": (1, 3, 30), "Mars": (0, 0, 12),
                "Mercury": (5, 15, 20), "Jupiter": (8, 0, 10), "Venus": (6, 0, 15),
                "Saturn": (10, 0, 20)}
OWN_SIGNS = {"Sun": [4], "Moon": [3], "Mars": [0, 7], "Mercury": [2, 5],
             "Jupiter": [8, 11], "Venus": [1, 6], "Saturn": [9, 10]}
# Combustion orbs in degrees from the Sun (Surya Siddhanta values commonly used).
COMBUSTION_ORB = {"Moon": 12, "Mars": 17, "Mercury": 14, "Jupiter": 11, "Venus": 10, "Saturn": 15}
COMBUSTION_ORB_RETRO = {"Mercury": 12, "Venus": 8}

# Natural (naisargika) relationships — BPHS.
NATURAL_FRIENDS = {
    "Sun": {"Moon", "Mars", "Jupiter"}, "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"}, "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"}, "Venus": {"Mercury", "Saturn"},
    "Saturn": {"Mercury", "Venus"},
}
NATURAL_ENEMIES = {
    "Sun": {"Venus", "Saturn"}, "Moon": set(), "Mars": {"Mercury"},
    "Mercury": {"Moon"}, "Jupiter": {"Mercury", "Venus"},
    "Venus": {"Sun", "Moon"}, "Saturn": {"Sun", "Moon", "Mars"},
}

# ---------------------------------------------------------------- Ashtakoota
# Varna by Moon sign: 0 Brahmin (water), 1 Kshatriya (fire), 2 Vaishya (earth), 3 Shudra (air).
VARNA_BY_SIGN = [1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0]
VARNA_NAMES = ["Brahmin", "Kshatriya", "Vaishya", "Shudra"]

# Vashya: five classes. Sagittarius and Capricorn are split at 15 degrees in vashya_class().
VASHYA_NAMES = ["Chatushpada", "Manava", "Jalachara", "Vanachara", "Keeta"]
VASHYA_CLASS = [0, 0, 1, 2, 3, 1, 1, 4, None, None, 1, 2]
# Widely used symmetric 5-class table (rows/cols in VASHYA_NAMES order).
VASHYA_MATRIX = [
    [2, 1, 1, 0.5, 1],
    [1, 2, 0.5, 0, 1],
    [1, 0.5, 2, 1, 1],
    [0.5, 0, 1, 2, 0],
    [1, 1, 1, 0, 2],
]

TARA_NAMES = ["Janma", "Sampat", "Vipat", "Kshema", "Pratyak", "Sadhana", "Naidhana", "Mitra", "Parama Mitra"]
TARA_FAVOURABLE = {1, 2, 4, 6, 8, 9}

FRIEND_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
# Graha Maitri points; symmetric. Both friends 5, friend+neutral 4, both neutral 3,
# friend+enemy 1, neutral+enemy 0.5, both enemies 0.
FRIENDSHIP = [
    [5, 5, 5, 4, 5, 0, 0],
    [5, 5, 4, 1, 4, .5, .5],
    [5, 4, 5, .5, 5, 3, .5],
    [4, 1, .5, 5, .5, 5, 4],
    [5, 4, 5, .5, 5, .5, 3],
    [0, .5, 3, 5, .5, 5, 5],
    [0, .5, .5, 4, 3, 5, 5],
]

GANA = [
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya",
    "Deva", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya",
    "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa",
    "Manushya", "Manushya", "Deva",
]
GANA_INDEX = {"Deva": 0, "Manushya": 1, "Rakshasa": 2}
GANA_MATRIX = [[6, 5, 1], [6, 6, 0], [0, 0, 6]]  # rows = bride, cols = groom

# Nadi: nine nakshatras each.
NADI = [
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya",
]

YONI = [
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep",
    "Cat", "Rat", "Rat", "Cow", "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer",
    "Deer", "Dog", "Monkey", "Mongoose", "Monkey", "Lion", "Horse",
    "Lion", "Cow", "Elephant",
]
YONI_ORDER = ["Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat",
              "Cow", "Buffalo", "Tiger", "Deer", "Monkey", "Mongoose", "Lion"]
# Symmetric standard table. Sworn-enemy pairs score 0: Horse-Buffalo, Elephant-Lion,
# Sheep-Monkey, Serpent-Mongoose, Dog-Deer, Cat-Rat, Cow-Tiger.
YONI_MATRIX = [
    [4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1],
    [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],
    [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],
    [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],
    [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],
    [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],
    [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],
    [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],
    [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],
    [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],
    [3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],
    [3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],
    [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],
    [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4],
]
YONI_INDEX = {name: i for i, name in enumerate(YONI_ORDER)}

# ---------------------------------------------------------------- Panchang
TITHIS = [
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi",
    "Shukla Panchami", "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami",
    "Shukla Navami", "Shukla Dashami", "Shukla Ekadashi", "Shukla Dwadashi",
    "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi",
    "Krishna Panchami", "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami",
    "Krishna Navami", "Krishna Dashami", "Krishna Ekadashi", "Krishna Dwadashi",
    "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya",
]
YOGAS = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha",
    "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
]
MOVING_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]
FIXED_KARANAS = {0: "Kimstughna", 57: "Shakuni", 58: "Chatushpada", 59: "Naga"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
VARA_LORDS = {"Sunday": "Sun", "Monday": "Moon", "Tuesday": "Mars", "Wednesday": "Mercury",
              "Thursday": "Jupiter", "Friday": "Venus", "Saturday": "Saturn"}

# ---------------------------------------------------------------- Gochara (Phaladeepika ch. 26)
GOCHARA_GOOD = {
    "Sun": {3, 6, 10, 11}, "Moon": {1, 3, 6, 7, 10, 11}, "Mars": {3, 6, 11},
    "Mercury": {2, 4, 6, 8, 10, 11}, "Jupiter": {2, 5, 7, 9, 11},
    "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12}, "Saturn": {3, 6, 11},
    "Rahu": {3, 6, 11}, "Ketu": {3, 6, 11},
}
# Vedha: favourable house -> obstructing house (counted from natal Moon).
GOCHARA_VEDHA = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 5},
    "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 6, 12: 3},
    "Saturn": {3: 12, 6: 9, 11: 5},
    "Rahu": {3: 12, 6: 9, 11: 5}, "Ketu": {3: 12, 6: 9, 11: 5},
}
# No vedha between Sun-Saturn and Moon-Mercury (father-son pairs).
VEDHA_EXEMPT = {frozenset({"Sun", "Saturn"}), frozenset({"Moon", "Mercury"})}

# ---------------------------------------------------------------- significations
HOUSE_MEANINGS = {
    1: "self, body, vitality and temperament",
    2: "wealth, family, speech and food",
    3: "courage, siblings, communication and short journeys",
    4: "mother, home, property, vehicles and inner peace",
    5: "children, intellect, education, creativity and past merit",
    6: "debts, illness, rivals, service and competition",
    7: "spouse, partnerships and public dealings",
    8: "longevity, sudden events, inheritance and hidden matters",
    9: "fortune, father, dharma, teachers and long journeys",
    10: "career, status, authority and public action",
    11: "gains, income, elder siblings and fulfilment of desires",
    12: "expenses, losses, foreign lands, sleep and liberation",
}
HOUSE_SHORT = {1: "self", 2: "wealth & family", 3: "courage & siblings", 4: "home & mother",
               5: "children & intellect", 6: "rivals & health", 7: "marriage & partners",
               8: "longevity & sudden events", 9: "fortune & father", 10: "career",
               11: "gains", 12: "expenses & foreign lands"}
KARAKATVA = {
    "Sun": "authority, father, vitality, government and self-confidence",
    "Moon": "mind, emotions, mother, the public and comforts",
    "Mars": "energy, courage, siblings, land and conflict",
    "Mercury": "intellect, speech, trade, learning and analysis",
    "Jupiter": "wisdom, children, teachers, wealth and dharma",
    "Venus": "marriage, love, arts, luxury and vehicles",
    "Saturn": "discipline, labour, delays, endurance and longevity",
    "Rahu": "ambition, foreign matters, the unconventional and sudden rises",
    "Ketu": "detachment, spirituality, research and past karma",
}
NATURAL_BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}
NATURAL_MALEFICS = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}

KENDRA = {1, 4, 7, 10}
TRIKONA = {1, 5, 9}
DUSTHANA = {6, 8, 12}
UPACHAYA = {3, 6, 10, 11}

SIGN_NATURE = {
    0: "movable fire sign ruled by Mars", 1: "fixed earth sign ruled by Venus",
    2: "dual air sign ruled by Mercury", 3: "movable water sign ruled by the Moon",
    4: "fixed fire sign ruled by the Sun", 5: "dual earth sign ruled by Mercury",
    6: "movable air sign ruled by Venus", 7: "fixed water sign ruled by Mars",
    8: "dual fire sign ruled by Jupiter", 9: "movable earth sign ruled by Saturn",
    10: "fixed air sign ruled by Saturn", 11: "dual water sign ruled by Jupiter",
}
# Brief traditional associations (summarised from the classical sign descriptions).
SIGN_TRAITS = {
    0: "initiative, courage, quick decisions and a pioneering, competitive drive",
    1: "steadiness, patience, love of comfort and beauty, and practical persistence",
    2: "curiosity, adaptability, wit, and skill with words and trade",
    3: "sensitivity, protectiveness, strong family ties and an emotional memory",
    4: "dignity, generosity, leadership and a need for recognition",
    5: "precision, service, analysis and attention to detail and health",
    6: "balance, diplomacy, fairness and a talent for partnership",
    7: "intensity, determination, secrecy and capacity for deep research",
    8: "idealism, optimism, love of learning, dharma and travel",
    9: "ambition, discipline, responsibility and slow, sustained rise",
    10: "independence, humanitarian ideals, original thinking and group work",
    11: "compassion, imagination, spirituality and a receptive nature",
}
