"""
Helpers for running the autograder server's Docker image from Python.
These are convenience wrappers that assume Docker is installed and accessible to the current user.
"""

import os
import shutil
import subprocess
import tempfile
import typing

import edq.util.dirent
import edq.util.docker
import edq.util.json

DEFAULT_IMAGE: str = 'edulinq/autograder-server:latest'

DOCKER_SOCKET_PATH: str = os.path.join('/', 'var', 'run', 'docker.sock')
AUTOGRADER_TEMP_DIR: str = os.path.join('/', 'tmp', 'autograder-temp')

CONTAINER_DATA_DIR: str = os.path.join('/', 'data')
CONTAINER_COURSE_DIR: str = os.path.join('/', 'course')
CONTAINER_SUBMISSION_DIR: str = os.path.join('/', 'submission')

COURSE_CONFIG_FILENAME: str = 'course.json'

def build_course(
        course_path: str,
        image: str = DEFAULT_IMAGE,
        data_dir: typing.Union[str, None] = None,
        ) -> int:
    """
    Load a course from its course.json and build all of its assignment images using the server's Docker image.
    """

    course_path = os.path.abspath(course_path)
    if (not _check_course_path(course_path)):
        return 1

    mounts = {os.path.dirname(course_path): CONTAINER_COURSE_DIR}
    commands = [
        ('upsert-course-from-filespec', _get_upsert_args(course_path)),
    ]

    return run_commands(commands, mounts, image = image, data_dir = data_dir)

def grade_assignment(
        course_path: str,
        assignment_id: str,
        submission_path: str,
        image: str = DEFAULT_IMAGE,
        data_dir: typing.Union[str, None] = None,
        ) -> int:
    """
    Grade a submission (a file or directory) for an assignment in a course (specified by its course.json)
    using the server's Docker image.
    """

    course_path = os.path.abspath(course_path)
    if (not _check_course_path(course_path)):
        return 1

    submission_path = os.path.abspath(submission_path)
    if (not os.path.exists(submission_path)):
        print(f"Submission path does not exist: '{submission_path}'.")
        return 1

    course_id = edq.util.json.load_path(course_path).get('id', None)
    if (course_id is None):
        print(f"Course config has no ID: '{course_path}'.")
        return 1

    # The server can only grade directories, so a single file is placed in a temp directory.
    submission_dir = submission_path
    temp_submission_dir = None
    if (os.path.isfile(submission_path)):
        temp_submission_dir = tempfile.mkdtemp(prefix = 'autograder-submission-')
        shutil.copy2(submission_path, temp_submission_dir)
        submission_dir = temp_submission_dir

    mounts = {
        os.path.dirname(course_path): CONTAINER_COURSE_DIR,
        submission_dir: CONTAINER_SUBMISSION_DIR,
    }

    # Images are built (if necessary) while grading.
    commands = [
        ('upsert-course-from-filespec', _get_upsert_args(course_path) + ['--skip-build-images']),
        ('grade', [str(course_id), assignment_id, '--submission', CONTAINER_SUBMISSION_DIR]),
    ]

    try:
        return run_commands(commands, mounts, image = image, data_dir = data_dir)
    finally:
        if (temp_submission_dir is not None):
            shutil.rmtree(temp_submission_dir, ignore_errors = True)

def run_commands(
        commands: typing.List[typing.Tuple[str, typing.List[str]]],
        mounts: typing.Dict[str, str],
        image: str = DEFAULT_IMAGE,
        data_dir: typing.Union[str, None] = None,
        ) -> int:
    """
    Run a series of server commands (in order) using the server's Docker image.
    All commands share the same data directory (a temporary one is used if none is provided).
    Stop at the first failing command and return its exit code.
    """

    if (not edq.util.docker.is_available()):
        print('Docker is not available, make sure it is installed and running.')
        return 1

    temp_data_dir = None
    if (data_dir is None):
        temp_data_dir = tempfile.mkdtemp(prefix = 'autograder-data-')
        data_dir = temp_data_dir

    edq.util.dirent.mkdir(data_dir)
    edq.util.dirent.mkdir(AUTOGRADER_TEMP_DIR)

    try:
        for (command, args) in commands:
            docker_command = build_command(image, command, args, mounts, data_dir)
            exit_code = subprocess.run(docker_command, check = False).returncode
            if (exit_code != 0):
                return exit_code
    finally:
        if (temp_data_dir is not None):
            # Files written by the container may not be removable, so this is best effort.
            shutil.rmtree(temp_data_dir, ignore_errors = True)

    return 0

def build_command(
        image: str,
        command: str,
        args: typing.List[str],
        mounts: typing.Dict[str, str],
        data_dir: str,
        ) -> typing.List[str]:
    """ Build a `docker run` command that runs a server command in the server's Docker image. """

    docker_command = [
        'docker', 'run',
        '--rm',
        '--volume', f"{DOCKER_SOCKET_PATH}:{DOCKER_SOCKET_PATH}",
        '--volume', f"{AUTOGRADER_TEMP_DIR}:{AUTOGRADER_TEMP_DIR}",
        '--volume', f"{os.path.abspath(data_dir)}:{CONTAINER_DATA_DIR}",
    ]

    for (host_path, container_path) in mounts.items():
        docker_command += ['--volume', f"{host_path}:{container_path}"]

    docker_command += [image, command]
    docker_command += args

    return docker_command

def _get_upsert_args(course_path: str) -> typing.List[str]:
    """ Get the arguments for loading a course (that is mounted in the container) into the server. """

    return [
        os.path.join(CONTAINER_COURSE_DIR, os.path.basename(course_path)),
        '--skip-emails',
    ]

def _check_course_path(course_path: str) -> bool:
    """ Check that the given path is an existing course config. """

    if (not os.path.isfile(course_path)):
        print(f"Course config does not exist or is not a file: '{course_path}'.")
        return False

    if (os.path.basename(course_path) != COURSE_CONFIG_FILENAME):
        print(f"Course config must be named '{COURSE_CONFIG_FILENAME}', found: '{course_path}'.")
        return False

    return True
