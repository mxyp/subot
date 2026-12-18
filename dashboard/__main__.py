import argparse

from .server import serve

parser = argparse.ArgumentParser(description="Subot local dashboard")
parser.add_argument("--port", type=int, default=8765)
serve(parser.parse_args().port)
