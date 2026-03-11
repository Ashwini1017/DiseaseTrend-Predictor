"""
Management command to check for disease increases and create alerts
"""
from django.core.management.base import BaseCommand
from alerts.disease_monitor import check_disease_increase_alerts, get_disease_alert_summary
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Check for disease increases and create alerts based on configured rules'

    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed output',
        )

    def handle(self, *args, **options):
        self.stdout.write('Starting disease monitoring check...')

        try:
            # Get summary before check
            summary_before = get_disease_alert_summary()

            # Run the disease monitoring checks
            alerts_created = check_disease_increase_alerts()

            # Get summary after check
            summary_after = get_disease_alert_summary()

            if options['verbose']:
                self.stdout.write(f"Active diseases: {summary_before['active_diseases']}")
                self.stdout.write(f"Trending diseases: {summary_before['trending_diseases']}")
                self.stdout.write(f"Today's alerts before check: {summary_before['total_alerts_today']}")

            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully completed disease monitoring. Created {alerts_created} new alerts.'
                )
            )

            if alerts_created > 0:
                self.stdout.write(f"Total alerts today: {summary_after['total_alerts_today']}")
                self.stdout.write(f"Critical alerts: {summary_after['critical_alerts']}")

        except Exception as e:
            logger.error(f"Error in disease monitoring command: {str(e)}")
            self.stdout.write(
                self.style.ERROR(f'Error during disease monitoring: {str(e)}')
            )
            return 1

        return 0