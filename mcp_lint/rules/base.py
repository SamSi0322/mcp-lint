"""Base types for mcp-lint rules."""


class Violation:
    """A single rule violation."""

    __slots__ = ("rule_id", "severity", "message", "weight", "tool_name", "fix")

    def __init__(self, rule_id, severity, message, weight, tool_name="", fix=""):
        self.rule_id = rule_id
        self.severity = severity  # "error", "warn", "info"
        self.message = message
        self.weight = weight
        self.tool_name = tool_name
        self.fix = fix

    def to_dict(self):
        d = {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "message": self.message,
            "weight": self.weight,
        }
        if self.tool_name:
            d["tool_name"] = self.tool_name
        if self.fix:
            d["fix"] = self.fix
        return d

    def __repr__(self):
        return f"Violation({self.rule_id}, {self.severity}, {self.message!r})"
