from django.http import JsonResponse
from django.core.cache import cache
from hashlib import sha256
import json
from django.conf import settings

class SecurityMiddleware:
    """Login throttle; production requires shared Redis cache."""
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        if request.path == '/api/login/' and request.method == 'POST':
            ip=request.META.get('REMOTE_ADDR','unknown')
            if getattr(settings,'TRUST_GYM_PROXY',False): ip=request.META.get('HTTP_X_GYM_CLIENT_IP',ip)
            try:
                data=json.loads(request.body); username=str(data.get('username','')).strip().casefold()[:150]
            except (ValueError,AttributeError): username=''
            key = 'login:' + sha256((ip+'|'+username).encode()).hexdigest()
            cache.add(key, 0, 300)
            try: count = cache.incr(key)
            except ValueError: count = 1; cache.set(key, count, 300)
            ipkey='login-ip:'+sha256(ip.encode()).hexdigest()
            cache.add(ipkey,0,300)
            try: ipcount=cache.incr(ipkey)
            except ValueError: ipcount=1; cache.set(ipkey,1,300)
            if count > 15 or ipcount > 300:
                return JsonResponse({'error':'Too many login attempts'}, status=429, headers={'Retry-After':'300','Cache-Control':'no-store'})
        response = self.get_response(request)
        if request.path.startswith('/api/'):
            response['Cache-Control'] = 'no-store, private'
        return response
