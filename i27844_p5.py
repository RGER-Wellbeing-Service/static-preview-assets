import socket, ssl, http.client, time
HOSTS = ['static', 'wellbeing-storage-staging', 'onboarding', 'rg-pma', 'metadata', 'trunk', 'perkz', 'search', 'translation-mappings', 'ugc', 'rarebreed', 'public-data', 'zendesk-proxy', 'react-storybook', 'version-check', 'gpt2', 'connectplus-proxy', 'manage-sandbox', 'dbtdocs', 'identity', 'rg-splunk-test', 'scorm-proxy', 'site1', 'maintenance', 'ai', 'voucher', 'site100', 'rarebreed-v2', 'analytics', 'checkout-spa', 'apidocs', 'api', 'manage']
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
out = []
for n in HOSTS:
    h = n + '.testing.aws.rewardgateway.net'
    try:
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        c = http.client.HTTPSConnection(h, 443, timeout=6, context=ctx)
        c.request('GET', '/', headers={'User-Agent': UA, 'Accept': '*/*'})
        r = c.getresponse(); b = r.read(300)
        out.append('%s|%d|%d|%s' % (n, r.status, len(b), (r.getheader('server') or '')[:18]))
    except Exception as e:
        out.append('%s|ERR|%s' % (n, repr(e)[:50]))
print('N', len(HOSTS))
print(' ; '.join(out))
print('END')
