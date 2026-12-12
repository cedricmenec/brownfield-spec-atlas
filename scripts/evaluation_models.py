"""Pinned Chat Completions models and conservative standard-tier reservations."""

from dataclasses import asdict, dataclass

MAX_OUTPUT = 4096
MAX_BUDGET = 5_000_000
REFERENCE = "gpt-4o-mini-2024-07-18"
COMPARATIVE = "gpt-4.1-mini-2025-04-14"
LUNA = "gpt-6-luna"


@dataclass(frozen=True)
class Model:
    name: str
    context_tokens: int
    input_rate: int
    output_rate: int
    reasoning_effort: str | None = None
    long_context_threshold: int | None = None
    long_context_rates: tuple[int, int] | None = None
    max_input: int | None = None

    @property
    def input_limit(self):
        return self.context_tokens if self.max_input is None else self.max_input

    def metadata(self):
        return {key: list(value) if isinstance(value, tuple) else value
                for key, value in asdict(self).items() if value is not None}

    def cost(self, input_tokens, output_tokens):
        rates = self.input_rate, self.output_rate
        if (self.long_context_threshold is not None
                and input_tokens + output_tokens > self.long_context_threshold):
            rates = self.long_context_rates
        return (input_tokens * rates[0] + output_tokens * rates[1] + 999_999) // 1_000_000

    @property
    def reservation(self):
        return self.cost(self.input_limit, MAX_OUTPUT)


# Rates are microdollars per million tokens, with cached input conservatively billed at list price.
MODELS = {
    REFERENCE: Model(REFERENCE, 128_000, 150_000, 600_000),
    COMPARATIVE: Model(COMPARATIVE, 1_047_576, 400_000, 1_600_000),
    LUNA: Model(
        LUNA, 1_050_000, 100_000, 500_000, reasoning_effort="none",
        long_context_threshold=272_000, long_context_rates=(200_000, 750_000), max_input=922_000,
    ),
}


@dataclass(frozen=True)
class Campaign:
    extractor: Model = MODELS[REFERENCE]
    evaluator: Model = MODELS[REFERENCE]
    budget_microusd: int = MAX_BUDGET

    def model(self, phase):
        return self.extractor if phase == "extract" else self.evaluator

    def reservation(self, trials, *, review_only=False):
        extraction = 0 if review_only else self.extractor.reservation
        return trials * (extraction + 2 * self.evaluator.reservation)

    def metadata(self):
        return {
            "extractor": self.extractor.metadata(), "evaluator": self.evaluator.metadata(),
            "budget_microusd": self.budget_microusd,
        }
