# Created and owned by Shoukhin.
"""Fail-closed explicit JSON Pointer redaction."""
import argparse,copy,json,math,re
MARKER="[REDACTED]"
def pairs(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def reject(_):raise ValueError("nonfinite JSON number")
def parse_pointer(p):
    if not isinstance(p,str) or len(p)>4096:raise ValueError("invalid pointer")
    if p=="":return ()
    if not p.startswith("/"):raise ValueError("invalid pointer")
    tokens=p[1:].split("/")
    if len(tokens)>128 or any(re.search(r"~(?![01])",x) for x in tokens):raise ValueError("invalid pointer encoding")
    return tuple(x.replace("~1","/").replace("~0","~") for x in tokens)
def index(node,token):
    if isinstance(node,dict):
        if token not in node:raise ValueError("pointer missing")
        return token
    if isinstance(node,list):
        if not re.fullmatch(r"0|[1-9][0-9]*",token) or len(token)>10:raise ValueError("invalid array index")
        i=int(token)
        if i>=len(node):raise ValueError("pointer missing")
        return i
    raise ValueError("pointer traverses scalar")
def validate(doc):
    stack=[(doc,0)];n=0
    while stack:
        value,depth=stack.pop();n+=1
        if n>200000 or depth>128:raise ValueError("document too complex")
        if isinstance(value,dict):
            if any(not isinstance(k,str) for k in value):raise ValueError("invalid key")
            stack.extend((v,depth+1) for v in value.values())
        elif isinstance(value,list):stack.extend((v,depth+1) for v in value)
        elif type(value) is float and not math.isfinite(value):raise ValueError("nonfinite number")
        elif value is not None and type(value) not in (str,int,float,bool):raise ValueError("invalid JSON value")
def redact(d):
    if not isinstance(d,dict) or "document" not in d:raise ValueError("document required")
    rules=d.get("pointers")
    if not isinstance(rules,list) or not 1<=len(rules)<=10000:raise ValueError("invalid rules")
    tokens=sorted(parse_pointer(p) for p in rules)
    for a,b in zip(tokens,tokens[1:]):
        if b[:len(a)]==a:raise ValueError("duplicate or overlapping pointer")
    validate(d["document"])
    out=copy.deepcopy(d["document"])
    for path in tokens:
        if not path:out=MARKER;continue
        node=out
        for t in path[:-1]:node=node[index(node,t)]
        node[index(node,path[-1])]=MARKER
    return {"document":out,"applied":len(tokens)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("file");a=p.parse_args()
    try:
        with open(a.file,encoding="utf-8") as f:r=redact(json.load(f,object_pairs_hook=pairs,parse_constant=reject))
        print(json.dumps(r,indent=2,allow_nan=False))
    except (OSError,ValueError,RecursionError):p.error("redaction refused: invalid document or pointer")
if __name__=="__main__":main()
