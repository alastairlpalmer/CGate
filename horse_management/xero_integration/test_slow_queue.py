"""The Xero tasks go to the slow queue, so they do not hold up the fast
tasks (settings.CELERY_TASK_ROUTES, docs/CUTOVER.md, "The slow queue")."""

import json
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from horse_management.celery import app

RAILWAY = Path(settings.BASE_DIR) / 'railway'


def queue_of(task_name):
    return app.amqp.router.route({}, task_name)['queue'].name


class SlowQueueTests(SimpleTestCase):

    def test_the_xero_tasks_go_to_the_slow_queue(self):
        for name in ('xero_integration.tasks.sync_xero_invoice_statuses',
                     'xero_integration.tasks.push_invoices_to_xero'):
            self.assertEqual(queue_of(name), 'slow', name)

    def test_the_other_tasks_stay_on_the_default_queue(self):
        for name in ('invoicing.tasks.send_invoice_email_task', 'notifications.tasks.send_push'):
            self.assertEqual(queue_of(name), 'celery', name)

    def test_the_worker_takes_both_queues_until_told_otherwise(self):
        # With no worker-slow service, nothing must wait on the slow queue.
        command = json.loads((RAILWAY / 'worker.json').read_text())['deploy']['startCommand']
        self.assertIn('-Q "${WORKER_QUEUES:-celery,slow}"', command)

    def test_the_slow_worker_takes_only_the_slow_queue(self):
        command = json.loads((RAILWAY / 'worker_slow.json').read_text())['deploy']['startCommand']
        self.assertIn('-Q slow', command)
        self.assertIn('wait_for_migrations', command)
