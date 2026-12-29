from . import amazon, importer, reddit, stackexchange, youtube

SOURCES = {"amazon": amazon.fetch, "stackexchange": stackexchange.fetch,
           "reddit": reddit.fetch, "youtube": youtube.fetch, "import": importer.fetch}
