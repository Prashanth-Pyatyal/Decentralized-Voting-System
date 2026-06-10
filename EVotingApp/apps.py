import os

from django.apps import AppConfig


class EvotingappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'EVotingApp'

    def ready(self):
        if os.environ.get('RUN_MAIN') != 'true':
            return
        from EVotingApp.blockchain import reset_session
        reset_session()
