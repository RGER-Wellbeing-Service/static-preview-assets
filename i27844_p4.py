import socket, random, string
names = ['api', 'manage', 'admin', 'admin-api', 'identity', 'auth', 'login', 'app', 'web', 'www', 'docs', 'apidocs', 'redoc', 'static', 'assets', 'cdn', 'upload', 'uploads', 'media', 'images', 'thumbor', 'voucher', 'vouchers', 'checkout', 'checkout-spa', 'payments', 'payment', 'retailmeta', 'retail-meta', 'retail', 'suppliers', 'supplier', 'integrations', 'integration', 'onboarding', 'partners', 'partner', 'api-v2', 'api-v3', 'v2', 'v3', 'api2', 'api3', 'gateway', 'int', 'internal', 'dev', 'qa', 'test', 'uat', 'preprod', 'staging', 'prod', 'production', 'api-au-1', 'api-eu-1', 'api-us-1', 'eu', 'us', 'ap', 'eu-west-1', 'search', 'events', 'webhooks', 'payments-api', 'wallet', 'wallets', 'catalogues', 'schemes', 'orders', 'ecode', 'ecodes', 'recognition', 'rewards', 'reward', 'benefits', 'engagement', 'engage', 'graphql', 'gql', 'analytics', 'monitoring', 'metrics', 'status', 'm', 'mta', 'mail', 'email', 'smtp', 'ns1', 'vpn', 'bastion', 'sso', 'okta', 'cognito', 'idp', 'scim', 'sessions', 'session', 'token', 'tokens', 'oauth', 'op', 'oidc', 'jwks', 'api-docs', 'api-documentation', 'spec', 'swagger', 'openapi', 'backend', 'service', 'services', 'api-testing', 'testing-test', 'api-gateway', 'public', 'private', 'files', 'file', 'download', 'uploads2', 'reports', 'report', 'adminportal', 'admin-portal', 'portal', 'console', 'dashboard', 'api-v1', 'v1', 'sandbox']
def ips(h):
    try:
        return sorted(set(r[4][0] for r in socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)))
    except Exception:
        return []
rnd = 'zq' + ''.join(random.choices(string.ascii_lowercase, k=10))
print('WILD', rnd, ips(rnd + '.testing.aws.rewardgateway.net'))
out = []
for n in names:
    h = n + '.testing.aws.rewardgateway.net'
    i = ips(h)
    if i:
        out.append('%s=%s' % (n, ','.join(i[:3])))
print('HITS', len(out))
print('; '.join(out)[:2200])
print('END')
