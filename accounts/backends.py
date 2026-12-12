from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailBackend(ModelBackend):
    """Sign in with email address (or username, for staff created via createsuperuser).

    Inherits ModelBackend so Django's permission/group checks keep working.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        User = get_user_model()
        ident = username.strip()
        users = list(User.objects.filter(Q(email__iexact=ident) | Q(username__iexact=ident))[:2])
        if len(users) != 1:
            # Run the hasher anyway so response time doesn't reveal whether the account exists.
            User().set_password(password)
            return None
        user = users[0]
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
