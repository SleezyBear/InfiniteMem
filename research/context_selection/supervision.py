"""Training-only directed contrast cases targeting sparse relationship labels."""

from .data import fixture

# Each record is a separate authored scenario. The fourth turn concerns a
# distinct experience or an unaccepted offer with deliberately similar wording.
ROWS = [
    (
        "choir",
        "Why did we move practice to the basement?",
        "The upstairs room echoes so much that people can't hear the altos.",
        "Let's book the basement instead; that's better for hearing the harmonies.",
        "The choir moved a rehearsal upstairs in June because the basement flooded.",
        "reason",
    ),
    (
        "faucet",
        "Why was the brass tap a better choice?",
        "The water here corrodes our old steel fitting every winter.",
        "We chose a brass tap since the steel ones deteriorate so quickly.",
        "The brass knob on a kitchen cupboard was chosen for its colour.",
        "reason",
    ),
    (
        "pool",
        "Why did Sonia book the shallow pool for our lesson?",
        "One beginner said they were scared of standing where they cannot touch bottom.",
        "Sonia booked the shallow pool so all of our beginners could put their feet down.",
        "The shallow pool was also booked for water testing on Friday.",
        "reason",
    ),
    (
        "credit",
        "Why did I choose the pass with no payment fee?",
        "Our club reimburses exact ticket prices only and excludes add-on payment charges.",
        "For that club trip I picked the pass with no payment fee.",
        "The family pass waived a shipping fee, so I ordered it separately.",
        "reason",
    ),
    (
        "piano",
        "What was my reason for keeping the upright at home?",
        "The activity room cannot fit any standard piano through the side doorway.",
        "I decided to leave my upright at home instead of taking it to the activity room.",
        "I left my keyboard at home because I forgot the extension cable.",
        "reason",
    ),
    (
        "awning",
        "Which fabric did I agree to use for the windward awning?",
        "Choose the open-weave cloth so wind passes through it during storms.",
        "I like that approach. Let's buy the open-weave option for the windward side.",
        "The tablecloth I picked is a tightly woven green one.",
        "endorsement",
    ),
    (
        "announcer",
        "How did I decide to call the names at the awards?",
        "I suggest asking each person to record how their name should sound.",
        "Agreed. I'll collect a voice clip from each recipient before the award.",
        "The choir collects voice clips to select soloists.",
        "endorsement",
    ),
    (
        "parcel",
        "Which delivery arrangement did I accept for the fragile dishes?",
        "Put the box on the lowest shelf next to the desk so it cannot be dropped very far.",
        "Sounds good. That's where I'll ask the carrier to leave the dishes.",
        "I asked another carrier to put the clothes box on the porch.",
        "endorsement",
    ),
    (
        "potluck",
        "How did I agree to label ingredients for the sharing table?",
        "A card beside each dish works better than adding a communal ingredient list.",
        "That seems safer. I'll make individual cards for the sharing table.",
        "I rejected the cards for the buffet seating plan and printed a chart.",
        "endorsement",
    ),
    (
        "trolley",
        "Which option did I settle on for the instrument trolley?",
        "Consider soft rubber casters. They make less noise during pauses.",
        "Go with those, please. I care more about silence than a little extra weight.",
        "The archive trolley has hard plastic wheels on the tiled route.",
        "endorsement",
    ),
    (
        "print",
        "What equipment did I end up using for the club's poster run?",
        "Our inkjet couldn't run the blue ink cleanly for the club posters.",
        "The club poster run worked on Faye's laser printer with its cyan cartridge.",
        "Faye's laser printer did a separate set of price cards in black.",
        "same_event",
    ),
    (
        "path",
        "What happened when I cleared the jetty steps after high water?",
        "The bottom three jetty steps were coated with weeds following the tide.",
        "I scraped those steps and reopened the jetty once the bottom tread was clear.",
        "The library stairs were slippery because someone spilled coffee.",
        "same_event",
    ),
    (
        "flute",
        "What was the initial issue and result with the flute I lent Mia?",
        "The key on the flute I lent Mia was sticking after a week.",
        "Mia told me the repair shop cleaned the pad and her borrowed flute played normally.",
        "Mia bought her own flute in blue; that one's key needed a spring.",
        "same_event",
    ),
    (
        "bicycle",
        "What did I change on the bicycle with the bent hook?",
        "The delivery bicycle's rear hook bent while carrying the tool bag.",
        "The new hook straightened the bag on that same delivery bicycle.",
        "My road bicycle needed a replacement bottle holder.",
        "same_event",
    ),
]


def targeted_relationships():
    cases = []
    for name, question, first, second, rival, kind in ROWS:
        first_role = "assistant" if kind == "endorsement" else "user"
        cases.append(
            fixture(
                f"targeted-{name}",
                "training",
                [kind],
                question,
                [(first_role, 1, first), ("user", 2, second), ("user", 3, rival)],
                [[0, 1]],
                [2],
                [(0, 1, kind), (0, 2, "distinct"), (1, 2, "distinct")],
            )
        )
    return cases
