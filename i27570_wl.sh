#!/bin/bash
set +e
echo "HOST=$(hostname)"
echo "EGRESS_CHECKIP=$(curl -sS -m 8 https://checkip.amazonaws.com 2>&1 | tr -d '\n\r')"
echo "EGRESS_IPIFY=$(curl -sS -m 8 https://api.ipify.org 2>&1 | tr -d '\n\r')"
for h in webservices.storedvalue.com webservices-cert.storedvalue.com svc.storedvalue.com svc-cert.storedvalue.com; do
  echo "DNS $h -> $(getent hosts $h | head -1 | tr '\n' ' ')"
done
echo "--- 1) WSDL prod webservices.storedvalue.com ---"
curl -sS -m 15 -k -o /tmp/w1 -w "STATUS %{http_code} len=%{size_download} tls=%{ssl_verify_result}\n" 'https://webservices.storedvalue.com/svsxml/services/SVSXMLWay?wsdl' 2>&1
head -c 100 /tmp/w1 | tr '\n' ' '; echo
echo "--- 2) WSDL cert webservices-cert.storedvalue.com ---"
curl -sS -m 15 -k -o /tmp/w2 -w "STATUS %{http_code} len=%{size_download}\n" 'https://webservices-cert.storedvalue.com/svsxml/services/SVSXMLWay?wsdl' 2>&1
head -c 100 /tmp/w2 | tr '\n' ' '; echo
cat > /tmp/soap_inner.xml <<'XML'
<request>
        <bean:amount><bean:amount>0.00</bean:amount><bean:currency>840</bean:currency></bean:amount>
        <bean:card><bean:cardCurrency>840</bean:cardCurrency><bean:cardNumber>5045075661270300485</bean:cardNumber><bean:pinNumber>2810</bean:pinNumber><bean:cardExpiration/><bean:cardTrackOne/><bean:cardTrackTwo/><bean:eovDate/></bean:card>
        <bean:merchant><bean:merchantName>Test</bean:merchantName><bean:merchantNumber>10001242</bean:merchantNumber><bean:storeNumber>1234</bean:storeNumber><bean:division>00000</bean:division></bean:merchant>
        <bean:invoiceNumber>00000001</bean:invoiceNumber>
        <bean:routingID>6006492606500000000</bean:routingID>
        <bean:stan>123456</bean:stan>
        <bean:transactionID>123456789</bean:transactionID>
        <bean:checkForDuplicate>false</bean:checkForDuplicate>
        <bean:date>2026-12-27T10:00:00Z</bean:date>
      </request>
XML
mk_soap() {
  local hdr="$1" out="$2"
  {
    printf '%s\n' '<?xml version="1.0" encoding="UTF-8"?>'
    printf '%s\n' '<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:svc="http://service.svsxml.svs.com" xmlns:bean="http://beans.svsxml.svs.com">'
    printf '<soapenv:Header>%s</soapenv:Header>\n' "$hdr"
    printf '%s\n' '<soapenv:Body><svc:balanceInquiry>'
    cat /tmp/soap_inner.xml
    printf '%s\n' '</svc:balanceInquiry></soapenv:Body></soapenv:Envelope>'
  } > "$out"
}
HDR_WSSE='<wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd" soapenv:mustUnderstand="1"><wsse:UsernameToken><wsse:Username>DXRWG</wsse:Username><wsse:Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordText">DXRWG</wsse:Password></wsse:UsernameToken></wsse:Security>'
mk_soap '' /tmp/soap_noauth.xml
mk_soap "$HDR_WSSE" /tmp/soap_wsse.xml
echo "--- 3) SOAP prod NOAUTH ---"
curl -sS -m 20 -k -o /tmp/s1 -w "STATUS %{http_code} len=%{size_download}\n" -H 'Content-Type: text/xml; charset=utf-8' -H 'SOAPAction: "balanceInquiry"' --data-binary @/tmp/soap_noauth.xml 'https://webservices.storedvalue.com/svsxml/services/SVSXMLWay' 2>&1
grep -oE '<faultcode[^>]*>[^<]*|<faultstring>[^<]*' /tmp/s1 | head -3 | tr '\n' ' '; echo
echo "--- 4) SOAP prod WSSE DXRWG/DXRWG ---"
curl -sS -m 20 -k -o /tmp/s2 -w "STATUS %{http_code} len=%{size_download}\n" -H 'Content-Type: text/xml; charset=utf-8' -H 'SOAPAction: "balanceInquiry"' --data-binary @/tmp/soap_wsse.xml 'https://webservices.storedvalue.com/svsxml/services/SVSXMLWay' 2>&1
grep -oE '<faultcode[^>]*>[^<]*|<faultstring>[^<]*' /tmp/s2 | head -3 | tr '\n' ' '; echo
echo "--- 5) svc prod / ---"
curl -sS -m 15 -k -o /tmp/c1 -w "STATUS %{http_code} len=%{size_download}\n" 'https://svc.storedvalue.com/' 2>&1
echo "--- 6) svc prod /oltp-gift/ ---"
curl -sS -m 15 -k -o /tmp/c2 -w "STATUS %{http_code} len=%{size_download}\n" 'https://svc.storedvalue.com/oltp-gift/' 2>&1
echo "--- 7) svc prod authenticate GET no header ---"
curl -sS -m 15 -k -o /tmp/c3 -w "STATUS %{http_code} len=%{size_download}\n" 'https://svc.storedvalue.com/oltp-gift/authenticate/' 2>&1
head -c 120 /tmp/c3 | tr '\n' ' '; echo
echo "--- 8) svc prod authenticate GET Auth-Id DXRWG ---"
curl -sS -m 15 -k -o /tmp/c4 -w "STATUS %{http_code} len=%{size_download}\n" -H 'Auth-Id: DXRWG' -H 'Accept: application/json' 'https://svc.storedvalue.com/oltp-gift/authenticate/' 2>&1
head -c 200 /tmp/c4 | tr '\n' ' '; echo
echo "--- 9) svc prod authenticate POST Auth-Id DXRWG empty ---"
curl -sS -m 15 -k -o /tmp/c5 -w "STATUS %{http_code} len=%{size_download}\n" -X POST -H 'Auth-Id: DXRWG' -H 'Content-Type: application/json' -H 'Accept: application/json' --data-binary '' 'https://svc.storedvalue.com/oltp-gift/authenticate/' 2>&1
head -c 200 /tmp/c5 | tr '\n' ' '; echo
echo "--- 10) svc-cert /oltp-gift/authenticate/ GET Auth-Id DXRWG ---"
curl -sS -m 15 -k -o /tmp/c6 -w "STATUS %{http_code} len=%{size_download}\n" -H 'Auth-Id: DXRWG' -H 'Accept: application/json' 'https://svc-cert.storedvalue.com/oltp-gift/authenticate/' 2>&1
head -c 200 /tmp/c6 | tr '\n' ' '; echo
echo "--- 11) svc-cert / ---"
curl -sS -m 15 -k -o /tmp/c7 -w "STATUS %{http_code} len=%{size_download}\n" 'https://svc-cert.storedvalue.com/' 2>&1
head -c 100 /tmp/c7 | tr '\n' ' '; echo
echo "--- 12) svc prod balance-inquiry POST Auth-Id DXRWG {} ---"
curl -sS -m 15 -k -o /tmp/c8 -w "STATUS %{http_code} len=%{size_download}\n" -X POST -H 'Auth-Id: DXRWG' -H 'Content-Type: application/json' -H 'Accept: application/json' --data-binary '{}' 'https://svc.storedvalue.com/oltp-gift/v1/balance-inquiry' 2>&1
head -c 200 /tmp/c8 | tr '\n' ' '; echo
echo "--- DONE ---"
