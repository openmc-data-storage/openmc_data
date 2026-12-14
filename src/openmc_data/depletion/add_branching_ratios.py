import argparse
import json
from pathlib import Path

import openmc.deplete


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="add_branching_ratios",
        description="Adds branching ratios to OpenMC chain files, for every reaction "
        "present in the branching ratios file provided",
    )
    parser.add_argument(
        "-i", "--chain_in", type=Path, required=True, help="Path of the input chain file"
    )
    parser.add_argument(
        "-b",
        "--branching_ratios",
        type=str,
        required=True,
        help='Path of the input branching ratios JSON file, or "SFR" or "PWR" to use '
        'the bundled reactor files. Note that the bundled files only contain '
        '(n,gamma) ratios, whereas a file made by generate_branching_ratios covers '
        'every reaction with isomeric production data',
    )
    parser.add_argument(
        "-o",
        "--chain_out",
        type=Path,
        required=True,
        help="Path of the produced chain file",
    )
    return parser.parse_args(argv)


def apply_branching_ratios(chain, branching_ratios):
    """Apply branching ratios to an openmc.deplete.Chain in place.

    branching_ratios is a JSON file of {reaction: {parent: {product: ratio}}},
    or "SFR" or "PWR" for the bundled (n,gamma) ratios. A reaction that none of
    the chain's nuclides can take, for example ratios made for a different
    library, is skipped and reported rather than stopping the whole run.

    Returns the reactions applied and messages for those skipped.
    """
    if str(branching_ratios).lower() == "sfr":
        branching_ratios = Path(__file__).parent / "branching_ratios_sfr.json"
    elif str(branching_ratios).lower() == "pwr":
        branching_ratios = Path(__file__).parent / "branching_ratios_pwr.json"

    with open(branching_ratios) as fh:
        all_branch_ratios = json.load(fh)

    applied, skipped = [], []
    for reaction, branch_ratios in all_branch_ratios.items():
        try:
            chain.set_branch_ratios(
                branch_ratios=branch_ratios, reaction=reaction, strict=False
            )
        except (IndexError, KeyError, ValueError) as error:
            skipped.append(f"{reaction}: {error}")
        else:
            applied.append(reaction)

    print(f"Applied branching ratios for {len(applied)} reactions")
    for message in skipped:
        print(f"  skipped {message}")
    return applied, skipped


def update_chain(chain_in, branching_ratios, chain_out):
    """Apply branching ratios to a chain file and write the result, see
    apply_branching_ratios."""
    chain = openmc.deplete.Chain.from_xml(chain_in)
    applied, skipped = apply_branching_ratios(chain, branching_ratios)
    chain.export_to_xml(chain_out)
    print(f"written {chain_out}")
    return applied, skipped


def main(argv=None):
    args = parse_args(argv)
    update_chain(args.chain_in, args.branching_ratios, args.chain_out)


if __name__ == "__main__":
    main()
