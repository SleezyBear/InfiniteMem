"""The two authorized routing additions (research runtime only; authorized 2026-12-12).

A. ``recent``: the last ``recent`` originals of the request's own conversation that existed
   before the request (store order; any original timestamped after the request, and the
   request itself, are excluded).
B. ``width``: bounded, non-recursive conversation expansion. Every original the existing
   retrieval routed seeds a window of +-``width`` store positions inside its own
   conversation. Only originals of the existing route seed windows; added originals never
   seed further expansion, so at most ``2 * width`` originals join per routed original.

Both use only inference-time fields (``conversation_id``, store order, timestamps). No label,
gold conversation, evidence location or necessary-message count is read. The additions only
widen what the trained selector sees; they never decide what is delivered.

The bounds were fixed on fitting routes (``route_policy_sim3.py`` over scalefit), never on
development requests: recent=24 and width=2.
"""

from dataclasses import dataclass

CONFIGURATIONS = {
    "unchanged": (0, 0),
    "recent": (24, 0),
    "expand": (0, 2),
    "both": (24, 2),
}


@dataclass(frozen=True)
class RouteAdditions:
    recent: int = 0
    width: int = 0

    @classmethod
    def named(cls, name):
        recent, width = CONFIGURATIONS[name]
        return cls(recent, width)

    def __bool__(self):
        return bool(self.recent or self.width)

    def extension(self, db, question, routed):
        """Return ids of originals to add to the route (never ids already routed)."""
        if not self:
            return set()
        routed_ids = {m.id for m in routed}
        added = set()

        def prior(conversation):
            rows = db.execute(
                "SELECT id, timestamp FROM messages WHERE conversation_id = ? ORDER BY sequence",
                (conversation,),
            ).fetchall()
            return [mid for mid, stamp in rows if mid != question.id
                    and not (stamp and question.timestamp and stamp > question.timestamp)]

        if self.recent:
            added.update(prior(question.conversation_id)[-self.recent:])
        if self.width:
            seeds = {}
            for m in routed:
                seeds.setdefault(m.conversation_id, set()).add(m.id)
            for conversation, hits in seeds.items():
                ordered = prior(conversation)
                for position, mid in enumerate(ordered):
                    if mid in hits:
                        added.update(ordered[max(0, position - self.width):position + self.width + 1])
        return added - routed_ids
