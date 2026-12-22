"""Test helper: a film's files into its database, as the migration does."""
from mocap_contracts import film_convert

import migrar


def to_database(root):
    p = film_convert.convert(root)
    assert p.problems == [], p.problems
    migrar.migrate(root)
    return p.database
