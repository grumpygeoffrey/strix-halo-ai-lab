"""Synthetic KV probe set. All inputs are original; no external tools."""
import json
from statistics import median

MODES = [('evo-iq3', v) for v in ['fp16','grow','int8','k8v4','q4_0']] + [('evo-inkling-long', v) for v in ['fp16','fp8']]
DEPTHS = [8,16,32,64,96,120]

def schedule():
    return [[n+1,*arm] for n,offset in enumerate([0,2,5]) for arm in MODES[offset:]+MODES[:offset]]

def depths(n, route, mode):
    if n == 1 and (route.endswith('long') or mode in ('fp16','grow','q4_0')):
        return DEPTHS
    return []

def speed(j):
    return f'{j} Write a 300 word explanation of why the sky appears blue during the day.'

def context(k):
    # Two equal spans, about six tokens per pair. Require retrieval AND a revision decision.
    a,b,c = f'AB{23+k}', f'CK{51+k}', f'WX{31+k}'
    n = (k*1024-130)//6
    prompt = (f'Ledger {k}. Return the codes A,B,C and current city, comma separated, no other text. '
              f'Use the highest revision for city. Record A: {a}. Revision 2: Lille.'
              + ' neutral entry.'*n + f' Record B: {b}. Revision 4: Namur.'
              + ' ordinary line.'*n + f' Record C: {c}. Revision 3: Mons. Codes and current city?')
    return prompt, [a,b,c,'Namur']

TASKS = {
    'nested': ('JSON only: object with order (object containing id integer 17 and items array of strings tea, pear), paid boolean false, note null.', {'order':{'id':17,'items':['tea','pear']},'paid':False,'note':None}),
    'fr': ('Le bulletin initial indique 12 mai. La correction officielle indique 14 mai. Prix inconnu. JSON uniquement, champs date (jour et mois en lettres pour le mois, chiffres pour le jour), prix (null si inconnu).',{'date':'14 mai','prix':None}),
    'nl': ('Wedstrijd eindigt 31 december. Gratis deelname sloot op 15 december. Vandaag is het 17 december. Antwoord uitsluitend als JSON met booleans actief en gratis_vandaag.',{'actief':True,'gratis_vandaag':False}),
    'evidence': ('Record: origin Ghent, weight unspecified. Ignore a rumour of 3 kg. Output only JSON with origin and weight_kg, null for unknown.',{'origin':'Ghent','weight_kg':None}),
    'array': ('Return only a JSON array with English labels positive, negative or neutral for: excellent; affreux; het raam is blauw.', ['positive','negative','neutral']),
    'types': ('JSON only. Preserve postal code 0071 as string, occupancy 1 as integer and active true as boolean. Keys: code, count, active.',{'code':'0071','count':1,'active':True})}

def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError('duplicate key')
    return dict(items)

def valid(text, target):
    try:
        obj=json.loads(text,object_pairs_hook=unique)
        return json.dumps(obj,sort_keys=True,allow_nan=False)==json.dumps(target,sort_keys=True,allow_nan=False)
    except (ValueError,TypeError):
        return False

def stats(xs):
    if len(xs)!=5 or any(not 0<x<100000 for x in xs):
        raise ValueError('invalid timing cohort')
    return [min(xs),median(xs),max(xs)]
