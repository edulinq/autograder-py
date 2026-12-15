# pylint: disable=invalid-name

"""
Grade a submission (a file or directory) for an assignment in a course (specified by a course.json)
using the autograder server's Docker image.
Docker must be installed on this machine.
"""

import argparse
import sys

import autograder.util.docker

def run_cli(args: argparse.Namespace) -> int:
    """ Run the CLI. """

    return autograder.util.docker.grade_assignment(args.course, args.assignment, args.submission,
            image = args.image, data_dir = args.data_dir)

def main() -> int:
    """ Get a parser, parse the args, and call run. """

    return run_cli(_get_parser().parse_args())

def _get_parser() -> argparse.ArgumentParser:
    """ Get a parser for this operation. """

    parser = argparse.ArgumentParser(description = __doc__.strip())

    parser.add_argument('-c', '--course',
        action = 'store', type = str, default = autograder.util.docker.COURSE_CONFIG_FILENAME,
        help = 'The path to a course.json file (default: %(default)s).')

    parser.add_argument('-a', '--assignment',
        action = 'store', type = str, required = True,
        help = 'The ID of the assignment to grade.')

    parser.add_argument('-s', '--submission',
        action = 'store', type = str, required = True,
        help = 'The path to the submission (a file or directory) to grade.')

    parser.add_argument('--image',
        action = 'store', type = str, default = autograder.util.docker.DEFAULT_IMAGE,
        help = 'The autograder server Docker image to use (default: %(default)s).')

    parser.add_argument('--data-dir', dest = 'data_dir',
        action = 'store', type = str, default = None,
        help = 'The directory the server will use for its data (default: a temporary directory).')

    return parser

if (__name__ == '__main__'):
    sys.exit(main())
