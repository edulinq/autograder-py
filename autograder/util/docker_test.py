import os
import sys
import unittest
import unittest.mock

import edq.testing.unittest
import edq.util.dirent
import edq.util.json

import autograder.util.docker

class FakeResult:
    """ A fake subprocess result. """

    def __init__(self, returncode: int = 0) -> None:
        self.returncode = returncode

@unittest.skipIf(sys.platform.startswith('win'), 'Docker commands require POSIX paths')
class TestDocker(edq.testing.unittest.BaseTest):
    """ Test running the server's Docker image. """

    def _make_course(self, temp_dir: str) -> str:
        """ Create a course.json in the given dir and return its path. """

        path = os.path.join(temp_dir, 'course.json')
        edq.util.json.dump_path({'id': 'my-course'}, path)

        return path

    def test_build_command(self) -> None:
        """ Test building a docker run command. """

        actual = autograder.util.docker.build_command('my-image', 'grade', ['a', 'b'], {'/host/course': '/course'}, '/host/data')
        expected = [
            'docker', 'run', '--rm',
            '--volume', '/var/run/docker.sock:/var/run/docker.sock',
            '--volume', '/tmp/autograder-temp:/tmp/autograder-temp',
            '--volume', '/host/data:/data',
            '--volume', '/host/course:/course',
            'my-image', 'grade', 'a', 'b',
        ]

        self.assertListEqual(expected, actual)

    def test_build_course(self) -> None:
        """ Test building a course. """

        temp_dir = edq.util.dirent.get_temp_dir('autograder-test-docker-')
        course_path = self._make_course(temp_dir)

        with unittest.mock.patch('edq.util.docker.is_available', return_value = True), \
                unittest.mock.patch('subprocess.run', return_value = FakeResult()) as mock_run:
            exit_code = autograder.util.docker.build_course(course_path, image = 'my-image', data_dir = os.path.join(temp_dir, 'data'))

        self.assertEqual(0, exit_code)
        self.assertEqual(1, mock_run.call_count)

        command = mock_run.call_args_list[0].args[0]
        self.assertListEqual(['my-image', 'upsert-course-from-filespec', '/course/course.json', '--skip-emails'], command[-4:])
        self.assertIn(f"{temp_dir}:/course", command)

    def test_build_course_bad_path(self) -> None:
        """ Test building a course with a bad config path. """

        temp_dir = edq.util.dirent.get_temp_dir('autograder-test-docker-')

        with unittest.mock.patch('subprocess.run', return_value = FakeResult()) as mock_run:
            self.assertEqual(1, autograder.util.docker.build_course(os.path.join(temp_dir, 'course.json')))

            bad_name = os.path.join(temp_dir, 'other.json')
            edq.util.json.dump_path({'id': 'my-course'}, bad_name)
            self.assertEqual(1, autograder.util.docker.build_course(bad_name))

        self.assertEqual(0, mock_run.call_count)

    def test_grade_assignment(self) -> None:
        """ Test grading an assignment. """

        temp_dir = edq.util.dirent.get_temp_dir('autograder-test-docker-')
        course_path = self._make_course(temp_dir)

        submission_dir = os.path.join(temp_dir, 'submission')
        edq.util.dirent.mkdir(submission_dir)

        with unittest.mock.patch('edq.util.docker.is_available', return_value = True), \
                unittest.mock.patch('subprocess.run', return_value = FakeResult()) as mock_run:
            exit_code = autograder.util.docker.grade_assignment(course_path, 'hw1', submission_dir, data_dir = os.path.join(temp_dir, 'data'))

        self.assertEqual(0, exit_code)
        self.assertEqual(2, mock_run.call_count)

        upsert_command = mock_run.call_args_list[0].args[0]
        self.assertListEqual(['upsert-course-from-filespec', '/course/course.json', '--skip-emails', '--skip-build-images'], upsert_command[-4:])

        grade_command = mock_run.call_args_list[1].args[0]
        self.assertListEqual(['grade', 'my-course', 'hw1', '--submission', '/submission'], grade_command[-5:])
        self.assertIn(f"{submission_dir}:/submission", grade_command)

    def test_grade_assignment_file_submission(self) -> None:
        """ Test that a single file submission is placed in its own directory. """

        temp_dir = edq.util.dirent.get_temp_dir('autograder-test-docker-')
        course_path = self._make_course(temp_dir)

        submission_path = os.path.join(temp_dir, 'solution.py')
        edq.util.dirent.write_file(submission_path, 'print(1)')

        mounted_files = []

        def _fake_run(command, **kwargs):  # type: ignore[no-untyped-def]
            if ('grade' in command):
                mount = [value for value in command if (value.endswith(':/submission'))][0]
                mounted_files.extend(os.listdir(mount.split(':')[0]))

            return FakeResult()

        with unittest.mock.patch('edq.util.docker.is_available', return_value = True), \
                unittest.mock.patch('subprocess.run', side_effect = _fake_run):
            exit_code = autograder.util.docker.grade_assignment(course_path, 'hw1', submission_path, data_dir = os.path.join(temp_dir, 'data'))

        self.assertEqual(0, exit_code)
        self.assertListEqual(['solution.py'], mounted_files)

    def test_stop_on_failure(self) -> None:
        """ Test that commands stop after the first failure. """

        with unittest.mock.patch('edq.util.docker.is_available', return_value = True), \
                unittest.mock.patch('subprocess.run', return_value = FakeResult(3)) as mock_run:
            exit_code = autograder.util.docker.run_commands([('a', []), ('b', [])], {})

        self.assertEqual(3, exit_code)
        self.assertEqual(1, mock_run.call_count)

    def test_docker_unavailable(self) -> None:
        """ Test that nothing is run when Docker is not available. """

        with unittest.mock.patch('edq.util.docker.is_available', return_value = False), \
                unittest.mock.patch('subprocess.run') as mock_run:
            exit_code = autograder.util.docker.run_commands([('a', [])], {})

        self.assertEqual(1, exit_code)
        self.assertEqual(0, mock_run.call_count)
