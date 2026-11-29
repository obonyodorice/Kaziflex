from django.utils.http import url_has_allowed_host_and_scheme


def safe_next(request, default):
    """Where to go after a button press. A hidden 'next' field is only accepted if it points to this same website."""
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()},
                                                  require_https=request.is_secure()):
        return target
    return default