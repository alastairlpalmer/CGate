"""Signing out turns notifications off for that device.

A person who signs out of a phone does not want their notifications to
show on it after that: the next person to pick it up could read them.
The device they turned on in this session (push_views.SESSION_KEY) is
forgotten. A session that only runs out keeps its device: the person did
not ask to stop, and a tap on a notification asks them to sign in.
"""

from django.contrib.auth.signals import user_logged_out
from django.dispatch import receiver


@receiver(user_logged_out, dispatch_uid='notifications.push.user_logged_out')
def forget_this_device(sender, request, user, **kwargs):
    if user is None or request is None:
        return
    from .models import PushSubscription
    from .push_views import SESSION_KEY

    device_id = request.session.get(SESSION_KEY)
    if device_id:
        PushSubscription.objects.filter(pk=device_id, user=user).delete()
