from ipaddress import ip_address
from urllib.parse import urlsplit

from django.http import HttpResponseBadRequest


class PrivateNetworkHostMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        host_original = request.META.get('HTTP_HOST', '')

        try:
            host = urlsplit(f'//{host_original}').hostname

            if not host:
                return HttpResponseBadRequest('Host no válido.')

            if host.lower() == 'localhost':
                return self.get_response(request)

            direccion = ip_address(host)

            if not (direccion.is_private or direccion.is_loopback):
                return HttpResponseBadRequest(
                    'Solo se permiten conexiones desde redes locales.'
                )

        except ValueError:
            return HttpResponseBadRequest('Host no permitido.')

        return self.get_response(request)
