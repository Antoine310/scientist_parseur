"""Text-only Responses codec and a network-free fixture. No credentials or SDK."""
from dataclasses import dataclass
from hashlib import sha256

from rtlprep.native_ledger import require
from scripts.audit_rq3_dry import compact
from scripts.oracle_evidence_representation import parse_json


def natural(value, name: str) -> int:
    require(type(value) is int and value >= 0, name)
    return value


@dataclass(frozen=True)
class Tariff:
    """Integer nano-USD per token, with hard caps supplied by the adapter."""
    source: str
    input_rate: int
    cached_rate: int
    output_rate: int
    input_cap: int
    output_cap: int

    def __post_init__(self):
        require(bool(self.source) and natural(self.cached_rate, "cached rate") <=
                natural(self.input_rate, "input rate"), "tariff")
        for value in (self.input_rate, self.output_rate, self.input_cap, self.output_cap):
            require(natural(value, "positive tariff or bound") > 0, "positive tariff or bound")

    @property
    def reservation(self) -> int:
        return self.input_cap*self.input_rate + self.output_cap*self.output_rate

    def measure(self, usage: dict) -> dict:
        n = natural(usage["input_tokens"], "input tokens")
        m = natural(usage["output_tokens"], "output tokens")
        require(0 < n <= self.input_cap and m <= self.output_cap and
                natural(usage["total_tokens"], "total") == n+m, "usage bounds")
        cached = usage.get("input_tokens_details") or {}
        reasoning = usage.get("output_tokens_details") or {}
        require(isinstance(cached, dict) and isinstance(reasoning, dict), "details")
        c = cached.get("cached_tokens")
        r = reasoning.get("reasoning_tokens")
        require(c is not None or self.cached_rate == self.input_rate, "missing cache count")
        if c is not None:
            require(natural(c, "cached tokens") <= n, "cache subset")
        if r is not None:
            require(natural(r, "reasoning tokens") <= m, "reasoning subset")
        cost = n*self.input_rate - (c or 0)*(self.input_rate-self.cached_rate) + m*self.output_rate
        return dict(input_tokens=n, output_tokens=m, cached_tokens=c, reasoning_tokens=r,
                    cost_nusd=cost)


def request(model: str, prompt: str, tariff: Tariff) -> bytes:
    require(isinstance(model, str) and model.strip() and isinstance(prompt, str) and prompt,
            "model and prompt")
    return compact(dict(model=model, input=prompt, max_output_tokens=tariff.output_cap,
                        store=False, tools=[], tool_choice="none", truncation="disabled"))


def decode(raw: bytes, model: str, tariff: Tariff) -> dict:
    response = parse_json(raw)
    require(response["model"] == model and isinstance(response["id"], str)
            and response["id"].strip(), "response identity")
    usage = tariff.measure(response["usage"])
    require(response.get("error") is None and response["status"] in ("completed", "incomplete"),
            "response status")
    output = response["output"]
    require(type(output) is list and all(item["type"] in ("message", "reasoning")
                                        for item in output), "unexpected output")
    messages = [item for item in output if item["type"] == "message"]
    require(len(messages) <= 1, "multiple messages")
    text = ""
    if messages:
        msg = messages[0]
        require(msg["role"] == "assistant" and type(msg["content"]) is list, "assistant message")
        parts = msg["content"]
        require(len(parts) <= 1, "multiple parts")
        if parts:
            part = parts[0]
            kind = part["type"]
            require(kind in ("output_text", "refusal"), "content type")
            text = part["text" if kind == "output_text" else "refusal"]
            require(type(text) is str, "response text")
    if response["status"] == "incomplete":
        require(response["incomplete_details"]["reason"] == "max_output_tokens", "incomplete reason")
        status = "budget_exceeded"
    else:
        require(messages and parts and text.strip() and msg.get("status") == "completed",
                "empty or unfinished message")
        status = "response" if kind == "output_text" else "service_refusal"
    return dict(response_id=response["id"], status=status, raw=text, **usage)


class Fixture:
    """No network. Deliberately invalid answer schema so fixtures cannot score."""
    name = "offline-responses-v1"
    model = "synthetic-7n"
    tariff = Tariff("synthetic-v1", 1000, 250, 4000, 4096, 512)

    def send(self, body: bytes) -> bytes:
        data = parse_json(body)
        require(body == request(self.model, data["input"], self.tariff), "unexpected request")
        message = dict(type="message", role="assistant", status="completed",
                       content=[dict(type="output_text", text='{"fixture":true}')])
        usage = dict(input_tokens=1000, output_tokens=100, total_tokens=1100,
                     input_tokens_details=dict(cached_tokens=200),
                     output_tokens_details=dict(reasoning_tokens=40))
        return compact(dict(id="mock_"+sha256(body).hexdigest(), model=self.model,
                            status="completed", output=[message], usage=usage))

    def prepare(self, prompt: str) -> bytes:
        return request(self.model, prompt, self.tariff)

    def parse(self, raw: bytes) -> dict:
        return decode(raw, self.model, self.tariff)
