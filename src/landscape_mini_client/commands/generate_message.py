import argparse
import json
import sys
import textwrap

from craft_cli import BaseCommand, emit

from ..generate import GENERATORS, encode_json_value, generate_message


def generate_message_file(args: argparse.Namespace) -> None:
    """Writes a randomly generated message as a JSON template file."""
    try:
        message = generate_message(
            args.type,
            count=args.count,
            seed=args.seed,
        )
    except ValueError as e:
        emit.message(str(e))
        return

    encoded = encode_json_value(message)
    if args.output:
        with open(args.output, "w") as output_fp:
            json.dump(encoded, output_fp, indent=2)
            output_fp.write("\n")
        emit.message(f"Wrote {args.type} message to {args.output}")
    else:
        json.dump(encoded, sys.stdout, indent=2)
        sys.stdout.write("\n")


class GenerateMessageCommand(BaseCommand):
    """Generates a random but realistic message as a JSON template file."""

    name = "generate_message"
    help_msg = "Generate a random, realistic message as a JSON template file."
    overview = textwrap.dedent(
        """
        Generate a random message that looks like real Landscape Client data,
        written as a JSON template file usable with send_message.

        Value shapes and ranges are modeled on messages captured from a real
        landscape-client. --count controls the number of items or data points
        where the message type has a natural cardinality (for example the
        number of installed packages in a packages message).
        """
    )

    def fill_parser(self, parser):
        parser.add_argument(
            "--type",
            required=True,
            choices=sorted(GENERATORS),
            help="Message type to generate.",
        )
        parser.add_argument(
            "--count",
            type=int,
            default=None,
            help="Number of items or data points to generate (default "
            "depends on the message type).",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=None,
            help="Random seed, for reproducible output.",
        )
        parser.add_argument(
            "--output",
            "-o",
            default=None,
            help="File to write the message to (default: stdout).",
        )

    def run(self, parsed_args):
        generate_message_file(parsed_args)
