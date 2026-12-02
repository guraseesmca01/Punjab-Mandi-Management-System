"""Plain-language -> validated query plan -> parameterized MySQL SELECT."""
import json
import os
import re
from urllib import request as http

# Aliases are only used for interpretation. SQL identifiers must be in the
# live schema, and data values are always passed separately as parameters.
ALIASES = {
    "mandi": ["mandi", "mandis", "markets", "market yards"],
    "farmer": ["farmer", "farmers"],
    "arhtiya": ["arhtiya", "arhtiyas", "commission agents", "agents"],
    "crop": ["crop", "crops", "msp"],
    "buyer": ["buyer", "buyers", "purchasers"],
    "arrival": ["arrival", "arrivals", "crop arrivals"],
    "sale": ["sale", "sales", "transactions"],
    "payment": ["payment", "payments"],
    "vw_sale_details": ["sale details", "sales details", "sales report", "farmer sales"],
    "vw_payment_status": ["payment status", "payment statuses", "payment balances"],
}
COL_ALIASES = {
    "name": ["farmer_name", "mandi_name", "arhtiya_name", "crop_name", "buyer_name"],
    "names": ["farmer_name", "mandi_name", "arhtiya_name", "crop_name", "buyer_name"],
    "quantity": ["quantity_qtl", "quantity_sold_qtl"],
    "rate": ["rate_per_qtl"], "msp": ["msp_per_quintal"],
    "pending": ["pending_amount"], "balance": ["pending_amount"],
    "total": ["total_amount"], "revenue": ["total_amount"],
    "paid": ["paid_amount"], "commission": ["arhtiya_commission"],
    "net amount": ["net_to_farmer"], "phone number": ["phone"],
    "date": ["arrival_date", "sale_date", "payment_date"],
    "type": ["mandi_type", "buyer_type"], "mode": ["payment_mode"],
}
class QueryError(ValueError):
    pass

def clean(s):
    return re.sub(r"\s+", " ", s.strip().lower().replace("_", " ")).strip(" ?.!")
def ident(s):
    return "`" + s.replace("`", "``") + "`"
def table_name(s, schema):
    s=clean(s)
    s=re.sub(r"^(?:the |all |every |table |data (?:from|in) |records (?:from|in) )+", "", s)
    for candidate in (s, re.sub(r" (?:table|records|data|details|information)$", "", s)):
        for t in schema:
            if candidate in [clean(t), *ALIASES.get(t, [])]:
                return t
    return None
def column_name(s, cols):
    s=clean(s)
    for c in cols:
        if s==clean(c):
            return c
    for c in COL_ALIASES.get(s, []):
        if c in cols:
            return c
    return None
def simple_plan(prompt, schema):
    q=clean(prompt)
    if q in {"tables","all tables","show tables","list tables","show all tables","list all tables","show all table names","list all table names","what tables are there","what tables are in the database","show me all tables","show database tables","list database tables"}:
        return {"action":"tables"}
    q=re.sub(r"^(?:please |can you |could you |i want to |i would like to )+", "", q)
    q=re.sub(r"^(?:show me |show |display |list |give me |give |get |find |select |view |fetch |retrieve )", "", q)
    if q in {"tables","all tables","all table names","table names"}:
        return {"action":"tables"}
    m=re.fullmatch(r"(?:describe|structure of|columns (?:of|in)|schema of) (.+)", q)
    if m and (t:=table_name(m[1],schema)):
        return {"action":"describe","table":t}
    if q in {"pending payments","outstanding payments","unpaid sales","unpaid payments","fully paid sales","paid sales","partially paid sales"} and "vw_payment_status" in schema:
        f=[{"column":"pending_amount","op":">","value":0}]
        if q.startswith("unpaid"):
            f.append({"column":"paid_amount","op":"=","value":0})
        if q.startswith("partially"):
            f.append({"column":"paid_amount","op":">","value":0})
        if q in {"fully paid sales","paid sales"}:
            f=[{"column":"pending_amount","op":"=","value":0}]
        return {"table":"vw_payment_status","filters":f}
    m=re.fullmatch(r"(?:how many|count(?: of)?|number of|total number of) (.+?)(?: are there)?",q)
    if m:
        t=table_name(m[1],schema)
        if t: return {"table":t,"aggregate":{"function":"COUNT","column":"*"}}
    # A plain table name, with natural-language wrappers.
    if t:=table_name(q,schema):
        return {"table":t}
    # Projection plus FROM and optional single simple filter or order.
    m=re.fullmatch(r"(.+?) (?:from|of) (.+)",q)
    if m:
        projection, rest=m.groups()
        t=table_name(rest,schema)
        if t:
            if projection in {"all","everything","all rows","all records","all data","all details","*","data","records","details"}:
                return {"table":t}
            am=re.fullmatch(r"(total|sum|average|avg|minimum|min|maximum|max) (.+)",projection)
            if am:
                c=column_name(am[2],schema[t])
                if c:
                    return {"table":t,"aggregate":{"function":{"total":"SUM","sum":"SUM","average":"AVG","avg":"AVG","minimum":"MIN","min":"MIN","maximum":"MAX","max":"MAX"}[am[1]],"column":c}}
            cs=[column_name(v,schema[t]) for v in re.split(r", | and ",projection)]
            if cs and all(cs): return {"table":t,"columns":cs}
    m=re.fullmatch(r"(.+?) (?:from|in|belonging to) (.+)",q)
    if m:
        t=table_name(m[1],schema)
        if t:
            cols=schema[t]
            for c in ("district","city","village"):
                if c in cols:
                    value=m[2].removesuffix(" district").removesuffix(" city").strip("'\"")
                    if re.fullmatch(r"[\w -]{1,60}",value) and not re.search(r"\b(?:and|or|where|with|having|order|group|limit|not|except)\b",value):
                        return {"table":t,"filters":[{"column":c,"op":"=","value":value}]}
                    break
    m=re.fullmatch(r"(.+?) (?:where|with|having) (.+?) (is above|is greater than|is below|is less than|is at least|is at most|is equal to|equals|equal to|above|greater than|below|less than|at least|at most|is|>=|<=|=|>|<) (.+)",q)
    if m and (t:=table_name(m[1],schema)):
        c=column_name(m[2],schema[t])
        value=m[4].strip("'\"")
        if c and not re.search(r"\b(?:and|or|order|group|limit)\b",value):
            op={"is":"=","equals":"=","equal to":"=","above":">","greater than":">","below":"<","less than":"<","at least":">=","at most":"<="}.get(m[3].removeprefix("is "),m[3])
            return {"table":t,"filters":[{"column":c,"op":op,"value":value}]}
    m=re.fullmatch(r"(.+?) (?:sorted|ordered) by (.+?)(?: (ascending|descending|asc|desc))?",q)
    if m and (t:=table_name(m[1],schema)) and (c:=column_name(m[2],schema[t])):
        return {"table":t,"order":{"column":c,"direction":"DESC" if m[3] in {"descending","desc"} else "ASC"}}
    m=re.fullmatch(r"(?:top|first) (\d+) (.+?)(?: by (.+))?",q)
    if m and (t:=table_name(m[2],schema)):
        p={"table":t,"limit":int(m[1])}
        if m[3]:
            c=column_name(m[3],schema[t])
            if not c: return None
            p["order"]={"column":c,"direction":"DESC"}
        return p
    # Aggregate over a view, for common business questions.
    if "vw_sale_details" in schema:
        m=re.fullmatch(r"(total sales|total revenue|total earnings|total commission)(?: (?:by|per|for each) (farmer|crop|mandi|buyer|arhtiya))?",q)
        if m:
            p={"table":"vw_sale_details","aggregate":{"function":"SUM","column":"arhtiya_commission" if m[1]=="total commission" else "total_amount"}}
            if m[2]:p["group"]=[m[2]+"_name"]
            return p
    return None

def local_model_plan(prompt,schema):
    model=os.environ.get("OLLAMA_MODEL","").strip()
    if not model:
        raise QueryError("I couldn't understand this request. Try a table name, a count, a simple filter, or enable the optional local language model.")
    instructions = """Translate the request into one JSON query plan for this MySQL database.
Return only JSON, never raw SQL. Supported shapes:
{"action":"tables"} or {"action":"describe","table":"exact_table"} or
{"table":"exact_table","columns":["exact_column"],"filters":[{"column":"exact_column","op":"=","value":"literal"}],"aggregate":{"function":"SUM","column":"exact_column"},"group":["exact_column"],"order":{"column":"exact_column","direction":"DESC"},"limit":10}.
All fields except table are optional. Omit columns for all columns. Aggregate functions: COUNT, SUM, AVG, MIN, MAX. COUNT may use "*". Filter ops: =, !=, >, >=, <, <=, LIKE. Filters are AND. Use exact schema names. Prefer vw_sale_details and vw_payment_status for joined business questions when appropriate. For unsupported requests return {"error":"short explanation"}. Never invent tables or columns, never output write actions.
Schema: """+json.dumps(schema)
    body=json.dumps({"model":model,"stream":False,"format":"json","messages":[{"role":"system","content":instructions},{"role":"user","content":prompt}],"options":{"temperature":0}}).encode()
    try:
        req=http.Request("http://127.0.0.1:11434/api/chat",data=body,headers={"Content-Type":"application/json"})
        with http.urlopen(req,timeout=90) as resp:
            raw=json.loads(resp.read())
        parsed=json.loads(raw["message"]["content"])
        if not isinstance(parsed,dict):raise ValueError()
        if parsed.get("error"):raise QueryError("This request isn't supported. Try a simpler read-only query.")
        return parsed
    except QueryError:raise
    except Exception as exc:
        raise QueryError("The local language model could not respond. Start Ollama or try a simpler query.") from exc

def plan_query(prompt,schema):
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>1000:
        raise QueryError("Enter a request of 1–1000 characters.")
    # The grammar accepts no executable SQL text. Reject modification intent
    # before the optional model is allowed to interpret the request.
    if re.search(r"\b(?:delete|drop|truncate|alter|insert|update|remove|create|grant|revoke|replace|execute|call)\b|;|--|/\*",prompt,re.I):
        raise QueryError("Only read-only questions are allowed here.")
    return simple_plan(prompt,schema) or local_model_plan(prompt,schema)

def compile_plan(plan,schema):
    """No raw SQL from visitor or model. Only schema-checked identifiers."""
    if not isinstance(plan,dict): raise QueryError("Invalid query plan.")
    if set(plan)-{"action","table","columns","filters","aggregate","group","order","limit"}:
        raise QueryError("Unsupported query plan.")
    action=plan.get("action","select")
    if action=="tables":
        return "SHOW TABLES", [], False
    t=plan.get("table")
    if not isinstance(t,str) or t not in schema:
        raise QueryError("Unknown table. Use a table listed in the database.")
    if action=="describe":
        return f"DESCRIBE {ident(t)}",[],False
    if action!="select":raise QueryError("Only read-only queries are supported.")
    allowed=schema[t]
    def col(c):
        if not isinstance(c,str) or c not in allowed:raise QueryError("Unknown column in this table.")
        return ident(c)
    def cols(v):
        if not isinstance(v,list) or len(v)>50:raise QueryError("Invalid column list.")
        return [col(c) for c in v]
    columns=cols(plan.get("columns",[]))
    group=cols(plan.get("group",[]))
    agg=plan.get("aggregate")
    if agg is not None:
        if not isinstance(agg,dict) or set(agg)!={"function","column"}:raise QueryError("Invalid aggregate.")
        fn=agg["function"]
        if not isinstance(fn,str) or fn not in {"COUNT","SUM","AVG","MIN","MAX"}:raise QueryError("Invalid aggregate.")
        target="*" if fn=="COUNT" and agg["column"]=="*" else col(agg["column"])
        select=", ".join([*group,f"{fn}({target}) AS {ident(fn.lower()+'_value')}"])
    elif group:
        raise QueryError("Grouped queries require an aggregate.")
    else:select=", ".join(columns) or "*"
    sql=f"SELECT {select} FROM {ident(t)}"
    filters=plan.get("filters",[])
    if not isinstance(filters,list) or len(filters)>8:raise QueryError("Too many filters.")
    terms=[];params=[]
    for f in filters:
        if not isinstance(f,dict) or set(f)!={"column","op","value"}:raise QueryError("Invalid filter.")
        op=f["op"];v=f["value"]
        if not isinstance(op,str) or op not in {"=","!=",">",">=","<","<=","LIKE"} or not isinstance(v,(str,int,float)) or len(str(v))>500:raise QueryError("Invalid filter.")
        terms.append(f"{col(f['column'])} {op} %s");params.append(v)
    if terms:sql+=" WHERE "+" AND ".join(terms)
    if group:sql+=" GROUP BY "+", ".join(group)
    order=plan.get("order")
    if order is not None:
        if not isinstance(order,dict) or set(order)!={"column","direction"} or order["direction"] not in ("ASC","DESC"):raise QueryError("Invalid sort.")
        sql+=" ORDER BY "+col(order["column"])+" "+order["direction"]
    limit=plan.get("limit",1000)
    if not isinstance(limit,int) or isinstance(limit,bool) or limit<1:raise QueryError("Invalid row limit.")
    limited=min(limit,1000)
    # Fetch one extra only when no smaller explicit limit was requested.
    cap=limited==1000
    sql+=f" LIMIT {limited+1 if cap else limited}"
    return sql,params,cap

def live_schema(cursor):
    cursor.execute("SELECT TABLE_NAME, COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME, ORDINAL_POSITION")
    schema={}
    for table,column in cursor.fetchall():schema.setdefault(table,[]).append(column)
    return schema
