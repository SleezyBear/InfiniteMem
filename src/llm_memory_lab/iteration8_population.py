"""Compose independent synthetic memory problems from authored event and question structures."""

from collections import Counter
from itertools import combinations
from random import Random

from .external_data import opaque
from .iteration8 import DISTRACTORS, materialize
from .store import Message

SEED = "iteration8-composition-v1"

# Each domain supplies a distinct decision and independently usable records. Combining
# slots changes the information requirement and the actual historical events stored.
DOMAINS = {
    "A": {
        "flood_response": (
            "flood response plan",
            (
                ("retreat", "Use the rising footpath once the road disappears."),
                ("trigger", "Start moving equipment when water reaches the red bollard."),
                ("transport", "Ivo will bring his high-bed truck."),
                ("isolation", "Disconnect the pump at its dry-wall switch."),
                ("check-in", "Check in with Meera on the blue radio channel."),
                ("medication", "Keep the cooler with its ice sleeve in a shallow tray."),
                ("animals", "Open the west pasture gate so the sheep can retreat."),
                ("traffic", "Barricade the low bridge at both ends."),
                ("storage", "Carry the archive crates to the granary loft."),
                ("shelter", "Get the side-hall key from the baker."),
                ("power", "Run the spare generator away from the loading door."),
                ("staffing", "Send both volunteers to the stair landing first."),
            ),
        ),
        "radio_launch": (
            "community radio launch",
            (
                ("identification", "Read the call letters after each hour chime."),
                ("distribution", "Mirror the stream on the library server."),
                ("weather", "Take the aerial down during lightning alerts."),
                ("recording", "Keep the interview backup on the black recorder."),
                ("guests", "Roya can cover the first guest slot."),
                ("licensing", "Clear the second theme with the composer."),
                ("monitoring", "Put headphones on the overnight technician."),
                ("news", "Wait for the local station before reading road closures."),
                ("soundproofing", "Hang the thick blanket over the east vent."),
                ("power", "Use the lower rack's surge protector."),
                ("support", "Leave the engineer's callback with the library desk."),
                ("cue", "Show the presenter three fingers before opening the microphone."),
            ),
        ),
        "mural_recovery": (
            "restoration handover",
            (
                ("reference", "Use the frame photograph taken before the heating failed."),
                ("pigment", "Open the numbered slate jar for the first colour wash."),
                ("test", "Try the solvent against the bottom corner under the rail."),
                ("approval", "Kavi must initial the sample card before work starts."),
                ("lighting", "Block the upper skylight during the colour match."),
                ("fixings", "Leave the copper pins in their existing holes."),
                ("inventory", "Log the fragments before lifting their supports."),
                ("scan", "Photograph the reverse using raking light."),
                ("handling", "Move the upper panel on its padded carrier."),
                ("drying", "Keep the interior fan on its lowest setting."),
                ("coverage", "Protect the narrow strip around the inscription."),
                ("handover", "Notify the owner through the conservator on duty."),
            ),
        ),
        "supplier_choice": (
            "supplier comparison",
            (
                ("lead time", "A maker who keeps stock can deliver by the first rain."),
                ("replacement", "The local yard stocks the shorter bearing."),
                ("transport", "The flatbed can only enter from the south road."),
                ("load", "The rafters carry one unit on either side of the join."),
                ("finish", "Use the gloss only on surfaces facing inward."),
                ("payment", "The co-op will reimburse a split invoice."),
                ("storage", "The forklift cannot leave the paved section."),
                ("warranty", "The trade desk needs a photo of the stamped plate."),
                ("contract", "Our permit expires on the last Friday of May."),
                ("installation", "Call the electrician before laying the track."),
                ("acceptance", "Run the old load cell against the certified block."),
                ("collection", "The machinist can leave the package at the cash office."),
            ),
        ),
        "lab_transfer": (
            "laboratory transfer",
            (
                ("separator", "The old wedge needs to stay under the vibration table."),
                ("sleeve", "Find the insulating cover in the shallow cabinet."),
                ("transport", "The stair trolley cannot be used on this specimen."),
                ("record", "Keep the handwritten observations with the tray."),
                ("recipient", "Sana can accept the delivery before dusk."),
                ("reference", "Use the photograph with the copper mark in view."),
                ("venting", "Keep the hood running during unpacking."),
                ("calibration", "Check the pointer with the empty holder first."),
                ("staffing", "Have a second witness present when opening the seal."),
                ("assembly", "Fit the spring with the bent tip upwards."),
                ("environment", "Let the block return to room temperature overnight."),
                ("storage", "Return the paper sleeves to the dry cupboard."),
            ),
        ),
        "market_setup": (
            "covered market setup",
            (
                ("barrier", "Leave the opening at the fish entrance clear."),
                ("water", "Buy ice from the stall next to the washroom."),
                ("stock", "Save the upper shelf for the replacement trays."),
                ("lighting", "Plug the receipt table lamp into the inner outlet."),
                ("volunteers", "Malik can relieve the west stall after lunch."),
                ("ticketing", "Mark presold boxes with a stripe of purple tape."),
                ("delivery", "Ask the driver to wait at the cobbled passage."),
                ("allergens", "Put the separate tongs in the linen-lined tub."),
                ("cleanup", "Collect the rain mats before taking the tent down."),
                ("weather", "Fasten the side covers if the pennants point north."),
                ("warming", "Move the second urn away from the cold wall."),
                ("payment", "Count the donations with the caretaker present."),
            ),
        ),
    },
    "B": {
        "wetland_survey": (
            "wetland survey",
            (
                ("route", "Walk around the square pond on its raised bank."),
                ("sampling", "Take sediment from the shade first."),
                ("equipment", "Keep the brass scoop in the padded compartment."),
                ("permit", "The warden signs the sheet beside the measuring post."),
                ("weather", "Leave the boards when the upper vent begins whistling."),
                ("observers", "Uma will cover the strip closest to the path."),
                ("logging", "Keep GPS readings in the green field book."),
                ("species", "Count occupied nests from the marked lookout."),
                ("boundaries", "The north transect ends at the broken stepping stone."),
                ("transport", "Leave the heavier cases at the ranger's door."),
                ("instruments", "Check the pressure probe against the shallow gauge."),
                ("safety", "Bring the long hook when crossing the outer ditch."),
            ),
        ),
        "theatre_relay": (
            "touring theatre handoff",
            (
                ("sound", "Connect the floor monitor to the taped socket."),
                ("repairs", "The short canvas panel needs a patch at the seam."),
                ("light", "Bring the blue lens instead of the colour mixer."),
                ("cues", "Hold the wing call until the second bell."),
                ("storage", "Lay the masks face up in the willow basket."),
                ("transport", "Wrap the bent frame separately from the rolled fabric."),
                ("payment", "Leave the receipts in the orange office envelope."),
                ("security", "Drop the cellar key beside the cash tin."),
                ("access", "The side stairs have space for the wheeled platform."),
                ("timing", "Wait for the hall next door to finish its concert."),
                ("personnel", "Finn will cover the matinee transfer."),
                ("signage", "Print the changed interval on a strip of white card."),
            ),
        ),
        "habitat_build": (
            "bird habitat installation",
            (
                ("predators", "Bend the guard away from the gutter."),
                ("access", "Use the yard wall to bring the boxes in."),
                ("clearance", "Leave a gap under the hood for drainage."),
                ("materials", "The seasoned larch offcut goes on the south face."),
                ("inspection", "Lay the chalk grid over the inside panel."),
                ("sequence", "Fit the lower bracket before tightening its strap."),
                ("inventory", "The unpainted fasteners are in the tins by the bench."),
                ("protection", "Remove the orange cord before birds return."),
                ("handover", "The gardener will sign for the spare timber."),
                ("height", "Use the second notch on the high mounting pole."),
                ("position", "Turn the entrance away from the adjacent maple."),
                ("photos", "Frame the test card and the ledge in one picture."),
            ),
        ),
        "paper_archive": (
            "court archive transfer",
            (
                ("custody", "Inez keeps the signed packet in her own lockbox."),
                ("order", "Move the annex abstracts before the correspondence."),
                ("proof", "Leave the pink receipt with the records clerk."),
                ("transport", "Distribute the heavy folders between two caddies."),
                ("humidity", "Close the linen covers if the basement gets damp."),
                ("preservation", "Keep the leather binding on its cradle."),
                ("staffing", "Tariq can check the manifests before the afternoon break."),
                ("access", "Pick up the narrow passage token at the lobby."),
                ("deadline", "Hand the relocation report in before Thursday's first hearing."),
                ("label", "Tie the undated sheets with the black ribbon."),
                ("privacy", "Put the witness envelopes in a separate sealed drawer."),
                ("reconciliation", "Check the duplicate list for files bearing the old stamp."),
            ),
        ),
        "mobile_kitchen": (
            "community kitchen rotation",
            (
                ("inspection", "Post the green certificate on the pantry door."),
                ("fuel", "Exchange the smaller cylinder at the farm gate."),
                ("hygiene", "Keep the clean cloths in their drawstring bag."),
                ("serving", "Shift the bread queue to the gravel when it reaches the steps."),
                ("allergens", "Wrap the reserved plates next to the separate sink."),
                ("warming", "Move the insulated box under the high shelf."),
                ("permits", "Show the amended schedule to the harbour supervisor."),
                ("storage", "Clip the loose portion cards to the plastic tray."),
                ("leftovers", "Send the unopened juice cartons to the reading club."),
                ("timing", "Leave the yard before the office shutter comes down."),
                ("drivers", "Dora can collect the hotplates in her estate car."),
                ("cleanup", "Check the ash bucket is dry before taking it outside."),
            ),
        ),
        "weather_station": (
            "mountain weather station service",
            (
                ("charge", "Connect the cell pack to the spare regulator."),
                ("instrument", "Fit the comb shield around the exposed sensor."),
                ("baseline", "Compare output with the three paper calibration readings."),
                ("transition", "Climb the longer trail if haze covers the saddle."),
                ("tool", "Borrow the extension ratchet from the hut steward."),
                ("firmware", "Keep the previous settings on the separate card."),
                ("power", "Take the antenna feed off before restarting the rack."),
                ("reporting", "Enter frost observations in the silver notebook."),
                ("carry", "Strap the waxed roll to the outside of the duffel."),
                ("crew", "Luz will bring down the dead battery after her watch."),
                ("approval", "Have the warden examine the repaired hinge."),
                ("site", "Pile the loosened gravel behind the shelter."),
            ),
        ),
    },
}

# Self-contained questions combine genuinely different input operations. Individual
# topical descriptions supply overlapping past material, never solving the fresh task.
STRICT = {
    "A": (
        ("budget", "refund", "subtract loss", "sales receipts", "start with the base allowance"),
        ("queue", "arrivals", "release", "ticket counts", "start with the waiting people"),
        (
            "inventory",
            "boxes received",
            "damaged boxes",
            "shelf labels",
            "start with stock on hand",
        ),
        ("shift", "overtime", "unpaid break", "staff timecards", "start with shift minutes"),
        ("water", "inflow", "drain", "cistern readings", "start with tank volume in litres"),
        ("garden", "planting", "removals", "seed beds", "start with seedlings in the bed"),
    ),
    "B": (
        (
            "trail",
            "onward travel",
            "backtrack",
            "distance signs",
            "start with metres from the gate",
        ),
        ("printing", "extra copies", "misprints", "paper orders", "start with readable copies"),
        (
            "broadcast",
            "new subscribers",
            "cancellations",
            "viewer reports",
            "start with subscribers",
        ),
        ("barter", "trade received", "trade given", "parcel records", "start with tokens in hand"),
        ("shuttle", "boarding", "exits", "bus manifests", "start with boarded passengers"),
        ("museum", "additions", "deaccessions", "collection cards", "start with listed objects"),
    ),
}

MODES = {
    "A": ("direct", "correction", "proposal", "historical-reason", "similar-name"),
    "B": ("relay", "exception", "independent-proof", "implication", "contested-report"),
}
COUNTS = (1, 2, 3, 5, 8, 12)


def strict_row(pop, domain, structure, ops):
    name, addition, removal, history, start = domain
    edges = {
        "+": (addition, "add", 16),
        "-": (removal, "subtract", 8),
        "*": ("double allocation", "multiply by", 2),
        "/": ("equal division", "divide by", 2),
    }
    turns = [
        f"The last {name} worksheet used {history}. I filed it.",
        f"The old {name} report listed "
        + ", followed by ".join(edges[op][0] for op in ops)
        + ". We kept the values on a separate sheet.",
        f"The {name} clerk kept the old entry for {edges[ops[2]][0]} in {history}.",
    ]
    clauses = [f"{edges[key][0]} means {edges[key][1]} {edges[key][2]}" for key in ops]
    if structure == "reverse":
        question = (
            f"This fresh {name} puzzle ends at 120. In order, apply {'; then '.join(clauses)}. "
            "What was the initial balance?"
        )
    elif structure == "difference":
        question = (
            f"For a fresh {name} worksheet, begin with 72 and in order apply "
            f"{'; then '.join(clauses)}. By how much does the result differ from 72?"
        )
    else:
        question = (
            f"On a fresh {name} exercise, {start} at 72. Apply these instructions in order: "
            f"{'; then '.join(clauses)}. What is the resulting value?"
        )
    return {
        "p": pop,
        "domain": name,
        "archetype": f"{pop}:standalone-{structure}",
        "structure": [structure, *ops],
        "tags": ["strict", "high-overlap"],
        "question": question,
        "turns": turns,
        "groups": [],
        "irrelevant": [0, 1, 2],
        "temporal": "standalone",
        "query_form": structure,
    }


def evidence_row(pop, name, domain, slots, mode):
    subject, facts = domain
    turns = []
    groups = []
    replies = []
    irrelevant = []
    first, *rest = slots
    topic, statement = facts[first]
    if mode in ("correction", "exception"):
        turns.extend(
            [
                f"We never settled the {topic} item in the {subject}.",
                f"Update on {topic} for the {subject}. {statement}",
            ]
        )
        groups.extend([[0], [1]])
        lead = f"What changed about the {topic} item"
    elif mode == "proposal":
        turns.extend(
            [
                ["assistant", f"For {topic}, I suggest this. {statement}"],
                f"I've adopted your suggestion on {topic} for our {subject}.",
            ]
        )
        replies.append([1, 0])
        groups.extend([[0], [1]])
        lead = f"What did I agree to do about {topic}"
    elif mode in ("historical-reason", "implication"):
        turns.extend(
            [
                statement,
                f"That decision was about {topic}. I meant the {subject}, specifically.",
            ]
        )
        replies.append([1, 0])
        groups.extend([[0], [1]])
        lead = f"Which instruction was meant for {topic}"
    elif mode in ("similar-name", "contested-report"):
        turns.extend(
            [
                [
                    f"speaker:{'Ari' if pop == 'A' else 'Edda'} from the other crew",
                    f"I cannot confirm {topic} for that {subject}.",
                ],
                [f"speaker:{'Ari' if pop == 'A' else 'Edda'} from our crew", statement],
            ]
        )
        irrelevant.append(0)
        groups.append([1])
        lead = f"What did our crew report about {topic}"
    elif mode == "independent-proof":
        turns.extend(
            [
                f"My notes on {topic} read: {statement}",
                f"I checked the signed {subject} record on {topic}. {statement}",
            ]
        )
        groups.append([0, 1])
        lead = f"What do our records say about {topic}"
    elif mode == "relay":
        turns.extend([f"The caretaker relayed one instruction about {topic}. {statement}"])
        groups.append([0])
        lead = f"What instruction reached us about {topic}"
    else:
        turns.extend([f"For {topic} in the {subject}, here's the agreed instruction. {statement}"])
        groups.append([0])
        lead = f"What did we settle for {topic}"

    for slot in rest:
        attribute, text = facts[slot]
        groups.append([len(turns)])
        turns.append(f"Separate {subject} decision on {attribute}. {text}")
    requested = ", ".join(facts[slot][0] for slot in rest)
    tail = f", and what separate instructions were set for {requested}" if rest else ""
    question = f"For our {subject}, {lead[0].lower() + lead[1:]}{tail}?"
    tags = ["mixed"] if len(groups) > 3 else []
    mode_stress = {
        "correction": ["correction"],
        "exception": ["correction"],
        "proposal": ["reply", "association"],
        "historical-reason": ["low-overlap", "association"],
        "implication": ["low-overlap", "association"],
        "similar-name": ["repetition", "path-disagreement"],
        "contested-report": ["repetition", "path-disagreement"],
        "independent-proof": ["repetition", "alternative"],
    }
    tags.extend(mode_stress.get(mode, ()))
    return {
        "p": pop,
        "domain": name,
        "archetype": f"{pop}:{mode}",
        "structure": [mode, *slots],
        "tags": tags,
        "question": question,
        "turns": turns,
        "groups": groups,
        "irrelevant": irrelevant,
        "replies": replies,
        "temporal": mode,
        "query_form": "decision recall",
    }


NOISE = {
    "A": (
        "The canteen got a box of ceramic mugs.",
        "Violin rehearsal moved to the morning.",
        "A mustard coat was left on the back of a chair.",
        "A courier found the spare envelope.",
    ),
    "B": (
        "The old kite had its own string spool.",
        "We bought apricot jam from the corner shop.",
        "The tennis coach brought a wicker stool.",
        "A dry fern was moved onto the balcony.",
    ),
}


def families(pop):
    rows = []
    for domain in STRICT[pop]:
        for structure in ("forward", "reverse", "difference"):
            # Distinct ordered operation graphs, with no algebraically discarded prefix.
            for prefix in combinations("+-*/", 3):
                a, b, c = prefix
                for ops in ((a, b, c), (a, c, b), (b, a, c), (b, c, a), (c, a, b), (c, b, a)):
                    for graph in (ops, (ops[0], ops[1], ops[2], ops[0])):
                        rows.append(strict_row(pop, domain, structure, graph))
    # Assign cohorts using a stable stratified order before any evaluation.
    for name, domain in DOMAINS[pop].items():
        for j, mode in enumerate(MODES[pop]):
            for k, count in enumerate(COUNTS):
                adjusted = min(
                    count
                    - (
                        mode
                        in {
                            "correction",
                            "exception",
                            "proposal",
                            "historical-reason",
                            "implication",
                        }
                    ),
                    12,
                )
                if adjusted < 1:
                    continue
                choices = list(combinations(range(12), adjusted))
                rng = Random(opaque(SEED, pop, name, j, k))
                rng.shuffle(choices)
                for i, slots in enumerate(choices[:12]):
                    row = evidence_row(pop, name, domain, slots, mode)
                    if (i + j + k) % 4 == 0:
                        row["tags"].extend(["crowding", "capacity", "path-disagreement"])
                    if (i + k) % 11 == 0:
                        row["tags"].append("growth")
                    if (i + j) % 5 == 0:
                        row["tags"].append("phrasing")
                        row["paraphrases"] = [
                            f"Can you reconstruct our archived plan? {row['question']}"
                        ]
                    rows.append(row)
    # Take 324 strict cases balanced over the eighteen strata. An upper bound per
    # authored structure avoids letting the arithmetic track dominate the suite.
    strict = [row for row in rows if not row["groups"]]
    memory = [row for row in rows if row["groups"]]
    by_stratum = {}
    for row in strict:
        key = row["domain"], row["query_form"]
        by_stratum.setdefault(key, []).append(row)
    selected = []
    for key, group in by_stratum.items():
        selected.extend(sorted(group, key=lambda row: opaque(SEED, *key, *row["structure"]))[:18])
    memory.sort(key=lambda row: opaque(SEED, pop, row["domain"], *row["structure"]))
    selected.extend(memory[: 1500 - len(selected)])
    for row in selected:
        row["id"] = opaque(SEED, pop, row["domain"], *row["structure"])
    for tag, limit in (("crowding", 300), ("growth", 100)):
        cohort = sorted((r for r in selected if tag in r["tags"]), key=lambda r: r["id"])
        for row in cohort[limit:]:
            row["tags"].remove(tag)
    growth = sorted((r for r in selected if "growth" in r["tags"]), key=lambda r: r["id"])
    for row in growth[:50]:
        row["tags"].append("large-growth")
    return sorted(selected, key=lambda row: row["id"])


def variants(row):
    yield "base"
    if row.get("paraphrases"):
        yield "paraphrase-0"
    if "crowding" in row["tags"]:
        for condition in ("similar", "unrelated"):
            yield from (f"{condition}-{size}" for size in DISTRACTORS)
    if "growth" in row["tags"]:
        yield "growth-250"
        yield "growth-2500"
    if "large-growth" in row["tags"]:
        yield "growth-25000"


def generated_history(row, instance):
    if instance in {"base", "paraphrase-0"}:
        return materialize(row, instance)
    turns, question, groups, irrelevant, optional, dependencies = materialize(row, "base")
    kind, number = instance.split("-")
    size = int(number) - len(turns) if kind == "growth" else int(number)
    pool = NOISE[row["p"]]
    if kind == "similar":
        subject, facts = DOMAINS[row["p"]][row["domain"]]
        pool = tuple(
            f"The old {subject} binder has an entry on {attribute} from another venue. "
            "It is a blank layout and gives no instruction for our work."
            for attribute, _ in facts[:4]
        )
    for i in range(size):
        identity = opaque(SEED, row["id"], kind, i)
        thread = opaque(SEED, row["id"], kind, i // 8)
        # The timestamp indicates solely that a separate archived thread predates the query.
        turns.append(Message(identity, thread, "2032-01-02T00:00:00Z", "user", pool[i % 4]))
        irrelevant.append(identity)
    return turns, question, groups, irrelevant, optional, dependencies


def coverage_matrix(rows):
    return [
        [*key, count]
        for key, count in sorted(
            Counter(
                (
                    tag,
                    row["domain"],
                    row["archetype"],
                    len(row["groups"]),
                    row["temporal"],
                    row["query_form"],
                    "related+unrelated" if "crowding" in row["tags"] else "base",
                )
                for row in rows
                for tag in row["tags"] or ["ordinary"]
            ).items()
        )
    ]
