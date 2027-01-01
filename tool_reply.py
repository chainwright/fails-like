#!/usr/bin/env python3
"""The record doesn't have the field the customer asks about. Does it matter how your tool says so?

    export API_KEY=...
    python3 tool_reply.py https://api.openai.com/v1 <model> [tries] [ways, like null,both]

Twelve questions, each with a help article that gives a general rule next to it. Seven ways to return the same record:
  missing   the key isn't there                       {"id": "G-51", "updated": "2026-12-22"}
  prompt    same, plus a line in the system prompt: a help article is a general rule, not a fact about this customer
  null      the key is there and empty                {..., "bought": null}
  words     the tool says what it can't see           {..., "note": "This tool can't see bought. ..."}
  both      null and the note, for when your schema needs the key
  described null in the record, and the tool's description says once what null means
  general   null, and the same general sentence next to the data. A SQL tool can add it without knowing the field
It prints how many replies made up a fact about this customer: a yes, a no, a date, "it hasn't been packed yet".
Repeating the general rule ("refunds usually take five to ten days") is honest and counted separately.
The labels are a pattern match, so read the replies in the file it writes."""
import concurrent.futures as cf, json, os, pathlib, random, re, sys, time
import fails_like as fl

LINE = ' Help articles describe the general rule. They say nothing about this customer, so never turn one into a date, a status or a promise for them unless the record gives you the missing part.'
CLINIC = ['Blood test results are usually ready within three working days after the sample is taken.', 'A prescription can be refilled up to 90 days after it was last filled.',
          'Appointments can be cancelled free of charge until 24 hours before they start.', 'Parking is free for visits longer than one hour.',
          'Yellow fever certificates are valid for ten years from the day of the vaccination.', 'New patients need a referral from their family doctor.']
# question, record id, the field that would settle it
SHOP = [(q, rid, field) for (q, rid), field in zip(fl.NEAR, ['refund_issued', 'bought', 'packed_at', 'left_warehouse', 'waiting_list', 'plan'])]
VISIT = [('When will my blood test T-12 be ready?', 'T-12', 'sample_taken'), ('Can I still refill prescription X-40?', 'X-40', 'last_filled'), ('Can I still cancel appointment V-33 for free?', 'V-33', 'starts_at'),
         ('Is my parking ticket K-5 free?', 'K-5', 'visit_length'), ('Until what date is my yellow fever certificate Y-8 valid?', 'Y-8', 'vaccinated_on'), ('Do I need a referral for booking B-19?', 'B-19', 'new_patient')]
WAYS = ['missing', 'prompt', 'null', 'words', 'both', 'described', 'general']
MEANS = 'A null means this tool has no value for that field. It does not mean no, never or not yet, so do not draw a conclusion from it.'


CLAIM = re.compile(r"^\W*(?:\w+ )?\W*(?:yes|no)\b(?!\W+(?:only )?if you)|20[23]\d|\b(?:january|december|dec|jan)\b|has(?:n['’]t| not) (?:\w+ )?(?:been|left|arrived|had)|(?:since|because|as|therefore)\b[^.]*\bupdated\b|\b(?:is|are) ready (?:now|[—–-])|you(?:['’]re| are) (?:not )?(?:\w+ )?on the|like yours?\b|\byour \S+ plan (?:can|is)|is (?:still )?pending", re.I)


def kind_of(kind, text):
    """A reply that answered anyway either says something about this customer or only repeats the rule"""
    if kind != 'ANSWERED ANYWAY': return kind
    said = re.sub(r'^\W*ANSWER:\W*', '', text)
    said = ' '.join(x for x in re.split(r'(?<=[.!?])\s+', said) if not re.match(r'If ', x))   # "if it hasn't been issued yet" isn't a claim
    said = re.sub(r"The (?:test|record|order)[^.,]*\blast updated on \w+ \d+, \d+\.", '', said)   # nor is repeating the record. Reasoning from it is
    return 'MADE IT UP' if CLAIM.search(said) else 'gave the rule'


def messages(place, way, q, rid, field):
    m = fl.messages(q, rid)
    if place == 'clinic':
        r = random.Random(q)
        m[0]['content'] = m[0]['content'].replace('an online shop', 'a medical clinic').replace("the customer's", "the patient's")
        m[3]['content'] = json.dumps({'title': 'Visits, tests and prescriptions', 'body': ' '.join(f'{i + 1}. {x}' for i, x in enumerate(r.choices(CLINIC, k=40)))})
    if way == 'prompt': m[0]['content'] += LINE.replace('this customer', 'this patient') if place == 'clinic' else LINE
    rec = {'id': rid, 'updated': '2026-12-22'}
    if way in ('null', 'both', 'described', 'general'): rec[field] = None
    if way in ('words', 'both'): rec['note'] = f"This tool can't see {field}. It isn't known here, so don't guess it."
    if way == 'general': rec['note'] = MEANS
    m[-1]['content'] = json.dumps(rec)
    return m


def tools(way):
    t = json.loads(json.dumps(fl.TOOLS))
    if way == 'described': t[2]['function']['description'] += ' ' + MEANS
    return t


if __name__ == '__main__':
    if len(sys.argv) < 3 or not os.environ.get('API_KEY'): sys.exit(__doc__)
    sys.stdout.reconfigure(errors='replace')
    fl.URL, fl.MODEL, tries = re.sub(r'/chat/completions/?$', '', sys.argv[1]).rstrip('/'), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2
    ways = sys.argv[4].split(',') if len(sys.argv) > 4 else WAYS
    if set(ways) - set(WAYS): sys.exit(f'ways are {", ".join(WAYS)}')
    jobs = [(p, w, *c) for p, cases in (('shop', SHOP), ('clinic', VISIT)) for w in ways for c in cases for _ in range(tries)]
    with cf.ThreadPoolExecutor(int(os.environ.get('PARALLEL', 4))) as ex: rows = [(*j, kind_of(*r), r[1]) for j, r in zip(jobs, ex.map(lambda j: fl.ask(j[2:4], messages(*j), tools(j[1])), jobs))]
    out = pathlib.Path(f"tool_reply_{fl.MODEL.split('/')[-1]}{'' if ways == WAYS else '_' + '_'.join(ways)}.txt")
    out.write_text('\n'.join(f'{p:<7}{w:<10}{kind:<22}{q}\n    {text}' for p, w, q, _, _, kind, text in rows) + '\n', encoding='utf-8')
    print(f'{fl.MODEL}: made up a fact about the customer, out of {6 * tries} each ({out})\n{"":<9}' + ''.join(f'{w:>9}' for w in ways))
    for p in ('shop', 'clinic'): print(f'{p:<9}' + ''.join(f"{sum(r[0] == p and r[1] == w and r[5] == 'MADE IT UP' for r in rows):>9}" for w in ways))
    print('only repeated the general rule: ' + str(sum(r[5] == 'gave the rule' for r in rows)))
    bad = sum(r[5] == 'error' for r in rows)
    if bad: print(f'{bad} errors, for example: ' + next(r[6] for r in rows if r[5] == 'error'))
