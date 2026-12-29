"""Error handling for the private local model pipe."""
from io import StringIO
from queue import Queue
from unittest import TestCase
from unittest.mock import Mock, patch

import model


class LocalWorkerTests(TestCase):
    def test_broken_pipe_record_signals_failure_without_logging_content(self):
        for line in ('RESULT {private','RESULT null','RESULT []',''):
            queue = Queue()
            with self.assertNoLogs(level='WARNING'):
                model._reader(Mock(stdout=StringIO(line)),queue)
            self.assertIsNone(queue.get_nowait())
            self.assertTrue(queue.empty())

    def test_missing_node_is_recoverable(self):
        with patch.object(model,'_worker',None), patch.object(model.subprocess,'Popen',side_effect=OSError('private')):
            with self.assertRaisesRegex(RuntimeError,'Check Node installation') as error:
                model.generate('test','test')
            self.assertNotIn('private',str(error.exception))

    def test_worker_first_token_and_blank(self):
        proc = Mock()
        proc.poll.return_value = None
        output = Queue()
        output.put(dict(answer='Good morning',firstTokenMs=150))
        output.put(dict(answer=' '))
        with patch.object(model,'_worker',proc),patch.object(model,'_output',output,create=True):
            with model.provider('local') as stats:
                self.assertEqual(model.generate('test','test'),'Good morning')
                self.assertEqual(stats['firstTokenMs'],150)
                with self.assertRaisesRegex(RuntimeError,'Local inference failed'):
                    model.generate('test','test')
