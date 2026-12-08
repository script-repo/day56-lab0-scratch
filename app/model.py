import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Classifier endpoint redirected")


def configuration():
    names = ["NAI_BASE_URL", "NAI_API_KEY", "NAI_MODEL"]
    values = [os.environ.get(n, "").strip() for n in names]
    if not all(values):
        raise ValueError("Live mode requires NAI_BASE_URL, NAI_API_KEY, NAI_MODEL")
    base, key, model = values
    u = urlsplit(base)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError("Live classifier URL must be an HTTPS API base")
    return base.rstrip("/"), key, model

def plan_remote(message):
    base,key,model=configuration()
    payload={"model":model,"temperature":0,"max_tokens":100,
             "messages":[{"role":"system","content":"Return only a JSON array of needed fictional specialist labels: research, analyse, draft. No tools or approvals. Unsupported: []."},
                         {"role":"user","content":json.dumps({"synthetic_request":message})}]}
    req=Request(f"{base}/chat/completions",data=json.dumps(payload).encode(),headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},method="POST")
    with build_opener(NoRedirect()).open(req,timeout=15) as res:
        return json.loads(json.loads(res.read(32768))["choices"][0]["message"]["content"])
