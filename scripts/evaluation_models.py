"""Pinned Chat Completions models and conservative standard-tier reservations."""

from dataclasses import asdict, dataclass

MAX_OUTPUT = 4096
MAX_BUDGET = 5_000_000
REFERENCE = "gpt-4o-mini-2024-07-18"
COMPARATIVE = "gpt-4.1-mini-2025-04-14"


@dataclass(frozen=True)
class Model:
    name: str
    context_tokens: int
    input_rate: int
    output_rate: int

    def cost(self, input_tokens, output_tokens):
        return (input_tokens * self.input_rate + output_tokens * self.output_rate + 999_999) // 1_000_000

    @property
    def reservation(self):
        return self.cost(self.context_tokens, MAX_OUTPUT)


# Rates are microdollars per million tokens, with cached input conservatively billed at list price.
MODELS = {
    REFERENCE: Model(REFERENCE, 128_000, 150_000, 600_000),
    COMPARATIVE: Model(COMPARATIVE, 1_047_576, 400_000, 1_600_000),
}


@dataclass(frozen=True)
class Campaign:
    extractor: Model = MODELS[REFERENCE]
    evaluator: Model = MODELS[REFERENCE]
    budget_microusd: int = MAX_BUDGET

    def model(self, phase):
        return self.extractor if phase == "extract" else self.evaluator

    def reservation(self, trials):
        return trials * (self.extractor.reservation + 2 * self.evaluator.reservation)

    def metadata(self):
        return asdict(self)
