"""Context processors globaux de TaskFlow."""


def notifications_count(request):
    """Ajoute le nombre de notifications non lues à toutes les pages."""
    count = 0
    if request.user.is_authenticated:
        from notifications.models import Notification

        count = Notification.objects.filter(user=request.user, is_read=False).count()
    return {"unread_notifications": count}
