from django.utils import timezone


class SystemClock:
    def now(self):
        return timezone.now()
