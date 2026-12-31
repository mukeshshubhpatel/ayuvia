"""How each AYUVIA medicine (named by its Indian / INN name) is named in US and chemistry sources.

India uses INNs (paracetamol, salbutamol); US sources use USANs (acetaminophen, albuterol), and US
labels name the salt (metformin hydrochloride). Matching is done on the base ingredient set, so
"amoxicillin and clavulanate potassium" matches amoxicillin + clavulanate.
"""
import re
from dataclasses import dataclass

# Salt and hydrate words removed before comparing ingredient names.
SALT_WORDS = {
    "hydrochloride", "hcl", "dihydrochloride", "sodium", "potassium", "calcium", "magnesium", "besylate", "besilate",
    "sulfate", "sulphate", "maleate", "mesylate", "mesilate", "tartrate", "succinate", "fumarate", "hyclate",
    "monohydrate", "dihydrate", "trihydrate", "hemihydrate", "anhydrous", "citrate", "acetate", "phosphate", "bromide",
    "medoxomil", "bisulfate", "hydrobromide", "disodium", "monosodium", "trometamol", "tromethamine", "lysine",
    "arginine", "chloride", "bitartrate", "malate", "palmitate", "propionate", "valerate", "xinafoate", "salt",
}


def base_name(name: str) -> str:
    words = [w for w in re.split(r"[^a-z0-9]+", name.lower()) if w and w not in SALT_WORDS]
    return " ".join(words)


def ingredient_set(generic: str) -> frozenset[str]:
    """'AMOXICILLIN AND CLAVULANATE POTASSIUM' -> {'amoxicillin', 'clavulanate'}."""
    parts = re.split(r"\s+and\s+|\s*/\s*|\s*,\s*|\s*\+\s*", generic.lower().strip())
    return frozenset(b for b in (base_name(p) for p in parts) if b)


@dataclass(frozen=True)
class Names:
    us_ingredients: tuple[str, ...]          # US (USAN) ingredient names, base form
    rxnorm_name: str                         # name to look up in RxNorm
    chemical: tuple[str, ...] = ()           # PubChem lookups, one per ingredient
    us_marketed: bool = True                 # False: not approved in the US, skip FDA / DailyMed
    notes: str = ""

    @property
    def us_set(self) -> frozenset[str]:
        return frozenset(base_name(n) for n in self.us_ingredients)


_OVERRIDES: dict[str, Names] = {
    "paracetamol": Names(("acetaminophen",), "acetaminophen", ("paracetamol",)),
    "aspirin": Names(("aspirin",), "aspirin", ("aspirin",)),
    "salbutamol": Names(("albuterol",), "albuterol", ("salbutamol",)),
    "amoxicillin-clavulanate": Names(("amoxicillin", "clavulanate"), "amoxicillin / clavulanate",
                                     ("amoxicillin", "clavulanic acid")),
    "artemether-lumefantrine": Names(("artemether", "lumefantrine"), "artemether / lumefantrine",
                                     ("artemether", "lumefantrine")),
    "ferrous-sulfate": Names(("ferrous",), "ferrous sulfate", ("ferrous sulfate",)),
    "levothyroxine": Names(("levothyroxine",), "levothyroxine", ("levothyroxine",)),
    "domperidone": Names(("domperidone",), "domperidone", ("domperidone",), us_marketed=False,
                         notes="Not approved in the United States."),
    "ors": Names((), "", (), us_marketed=False,
                 notes="Oral rehydration salts (WHO formula): a mixture, not a single compound."),
}


def names_for(slug: str) -> Names:
    if slug in _OVERRIDES:
        return _OVERRIDES[slug]
    plain = slug.replace("-", " ")
    return Names((plain,), plain, (plain,))
