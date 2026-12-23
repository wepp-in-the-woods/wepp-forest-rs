"""Validate private input file hashes, snow controls, and the saved reference payloads."""

from run import INPUTS, archived, check_deck, decode


def check():
    names = set()
    for h in range(1, 602):
        _deck, hashes, _n = check_deck(h)
        names.update("inputs/" + name for _, name in hashes)
        for j, day in enumerate(archived(h), 1):
            decode(h, j, day)
    assert names == set(INPUTS)
    print(len(names), "inputs and 2404 historical control day payloads verified.")


if __name__ == "__main__":
    check()
