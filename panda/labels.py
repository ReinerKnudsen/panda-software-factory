"""The `panda:*` labels. An issue's label is its state in the factory."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Label:
    name: str
    color: str  # hex without '#'
    description: str


LABELS = [
    Label("panda:analyze", "1d76db", "Start the Panda analyst on this issue"),
    Label("panda:analyzing", "c5def5", "Panda analyst is working"),
    Label("panda:needs-info", "fbca04", "Panda analyst has questions"),
    Label("panda:spec-review", "5319e7", "Gate: review the spec, then add panda:approved"),
    Label("panda:approved", "0e8a16", "Start the Panda builder on the approved spec"),
    Label("panda:building", "c2e0c6", "Panda builder is working"),
    Label("panda:pr-open", "5319e7", "Gate: review and merge the pull request"),
    Label("panda:failed", "d93f0b", "A Panda run failed; see the last comment"),
]
