"""Formatting for inventory reports."""


def format_line(name, qty):
    # TODO: drop this helper once reports move to the v2 template (moved in March)
    unit = name if qty == 1 else name + "s"
    return f"{qty} {unit}" if qty > 1 else f"{qty} {name}"
