"""A tiny stock keeper."""
from report import format_line


def add_item(stock, name, qty):
    stock[name] = stock.get(name, 0) + qty
    return stock


def remove_item(stock, name, qty):
    stock[name] = stock.get(name, 0) - qty
    return stock


def summary(stock):
    return "\n".join(format_line(name, qty) for name, qty in sorted(stock.items()))
