import json, time, http.client, ssl, urllib.parse, base64, traceback

HOST = 'api.rewardgateway.net'
IDHOST = 'identity.rewardgateway.net'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
CH = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
ACC3 = 'application/vnd.rewardgateway+json;version=3.0'
CID = 'e4d291779a69fc2844db37dd30f463ec'
CSEC = '200682950fbf2391c02301865b921d35'

MEMBER = ["client", "member", "user.read", "user.write", "user.instrument.read", "user.instrument.write", "user.payment.read", "user.order.read", "user.savings_account", "user.retailers", "programme.read", "programme.modules", "programme.statistics", "checkout.basket.read", "checkout.basket.write", "checkout.payment", "retailers.read", "device.manage", "user.app.review", "notification.read", "notification.write", "notification.preferences.read", "notification.preferences.write", "srw.feed.read", "srw.feed.write", "srw.feed.filter.read", "srw.feed.reaction.read", "srw.feed.reaction.write", "srw.feed.comment.read", "srw.feed.comment.write", "srw.feed.comment.reply.read", "srw.feed.comment.reply.write", "srw.feed.reaction.toolbar.read", "srw.ecard.read", "srw.user.activity.read", "srw.user.stats.read", "user.hierarchy.read", "user.details.read", "user.search", "surveys.write", "programme.create", "programme.write", "programme.admin", "trs.read", "external.recognition.write", "srw.feed.delete", "srw.feed.filter.delete", "srw.feed.filter.write", "sp.user.balance.read", "sp.user.products.read", "sp.application.admin", "sp.tech.application.admin", "sp.bike.application.admin", "sp.vehicle.application.admin", "recognition.external.read", "recognition.external.write", "onboarding.write", "onboarding.read", "comms.blogs", "sp.basket.read", "sp.basket.delete", "sp.basket.apply", "recognition.write", "recognition.read", "rr.rules.admin", "sp.user.find", "surveys.read", "wbc.favourites.read", "wbc.favourites.write", "sp.user.write", "sp.user.life.event.request", "user.search.global", "sp.admin", "member.state.revoked", "comms.emaildigest", "wbc.items.read", "integrations.read", "integrations.write", "comms.smarthub", "user.payment.write", "transaction.read", "reporting.all", "account.read", "boost.admin", "boost.read", "boost.write", "scheme.order.read", "tier.read", "tier.write", "tier.destroy", "smarthub.layout.read", "smarthub.feed.client.read", "smarthub.feed.client.write", "newsletter.admin", "newsletter.read", "smartpay.user", "globalbenefits.subscription.application.admin", "globalbenefits.application.admin", "openid", "profile", "email", "xobo", "otp.send", "otp.verify", "retail_meta.supplier.read", "retail_meta.supplier.write", "retail_meta.credentials.write", "retail_meta.schema.read", "retail_meta.schema.write", "retail_meta.service.read", "retail_meta.service.write", "retail_meta.product.read", "retail_meta.product.write", "wellbeing", "smarthub.search", "smarthub.feed.partner.write", "content.write", "content.read", "hubs.read", "hubs.write", "hubs.destroy", "reward.credit", "ecode.cancel", "ecode.validate", "ecode.serial.read", "ecode.order.data.download", "ecode.order.data.read", "ecode.order.status.read", "ecode.order.create", "webhooks.read", "webhooks.write", "guest.order.write", "guest.order.read", "ecode.bulk.cancel", "account.balance.read", "ecode.order.cancel", "engagement.read", "engagement.write", "favorites", "tts", "content.integration", "banners.read", "banners.write", "banners.destroy", "employee.assistant.content.read", "event.dispatching.write", "text.generation.write", "legal_documents.read", "legal_documents.write", "consent.read", "consent.write", "smartfinder.sponsored_terms.write", "sp.benefit.pot.balance.read", "sp.benefit.pot.product.read", "sp.benefit.pot.configuration.read", "globalbenefits.payroll.read"]

CAND = ["account.balance.read", "account.read", "banners.destroy", "banners.read", "banners.write", "boost.admin", "boost.read", "boost.write", "checkout.basket.read", "checkout.basket.write", "checkout.payment", "client", "comms.blogs", "comms.emaildigest", "comms.smarthub", "consent.read", "consent.write", "content.integration", "content.read", "content.write", "credential", "credential.access", "credential.admin", "credential.create", "credential.delete", "credential.list", "credential.manage", "credential.read", "credential.read.write", "credential.readOnly", "credential.readWrite", "credential.update", "credential.view", "credential.write", "credentials", "credentials.access", "credentials.admin", "credentials.create", "credentials.delete", "credentials.list", "credentials.manage", "credentials.read", "credentials.read.write", "credentials.readOnly", "credentials.readWrite", "credentials.update", "credentials.view", "credentials.write", "device.manage", "ecode.bulk.cancel", "ecode.cancel", "ecode.order.cancel", "ecode.order.create", "ecode.order.data.download", "ecode.order.data.read", "ecode.order.status.read", "ecode.serial.read", "ecode.validate", "email", "employee.assistant.content.read", "engagement.read", "engagement.write", "event.dispatching.write", "external.recognition.write", "favorites", "globalbenefits.application.admin", "globalbenefits.payroll.read", "globalbenefits.subscription.application.admin", "guest.order.read", "guest.order.write", "hubs.destroy", "hubs.read", "hubs.write", "integrations.read", "integrations.write", "legal_documents.read", "legal_documents.write", "member", "member.state.revoked", "newsletter.admin", "newsletter.read", "notification.preferences.read", "notification.preferences.write", "notification.read", "notification.write", "on-behalf-of", "on_behalf_of", "onboarding.read", "onboarding.write", "openid", "otp.send", "otp.verify", "partner", "partner.access", "partner.admin", "partner.create", "partner.credentials", "partner.credentials.access", "partner.credentials.admin", "partner.credentials.create", "partner.credentials.delete", "partner.credentials.list", "partner.credentials.manage", "partner.credentials.read", "partner.credentials.read.write", "partner.credentials.readOnly", "partner.credentials.readWrite", "partner.credentials.update", "partner.credentials.view", "partner.credentials.write", "partner.delete", "partner.list", "partner.manage", "partner.read", "partner.read.write", "partner.readOnly", "partner.readWrite", "partner.retail_meta", "partner.retail_meta.access", "partner.retail_meta.admin", "partner.retail_meta.create", "partner.retail_meta.delete", "partner.retail_meta.list", "partner.retail_meta.manage", "partner.retail_meta.read", "partner.retail_meta.read.write", "partner.retail_meta.readOnly", "partner.retail_meta.readWrite", "partner.retail_meta.update", "partner.retail_meta.view", "partner.retail_meta.write", "partner.update", "partner.view", "partner.write", "profile", "programme.admin", "programme.create", "programme.modules", "programme.read", "programme.statistics", "programme.write", "recognition.external.read", "recognition.external.write", "recognition.read", "recognition.write", "reporting.all", "retail_meta", "retail_meta.access", "retail_meta.admin", "retail_meta.create", "retail_meta.credential", "retail_meta.credential.access", "retail_meta.credential.admin", "retail_meta.credential.create", "retail_meta.credential.delete", "retail_meta.credential.list", "retail_meta.credential.manage", "retail_meta.credential.read", "retail_meta.credential.read.write", "retail_meta.credential.readOnly", "retail_meta.credential.readWrite", "retail_meta.credential.update", "retail_meta.credential.view", "retail_meta.credential.write", "retail_meta.credentials", "retail_meta.credentials.access", "retail_meta.credentials.admin", "retail_meta.credentials.create", "retail_meta.credentials.delete", "retail_meta.credentials.list", "retail_meta.credentials.manage", "retail_meta.credentials.read", "retail_meta.credentials.read.write", "retail_meta.credentials.readOnly", "retail_meta.credentials.readWrite", "retail_meta.credentials.update", "retail_meta.credentials.view", "retail_meta.credentials.write", "retail_meta.delete", "retail_meta.list", "retail_meta.manage", "retail_meta.product.read", "retail_meta.product.write", "retail_meta.read", "retail_meta.read.write", "retail_meta.readOnly", "retail_meta.readWrite", "retail_meta.schema.read", "retail_meta.schema.write", "retail_meta.service.read", "retail_meta.service.write", "retail_meta.supplier", "retail_meta.supplier.access", "retail_meta.supplier.admin", "retail_meta.supplier.create", "retail_meta.supplier.credentials", "retail_meta.supplier.credentials.access", "retail_meta.supplier.credentials.admin", "retail_meta.supplier.credentials.create", "retail_meta.supplier.credentials.delete", "retail_meta.supplier.credentials.list", "retail_meta.supplier.credentials.manage", "retail_meta.supplier.credentials.read", "retail_meta.supplier.credentials.read.write", "retail_meta.supplier.credentials.readOnly", "retail_meta.supplier.credentials.readWrite", "retail_meta.supplier.credentials.update", "retail_meta.supplier.credentials.view", "retail_meta.supplier.credentials.write", "retail_meta.supplier.delete", "retail_meta.supplier.list", "retail_meta.supplier.manage", "retail_meta.supplier.read", "retail_meta.supplier.read.write", "retail_meta.supplier.readOnly", "retail_meta.supplier.readWrite", "retail_meta.supplier.update", "retail_meta.supplier.view", "retail_meta.supplier.write", "retail_meta.suppliers", "retail_meta.suppliers.access", "retail_meta.suppliers.admin", "retail_meta.suppliers.create", "retail_meta.suppliers.credentials", "retail_meta.suppliers.credentials.access", "retail_meta.suppliers.credentials.admin", "retail_meta.suppliers.credentials.create", "retail_meta.suppliers.credentials.delete", "retail_meta.suppliers.credentials.list", "retail_meta.suppliers.credentials.manage", "retail_meta.suppliers.credentials.read", "retail_meta.suppliers.credentials.read.write", "retail_meta.suppliers.credentials.readOnly", "retail_meta.suppliers.credentials.readWrite", "retail_meta.suppliers.credentials.update", "retail_meta.suppliers.credentials.view", "retail_meta.suppliers.credentials.write", "retail_meta.suppliers.delete", "retail_meta.suppliers.list", "retail_meta.suppliers.manage", "retail_meta.suppliers.read", "retail_meta.suppliers.read.write", "retail_meta.suppliers.readOnly", "retail_meta.suppliers.readWrite", "retail_meta.suppliers.update", "retail_meta.suppliers.view", "retail_meta.suppliers.write", "retail_meta.update", "retail_meta.view", "retail_meta.write", "retailers.read", "retailmeta", "retailmeta.access", "retailmeta.admin", "retailmeta.create", "retailmeta.delete", "retailmeta.list", "retailmeta.manage", "retailmeta.read", "retailmeta.read.write", "retailmeta.readOnly", "retailmeta.readWrite", "retailmeta.update", "retailmeta.view", "retailmeta.write", "reward.credit", "rr.rules.admin", "scheme.order.read", "scim.credentials.read", "scim.provision", "scim.read", "scim.readOnly", "scim.readWrite", "scim.write", "smartfinder.sponsored_terms.write", "smarthub.feed.client.read", "smarthub.feed.client.write", "smarthub.feed.partner.write", "smarthub.layout.read", "smarthub.search", "smartpay.user", "sp.admin", "sp.application.admin", "sp.basket.apply", "sp.basket.delete", "sp.basket.read", "sp.benefit.pot.balance.read", "sp.benefit.pot.configuration.read", "sp.benefit.pot.product.read", "sp.bike.application.admin", "sp.tech.application.admin", "sp.user.balance.read", "sp.user.find", "sp.user.life.event.request", "sp.user.products.read", "sp.user.write", "sp.vehicle.application.admin", "srw.ecard.read", "srw.feed.comment.read", "srw.feed.comment.reply.read", "srw.feed.comment.reply.write", "srw.feed.comment.write", "srw.feed.delete", "srw.feed.filter.delete", "srw.feed.filter.read", "srw.feed.filter.write", "srw.feed.reaction.read", "srw.feed.reaction.toolbar.read", "srw.feed.reaction.write", "srw.feed.read", "srw.feed.write", "srw.user.activity.read", "srw.user.stats.read", "supplier.credential", "supplier.credential.access", "supplier.credential.admin", "supplier.credential.create", "supplier.credential.delete", "supplier.credential.list", "supplier.credential.manage", "supplier.credential.read", "supplier.credential.read.write", "supplier.credential.readOnly", "supplier.credential.readWrite", "supplier.credential.update", "supplier.credential.view", "supplier.credential.write", "supplier.credentials", "supplier.credentials.access", "supplier.credentials.admin", "supplier.credentials.create", "supplier.credentials.delete", "supplier.credentials.list", "supplier.credentials.manage", "supplier.credentials.read", "supplier.credentials.read.write", "supplier.credentials.readOnly", "supplier.credentials.readWrite", "supplier.credentials.update", "supplier.credentials.view", "supplier.credentials.write", "surveys.read", "surveys.write", "text.generation.write", "tier.destroy", "tier.read", "tier.write", "transaction.read", "trs.read", "tts", "user.app.review", "user.details.read", "user.hierarchy.read", "user.instrument.read", "user.instrument.write", "user.order.read", "user.payment.read", "user.payment.write", "user.read", "user.retailers", "user.savings_account", "user.search", "user.search.global", "user.write", "wbc.favourites.read", "wbc.favourites.write", "wbc.items.read", "webhooks.read", "webhooks.write", "wellbeing", "x-on-behalf-of", "xobo"]

def q(x):
    return urllib.parse.quote(x, safe='')

def hreq(method, uri, headers=None, body=None, timeout=25, host=HOST):
    try:
        c = http.client.HTTPSConnection(host, 443, timeout=timeout, context=CTX)
        c.putrequest(method, uri, skip_host=True, skip_accept_encoding=True)
        h = {'Host': host, 'User-Agent': CH}
        if headers:
            h.update(headers)
        for k, v in h.items():
            c.putheader(k, v)
        if body is not None:
            c.putheader('Content-Length', str(len(body)))
        c.endheaders()
        if body:
            c.send(body)
        r = c.getresponse()
        b = r.read(300000)
        hd = {k.lower(): v for k, v in r.getheaders()}
        c.close()
        return r.status, hd, b
    except Exception as e:
        return -1, {}, repr(e).encode()[:160]

def parse_tok(b):
    try:
        j = json.loads(b)
        t = j.get('access_token', '')
        if not t:
            return '', None, '', ''
        p = t.split('.')[1]; p += '=' * (-len(p) % 4)
        c = json.loads(base64.urlsafe_b64decode(p))
        return t, c.get('scopes'), c.get('sub', ''), t
    except Exception:
        return '', None, '', ''

def mint(extra='', host=HOST):
    body = ('grant_type=partner&client_id=%s&client_secret=%s&partner_id=179%s' % (CID, CSEC, extra)).encode()
    s, hd, b = hreq('POST', '/auth/access_token',
                    {'Content-Type': 'application/x-www-form-urlencoded', 'Accept': ACC3},
                    body, host=host, timeout=30)
    t, sc, sub, _ = parse_tok(b)
    return s, t, sc, sub, b[:140]

def scstr(sc):
    if sc is None: return 'NONE'
    if isinstance(sc, list): return ','.join(sc)
    return str(sc)

def lsc(label, qs=None, tok=None):
    uri = '/helpers/lookup-scopes' + ('?' + qs if qs is not None else '')
    s, hd, b = hreq('GET', uri, {'Authorization': 'Bearer ' + (tok or ''), 'Accept': ACC3})
    keys = None
    try:
        j = json.loads(b)
        if isinstance(j, dict): keys = list(j.keys())
    except Exception:
        pass
    print('M|%s|%d|%d|%s' % (label, s, len(b), (','.join(keys)[:150] if keys is not None else b[:110].decode('utf8','replace').replace('\n', ' '))), flush=True)
    return s, b, keys

def main():
    s, TOK, SC, SUB, bb = mint()
    print('AUTH|%d|%s|%s|%s' % (s, scstr(SC), SUB, bb[:80].decode('utf8','replace')), flush=True)
    if not TOK:
        print('NO TOKEN'); return

    lsc('none', None, TOK)
    lsc('empty', 'scopes=', TOK)
    s1, b1, k1 = lsc('one', 'scopes=scim.readOnly', TOK)
    s2, b2, k2 = lsc('sp2', 'scopes=' + q('scim.readOnly retail_meta.supplier.read'), TOK)
    s3, b3, k3 = lsc('cm2', 'scopes=' + q('scim.readOnly,retail_meta.supplier.read'), TOK)
    lsc('unk', 'scopes=zzznotascope.zzz', TOK)
    s5, b5, k5 = lsc('mix', 'scopes=' + q('scim.readOnly zzznotascope.zzz'), TOK)
    lsc('rep', 'scopes=scim.readOnly&scopes=retail_meta.supplier.read', TOK)
    lsc('star', 'scopes=*', TOK)
    lsc('all', 'scopes=all', TOK)
    lsc('pct', 'scopes=%25', TOK)
    lsc('sing', 'scope=scim.readOnly', TOK)

    mode = 'single'
    if s2 == 200 and k2 and len(k2) >= 2:
        mode = 'batch'
    elif s2 == 200 and k2:
        mode = 'batch_matched'
    elif s5 == 200 and k5 and len(k5) >= 1:
        mode = 'batch_matched'

    hits = {}
    t0 = time.time()
    if mode in ('batch', 'batch_matched'):
        chunk = 25
        for i in range(0, len(CAND), chunk):
            part = CAND[i:i + chunk]
            uri = '/helpers/lookup-scopes?scopes=' + q(' '.join(part))
            for attempt in range(2):
                s, hd, b = hreq('GET', uri, {'Authorization': 'Bearer ' + TOK, 'Accept': ACC3})
                if s == 200:
                    try: hits.update(json.loads(b))
                    except Exception: pass
                    break
                elif s == 429:
                    time.sleep(2)
                else:
                    break
    else:
        for name in CAND:
            uri = '/helpers/lookup-scopes?scopes=' + q(name)
            s, hd, b = hreq('GET', uri, {'Authorization': 'Bearer ' + TOK, 'Accept': ACC3})
            if s == 200:
                try: hits.update(json.loads(b))
                except Exception: pass

    print('ENUM|mode=%s|n=%d|hits=%d|t=%.1fs' % (mode, len(CAND), len(hits), time.time() - t0), flush=True)

    new = [k for k in hits if k not in set(MEMBER)]
    print('NEWN|%d|%s' % (len(new), ','.join(new)[:500]), flush=True)
    for k in new[:40]:
        print('NEW|%s|%s' % (k, str(hits[k])[:70]), flush=True)

    rel = [k for k in hits if ('retail' in k or 'credential' in k or k.startswith('scim') or 'partner' in k)]
    print('RELN|%d' % len(rel), flush=True)
    for k in rel[:40]:
        print('REL|%s|%s' % (k, str(hits[k])[:90]), flush=True)

    s, hd, b = hreq('GET', '/v3/retailmeta/suppliers/1/credentials',
                    {'Authorization': 'Bearer ' + TOK, 'Accept': ACC3})
    print('E|cred_179|%d|%s' % (s, b[:140].decode('utf8','replace').replace('\n', ' ')), flush=True)
    if hd.get('www-authenticate'):
        print('E|cred_179|WA|%s' % hd.get('www-authenticate')[:120], flush=True)
    s, hd, b = hreq('GET', '/v3/retailmeta/suppliers', {'Authorization': 'Bearer ' + TOK, 'Accept': ACC3})
    print('E|supl_179|%d|%s' % (s, b[:120].decode('utf8','replace').replace('\n', ' ')), flush=True)

    for lab, extra in [('sc_cred', '&scope=' + q('retail_meta.credentials.write')),
                       ('sc_both', '&scope=' + q('scim.readOnly retail_meta.credentials.write')),
                       ('scs_cred', '&scopes=' + q('retail_meta.credentials.write')),
                       ('sc_ecode', '&scope=' + q('ecode.order.data.read'))]:
        s2, t2, sc2, sub2, b2 = mint(extra)
        print('SM|%s|%d|%s|%s' % (lab, s2, scstr(sc2), b2[:70].decode('utf8','replace').replace('\n', ' ')), flush=True)
        if t2 and sc2 and 'retail_meta.credentials.write' in scstr(sc2):
            s3, hd3, b3 = hreq('GET', '/v3/retailmeta/suppliers/1/credentials',
                                {'Authorization': 'Bearer ' + t2, 'Accept': ACC3})
            print('E|cred_%s|%d|%s' % (lab, s3, b3[:140].decode('utf8','replace').replace('\n', ' ')), flush=True)

    s4, t4, sc4, sub4, b4 = mint('', host=IDHOST)
    print('ID|%d|%s|%s' % (s4, scstr(sc4), b4[:80].decode('utf8','replace').replace('\n', ' ')), flush=True)
    s5, t5, sc5, sub5, b5 = mint('&scope=' + q('retail_meta.credentials.write'), host=IDHOST)
    print('IDSC|%d|%s|%s' % (s5, scstr(sc5), b5[:80].decode('utf8','replace').replace('\n', ' ')), flush=True)

    print('DONE', flush=True)

try:
    main()
except Exception:
    print('EXC', traceback.format_exc()[-600:])
