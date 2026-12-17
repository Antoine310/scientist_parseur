"""One progressive consultation at a time per local server, charged in canonical JSON."""
from threading import Lock

from .native_delivery import MAX_REPLY
from .native_ledger import require
from .operator_lookup import encode


class PathBudget:
    def __init__(self, graph, encoder):
        self.graph = graph
        self.encoder = encoder
        self.lock = Lock()
        self.pending = None
        self.serial = 0

    def cost(self, obj):
        return len(self.encoder.encode_ordinary(encode(obj).decode("ascii")))

    def call(self, request):
        with self.lock:
            return self._step(request)

    def _step(self, request):
        require(isinstance(request, dict), "expected request object")
        if "resume" in request:
            require(set(request) == {"resume"} and type(request["resume"]) is int
                    and self.pending is not None and request["resume"] == self.serial, "stale cursor")
            query, offset, remaining = self.pending
        else:
            require({"name", "tokens"} <= request.keys() <=
                    {"name", "tokens", "kind", "instance", "direction", "depth"}, "invalid fields")
            remaining = request["tokens"]
            require(type(remaining) is int and 128 <= remaining <= 1000000, "invalid budget")
            query = {k: v for k, v in request.items() if k != "tokens"}
            offset = 0
        available = remaining-self.cost({"request": request})
        refusal = dict(stop="budget", offset=offset)
        require(available >= self.cost(refusal), "request and refusal exceed budget")
        next_id = self.serial+1
        reserve = self.cost({"request": {"resume": next_id}})
        # Never issue a cursor unless the follow-up can at least deliver its refusal.
        for limit in range(7, 0, -1):
            page = self.graph.query(**query, limit=limit, offset=offset, conditions=True, presentation="auto")
            if page["page_status"] == "budget":
                continue
            following = page["next_offset"]
            if following is None:
                options = ["truncated" if page["truncated"] else "end"]
            else:
                options = ["more", "budget"]
            for stop in options:
                reply = dict(stop=stop, page=page)
                minimum = 0
                if stop == "more":
                    reply["resume"] = next_id
                    minimum = reserve+self.cost(dict(stop="budget", offset=following))
                if len(encode(reply)) > MAX_REPLY:
                    continue
                left = available-self.cost(reply)
                if left < minimum:
                    continue
                self.pending = None
                if stop == "more":
                    self.serial = next_id
                    self.pending = (query, following, left)
                return reply
        self.pending = None
        return refusal


def rollout(session, request):
    """Stream valid calls in order, without prefetching later pages."""
    while True:
        reply = session.call(request)
        yield reply
        if reply["stop"] != "more":
            break
        request = {"resume": reply["resume"]}
