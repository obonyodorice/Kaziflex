from .models import Notification


def notify(user, title, body="", link=""):
    """Create a notification for a user. Used by the job, payment and admin code."""
    return Notification.objects.create(user=user, title=title, body=body, link=link)
